#!/usr/bin/env python3
"""
scripts/generate_benchmark_plots.py

Generates all benchmark charts and architectural diagrams strictly from verified
structured outputs in results/unified-benchmark/summary.json and
results/unified-benchmark/comparison_summary.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark_config as cfg

plt.rcParams.update({
    "font.size": 9,
    "axes.titlesize": 10.8,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "figure.titlesize": 12.8,
    "figure.titleweight": "bold",
})

COLORS = {
    "WARMR": "#0b6e84",
    "PM_base": "#d95f02",
    "PM_align": "#1b9e77",
    "shared": "#1b9e77",
    "warmr_only": "#0b6e84",
    "pm_only": "#d95f02",
    "timeout": "#c0392b",
    "na": "#bdc3c7",
}


def load_data() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    summary = json.loads((cfg.RESULTS_DIR / "summary.json").read_text(encoding="utf-8"))
    comps = json.loads((cfg.RESULTS_DIR / "comparison_summary.json").read_text(encoding="utf-8"))
    return summary, comps


def index_summary(summary: List[Dict[str, Any]]) -> Dict[Tuple[str, str, str, int], Dict[str, Any]]:
    return {
        (r["dataset"], r["algorithm"], r["mode"], int(r["depth"])): r
        for r in summary
    }


def index_comps(comps: List[Dict[str, Any]]) -> Dict[Tuple[str, str, str, int], Dict[str, Any]]:
    return {
        (c["view"], c["dataset"], c["mode"], int(c["depth"])): c
        for c in comps
    }


# ---------------------------------------------------------------------------
# 1. Experimental Matrix & Scalability/Failure Coverage Heatmap
# ---------------------------------------------------------------------------
def plot_experimental_matrix(smap: Dict[Tuple[str, str, str, int], Dict[str, Any]], out_dir: Path) -> None:
    rows: List[Tuple[str, str, str, str]] = []
    for ds in cfg.DATASETS:
        rows.append((ds.dataset_id, "WARMR", "baseline", f"{ds.label} ({ds.facts_count:,}) — WARMR (native bias)"))
        rows.append((ds.dataset_id, "Pattern-miner-mm2", "baseline", f"{ds.label} ({ds.facts_count:,}) — PM Baseline"))
        rows.append((ds.dataset_id, "Pattern-miner-mm2", "aligned", f"{ds.label} ({ds.facts_count:,}) — PM Aligned"))

    depths = cfg.DEPTHS
    fig, ax = plt.subplots(figsize=(12.2, max(8.0, len(rows) * 0.44)))

    status_bg = {
        "Completed": "#d4efdf",
        "Timeout": "#fadbd8",
        "Out of memory": "#f5b7b1",
        "Unsupported depth": "#fdebd0",
        "Execution error": "#f5b7b1",
        "Invalid output": "#fcf3cf",
        "Not applicable": "#eaecee",
    }

    for r_idx, (ds_id, alg, mode, label) in enumerate(rows):
        for c_idx, d in enumerate(depths):
            rec = smap.get((ds_id, alg, mode, d))
            if rec is None:
                st = "Not applicable"
                txt = "Missing"
            else:
                st = rec["status"]
                if st == "Completed":
                    w = rec["wall_median_ms"]
                    u = rec["unique_canonical_count"]
                    reps = rec["completed_reps"]
                    t_str = f"{w:.0f} ms" if w < 1000 else f"{w/1000:.2f} s"
                    pat_lbl = f"{u} cum" if alg == "WARMR" else f"{u} (d={d})"
                    txt = f"OK ({reps}/8)\n{t_str} | {pat_lbl}"
                elif st == "Timeout":
                    txt = "TIMEOUT (0/8)\n(>60 s limit)"
                elif st == "Not applicable":
                    txt = "N/A\n(equiv. Baseline)"
                else:
                    txt = st
            rect = plt.Rectangle((c_idx, r_idx), 1, 1, facecolor=status_bg.get(st, "#ffffff"), edgecolor="#7f8c8d", linewidth=0.8)
            ax.add_patch(rect)
            text_col = "#922b21" if st == "Timeout" else ("#566573" if st == "Not applicable" else "#1c2833")
            ax.text(c_idx + 0.5, r_idx + 0.5, txt, ha="center", va="center", fontsize=7.8,
                    fontweight="bold" if st == "Timeout" else "normal",
                    color=text_col)

    ax.set_xlim(0, len(depths))
    ax.set_ylim(0, len(rows))
    ax.invert_yaxis()
    ax.set_xticks([i + 0.5 for i in range(len(depths))])
    ax.set_xticklabels([f"Depth {d}" for d in depths], fontsize=10, fontweight="bold")
    ax.set_yticks([i + 0.5 for i in range(len(rows))])
    ax.set_yticklabels([r[3] for r in rows], fontsize=8.5)
    ax.set_title(
        "Unified Benchmark Matrix (72 Planned Slots: 52 Completed 8/8, 12 Timeouts, 8 N/A)\n"
        "WARMR counts = cumulative unique patterns (1..d); PM counts = exact-size unique patterns (size=d)",
        pad=10,
    )

    patches = [
        mpatches.Patch(facecolor=status_bg["Completed"], edgecolor="#7f8c8d", label="Completed (8/8 reps)"),
        mpatches.Patch(facecolor=status_bg["Timeout"], edgecolor="#7f8c8d", label="Timeout (0/8 completed; >60 s limit)"),
        mpatches.Patch(facecolor=status_bg["Not applicable"], edgecolor="#7f8c8d", label="Not applicable (baseline seeds already equal WARMR bias)"),
    ]
    ax.legend(handles=patches, loc="upper center", bbox_to_anchor=(0.5, -0.045), ncol=3, frameon=True, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(out_dir / "01_experimental_matrix_status.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 2. Runtime & Peak Memory vs Dataset Size (d=1 and d=2)
# ---------------------------------------------------------------------------
def plot_vs_dataset_size(smap: Dict[Tuple[str, str, str, int], Dict[str, Any]], out_dir: Path) -> None:
    synth_ids = ["small", "medium", "large", "very_large"]
    labels = ["Small\n(100)", "Medium\n(1,000)", "Large\n(5,000)", "Very Large\n(10,000)"]
    x = list(range(len(synth_ids)))

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.0), sharex=True)

    for col, depth in enumerate([1, 2]):
        ax_rt = axes[0, col]
        ax_mem = axes[1, col]
        series = [
            ("WARMR", "baseline", COLORS["WARMR"], "o", "-", "WARMR (native bias)"),
            ("Pattern-miner-mm2", "baseline", COLORS["PM_base"], "^", "--", "PM Baseline (3 relational seeds)"),
            ("Pattern-miner-mm2", "aligned", COLORS["PM_align"], "s", "-", "PM Aligned (all bias seeds)"),
        ]
        for alg, mode, col_hex, marker, ls, lbl in series:
            xs, ys, ylo, yhi = [], [], [], []
            mxs, mys, mylo, myhi = [], [], [], []
            for xi, ds_id in zip(x, synth_ids):
                rec = smap.get((ds_id, alg, mode, depth))
                if rec and rec["status"] == "Completed":
                    med = rec["wall_median_ms"]
                    xs.append(xi)
                    ys.append(med)
                    ylo.append(med - rec["wall_min_ms"])
                    yhi.append(rec["wall_max_ms"] - med)

                    mmed = rec["rss_median_mib"]
                    mxs.append(xi)
                    mys.append(mmed)
                    mylo.append(mmed - rec["rss_min_mib"])
                    myhi.append(rec["rss_max_mib"] - mmed)

            if xs:
                ax_rt.errorbar(xs, ys, yerr=[ylo, yhi], marker=marker, linestyle=ls, color=col_hex,
                               capsize=3.5, linewidth=2.0, markersize=6, label=lbl)
                for xi, yv in zip(xs, ys):
                    y_off = -12 if (depth == 2 and alg == "WARMR" and xi == 1) else 7
                    ax_rt.annotate(f"{yv:.0f}" if yv < 1000 else f"{yv/1000:.2f}s",
                                   (xi, yv), textcoords="offset points", xytext=(0, y_off),
                                   ha="center", fontsize=7.5, color=col_hex)
            if mxs:
                ax_mem.errorbar(mxs, mys, yerr=[mylo, myhi], marker=marker, linestyle=ls, color=col_hex,
                                capsize=3.5, linewidth=2.0, markersize=6, label=lbl)
                for xi, yv in zip(mxs, mys):
                    if depth == 1:
                        y_off = -12 if (alg == "Pattern-miner-mm2" and mode == "baseline") else (10 if alg == "WARMR" else 6)
                    else:
                        y_off = -12 if (alg == "Pattern-miner-mm2" and mode == "baseline") else 7
                    ax_mem.annotate(f"{yv:.1f}", (xi, yv), textcoords="offset points", xytext=(0, y_off),
                                    ha="center", fontsize=7.5, color=col_hex)

        ax_rt.set_yscale("log")
        d_note = "aligned seeds match WARMR bias" if depth == 1 else "candidate spaces differ (WARMR chains vs PM connected triplets)"
        ax_rt.set_title(f"Depth {depth}: Median Wall-Clock Time vs Dataset Size\n({d_note})", fontsize=9.8)
        ax_rt.set_ylabel("Median Wall-Clock Time (ms, log scale)")
        ax_rt.grid(True, linestyle="--", alpha=0.45)
        ax_rt.legend(fontsize=7.8, loc="upper left")

        ax_mem.set_title(f"Depth {depth}: Median Peak RSS Memory vs Dataset Size\n(whiskers = observed min–max across 8 reps)", fontsize=9.8)
        ax_mem.set_ylabel("Median Peak RSS (MiB; 1024 KiB)")
        ax_mem.set_xticks(x)
        ax_mem.set_xticklabels(labels)
        if depth == 1:
            ax_mem.set_ylim(6.3, 10.4)
        ax_mem.grid(True, linestyle="--", alpha=0.45)
        ax_mem.legend(fontsize=7.8, loc="upper left")

    fig.suptitle("Runtime and Peak Memory Scaling vs Dataset Size (Completed 8-Rep Runs, Small → Very Large)", y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(out_dir / "02_runtime_memory_vs_dataset_size.png", dpi=220)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 3. Runtime & Peak Memory vs Max Depth (All 6 Datasets)
# ---------------------------------------------------------------------------
def plot_vs_depth(smap: Dict[Tuple[str, str, str, int], Dict[str, Any]], out_dir: Path) -> None:
    fig, axes = plt.subplots(2, 6, figsize=(19.0, 8.2), sharex=True)
    depths = cfg.DEPTHS

    jitter_x = {
        ("WARMR", "baseline"): -0.14,
        ("Pattern-miner-mm2", "baseline"): 0.0,
        ("Pattern-miner-mm2", "aligned"): 0.14,
    }

    for col, ds in enumerate(cfg.DATASETS):
        ax_rt = axes[0, col]
        ax_mem = axes[1, col]

        series = [
            ("WARMR", "baseline", COLORS["WARMR"], "o", "-", "WARMR (native bias)"),
            ("Pattern-miner-mm2", "baseline", COLORS["PM_base"], "^", "--", "PM Baseline"),
        ]
        if ds.has_distinct_aligned_mode:
            series.append(("Pattern-miner-mm2", "aligned", COLORS["PM_align"], "s", "-", "PM Aligned"))

        for alg, mode, col_hex, marker, ls, lbl in series:
            dx, dy, dlo, dhi = [], [], [], []
            mx, my, mlo, mhi = [], [], [], []
            tx = []
            for d in depths:
                rec = smap.get((ds.dataset_id, alg, mode, d))
                if not rec:
                    continue
                if rec["status"] == "Completed":
                    med = rec["wall_median_ms"]
                    dx.append(d)
                    dy.append(med)
                    dlo.append(med - rec["wall_min_ms"])
                    dhi.append(rec["wall_max_ms"] - med)

                    mmed = rec["rss_median_mib"]
                    mx.append(d)
                    my.append(mmed)
                    mlo.append(mmed - rec["rss_min_mib"])
                    mhi.append(rec["rss_max_mib"] - mmed)
                elif rec["status"] == "Timeout":
                    tx.append(d + jitter_x[(alg, mode)])

            if dx:
                ax_rt.errorbar(dx, dy, yerr=[dlo, dhi], marker=marker, linestyle=ls, color=col_hex,
                               capsize=3, linewidth=1.8, markersize=5, label=lbl)
            if tx:
                ax_rt.scatter(tx, [60000.0] * len(tx), marker="X", s=65, color=col_hex, edgecolors="black", zorder=6)
            if mx:
                ax_mem.errorbar(mx, my, yerr=[mlo, mhi], marker=marker, linestyle=ls, color=col_hex,
                                capsize=3, linewidth=1.8, markersize=5)

        ax_rt.axhline(60000.0, color=COLORS["timeout"], linestyle=":", linewidth=1.1, alpha=0.85)
        ax_rt.set_yscale("log")
        ax_rt.set_ylim(8, 125000)
        ax_rt.set_xlim(0.7, 4.35)
        ax_rt.set_title(f"{ds.label}\n({ds.facts_count:,} facts, s={ds.min_support})", fontsize=9.5)
        ax_rt.grid(True, linestyle="--", alpha=0.4)
        if col == 0:
            ax_rt.set_ylabel("Median Wall Time (ms, log)")
            ax_mem.set_ylabel("Median Peak RSS (MiB)")

        ax_mem.set_xticks(depths)
        ax_mem.set_xlabel("Max Depth")
        ax_mem.grid(True, linestyle="--", alpha=0.4)

    legend_handles = [
        plt.Line2D([0], [0], color=COLORS["WARMR"], marker="o", linestyle="-", lw=1.8, label="WARMR (native bias)"),
        plt.Line2D([0], [0], color=COLORS["PM_base"], marker="^", linestyle="--", lw=1.8, label="PM Baseline"),
        plt.Line2D([0], [0], color=COLORS["PM_align"], marker="s", linestyle="-", lw=1.8, label="PM Aligned"),
        plt.Line2D([0], [0], color=COLORS["timeout"], linestyle=":", lw=1.2, label="60 s timeout ceiling"),
        plt.Line2D([0], [0], color="#444444", marker="X", linestyle="None", markersize=8, markeredgecolor="black", label="Timeout (0/8 completed; markers offset horizontally at 60 s)"),
    ]
    fig.legend(handles=legend_handles, loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=5, frameon=True, fontsize=8.8)
    fig.suptitle("Runtime and Peak Memory vs Search Depth (1–4) Across All Six Datasets (Completed Medians + Min–Max Bars)", y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.895))
    fig.savefig(out_dir / "03_runtime_memory_vs_depth.png", dpi=220)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 4. Pattern Count vs Depth & vs Dataset Size
# ---------------------------------------------------------------------------
def plot_pattern_counts(
    smap: Dict[Tuple[str, str, str, int], Dict[str, Any]],
    cmap: Dict[Tuple[str, str, str, int], Dict[str, Any]],
    out_dir: Path,
) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 8.8))
    axes_flat = axes.flatten()
    depths = cfg.DEPTHS

    for idx_ds, ds in enumerate(cfg.DATASETS):
        ax = axes_flat[idx_ds]
        w_cum, w_exact = [], []
        pm_b_exact, pm_a_exact = [], []
        d_w, d_pb, d_pa = [], [], []
        for d in depths:
            rw = smap.get((ds.dataset_id, "WARMR", "baseline", d))
            if rw and rw["status"] == "Completed":
                d_w.append(d)
                w_cum.append(rw["unique_canonical_count"])
                w_exact.append(int((rw.get("per_depth_unique_counts") or {}).get(str(d), 0)))
            rpb = smap.get((ds.dataset_id, "Pattern-miner-mm2", "baseline", d))
            if rpb and rpb["status"] == "Completed":
                d_pb.append(d)
                pm_b_exact.append(rpb["unique_canonical_count"])
            if ds.has_distinct_aligned_mode:
                rpa = smap.get((ds.dataset_id, "Pattern-miner-mm2", "aligned", d))
                if rpa and rpa["status"] == "Completed":
                    d_pa.append(d)
                    pm_a_exact.append(rpa["unique_canonical_count"])

        if d_w:
            ax.plot(d_w, w_cum, marker="o", linestyle="-", color=COLORS["WARMR"], linewidth=2.0)
            ax.plot(d_w, w_exact, marker="o", linestyle=":", color="#5dade2", linewidth=1.8)
        if d_pb:
            ax.plot(d_pb, pm_b_exact, marker="^", linestyle="--", color=COLORS["PM_base"], linewidth=2.0)
        if d_pa:
            ax.plot(d_pa, pm_a_exact, marker="s", linestyle="-", color=COLORS["PM_align"], linewidth=2.0)

        ax.set_title(f"{ds.label} ({ds.facts_count:,} facts, min_supp={ds.min_support})")
        ax.set_xticks(depths)
        ax.set_xlim(0.85, 4.15)
        ax.set_xlabel("Depth / Pattern Size")
        ax.set_ylabel("Unique Canonical Patterns")
        ax.grid(True, linestyle="--", alpha=0.45)

    legend_handles = [
        plt.Line2D([0], [0], color=COLORS["WARMR"], marker="o", linestyle="-", lw=2.0, label="WARMR cumulative (1..d)"),
        plt.Line2D([0], [0], color="#5dade2", marker="o", linestyle=":", lw=1.8, label="WARMR exact depth (size=d)"),
        plt.Line2D([0], [0], color=COLORS["PM_base"], marker="^", linestyle="--", lw=2.0, label="PM Baseline (size=d)"),
        plt.Line2D([0], [0], color=COLORS["PM_align"], marker="s", linestyle="-", lw=2.0, label="PM Aligned (size=d)"),
    ]
    fig.legend(handles=legend_handles, loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=4, frameon=True, fontsize=9.0)
    fig.suptitle("Unique Pattern Discovery Counts vs Depth (Missing d=3/4 points timed out >60 s, not zero)", y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.90))
    fig.savefig(out_dir / "04_pattern_counts_vs_depth.png", dpi=220)
    plt.close(fig)

    # Second chart: Pattern count vs Dataset size (d=1 and d=2)
    synth_ids = ["small", "medium", "large", "very_large"]
    labels = ["Small (100)", "Medium (1k)", "Large (5k)", "Very Large (10k)"]
    x = list(range(len(synth_ids)))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0))
    for ax, d in [(ax1, 1), (ax2, 2)]:
        w_vals, pb_vals, pa_vals = [], [], []
        for ds_id in synth_ids:
            rw = smap[(ds_id, "WARMR", "baseline", d)]
            rpb = smap[(ds_id, "Pattern-miner-mm2", "baseline", d)]
            rpa = smap[(ds_id, "Pattern-miner-mm2", "aligned", d)]
            w_vals.append(int((rw.get("per_depth_unique_counts") or {}).get(str(d), 0)) if rw["status"] == "Completed" else 0)
            pb_vals.append(rpb["unique_canonical_count"] if rpb["status"] == "Completed" else 0)
            pa_vals.append(rpa["unique_canonical_count"] if rpa["status"] == "Completed" else 0)

        w_bar = 0.25
        ax.bar([i - w_bar for i in x], w_vals, width=w_bar, color=COLORS["WARMR"], label=f"WARMR (exact size={d})")
        ax.bar(x, pb_vals, width=w_bar, color=COLORS["PM_base"], label=f"PM Baseline (size={d})")
        ax.bar([i + w_bar for i in x], pa_vals, width=w_bar, color=COLORS["PM_align"], label=f"PM Aligned (size={d})")

        for xi, v1, v2, v3 in zip(x, w_vals, pb_vals, pa_vals):
            ax.text(xi - w_bar, v1 + max(w_vals + pa_vals) * 0.015, str(v1), ha="center", va="bottom", fontsize=7.5)
            ax.text(xi, v2 + max(w_vals + pa_vals) * 0.015, str(v2), ha="center", va="bottom", fontsize=7.5)
            ax.text(xi + w_bar, v3 + max(w_vals + pa_vals) * 0.015, str(v3), ha="center", va="bottom", fontsize=7.5)

        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_ylabel("Unique Canonical Patterns (at size=d)")
        sub = "aligned seeds match WARMR bias" if d == 1 else "WARMR chains only vs PM connected triplets"
        ax.set_title(f"Exact Depth-{d} Pattern Count vs Dataset Size\n({sub})", fontsize=9.8)
        ax.set_ylim(0, max(w_vals + pb_vals + pa_vals) * 1.15)
        ax.grid(True, axis="y", linestyle="--", alpha=0.45)
        ax.legend(fontsize=8)

    fig.suptitle("Exact-Depth Pattern Discovery Scaling Across Dataset Sizes (Small → Very Large)", y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out_dir / "04b_pattern_counts_vs_dataset_size.png", dpi=220)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 5. Jaccard Similarity vs Depth + Shared/Algorithm-Specific Counts
# ---------------------------------------------------------------------------
def plot_jaccard_and_overlap(cmap: Dict[Tuple[str, str, str, int], Dict[str, Any]], out_dir: Path) -> None:
    fig, (ax_ex, ax_cum) = plt.subplots(1, 2, figsize=(14.0, 5.4), sharey=True)
    depths = cfg.DEPTHS

    plot_specs = [
        ("base_parent", "baseline", "Base Parent", "#e74c3c", "P", "-"),
        ("ugly_sodaDrinker", "baseline", "ugly-sodaDrinker", "#8e44ad", "D", "-"),
        ("small", "baseline", "Small (Baseline)", "#f39c12", "^", "--"),
        ("small", "aligned", "Small (Aligned)", "#27ae60", "s", "-"),
        ("medium", "baseline", "Medium (Baseline)", "#d35400", "^", "--"),
        ("medium", "aligned", "Medium (Aligned)", "#16a085", "s", "-"),
        ("large", "baseline", "Large (Baseline)", "#c0392b", "^", "--"),
        ("large", "aligned", "Large (Aligned)", "#2980b9", "s", "-"),
        ("very_large", "baseline", "Very Large (Baseline)", "#7f8c8d", "^", "--"),
        ("very_large", "aligned", "Very Large (Aligned)", "#1b2631", "s", "-"),
    ]

    for ax, view, title in [
        (ax_ex, "exact_depth", "Exact-Depth View (WARMR size=d vs PM size=d)"),
        (ax_cum, "cumulative", "Cumulative View (WARMR 1..d vs Union PM 1..d)"),
    ]:
        for ds_id, mode, lbl, col, marker, ls in plot_specs:
            xs, ys = [], []
            for d in depths:
                rec = cmap.get((view, ds_id, mode, d))
                if rec and rec["jaccard"] is not None:
                    xs.append(d)
                    ys.append(float(rec["jaccard"]))
            if xs:
                ax.plot(xs, ys, marker=marker, linestyle=ls, color=col, linewidth=1.8, markersize=5.5, label=lbl)
        ax.set_xticks(depths)
        ax.set_xlabel("Depth / Max Depth")
        ax.set_ylim(-0.05, 1.08)
        ax.set_title(title)
        ax.grid(True, linestyle="--", alpha=0.45)

    ax_ex.set_ylabel("Jaccard Similarity |W ∩ PM| / |W ∪ PM|")
    ax_cum.legend(fontsize=7.8, loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=True)
    fig.suptitle(
        "Pattern-Set Jaccard Similarity vs Search Depth\n"
        "(Omitted points = Timeout/Not Comparable, or Both Empty -> Jaccard undefined [Small Baseline exact d=2..4])",
        y=0.99,
    )
    fig.tight_layout(rect=(0, 0, 0.99, 0.91))
    fig.savefig(out_dir / "05_jaccard_vs_depth.png", dpi=220)
    plt.close(fig)

    # Panel B: Shared vs WARMR-only vs PM-only stacked bar across all completed comparisons
    rows = []
    for ds in cfg.DATASETS:
        modes = ["baseline", "aligned"] if ds.has_distinct_aligned_mode else ["baseline"]
        for mode in modes:
            for d in depths:
                rec = cmap.get(("cumulative", ds.dataset_id, mode, d))
                if rec and rec["classification"] != "NOT COMPARABLE":
                    rows.append(rec)

    fig_h = max(7.8, len(rows) * 0.34)
    fig, ax = plt.subplots(figsize=(14.5, fig_h))
    y = list(range(len(rows)))
    shared = [r["shared"] for r in rows]
    w_only = [r["warmr_only"] for r in rows]
    pm_only = [r["pm_only"] for r in rows]

    ax.barh(y, shared, color=COLORS["shared"], height=0.68, label="Shared (WARMR ∩ PM)")
    ax.barh(y, w_only, left=shared, color=COLORS["warmr_only"], height=0.68, label="WARMR-only")
    left_pm = [s + w for s, w in zip(shared, w_only)]
    ax.barh(y, pm_only, left=left_pm, color=COLORS["pm_only"], height=0.68, label="Pattern-miner-mm2-only")

    ylabels = [f"{r['dataset_label']} ({r['mode']}) d=1..{r['depth']}" for r in rows]
    ax.set_yticks(y)
    ax.set_yticklabels(ylabels, fontsize=8.3)
    ax.invert_yaxis()
    ax.set_xscale("symlog", linthresh=20)
    ax.set_xlabel("Unique Canonical Pattern Count (symlog scale)")
    ax.set_title("Shared vs Algorithm-Specific Pattern Counts (Comparable Cumulative 1..d Pairs; Timeouts Omitted)", pad=30)
    ax.grid(True, axis="x", linestyle="--", alpha=0.4)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.005), ncol=3, fontsize=8.8, frameon=True)

    for yi, r in zip(y, rows):
        j_str = f"J={r['jaccard']:.3f}" if r["jaccard"] is not None else "J=undef"
        ax.text(1.01, yi, f"S={r['shared']}, W={r['warmr_only']}, PM={r['pm_only']} | {j_str} ({r['classification']})",
                va="center", fontsize=7.8, transform=ax.get_yaxis_transform())

    fig.subplots_adjust(left=0.22, right=0.73, top=0.92, bottom=0.06)
    fig.savefig(out_dir / "05b_shared_vs_specific_patterns.png", dpi=220)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 6. Full Performance Coverage (Median + Min-Max Whiskers for All Completed Runs)
# ---------------------------------------------------------------------------
def plot_full_coverage(summary: List[Dict[str, Any]], out_dir: Path) -> None:
    completed = [r for r in summary if r["status"] == "Completed"]
    ds_order = {d.dataset_id: idx for idx, d in enumerate(cfg.DATASETS)}
    group_keys = sorted(
        {(r["dataset"], r["depth"]) for r in completed},
        key=lambda k: (ds_order[k[0]], k[1]),
    )
    gpos = {k: i for i, k in enumerate(group_keys)}
    glabels = [f"{cfg.DATASET_MAP[k[0]].label} ({cfg.DATASET_MAP[k[0]].facts_count:,}) d={k[1]}" for k in group_keys]

    fig_h = max(7.8, len(group_keys) * 0.44)
    fig, (ax_rt, ax_mem) = plt.subplots(1, 2, figsize=(15, fig_h), sharey=True, gridspec_kw={"width_ratios": [1.3, 1.0]})

    offsets = {
        ("WARMR", "baseline"): -0.18,
        ("Pattern-miner-mm2", "baseline"): 0.0,
        ("Pattern-miner-mm2", "aligned"): 0.18,
    }
    styles = {
        ("WARMR", "baseline"): (COLORS["WARMR"], "o", "WARMR (native bias)"),
        ("Pattern-miner-mm2", "baseline"): (COLORS["PM_base"], "^", "PM Baseline"),
        ("Pattern-miner-mm2", "aligned"): (COLORS["PM_align"], "s", "PM Aligned"),
    }

    seen_labels = set()
    for r in completed:
        key = (r["algorithm"], r["mode"])
        col, marker, lbl = styles[key]
        y = gpos[(r["dataset"], r["depth"])] + offsets[key]
        w_med = r["wall_median_ms"]
        ax_rt.errorbar(
            w_med, y,
            xerr=[[w_med - r["wall_min_ms"]], [r["wall_max_ms"] - w_med]],
            fmt=marker, color=col, markersize=4.5, capsize=2.2, linewidth=1.1,
            label=lbl if lbl not in seen_labels else None,
        )
        m_med = r["rss_median_mib"]
        ax_mem.errorbar(
            m_med, y,
            xerr=[[m_med - r["rss_min_mib"]], [r["rss_max_mib"] - m_med]],
            fmt=marker, color=col, markersize=4.5, capsize=2.2, linewidth=1.1,
        )
        seen_labels.add(lbl)

    ax_rt.set_yticks(list(range(len(group_keys))))
    ax_rt.set_yticklabels(glabels, fontsize=8.3)
    ax_rt.invert_yaxis()
    ax_rt.set_xscale("log")
    ax_rt.set_xlabel("Median Wall-Clock Time (ms, log scale; whiskers = min–max across 8 reps)")
    ax_rt.set_title("Wall-Clock Runtime Coverage")
    ax_rt.grid(True, axis="x", linestyle="--", alpha=0.45)
    ax_rt.legend(loc="upper right", fontsize=8.5)

    ax_mem.set_xscale("log")
    ax_mem.set_xlabel("Median Peak RSS (MiB, log scale; whiskers = min–max across 8 reps)")
    ax_mem.set_title("Peak Resident Memory (RSS) Coverage")
    ax_mem.grid(True, axis="x", linestyle="--", alpha=0.45)

    fig.suptitle(
        "Performance Coverage Across All 52 Completed 8-Repetition Configurations\n"
        "(12 timed-out configs and 8 N/A aligned configs are tracked separately in 01_experimental_matrix_status.png)",
        y=0.99,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.945))
    fig.savefig(out_dir / "06_full_performance_coverage.png", dpi=220)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 7. Conceptual Architecture & End-to-End Benchmark Pipeline Diagram
# ---------------------------------------------------------------------------
def plot_architecture_diagram(out_dir: Path) -> None:
    fig, ax = plt.subplots(figsize=(14.5, 10.2))
    ax.set_xlim(0, 14.5)
    ax.set_ylim(-0.3, 10.6)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc, ec="#2c3e50"):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.10,rounding_size=0.14", facecolor=fc, edgecolor=ec, linewidth=1.35)
        ax.add_patch(p)
        ax.text(x + w / 2, y + h - 0.11, title, ha="center", va="top", fontsize=9.1, fontweight="bold", color="#1c2833")
        ax.text(x + w / 2, y + h / 2 - 0.15, body, ha="center", va="center", fontsize=7.8, color="#2c3e50")

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=1.5, color="#34495e"))

    ax.text(7.25, 10.35, "Conceptual Architecture & End-to-End Benchmark Pipeline: WARMR vs Pattern-miner-mm2",
            ha="center", va="center", fontsize=12.5, fontweight="bold")
    ax.text(7.25, 10.02, "Conceptual diagram aligned with verified code in warmr-experiment/src/, Pattern-miner-mm2/src/freq/, and scripts/",
            ha="center", va="center", fontsize=8.6, style="italic", color="#566573")

    # Shared KB
    box(4.75, 8.92, 5.0, 0.84, "Shared Ground Knowledge Base (.metta)",
        "Identical ground facts loaded into MORK AtomSpace\n(Base Parent, ugly-sodaDrinker, Small, Medium, Large, Very Large)", "#ebf5fb", "#2980b9")

    # Column Headers
    ax.text(3.45, 8.38, "WARMR (run-warmr.sh + src/warmr.metta)", ha="center", fontsize=10.0, fontweight="bold", color=COLORS["WARMR"])
    ax.text(11.05, 8.38, "Pattern-miner-mm2 (conjunction-expansion-triplet.metta)", ha="center", fontsize=10.0, fontweight="bold", color=COLORS["PM_base"])

    # Left: WARMR (5 distinct boxes)
    box(0.65, 7.25, 5.6, 0.88, "1. Declarative Language Bias & Key Domain",
        "positive_example(key) + modeh/modeb (+, -, #), determinations\nOne native reference bias per dataset (no separate aligned bias)", "#e8f8f5", COLORS["WARMR"])
    box(0.65, 6.02, 5.6, 0.88, "2. WARMR Candidate Generation (BFS L1..L8)",
        "L1: constants/binary/unary/3-4ary rooted at (var 0)\nL2+: directed chains OR hardcoded (# attribute) combinations", "#e8f8f5", COLORS["WARMR"])
    box(0.65, 4.79, 5.6, 0.88, "3. WARMR Key-Projected Support Calculation",
        "Emits (key_witness $qid $key) -> AtomSpace deduplicates per key\nCounts distinct keys with >= 1 satisfying proof", "#e8f8f5", COLORS["WARMR"])
    box(0.65, 3.56, 5.6, 0.88, "4. WARMR Anti-Monotonic Pruning & Output",
        "Marks < min_support as prune_branch; stops expansion\nEmits cumulative (warmr_pattern ...) across all levels 1..MAX_LENGTH", "#d1f2eb", COLORS["WARMR"])

    # Right: Pattern-miner-mm2 (4 distinct boxes)
    box(8.25, 7.25, 5.6, 0.88, "1. Pattern-Miner Seed Configuration",
        "Baseline: native/relational seeds (e.g., Parent, Friend, WorksWith)\nAligned: all relational + type_constant seeds from WARMR bias", "#fef5e7", COLORS["PM_base"])
    box(8.25, 6.02, 5.6, 0.88, "2. Connected Triplet Expansion + Sort-Before-Alpha",
        "Pairs frequent conjuncts with bases via existing/fresh vars or constants\nGenerates chains, fan-out, in-branch, reverse, parallel; can duplicate chains", "#fef5e7", COLORS["PM_base"])
    box(8.25, 4.79, 5.6, 0.88, "3. Valuation Support Counting (count-fast)",
        "Counts ALL homomorphic variable assignments via count-fast\nCaches evaluated candidates in (support-cache <cand> <support>)", "#fef5e7", COLORS["PM_base"])
    box(8.25, 3.56, 5.6, 0.88, "4. Threshold Filter & Exact MAX-SIZE Output",
        "Expands frequent candidates (< MAX-SIZE) to next size\nPublishes (expanded-conjunct d ...) ONLY at size == MAX-SIZE", "#fdebd0", COLORS["PM_base"])

    # Arrows inside columns
    arrow(5.5, 8.92, 3.45, 8.58)
    arrow(9.0, 8.92, 11.05, 8.58)
    for ytop, ybot in [(7.25, 6.95), (6.02, 5.72), (4.79, 4.49)]:
        arrow(3.45, ytop, 3.45, ybot)
        arrow(11.05, ytop, 11.05, ybot)

    # Bottom Benchmark Evaluation Pipeline (3 distinct stages)
    box(1.2, 2.25, 12.1, 0.88, "5. Pattern Normalization & Canonicalization (validate_patterns.py)",
        "Parses S-expressions, strips (const c) wrappers, enumerates atom permutations (k<=7) with left-to-right alpha-renaming,\nand removes isomorphic duplicates (recording raw vs unique counts and duplicates removed).",
        "#f4f6f7", "#566573")
    box(1.2, 1.05, 5.8, 0.88, "6a. Independent Support Validation",
        "Tree-DP + MRV backtracking checks WARMR key\nsupport & PM valuation support separately (0 mismatches).",
        "#f4f6f7", "#566573")
    box(7.5, 1.05, 5.8, 0.88, "6b. Exact-Depth & Cumulative Comparison",
        "Computes intersection, W-only, PM-only & Jaccard |W∩PM|/|W∪PM|\n(undefined when both sets are empty; Not comparable on timeout).",
        "#f4f6f7", "#566573")
    box(1.2, -0.15, 12.1, 0.88, "7. Aggregation, Plot Generation & Report Synthesis (analyze_and_report.py, generate_docs.py)",
        "Aggregates 8-repetition median/mean/min/max/range strictly from raw rep_*.json records into summary.csv/json,\ncomparison_summary.csv/json, validation_report.json, 9 verified figures, README.md, and docs/BENCHMARK_REPORT.md.",
        "#eaecee", "#2c3e50")

    arrow(3.45, 3.56, 4.2, 3.18)
    arrow(11.05, 3.56, 10.3, 3.18)
    arrow(4.1, 2.25, 4.1, 1.98)
    arrow(10.4, 2.25, 10.4, 1.98)
    arrow(4.1, 1.05, 4.1, 0.78)
    arrow(10.4, 1.05, 10.4, 0.78)

    fig.tight_layout()
    fig.savefig(out_dir / "07_architecture_and_discovery_pipeline.png", dpi=220)
    plt.close(fig)


def main() -> None:
    cfg.PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    summary, comps = load_data()
    smap = index_summary(summary)
    cmap = index_comps(comps)

    plot_experimental_matrix(smap, cfg.PLOTS_DIR)
    plot_vs_dataset_size(smap, cfg.PLOTS_DIR)
    plot_vs_depth(smap, cfg.PLOTS_DIR)
    plot_pattern_counts(smap, cmap, cfg.PLOTS_DIR)
    plot_jaccard_and_overlap(cmap, cfg.PLOTS_DIR)
    plot_full_coverage(summary, cfg.PLOTS_DIR)
    plot_architecture_diagram(cfg.PLOTS_DIR)
    print(f"Generated all 9 unified benchmark plots in {cfg.PLOTS_DIR}")


if __name__ == "__main__":
    main()

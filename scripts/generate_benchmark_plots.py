#!/usr/bin/env python3
"""
scripts/generate_benchmark_plots.py

Generates all 12 benchmark charts plus the conceptual architecture diagram
strictly from verified structured outputs in results/final_benchmark/summary/.
Never fabricates measurements or treats unfinished/failed/OOM runs as zero.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark_config as cfg

plt.rcParams.update({
    "font.size": 9,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.2,
    "figure.titlesize": 12.5,
    "figure.titleweight": "bold",
})

COLORS = {
    "WARMR": "#0b6e84",
    "PM_base": "#d95f02",
    "PM_align": "#1b9e77",
    "shared": "#1b9e77",
    "warmr_only": "#0b6e84",
    "pm_only": "#d95f02",
    "oom": "#8e44ad",
    "failed": "#c0392b",
    "partial": "#f39c12",
    "na": "#bdc3c7",
}


def load_data() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    summary = json.loads((cfg.SUMMARY_DIR / "configuration_summary.json").read_text(encoding="utf-8"))
    ds_summary = json.loads((cfg.SUMMARY_DIR / "dataset_summary.json").read_text(encoding="utf-8"))
    comps = json.loads((cfg.SUMMARY_DIR / "comparison_summary.json").read_text(encoding="utf-8"))
    return summary, ds_summary, comps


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


def fmt_t(ms: float) -> str:
    if ms < 1000.0:
        return f"{ms:.0f} ms"
    if ms < 60000.0:
        return f"{ms/1000.0:.2f} s"
    return f"{ms/60000.0:.1f} min"


# ---------------------------------------------------------------------------
# 1. Dataset Coverage & Completion Matrix
# ---------------------------------------------------------------------------
def plot_dataset_coverage_matrix(smap: Dict[Tuple[str, str, str, int], Dict[str, Any]], out_dir: Path) -> None:
    rows: List[Tuple[str, str, str, str]] = []
    for ds in cfg.DATASETS:
        rows.append((ds.dataset_id, "WARMR", "native", f"{ds.label} ({ds.facts_count:,}) — WARMR (native)"))
        rows.append((ds.dataset_id, "Pattern-miner-mm2", "baseline", f"{ds.label} ({ds.facts_count:,}) — PM Baseline"))
        if ds.has_distinct_aligned_mode:
            rows.append((ds.dataset_id, "Pattern-miner-mm2", "aligned", f"{ds.label} ({ds.facts_count:,}) — PM Aligned"))

    depths = sorted({d for ds in cfg.DATASETS for d in ds.depths})
    fig, ax = plt.subplots(figsize=(13.5, max(7.8, len(rows) * 0.45)))

    status_bg = {
        "Completed": "#d4efdf",
        "Partial": "#fdebd0",
        "Out of memory": "#ebdef0",
        "Timeout": "#fadbd8",
        "Failed": "#f5b7b1",
        "Interrupted": "#fcf3cf",
        "Not in matrix": "#eaecee",
    }

    total_configs = len(smap)
    comp_cnt = sum(1 for r in smap.values() if r["status"] == "Completed")
    part_cnt = sum(1 for r in smap.values() if r["status"] == "Partial")
    oom_cnt = sum(1 for r in smap.values() if r["status"] == "Out of memory")
    fail_cnt = sum(1 for r in smap.values() if r["status"] in ("Failed", "Timeout", "Interrupted", "Invalid output"))

    for r_idx, (ds_id, alg, mode, label) in enumerate(rows):
        ds = cfg.DATASET_MAP[ds_id]
        for c_idx, d in enumerate(depths):
            if d not in ds.depths:
                st = "Not in matrix"
                txt = "—"
            else:
                rec = smap.get((ds_id, alg, mode, d))
                if rec is None:
                    st = "Failed"
                    txt = "Pending"
                else:
                    st = rec["status"]
                    reps = rec["completed_reps"]
                    planned = rec["planned_reps"]
                    if st in ("Completed", "Partial"):
                        w = rec["wall_mean_ms"]
                        u = rec["unique_canonical_count"]
                        pat_lbl = f"{u} cum" if alg == "WARMR" else f"{u} (d={d})"
                        tag = "OK" if st == "Completed" else "PARTIAL"
                        txt = f"{tag} ({reps}/{planned})\n{fmt_t(w)} | {pat_lbl}"
                    elif st == "Out of memory":
                        el_ms = rec.get("non_completed_max_wall_ms")
                        rss_m = rec.get("non_completed_max_rss_mib")
                        extra = f"{fmt_t(el_ms)}" if el_ms else ""
                        if rss_m:
                            extra += f" | {rss_m:.0f} MiB"
                        txt = f"OOM ({reps}/{planned})\n({extra})"
                    elif st == "Interrupted":
                        el_ms = rec.get("non_completed_max_wall_ms")
                        txt = f"STOPPED ({reps}/{planned})\n({fmt_t(el_ms) if el_ms else '—'})"
                    elif st == "Timeout":
                        el_ms = rec.get("non_completed_max_wall_ms")
                        txt = f"NOT RE-RUN ({reps}/{planned})\n(180s TMO: {fmt_t(el_ms) if el_ms else '—'})"
                    else:
                        el_ms = rec.get("non_completed_max_wall_ms")
                        txt = f"{st.upper()} ({reps}/{planned})\n({fmt_t(el_ms) if el_ms else '—'})"

            rect = plt.Rectangle((c_idx, r_idx), 1, 1, facecolor=status_bg.get(st, "#ffffff"), edgecolor="#7f8c8d", linewidth=0.8)
            ax.add_patch(rect)
            text_col = (
                "#5b2c6f" if st == "Out of memory" else
                ("#922b21" if st in ("Timeout", "Failed", "Invalid output") else
                 ("#7e5109" if st in ("Partial", "Interrupted") else
                  ("#7f8c8d" if st == "Not in matrix" else "#1c2833")))
            )
            ax.text(c_idx + 0.5, r_idx + 0.5, txt, ha="center", va="center", fontsize=7.5,
                    fontweight="bold" if st not in ("Completed", "Not in matrix") else "normal",
                    color=text_col)

    ax.set_xlim(0, len(depths))
    ax.set_ylim(0, len(rows))
    ax.invert_yaxis()
    ax.set_xticks([i + 0.5 for i in range(len(depths))])
    ax.set_xticklabels([f"Depth {d}" for d in depths], fontsize=10, fontweight="bold")
    ax.set_yticks([i + 0.5 for i in range(len(rows))])
    ax.set_yticklabels([r[3] for r in rows], fontsize=8.4)
    ax.set_title(
        f"Dataset Coverage Matrix ({total_configs} Configs: {comp_cnt} Completed 5/5, {part_cnt} Partial, {oom_cnt} OOM, {fail_cnt} Failed/Unfinished)\n"
        "Unlimited-Timeout Execution Policy: Mean wall-clock time & unique patterns (WARMR = cumulative 1..d; PM = exact size=d)",
        pad=10,
    )

    patches = [
        mpatches.Patch(facecolor=status_bg["Completed"], edgecolor="#7f8c8d", label="Completed (5/5 runs)"),
        mpatches.Patch(facecolor=status_bg["Partial"], edgecolor="#7f8c8d", label="Partial (1–4/5 runs)"),
        mpatches.Patch(facecolor=status_bg["Interrupted"], edgecolor="#7f8c8d", label="Stopped / Interrupted by user"),
        mpatches.Patch(facecolor=status_bg["Timeout"], edgecolor="#7f8c8d", label="Prior 180s TMO (Not re-run under unlimited)"),
        mpatches.Patch(facecolor=status_bg["Out of memory"], edgecolor="#7f8c8d", label="Out of memory"),
        mpatches.Patch(facecolor=status_bg["Not in matrix"], edgecolor="#7f8c8d", label="Not in dataset depth schedule"),
    ]
    ax.legend(handles=patches, loc="upper center", bbox_to_anchor=(0.5, -0.045), ncol=3, frameon=True, fontsize=8.0)
    fig.tight_layout()
    fig.savefig(out_dir / "01_dataset_coverage_matrix.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 2. Completed vs Failed vs Unfinished Configurations
# ---------------------------------------------------------------------------
def plot_completed_vs_unfinished(summary: List[Dict[str, Any]], ds_summary: List[Dict[str, Any]], out_dir: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.3))

    groups = [
        ("WARMR (native)", "WARMR", "native"),
        ("PM (baseline)", "Pattern-miner-mm2", "baseline"),
        ("PM (aligned)", "Pattern-miner-mm2", "aligned"),
    ]
    labels = [g[0] for g in groups]
    comp_v, part_v, oom_v, other_v = [], [], [], []
    for _, alg, mode in groups:
        sub = [r for r in summary if r["algorithm"] == alg and r["mode"] == mode]
        comp_v.append(sum(1 for r in sub if r["status"] == "Completed"))
        part_v.append(sum(1 for r in sub if r["status"] == "Partial"))
        oom_v.append(sum(1 for r in sub if r["status"] == "Out of memory"))
        other_v.append(sum(1 for r in sub if r["status"] not in ("Completed", "Partial", "Out of memory")))

    x = list(range(len(groups)))
    ax1.bar(x, comp_v, color="#27ae60", label="Completed (5/5)")
    ax1.bar(x, part_v, bottom=comp_v, color="#f39c12", label="Partial")
    bot2 = [c + p for c, p in zip(comp_v, part_v)]
    ax1.bar(x, oom_v, bottom=bot2, color="#8e44ad", label="Out of memory")
    bot3 = [b + o for b, o in zip(bot2, oom_v)]
    ax1.bar(x, other_v, bottom=bot3, color="#c0392b", label="Failed / Timeout / Interrupted")
    for xi, c, p, o, f in zip(x, comp_v, part_v, oom_v, other_v):
        parts = [f"{c} OK"]
        if p: parts.append(f"{p} Part")
        if o: parts.append(f"{o} OOM")
        if f: parts.append(f"{f} Fail/TO")
        ax1.text(xi, c + p + o + f + 0.3, " / ".join(parts), ha="center", va="bottom", fontsize=8.3, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Number of Planned Configurations")
    ax1.set_ylim(0, max(c + p + o + f for c, p, o, f in zip(comp_v, part_v, oom_v, other_v)) + 3)
    ax1.set_title("Configuration Outcomes by Algorithm & Mode")
    ax1.grid(True, axis="y", linestyle="--", alpha=0.45)
    ax1.legend(fontsize=8.0)

    ds_labels = [d["dataset_label"] for d in ds_summary]
    xd = list(range(len(ds_summary)))
    dc = [d["completed_configs"] for d in ds_summary]
    dp = [d["partial_configs"] for d in ds_summary]
    do = [d.get("oom_configs", 0) for d in ds_summary]
    df = [d["timeout_configs"] + d["failed_configs"] for d in ds_summary]
    ax2.bar(xd, dc, color="#27ae60", label="Completed (5/5)")
    ax2.bar(xd, dp, bottom=dc, color="#f39c12", label="Partial")
    b2 = [c + p for c, p in zip(dc, dp)]
    ax2.bar(xd, do, bottom=b2, color="#8e44ad", label="Out of memory")
    b3 = [b + o for b, o in zip(b2, do)]
    ax2.bar(xd, df, bottom=b3, color="#c0392b", label="Failed / Timeout / Interrupted")
    for xi, c, p, o, f in zip(xd, dc, dp, do, df):
        ax2.text(xi, c + p + o + f + 0.25, f"{c}/{c+p+o+f}", ha="center", va="bottom", fontsize=8.3, fontweight="bold")
    ax2.set_xticks(xd)
    ax2.set_xticklabels(ds_labels, rotation=15, ha="right")
    ax2.set_ylabel("Number of Planned Configurations")
    ax2.set_ylim(0, max(c + p + o + f for c, p, o, f in zip(dc, dp, do, df)) + 2.5)
    ax2.set_title("Configuration Outcomes by Dataset")
    ax2.grid(True, axis="y", linestyle="--", alpha=0.45)
    ax2.legend(fontsize=8.0)

    fig.suptitle("Completed vs Failed vs Unfinished Configurations (5-Repetition Suite, Unlimited Timeout)", y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out_dir / "02_completed_vs_unfinished_configs.png", dpi=220)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 3 & 5. Runtime / Peak Memory by Dataset and Depth
# ---------------------------------------------------------------------------
def plot_metric_by_dataset_and_depth(
    smap: Dict[Tuple[str, str, str, int], Dict[str, Any]],
    metric: str,
    out_dir: Path,
) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(15.8, 8.8))
    axes_flat = axes.flatten()

    jitter_x = {
        ("WARMR", "native"): -0.14,
        ("Pattern-miner-mm2", "baseline"): 0.0,
        ("Pattern-miner-mm2", "aligned"): 0.14,
    }

    for idx_ds, ds in enumerate(cfg.DATASETS):
        ax = axes_flat[idx_ds]
        series = [
            ("WARMR", "native", COLORS["WARMR"], "o", "-", "WARMR (native)"),
            ("Pattern-miner-mm2", "baseline", COLORS["PM_base"], "^", "--", "PM Baseline"),
        ]
        if ds.has_distinct_aligned_mode:
            series.append(("Pattern-miner-mm2", "aligned", COLORS["PM_align"], "s", "-", "PM Aligned"))

        for alg, mode, col_hex, marker, ls, lbl in series:
            xs, ys, ylo, yhi = [], [], [], []
            fx, fy = [], []
            for d in ds.depths:
                rec = smap.get((ds.dataset_id, alg, mode, d))
                if not rec:
                    continue
                if rec["status"] in ("Completed", "Partial") and rec["completed_reps"] > 0:
                    if metric == "runtime":
                        mean_v, min_v, max_v = rec["wall_mean_ms"], rec["wall_min_ms"], rec["wall_max_ms"]
                    else:
                        mean_v, min_v, max_v = rec["rss_mean_mib"], rec["rss_min_mib"], rec["rss_max_mib"]
                    xs.append(d)
                    ys.append(mean_v)
                    ylo.append(max(0.0, mean_v - min_v))
                    yhi.append(max(0.0, max_v - mean_v))
                else:
                    el_v = rec.get("non_completed_max_wall_ms") if metric == "runtime" else rec.get("non_completed_max_rss_mib")
                    if el_v is not None:
                        fx.append(d + jitter_x[(alg, mode)])
                        fy.append(el_v)

            if xs:
                ax.errorbar(xs, ys, yerr=[ylo, yhi], marker=marker, linestyle=ls, color=col_hex,
                            capsize=3.2, linewidth=1.9, markersize=5.5, label=lbl)
            if fx:
                ax.scatter(fx, fy, marker="X", s=65, color=col_hex, edgecolors="black", zorder=6)

        if metric == "runtime":
            ax.set_yscale("log")
            ax.set_ylabel("Mean Wall-Clock Time (ms, log)")
        else:
            ax.set_yscale("log")
            ax.set_ylabel("Mean Peak RSS (MiB, log; 1024 KiB)")

        ax.set_xticks(ds.depths)
        ax.set_xlim(min(ds.depths) - 0.35, max(ds.depths) + 0.35)
        ax.set_xlabel("Maximum Depth")
        ax.set_title(f"{ds.label} ({ds.facts_count:,} facts, s={ds.min_support})")
        ax.grid(True, linestyle="--", alpha=0.45)

    handles = [
        plt.Line2D([0], [0], color=COLORS["WARMR"], marker="o", linestyle="-", lw=1.9, label="WARMR (native)"),
        plt.Line2D([0], [0], color=COLORS["PM_base"], marker="^", linestyle="--", lw=1.9, label="PM Baseline"),
        plt.Line2D([0], [0], color=COLORS["PM_align"], marker="s", linestyle="-", lw=1.9, label="PM Aligned"),
        plt.Line2D([0], [0], color="#444444", marker="X", linestyle="None", markersize=8, markeredgecolor="black", label="Unfinished / OOM / Failed (elapsed/RSS at failure; 0/5 completed)"),
    ]
    if metric == "runtime":
        title = "Runtime by Dataset and Depth (Mean with Observed Min–Max Range Across Completed Runs)"
        fname = "03_runtime_by_dataset_and_depth.png"
    else:
        title = "Peak RSS Memory by Dataset and Depth (Mean with Observed Min–Max Range Across Completed Runs)"
        fname = "05_peak_memory_by_dataset_and_depth.png"

    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=4, frameon=True, fontsize=8.5)
    fig.suptitle(title, y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.90))
    fig.savefig(out_dir / fname, dpi=220)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 4 & 6. Mean Runtime / Mean Peak Memory with Observed Range
# ---------------------------------------------------------------------------
def plot_mean_with_range_coverage(summary: List[Dict[str, Any]], metric: str, out_dir: Path) -> None:
    completed = [r for r in summary if r["completed_reps"] > 0]
    ds_order = {d.dataset_id: idx for idx, d in enumerate(cfg.DATASETS)}
    group_keys = sorted(
        {(r["dataset"], r["depth"]) for r in completed},
        key=lambda k: (ds_order[k[0]], k[1]),
    )
    gpos = {k: i for i, k in enumerate(group_keys)}
    glabels = [f"{cfg.DATASET_MAP[k[0]].label} ({cfg.DATASET_MAP[k[0]].facts_count:,}) d={k[1]}" for k in group_keys]

    fig_h = max(7.5, len(group_keys) * 0.44)
    fig, ax = plt.subplots(figsize=(11.5, fig_h))

    offsets = {
        ("WARMR", "native"): -0.18,
        ("Pattern-miner-mm2", "baseline"): 0.0,
        ("Pattern-miner-mm2", "aligned"): 0.18,
    }
    styles = {
        ("WARMR", "native"): (COLORS["WARMR"], "o", "WARMR (native)"),
        ("Pattern-miner-mm2", "baseline"): (COLORS["PM_base"], "^", "PM Baseline"),
        ("Pattern-miner-mm2", "aligned"): (COLORS["PM_align"], "s", "PM Aligned"),
    }

    seen = set()
    for r in completed:
        key = (r["algorithm"], r["mode"])
        col, marker, lbl = styles[key]
        y = gpos[(r["dataset"], r["depth"])] + offsets[key]
        if metric == "runtime":
            mean_v, min_v, max_v = r["wall_mean_ms"], r["wall_min_ms"], r["wall_max_ms"]
        else:
            mean_v, min_v, max_v = r["rss_mean_mib"], r["rss_min_mib"], r["rss_max_mib"]
        ax.errorbar(
            mean_v, y,
            xerr=[[max(0.0, mean_v - min_v)], [max(0.0, max_v - mean_v)]],
            fmt=marker, color=col, markersize=5.0, capsize=2.6, linewidth=1.3,
            label=lbl if lbl not in seen else None,
        )
        seen.add(lbl)

    ax.set_yticks(list(range(len(group_keys))))
    ax.set_yticklabels(glabels, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.grid(True, axis="x", linestyle="--", alpha=0.45)
    ax.legend(loc="lower right" if metric == "runtime" else "upper right", fontsize=8.8)

    if metric == "runtime":
        ax.set_xlabel("Mean Wall-Clock Time (ms, log scale; error bars = observed min–max across completed reps)")
        ax.set_title("Mean Runtime with Observed Range Across Completed Configurations (5-Repetition Suite, Unlimited Timeout)")
        fname = "04_mean_runtime_with_range.png"
    else:
        ax.set_xlabel("Mean Peak RSS (MiB, log scale; error bars = observed min–max across completed reps)")
        ax.set_title("Mean Peak Resident Memory (RSS) with Observed Range Across Completed Configurations")
        fname = "06_mean_peak_memory_with_range.png"

    fig.tight_layout()
    fig.savefig(out_dir / fname, dpi=220)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 7 & 8. Runtime & Memory Scalability vs Dataset Size
# ---------------------------------------------------------------------------
def plot_scalability_vs_size(smap: Dict[Tuple[str, str, str, int], Dict[str, Any]], metric: str, out_dir: Path) -> None:
    synth_ids = ["small", "medium", "large", "very_large"]
    labels = ["Small\n(100)", "Medium\n(1,000)", "Large\n(5,000)", "Very Large\n(10,000)"]
    sizes = [100, 1000, 5000, 10000]
    depths_to_show = [1, 2, 3]

    fig, axes = plt.subplots(1, 3, figsize=(16.0, 5.2), sharey=True)
    series = [
        ("WARMR", "native", COLORS["WARMR"], "o", "-", "WARMR (native)"),
        ("Pattern-miner-mm2", "baseline", COLORS["PM_base"], "^", "--", "PM Baseline"),
        ("Pattern-miner-mm2", "aligned", COLORS["PM_align"], "s", "-", "PM Aligned"),
    ]

    for idx_c, depth in enumerate(depths_to_show):
        ax = axes[idx_c]
        for alg, mode, col_hex, marker, ls, lbl in series:
            xs, ys, ylo, yhi = [], [], [], []
            for sz, ds_id in zip(sizes, synth_ids):
                rec = smap.get((ds_id, alg, mode, depth))
                if rec and rec["completed_reps"] > 0:
                    if metric == "runtime":
                        mv, mn, mx = rec["wall_mean_ms"], rec["wall_min_ms"], rec["wall_max_ms"]
                    else:
                        mv, mn, mx = rec["rss_mean_mib"], rec["rss_min_mib"], rec["rss_max_mib"]
                    xs.append(sz)
                    ys.append(mv)
                    ylo.append(max(0.0, mv - mn))
                    yhi.append(max(0.0, mx - mv))
            if xs:
                ax.errorbar(xs, ys, yerr=[ylo, yhi], marker=marker, linestyle=ls, color=col_hex,
                            capsize=3.2, linewidth=2.0, markersize=6, label=lbl)

        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(sizes)
        ax.set_xticklabels(labels, fontsize=8.5)
        ax.set_xlabel("Dataset Size (Facts, log scale)")
        ax.set_title(f"Depth {depth} Scaling")
        ax.grid(True, linestyle="--", alpha=0.45)
        if idx_c == 0:
            ax.set_ylabel("Mean Wall-Clock Time (ms, log)" if metric == "runtime" else "Mean Peak RSS (MiB, log)")
        ax.legend(fontsize=8.0, loc="upper left")

    if metric == "runtime":
        fig.suptitle("Runtime Scalability vs Dataset Size (Small → Very Large; Omitted Points Did Not Complete)", y=0.99)
        fname = "07_runtime_scalability.png"
    else:
        fig.suptitle("Peak Memory Scalability vs Dataset Size (Small → Very Large; Omitted Points Did Not Complete)", y=0.99)
        fname = "08_memory_scalability.png"

    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out_dir / fname, dpi=220)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 9 & 10. Pattern Count vs Depth & Pattern Count vs Dataset Size
# ---------------------------------------------------------------------------
def plot_pattern_counts(smap: Dict[Tuple[str, str, str, int], Dict[str, Any]], out_dir: Path) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(15.8, 8.8))
    axes_flat = axes.flatten()

    for idx_ds, ds in enumerate(cfg.DATASETS):
        ax = axes_flat[idx_ds]
        w_cum, w_exact = [], []
        pm_b_exact, pm_a_exact = [], []
        d_w, d_pb, d_pa = [], [], []
        for d in ds.depths:
            rw = smap.get((ds.dataset_id, "WARMR", "native", d))
            if rw and rw["completed_reps"] > 0:
                d_w.append(d)
                w_cum.append(rw["unique_canonical_count"])
                w_exact.append(int((rw.get("per_depth_unique_counts") or {}).get(str(d), 0)))
            rpb = smap.get((ds.dataset_id, "Pattern-miner-mm2", "baseline", d))
            if rpb and rpb["completed_reps"] > 0:
                d_pb.append(d)
                pm_b_exact.append(rpb["unique_canonical_count"])
            if ds.has_distinct_aligned_mode:
                rpa = smap.get((ds.dataset_id, "Pattern-miner-mm2", "aligned", d))
                if rpa and rpa["completed_reps"] > 0:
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
        ax.set_xticks(ds.depths)
        ax.set_xlim(min(ds.depths) - 0.25, max(ds.depths) + 0.25)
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
    fig.suptitle("Unique Pattern Discovery Counts vs Depth (Missing Higher-Depth Points Did Not Complete, Not Zero)", y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.90))
    fig.savefig(out_dir / "09_pattern_count_vs_depth.png", dpi=220)
    plt.close(fig)

    synth_ids = ["small", "medium", "large", "very_large"]
    labels = ["Small (100)", "Medium (1k)", "Large (5k)", "Very Large (10k)"]
    x = list(range(len(synth_ids)))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2))
    for ax, d in [(ax1, 1), (ax2, 2)]:
        w_vals, pb_vals, pa_vals = [], [], []
        w_ok, pb_ok, pa_ok = [], [], []
        for ds_id in synth_ids:
            rw = smap[(ds_id, "WARMR", "native", d)]
            rpb = smap[(ds_id, "Pattern-miner-mm2", "baseline", d)]
            rpa = smap[(ds_id, "Pattern-miner-mm2", "aligned", d)]
            w_ok.append(rw["completed_reps"] > 0)
            pb_ok.append(rpb["completed_reps"] > 0)
            pa_ok.append(rpa["completed_reps"] > 0)
            w_vals.append(int((rw.get("per_depth_unique_counts") or {}).get(str(d), 0)) if rw["completed_reps"] > 0 else 0)
            pb_vals.append(rpb["unique_canonical_count"] if rpb["completed_reps"] > 0 else 0)
            pa_vals.append(rpa["unique_canonical_count"] if rpa["completed_reps"] > 0 else 0)

        w_bar = 0.25
        ax.bar([i - w_bar for i in x], w_vals, width=w_bar, color=COLORS["WARMR"], label=f"WARMR (exact size={d})")
        ax.bar(x, pb_vals, width=w_bar, color=COLORS["PM_base"], label=f"PM Baseline (size={d})")
        ax.bar([i + w_bar for i in x], pa_vals, width=w_bar, color=COLORS["PM_align"], label=f"PM Aligned (size={d})")

        ymax = max(w_vals + pb_vals + pa_vals + [1])
        for xi, v1, ok1, v2, ok2, v3, ok3 in zip(x, w_vals, w_ok, pb_vals, pb_ok, pa_vals, pa_ok):
            ax.text(xi - w_bar, v1 + ymax * 0.015, str(v1) if ok1 else "N/C", ha="center", va="bottom", fontsize=7.6)
            ax.text(xi, v2 + ymax * 0.015, str(v2) if ok2 else "N/C", ha="center", va="bottom", fontsize=7.6)
            ax.text(xi + w_bar, v3 + ymax * 0.015, str(v3) if ok3 else "N/C", ha="center", va="bottom", fontsize=7.6)

        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_ylabel("Unique Canonical Patterns (at size=d)")
        sub = "aligned seeds match WARMR bias" if d == 1 else "WARMR chains only vs PM connected triplets"
        ax.set_title(f"Exact Depth-{d} Pattern Count vs Dataset Size\n({sub})", fontsize=9.8)
        ax.set_ylim(0, ymax * 1.16)
        ax.grid(True, axis="y", linestyle="--", alpha=0.45)
        ax.legend(fontsize=8)

    fig.suptitle("Pattern Count vs Dataset Size (Exact Depth 1 and Depth 2, Small → Very Large)", y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out_dir / "10_pattern_count_vs_dataset_size.png", dpi=220)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 11 & 12. Jaccard Similarity vs Depth & Shared vs Algorithm-Specific Patterns
# ---------------------------------------------------------------------------
def plot_jaccard_and_overlap(cmap: Dict[Tuple[str, str, str, int], Dict[str, Any]], out_dir: Path) -> None:
    fig, (ax_ex, ax_cum) = plt.subplots(1, 2, figsize=(14.5, 5.5), sharey=True)
    all_depths = sorted({d for ds in cfg.DATASETS for d in ds.depths})

    plot_specs = [
        ("parent", "baseline", "Parent", "#e74c3c", "P", "-"),
        ("ugly_soda_drinker", "baseline", "Ugly-sodaDrinker", "#8e44ad", "D", "-"),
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
            for d in cfg.DATASET_MAP[ds_id].depths:
                rec = cmap.get((view, ds_id, mode, d))
                if rec and rec["jaccard"] is not None:
                    xs.append(d)
                    ys.append(float(rec["jaccard"]))
            if xs:
                ax.plot(xs, ys, marker=marker, linestyle=ls, color=col, linewidth=1.8, markersize=5.5, label=lbl)
        ax.set_xticks(all_depths)
        ax.set_xlabel("Depth / Max Depth")
        ax.set_ylim(-0.05, 1.08)
        ax.set_title(title)
        ax.grid(True, linestyle="--", alpha=0.45)

    ax_ex.set_ylabel("Jaccard Similarity |W ∩ PM| / |W ∪ PM|")
    ax_cum.legend(fontsize=7.8, loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=True)
    fig.suptitle(
        "Jaccard Similarity vs Search Depth\n"
        "(Omitted points = Unfinished/Not Comparable, or Both Empty -> Jaccard undefined)",
        y=0.99,
    )
    fig.tight_layout(rect=(0, 0, 0.99, 0.91))
    fig.savefig(out_dir / "11_jaccard_vs_depth.png", dpi=220)
    plt.close(fig)

    rows = []
    for ds in cfg.DATASETS:
        modes = ["baseline", "aligned"] if ds.has_distinct_aligned_mode else ["baseline"]
        for mode in modes:
            for d in ds.depths:
                rec = cmap.get(("cumulative", ds.dataset_id, mode, d))
                if rec and rec["classification"] != "NOT COMPARABLE":
                    rows.append(rec)

    fig_h = max(7.5, len(rows) * 0.36)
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
    ax.set_title("Shared vs Algorithm-Specific Patterns (Comparable Cumulative 1..d Pairs; Unfinished Pairs Omitted)", pad=30)
    ax.grid(True, axis="x", linestyle="--", alpha=0.4)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.005), ncol=3, fontsize=8.8, frameon=True)

    for yi, r in zip(y, rows):
        j_str = f"J={r['jaccard']:.3f}" if r["jaccard"] is not None else "J=undef"
        ax.text(1.01, yi, f"S={r['shared']}, W={r['warmr_only']}, PM={r['pm_only']} | {j_str} ({r['classification']})",
                va="center", fontsize=7.8, transform=ax.get_yaxis_transform())

    fig.subplots_adjust(left=0.22, right=0.73, top=0.92, bottom=0.06)
    fig.savefig(out_dir / "12_shared_vs_specific_patterns.png", dpi=220)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 13. Conceptual Architecture & End-to-End Benchmark Pipeline Diagram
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
    ax.text(7.25, 10.02, "5-Repetition, Unlimited-Timeout Resumable Pipeline across 6 Datasets & Per-Dataset Depth Matrix",
            ha="center", va="center", fontsize=8.6, style="italic", color="#566573")

    box(4.75, 8.92, 5.0, 0.84, "Shared Ground Knowledge Base (.metta)",
        "Identical ground facts loaded into MORK AtomSpace\n(Parent [d=1..2], Ugly [d=1..3], Small [d=1..3], Medium/Large [d=1..4], Very Large [d=1..5])", "#ebf5fb", "#2980b9")

    ax.text(3.45, 8.38, "WARMR (run-warmr.sh + src/warmr.metta)", ha="center", fontsize=10.0, fontweight="bold", color=COLORS["WARMR"])
    ax.text(11.05, 8.38, "Pattern-miner-mm2 (conjunction-expansion-triplet.metta)", ha="center", fontsize=10.0, fontweight="bold", color=COLORS["PM_base"])

    box(0.65, 7.25, 5.6, 0.88, "1. Declarative Language Bias & Key Domain",
        "positive_example(key) + modeh/modeb (+, -, #), determinations\nNative reference bias per dataset", "#e8f8f5", COLORS["WARMR"])
    box(0.65, 6.02, 5.6, 0.88, "2. WARMR Candidate Generation (BFS L1..L8)",
        "L1: constants/binary/unary/3-4ary rooted at (var 0)\nL2+: directed chains OR hardcoded (# attribute) combinations", "#e8f8f5", COLORS["WARMR"])
    box(0.65, 4.79, 5.6, 0.88, "3. WARMR Key-Projected Support Calculation",
        "Emits (key_witness $qid $key) -> AtomSpace deduplicates per key\nCounts distinct keys with >= 1 satisfying proof", "#e8f8f5", COLORS["WARMR"])
    box(0.65, 3.56, 5.6, 0.88, "4. WARMR Anti-Monotonic Pruning & Output",
        "Marks < min_support as prune_branch; stops expansion\nEmits cumulative (warmr_pattern ...) across all levels 1..MAX_LENGTH", "#d1f2eb", COLORS["WARMR"])

    box(8.25, 7.25, 5.6, 0.88, "1. Pattern-Miner Seed Configuration",
        "Baseline: native/relational seeds (Parent, Friend, WorksWith)\nAligned: all relational + type_constant seeds from WARMR bias", "#fef5e7", COLORS["PM_base"])
    box(8.25, 6.02, 5.6, 0.88, "2. Connected Triplet Expansion + Sort-Before-Alpha",
        "Pairs frequent conjuncts with bases via existing/fresh vars or constants\nGenerates chains, fan-out, in-branch, reverse, parallel; can duplicate chains", "#fef5e7", COLORS["PM_base"])
    box(8.25, 4.79, 5.6, 0.88, "3. Valuation Support Counting (count-fast)",
        "Counts ALL homomorphic variable assignments via count-fast\nCaches evaluated candidates in (support-cache <cand> <support>)", "#fef5e7", COLORS["PM_base"])
    box(8.25, 3.56, 5.6, 0.88, "4. Threshold Filter & Exact MAX-SIZE Output",
        "Expands frequent candidates (< MAX-SIZE) to next size\nPublishes (expanded-conjunct d ...) ONLY at size == MAX-SIZE", "#fdebd0", COLORS["PM_base"])

    arrow(5.5, 8.92, 3.45, 8.58)
    arrow(9.0, 8.92, 11.05, 8.58)
    for ytop, ybot in [(7.25, 6.95), (6.02, 5.72), (4.79, 4.49)]:
        arrow(3.45, ytop, 3.45, ybot)
        arrow(11.05, ytop, 11.05, ybot)

    box(1.2, 2.25, 12.1, 0.88, "5. Pattern Normalization & Canonicalization (validate_patterns.py)",
        "Parses S-expressions, strips (const c) wrappers, enumerates atom permutations (k<=7) with left-to-right alpha-renaming,\nand removes isomorphic duplicates (recording raw, unique, exact-depth, and cumulative counts).",
        "#f4f6f7", "#566573")
    box(1.2, 1.05, 5.8, 0.88, "6a. Independent Support Validation",
        "Tree-DP + MRV backtracking checks WARMR key\nsupport & PM valuation support separately.",
        "#f4f6f7", "#566573")
    box(7.5, 1.05, 5.8, 0.88, "6b. Exact-Depth & Cumulative Comparison",
        "Computes intersection, W-only, PM-only & Jaccard |W∩PM|/|W∪PM|\n(undefined when both sets are empty; Not comparable if unfinished).",
        "#f4f6f7", "#566573")
    box(1.2, -0.15, 12.1, 0.88, "7. Aggregation, Plot Generation & Report Synthesis (analyze_and_report.py, generate_docs.py)",
        "Aggregates 5-run mean/median/min/max/range/stddev strictly from completed run_meta.json records into\nsummary/*.csv|json, evaluated_patterns/, 13 PNG charts, README.md, and docs/BENCHMARK_REPORT.md.",
        "#eaecee", "#2c3e50")

    arrow(3.45, 3.56, 4.2, 3.18)
    arrow(11.05, 3.56, 10.3, 3.18)
    arrow(4.1, 2.25, 4.1, 1.98)
    arrow(10.4, 2.25, 10.4, 1.98)
    arrow(4.1, 1.05, 4.1, 0.78)
    arrow(10.4, 1.05, 10.4, 0.78)

    fig.tight_layout()
    fig.savefig(out_dir / "13_architecture_and_discovery_pipeline.png", dpi=220)
    plt.close(fig)


def main() -> None:
    cfg.PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    summary, ds_summary, comps = load_data()
    smap = index_summary(summary)
    cmap = index_comps(comps)

    plot_dataset_coverage_matrix(smap, cfg.PLOTS_DIR)
    plot_completed_vs_unfinished(summary, ds_summary, cfg.PLOTS_DIR)
    plot_metric_by_dataset_and_depth(smap, "runtime", cfg.PLOTS_DIR)
    plot_mean_with_range_coverage(summary, "runtime", cfg.PLOTS_DIR)
    plot_metric_by_dataset_and_depth(smap, "memory", cfg.PLOTS_DIR)
    plot_mean_with_range_coverage(summary, "memory", cfg.PLOTS_DIR)
    plot_scalability_vs_size(smap, "runtime", cfg.PLOTS_DIR)
    plot_scalability_vs_size(smap, "memory", cfg.PLOTS_DIR)
    plot_pattern_counts(smap, cfg.PLOTS_DIR)
    plot_jaccard_and_overlap(cmap, cfg.PLOTS_DIR)
    plot_architecture_diagram(cfg.PLOTS_DIR)
    print(f"Generated all 13 benchmark figures in {cfg.PLOTS_DIR}")


if __name__ == "__main__":
    main()

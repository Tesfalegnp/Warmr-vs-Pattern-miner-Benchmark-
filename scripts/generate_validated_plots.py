#!/usr/bin/env python3
"""
scripts/generate_validated_plots.py

Generates publication-grade charts from the verified main-branch validation
datasets (results/independent-validation/ and results/extended-validation/)
and saves them under results/plots/ without altering existing original plots.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches


BENCH_DIR = Path("/home/hope/Projects/warmr-pattern-miner-benchmark")
IND_CSV = BENCH_DIR / "results/independent-validation/baseline_runs_summary.csv"
IND_CTRL = BENCH_DIR / "results/independent-validation/controlled_experiments/controlled_results.json"
EXT_CSV = BENCH_DIR / "results/extended-validation/extended_runs_summary.csv"
UNI_CSV = BENCH_DIR / "results/extended-validation/unified_pattern_comparison.csv"
OUT_DIR = BENCH_DIR / "results/plots"


def load_csv_map(path: Path):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    return {(r["tag"], r["system"]): r for r in rows}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ind = load_csv_map(IND_CSV)
    ext = load_csv_map(EXT_CSV)
    ctrl = json.load(open(IND_CTRL, encoding="utf-8"))
    uni = list(csv.DictReader(open(UNI_CSV, encoding="utf-8")))

    # ------------------------------------------------------------------
    # Plot 1: Depth-1 Scaling Across Small -> Medium -> Large -> Very Large
    # ------------------------------------------------------------------
    sizes_labels = ["Small\n(100 facts)", "Medium\n(1,000 facts)", "Large\n(5,000 facts)", "Very Large\n(10,000 facts)"]
    warmr_d1_wall = [
        float(ind[("small_d1_s2", "WARMR")]["wall_median_ms"]),
        float(ind[("medium_d1_s5", "WARMR")]["wall_median_ms"]),
        float(ext[("large_d1_s5", "WARMR")]["wall_median_ms"]),
        float(ext[("very_large_d1_s5", "WARMR")]["wall_median_ms"]),
    ]
    pm_base_d1_wall = [
        float(ind[("small_d1_s2", "Pattern-miner-mm2")]["wall_median_ms"]),
        float(ind[("medium_d1_s5", "Pattern-miner-mm2")]["wall_median_ms"]),
        float(ext[("large_d1_s5", "Pattern-miner-mm2")]["wall_median_ms"]),
        float(ext[("very_large_d1_s5", "Pattern-miner-mm2")]["wall_median_ms"]),
    ]
    med_aligned_ms = float(ctrl["medium_aligned_d1_s5"]["pm_aligned_wall_ms"])
    large_aligned_ms = float(ext[("large_aligned_d1_s5", "Pattern-miner-mm2")]["wall_median_ms"])
    vlarge_aligned_ms = float(ext[("very_large_aligned_d1_s5", "Pattern-miner-mm2")]["wall_median_ms"])

    warmr_d1_rss = [
        float(ind[("small_d1_s2", "WARMR")]["rss_median_kb"]) / 1024.0,
        float(ind[("medium_d1_s5", "WARMR")]["rss_median_kb"]) / 1024.0,
        float(ext[("large_d1_s5", "WARMR")]["rss_median_kb"]) / 1024.0,
        float(ext[("very_large_d1_s5", "WARMR")]["rss_median_kb"]) / 1024.0,
    ]
    pm_base_d1_rss = [
        float(ind[("small_d1_s2", "Pattern-miner-mm2")]["rss_median_kb"]) / 1024.0,
        float(ind[("medium_d1_s5", "Pattern-miner-mm2")]["rss_median_kb"]) / 1024.0,
        float(ext[("large_d1_s5", "Pattern-miner-mm2")]["rss_median_kb"]) / 1024.0,
        float(ext[("very_large_d1_s5", "Pattern-miner-mm2")]["rss_median_kb"]) / 1024.0,
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    x = list(range(len(sizes_labels)))

    ax1.plot(x, warmr_d1_wall, marker="o", linewidth=2.2, color="#1f77b4", label="WARMR (full bias: 13/28/57/104 patterns)")
    ax1.plot(x, pm_base_d1_wall, marker="^", linewidth=2.0, linestyle="--", color="#ff7f0e", label="Pattern-miner-MM2 baseline (0/3/3/3 patterns)")
    ax1.plot([1, 2, 3], [med_aligned_ms, large_aligned_ms, vlarge_aligned_ms], marker="s", linewidth=2.2, color="#2ca02c", label="Pattern-miner-MM2 aligned (28/57/104 patterns)")
    for xi, yv in zip(x, warmr_d1_wall):
        ax1.annotate(f"{yv:.0f} ms", (xi, yv), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8.5, color="#1f77b4")
    for xi, yv in zip([1, 2, 3], [med_aligned_ms, large_aligned_ms, vlarge_aligned_ms]):
        ax1.annotate(f"{yv:.0f} ms", (xi, yv), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8.5, color="#2ca02c")
    for xi, yv in zip(x, pm_base_d1_wall):
        ax1.annotate(f"{yv:.0f}", (xi, yv), textcoords="offset points", xytext=(0, -11), ha="center", fontsize=7.8, color="#d95f02")
    ax1.set_xticks(x)
    ax1.set_xticklabels(sizes_labels, fontsize=9)
    ax1.set_ylabel("Wall-clock Time (ms)")
    ax1.set_title("Depth-1 Runtime Scaling (100 to 10,000 Facts)")
    ax1.set_ylim(-35, max(warmr_d1_wall) * 1.18)
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.legend(fontsize=8, loc="upper left")

    w = 0.34
    ax2.bar([i - w / 2 for i in x], warmr_d1_rss, width=w, color="#1f77b4", label="WARMR")
    ax2.bar([i + w / 2 for i in x], pm_base_d1_rss, width=w, color="#ff7f0e", label="Pattern-miner-MM2")
    for xi, yv in zip(x, warmr_d1_rss):
        ax2.text(xi - w / 2, yv + 0.15, f"{yv:.1f}", ha="center", va="bottom", fontsize=8)
    for xi, yv in zip(x, pm_base_d1_rss):
        ax2.text(xi + w / 2, yv + 0.15, f"{yv:.1f}", ha="center", va="bottom", fontsize=8)
    ax2.set_xticks(x)
    ax2.set_xticklabels(sizes_labels, fontsize=9)
    ax2.set_ylabel("Median Peak RSS (MB)")
    ax2.set_title("Depth-1 Peak Memory Footprint (100 to 10,000 Facts)")
    ax2.set_ylim(0, 11.8)
    ax2.grid(True, axis="y", linestyle="--", alpha=0.5)
    ax2.legend(fontsize=8.5, loc="upper left")

    fig.tight_layout()
    fig.savefig(OUT_DIR / "validated_scaling_d1_small_to_very_large.png", dpi=200)
    plt.close(fig)

    # ------------------------------------------------------------------
    # Plot 2: Depth-2 Crossover on Large (5k) and Very Large (10k)
    # ------------------------------------------------------------------
    cats = [
        "Ugly (60)\nd=1",
        "Ugly (60)\nd=2",
        "Ugly (60)\nd=3",
        "Large (5k)\nd=1 aligned",
        "Large (5k)\nd=2 probe",
        "Very Large (10k)\nd=1 aligned",
        "Very Large (10k)\nd=2 probe",
    ]
    w_vals = [
        float(ind[("ugly_d1_s1", "WARMR")]["wall_median_ms"]),
        float(ind[("ugly_d2_s2", "WARMR")]["wall_median_ms"]),
        float(ind[("ugly_d3_s2", "WARMR")]["wall_median_ms"]),
        float(ext[("large_d1_s5", "WARMR")]["wall_median_ms"]),
        float(ext[("large_d2_s5", "WARMR")]["wall_median_ms"]),
        float(ext[("very_large_d1_s5", "WARMR")]["wall_median_ms"]),
        float(ext[("very_large_d2_s5", "WARMR")]["wall_median_ms"]),
    ]
    pm_vals = [
        float(ind[("ugly_d1_s1", "Pattern-miner-mm2")]["wall_median_ms"]),
        float(ind[("ugly_d2_s2", "Pattern-miner-mm2")]["wall_median_ms"]),
        float(ind[("ugly_d3_s2", "Pattern-miner-mm2")]["wall_median_ms"]),
        float(ext[("large_aligned_d1_s5", "Pattern-miner-mm2")]["wall_median_ms"]),
        float(ext[("large_d2_s5", "Pattern-miner-mm2")]["wall_median_ms"]),
        float(ext[("very_large_aligned_d1_s5", "Pattern-miner-mm2")]["wall_median_ms"]),
        float(ext[("very_large_d2_s5", "Pattern-miner-mm2")]["wall_median_ms"]),
    ]

    fig, ax = plt.subplots(figsize=(11, 5.0))
    x2 = list(range(len(cats)))
    w2 = 0.36
    ax.bar([i - w2 / 2 for i in x2], w_vals, width=w2, color="#1f77b4", label="WARMR (median wall ms)")
    ax.bar([i + w2 / 2 for i in x2], pm_vals, width=w2, color="#d62728", label="Pattern-miner-MM2 (median wall ms)")
    for xi, yv in zip(x2, w_vals):
        ax.text(xi - w2 / 2, yv + 120, f"{yv:.0f}", ha="center", va="bottom", fontsize=8, rotation=0)
    for xi, yv in zip(x2, pm_vals):
        ax.text(xi + w2 / 2, yv + 120, f"{yv:.0f}", ha="center", va="bottom", fontsize=8, rotation=0)

    ax.annotate("PM 3.35x slower\n(hub joins)", xy=(4 + w2 / 2 - 0.14, pm_vals[4] * 0.78), xytext=(3.15, 4500),
                arrowprops=dict(arrowstyle="->", color="#444444"), fontsize=8.5, ha="center")
    ax.annotate("PM 5.27x slower\n(158,924 valuations)", xy=(6 + w2 / 2 - 0.16, pm_vals[6] * 0.85), xytext=(4.85, 6700),
                arrowprops=dict(arrowstyle="->", color="#444444"), fontsize=8.5, ha="center")

    ax.set_xticks(x2)
    ax.set_xticklabels(cats, fontsize=9)
    ax.set_ylabel("Median Wall-clock Runtime (ms)")
    ax.set_title("Runtime Crossover: Pattern Miner Faster at Depth 1, WARMR Faster at Depth 2 on Large Graphs")
    ax.set_ylim(0, max(pm_vals) * 1.14)
    ax.grid(True, axis="y", linestyle="--", alpha=0.5)
    ax.legend(fontsize=9, loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "validated_depth2_crossover_large_vs_very_large.png", dpi=200)
    plt.close(fig)

    # ------------------------------------------------------------------
    # Plot 3: Normalized Pattern Identity Similarity (Jaccard) Across All Configs
    # ------------------------------------------------------------------
    # Select representative clear rows from unified_pattern_comparison.csv
    selected_rows = []
    label_map = {
        ("parent_5facts_d2", "existing_single_run"): "Parent d=2 (single run)",
        ("parent_5facts_d2", "existing_cumulative"): "Parent d=2 (cumulative d=1..2)",
        ("ugly_d1_s1", "existing_single_run"): "Ugly d=1, s=1",
        ("ugly_d2_s2", "existing_cumulative"): "Ugly d=2, s=2 (cumulative)",
        ("ugly_d3_s2", "existing_cumulative"): "Ugly d=3, s=2 (cumulative)",
        ("small_d1_s2", "existing_single_run"): "Small d=1, s=2 (baseline mismatch)",
        ("small_aligned_d1_s2", "aligned"): "Small d=1, s=2 (aligned)",
        ("medium_d1_s5", "existing_single_run"): "Medium d=1, s=5 (baseline)",
        ("medium_aligned_d1_s5", "aligned"): "Medium d=1, s=5 (aligned)",
        ("large_d1_s5", "baseline"): "Large 5k d=1, s=5 (baseline)",
        ("large_aligned_d1_s5", "aligned"): "Large 5k d=1, s=5 (aligned)",
        ("large_d2_s5", "depth2_probe"): "Large 5k d=2, s=5 (probe)",
        ("very_large_d1_s5", "baseline"): "Very Large 10k d=1, s=5 (baseline)",
        ("very_large_aligned_d1_s5", "aligned"): "Very Large 10k d=1, s=5 (aligned)",
        ("very_large_d2_s5", "depth2_probe"): "Very Large 10k d=2, s=5 (probe)",
    }
    uni_map = {(r["tag"], r["scope"]): r for r in uni}
    # Add Small aligned and Medium aligned from controlled_results.json if not in uni_csv
    ordered_keys = [
        ("parent_5facts_d2", "existing_single_run"),
        ("parent_5facts_d2", "existing_cumulative"),
        ("ugly_d1_s1", "existing_single_run"),
        ("ugly_d2_s2", "existing_cumulative"),
        ("ugly_d3_s2", "existing_cumulative"),
        ("small_d1_s2", "existing_single_run"),
        ("small_aligned_d1_s2", "aligned"),
        ("medium_d1_s5", "existing_single_run"),
        ("medium_aligned_d1_s5", "aligned"),
        ("large_d1_s5", "baseline"),
        ("large_aligned_d1_s5", "aligned"),
        ("large_d2_s5", "depth2_probe"),
        ("very_large_d1_s5", "baseline"),
        ("very_large_aligned_d1_s5", "aligned"),
        ("very_large_d2_s5", "depth2_probe"),
    ]
    for k in ordered_keys:
        if k in uni_map:
            r = uni_map[k]
            selected_rows.append((label_map[k], float(r["jaccard"]), r["classification"], f"{r['common']}/{int(r['warmr_unique'])+int(r['pm_only'])}"))
        elif k == ("small_aligned_d1_s2", "aligned"):
            c = ctrl["small_aligned_d1_s2"]["comparison_warmr_vs_pm_const_seeds"]
            selected_rows.append((label_map[k], float(c["jaccard_similarity"]), "SAME", f"{c['exact_common_count']}/{c['union_count']}"))
        elif k == ("medium_aligned_d1_s5", "aligned"):
            c = ctrl["medium_aligned_d1_s5"]["comparison_warmr_vs_pm_aligned"]
            selected_rows.append((label_map[k], float(c["jaccard_similarity"]), "SAME", f"{c['exact_common_count']}/{c['union_count']}"))

    color_map = {
        "SAME": "#2ca02c",
        "PARTIALLY SAME": "#ff7f0e",
        "WARMR ONLY": "#d62728",
    }
    labels_p = [r[0] for r in selected_rows][::-1]
    jvals = [r[1] for r in selected_rows][::-1]
    classes = [r[2] for r in selected_rows][::-1]
    ratios = [r[3] for r in selected_rows][::-1]
    colors = [color_map.get(c, "#7f7f7f") for c in classes]

    fig, ax = plt.subplots(figsize=(10.5, 6.4))
    y_pos = list(range(len(labels_p)))
    ax.barh(y_pos, jvals, color=colors, height=0.68)
    for yi, jv, cl, rt in zip(y_pos, jvals, classes, ratios):
        ax.text(jv + 0.015, yi, f"{jv:.3f} ({rt}) — {cl}", va="center", fontsize=8.2)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels_p, fontsize=8.8)
    ax.set_xlim(0, 1.38)
    ax.set_xlabel("Jaccard Similarity (|Intersection| / |Union| of Normalized Canonical Patterns)")
    ax.set_title("Normalized Discovered Pattern Identity Across All Benchmarks (Small to Very Large)")
    ax.grid(True, axis="x", linestyle="--", alpha=0.5)
    patches = [
        mpatches.Patch(color="#2ca02c", label="SAME (J = 1.000)"),
        mpatches.Patch(color="#ff7f0e", label="PARTIALLY SAME (0 < J < 1)"),
        mpatches.Patch(color="#d62728", label="WARMR ONLY (J = 0.000)"),
    ]
    ax.legend(handles=patches, loc="lower right", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "validated_pattern_identity_jaccard.png", dpi=200)
    plt.close(fig)
    print("Generated validated plots in", OUT_DIR)


if __name__ == "__main__":
    main()

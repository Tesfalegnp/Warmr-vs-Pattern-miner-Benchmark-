#!/usr/bin/env python3
"""
generate_plots.py
Generates visual comparison charts using matplotlib based on actual benchmark data.
"""

import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

BENCH_DIR = "/home/hope/Projects/warmr-pattern-miner-benchmark"
CSV_PATH = f"{BENCH_DIR}/results/benchmark-summary.csv"
OUT_DIR = f"{BENCH_DIR}/results/plots"
os.makedirs(OUT_DIR, exist_ok=True)

df = pd.read_csv(CSV_PATH)

# 1. Ugly SodaDrinker: Runtime vs Search Depth
df_ugly = df[df['tag'].str.startswith('ugly_')].copy()
fig, ax = plt.subplots(figsize=(8, 5))
for sys_name in ['WARMR', 'Pattern-miner-mm2']:
    sub = df_ugly[df_ugly['system'] == sys_name].sort_values('max_depth')
    ax.plot(sub['max_depth'], sub['wall_median'] * 1000, marker='o', label=sys_name, linewidth=2)
ax.set_title("Ugly SodaDrinker: Wall-clock Runtime vs Max Search Depth (Depth 1-3)")
ax.set_xlabel("Max Search Depth (Atoms)")
ax.set_ylabel("Median Wall-clock Time (ms)")
ax.grid(True, linestyle='--', alpha=0.6)
ax.legend()
plt.tight_layout()
fig.savefig(f"{OUT_DIR}/runtime_vs_depth_ugly.png", dpi=200)
plt.close(fig)

# 2. Ugly SodaDrinker: Peak Memory (RSS) vs Search Depth
fig, ax = plt.subplots(figsize=(8, 5))
for sys_name in ['WARMR', 'Pattern-miner-mm2']:
    sub = df_ugly[df_ugly['system'] == sys_name].sort_values('max_depth')
    ax.plot(sub['max_depth'], sub['rss_median_kb'] / 1024, marker='s', label=sys_name, linewidth=2)
ax.set_title("Ugly SodaDrinker: Peak Memory (RSS) vs Search Depth")
ax.set_xlabel("Max Search Depth (Atoms)")
ax.set_ylabel("Peak Memory RSS (MB)")
ax.grid(True, linestyle='--', alpha=0.6)
ax.legend()
plt.tight_layout()
fig.savefig(f"{OUT_DIR}/memory_vs_depth_ugly.png", dpi=200)
plt.close(fig)

# 3. Frequent Patterns Count: ugly-sodaDrinker vs parent
fig, ax = plt.subplots(figsize=(8, 5))
bar_width = 0.35
tags = ['parent_5facts_d2', 'ugly_d1_s1', 'ugly_d2_s2', 'ugly_d3_s2']
warmr_counts = [df[(df['system']=='WARMR') & (df['tag']==t)]['frequent_patterns_count'].values[0] for t in tags]
pm_counts = [df[(df['system']=='Pattern-miner-mm2') & (df['tag']==t)]['frequent_patterns_count'].values[0] for t in tags]

x = range(len(tags))
ax.bar([i - bar_width/2 for i in x], warmr_counts, width=bar_width, label='WARMR', color='#1f77b4')
ax.bar([i + bar_width/2 for i in x], pm_counts, width=bar_width, label='Pattern-miner-mm2', color='#ff7f0e')
ax.set_xticks(x)
ax.set_xticklabels(tags, rotation=15)
ax.set_title("Frequent Patterns Returned by Configuration")
ax.set_ylabel("Pattern Count")
ax.grid(True, linestyle='--', alpha=0.6)
ax.legend()
plt.tight_layout()
fig.savefig(f"{OUT_DIR}/patterns_count_comparison.png", dpi=200)
plt.close(fig)

print("Generated plots in", OUT_DIR)

#!/usr/bin/env python3
"""
run_benchmarks.py
Systematic, reproducible benchmark runner for WARMR and Pattern Miner MM2.
Measures wall-clock time, CPU time, peak memory (RSS) using /usr/bin/time -v.
Collects candidates, frequent patterns, support counts.
Runs 5 repetitions per configuration, computes min, median, max.
"""

import os
import sys
import json
import time
import subprocess
import statistics
import csv

BENCH_DIR = "/home/hope/Projects/warmr-pattern-miner-benchmark"
WARMR_DIR = "/home/hope/Projects/warmr-experiment"
PM_DIR = "/home/hope/Projects/Pattern-miner-mm2"
MORK_BIN = "/home/hope/.local/bin/mork"

REPETITIONS = 5

def run_command_timed(cmd):
    time_cmd = ["/usr/bin/time", "-v"] + cmd
    start_wall = time.time()
    res = subprocess.run(time_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    end_wall = time.time()
    
    wall_time = end_wall - start_wall
    user_cpu = 0.0
    sys_cpu = 0.0
    max_rss_kb = 0
    
    for line in res.stderr.splitlines():
        line = line.strip()
        if "User time (seconds):" in line:
            user_cpu = float(line.split(":")[1].strip())
        elif "System time (seconds):" in line:
            sys_cpu = float(line.split(":")[1].strip())
        elif "Maximum resident set size (kbytes):" in line:
            max_rss_kb = int(line.split(":")[1].strip())
            
    return {
        "returncode": res.returncode,
        "stdout": res.stdout,
        "stderr": res.stderr,
        "wall_time": wall_time,
        "cpu_time": user_cpu + sys_cpu,
        "max_rss_kb": max_rss_kb
    }

def benchmark_warmr(dataset_path, keys_path, bias_path, min_support, max_length, tag):
    cmd = [
        os.path.join(WARMR_DIR, "scripts/run-warmr.sh"),
        "--dataset", dataset_path,
        "--keys", keys_path,
        "--bias", bias_path,
        "--min-support", str(min_support),
        "--max-length", str(max_length),
        "--dataset-id", tag
    ]
    runs = []
    stdout_last = ""
    for r in range(REPETITIONS):
        out = run_command_timed(cmd)
        if out["returncode"] != 0:
            print(f"WARMR failed on {tag}: {out['stderr']}")
            return None
        runs.append(out)
        stdout_last = out["stdout"]
        
    wall_times = [r["wall_time"] for r in runs]
    cpu_times = [r["cpu_time"] for r in runs]
    rss_kbs = [r["max_rss_kb"] for r in runs]
    
    # parse discovered patterns
    patterns = []
    for line in stdout_last.splitlines():
        if line.startswith("(warmr_pattern"):
            patterns.append(line.strip())
            
    return {
        "system": "WARMR",
        "tag": tag,
        "dataset": os.path.basename(dataset_path),
        "min_support": min_support,
        "max_depth": max_length,
        "reps": REPETITIONS,
        "wall_median": statistics.median(wall_times),
        "wall_min": min(wall_times),
        "wall_max": max(wall_times),
        "cpu_median": statistics.median(cpu_times),
        "rss_median_kb": statistics.median(rss_kbs),
        "frequent_patterns_count": len(patterns),
        "patterns": patterns,
        "raw_stdout": stdout_last
    }

def benchmark_pattern_miner(dataset_path, seed_patterns, min_support, max_size, tag):
    # Create temp runner metta
    runner_file = f"/tmp/pm_bench_{tag}.metta"
    with open(runner_file, "w") as f:
        f.write(f';; TEST-AUX {dataset_path}\n')
        f.write(f';; TEST-AUX {PM_DIR}/src/common-utils/utils.metta\n')
        f.write(f';; TEST-AUX {PM_DIR}/src/conjunction-expansion-triplet.metta\n\n')
        f.write(f'(INPUT MIN-SUPPORT {min_support})\n')
        f.write(f'(INPUT MAX-SIZE {max_size})\n\n')
        for sp in seed_patterns:
            f.write(f'(pattern 0 {sp})\n')
            
    cmd = [
        MORK_BIN, "run", runner_file,
        "--aux-path", dataset_path,
        "--aux-path", f"{PM_DIR}/src/common-utils/utils.metta",
        "--aux-path", f"{PM_DIR}/src/conjunction-expansion-triplet.metta"
    ]
    
    runs = []
    stdout_last = ""
    for r in range(REPETITIONS):
        out = run_command_timed(cmd)
        if out["returncode"] != 0:
            print(f"Pattern Miner failed on {tag}: {out['stderr']}")
            return None
        runs.append(out)
        stdout_last = out["stdout"]
        
    wall_times = [r["wall_time"] for r in runs]
    cpu_times = [r["cpu_time"] for r in runs]
    rss_kbs = [r["max_rss_kb"] for r in runs]
    
    patterns = []
    for line in stdout_last.splitlines():
        if "(expanded-conjunct" in line and not line.strip().startswith("(DEF"):
            patterns.append(line.strip())
            
    return {
        "system": "Pattern-miner-mm2",
        "tag": tag,
        "dataset": os.path.basename(dataset_path),
        "min_support": min_support,
        "max_depth": max_size,
        "reps": REPETITIONS,
        "wall_median": statistics.median(wall_times),
        "wall_min": min(wall_times),
        "wall_max": max(wall_times),
        "cpu_median": statistics.median(cpu_times),
        "rss_median_kb": statistics.median(rss_kbs),
        "frequent_patterns_count": len(patterns),
        "patterns": patterns,
        "raw_stdout": stdout_last
    }

def main():
    results = []
    
    # 1. Base Parent Dataset (5 facts)
    parent_facts = f"{WARMR_DIR}/data.metta"
    parent_keys = f"{WARMR_DIR}/benchmarks/family-keys.metta"
    parent_bias = f"{WARMR_DIR}/config/family-bias.metta"
    
    print(">>> Benchmarking Base Parent Dataset (5 facts)...")
    res_w_p = benchmark_warmr(parent_facts, parent_keys, parent_bias, 1, 2, "parent_5facts_d2")
    if res_w_p: results.append(res_w_p)
    
    res_pm_p = benchmark_pattern_miner(parent_facts, ["(parent $x $y)"], 1, 2, "parent_5facts_d2")
    if res_pm_p: results.append(res_pm_p)
    
    # 2. Shared MM2 Benchmark: ugly-sodaDrinker (60 facts)
    ugly_facts = f"{WARMR_DIR}/benchmarks/ugly-sodaDrinker.metta"
    ugly_keys = f"{WARMR_DIR}/benchmarks/ugly-sodaDrinker-keys.metta"
    ugly_bias = f"{WARMR_DIR}/config/mm2-bias.metta"
    ugly_seeds = [
        "(Inheritance $x human)", "(Inheritance $x man)", "(Inheritance $x woman)",
        "(Inheritance $x ugly)", "(Inheritance $x sodaDrinker)"
    ]
    
    for d, ms in [(1, 1), (2, 2), (3, 2)]:
        tag = f"ugly_d{d}_s{ms}"
        print(f">>> Benchmarking ugly-sodaDrinker depth={d}, min_supp={ms}...")
        w_res = benchmark_warmr(ugly_facts, ugly_keys, ugly_bias, ms, d, tag)
        if w_res: results.append(w_res)
        pm_res = benchmark_pattern_miner(ugly_facts, ugly_seeds, ms, d, tag)
        if pm_res: results.append(pm_res)

    # 3. Deterministic Synthetic Datasets: Small (100 facts) and Medium (1000 facts)
    synth_dir = f"{BENCH_DIR}/datasets"
    for name, depth, min_s in [("small", 1, 2), ("small", 2, 2), ("medium", 1, 5)]:
        d_facts = f"{synth_dir}/{name}/{name}.metta"
        d_keys = f"{synth_dir}/{name}/{name}_keys.metta"
        d_bias = f"{synth_dir}/{name}/{name}_bias.metta"
        tag = f"{name}_d{depth}_s{min_s}"
        print(f">>> Benchmarking synthetic {name} depth={depth}, min_supp={min_s}...")
        
        w_res = benchmark_warmr(d_facts, d_keys, d_bias, min_s, depth, tag)
        if w_res: results.append(w_res)
        
        seeds = ["(Parent $x $y)", "(Friend $x $y)", "(WorksWith $x $y)"]
        pm_res = benchmark_pattern_miner(d_facts, seeds, min_s, depth, tag)
        if pm_res: results.append(pm_res)

    # Save summary CSV and JSON
    csv_file = f"{BENCH_DIR}/results/benchmark-summary.csv"
    json_file = f"{BENCH_DIR}/results/benchmark-summary.json"
    
    with open(json_file, "w") as f:
        json.dump(results, f, indent=2)
        
    keys = ["system", "tag", "dataset", "max_depth", "min_support", "frequent_patterns_count", "wall_median", "wall_min", "wall_max", "cpu_median", "rss_median_kb"]
    with open(csv_file, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        for r in results:
            writer.writerow({k: r[k] for k in keys})
            
    print(f"Benchmark completed! Saved {len(results)} configurations to {csv_file}")

if __name__ == "__main__":
    main()

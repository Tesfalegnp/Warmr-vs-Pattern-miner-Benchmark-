#!/usr/bin/env python3
"""
scripts/run_independent_validation.py

Independent, reproducible validation runner for WARMR vs Pattern Miner MM2.
- Runs on main branches of all three repositories.
- Preserves all 5 individual repetitions (stdout, stderr, exit code, wall time,
  CPU time, peak RSS) without overwriting original results.
- Uses scripts/validate_patterns.py to canonicalize, compare pattern sets,
  detect duplicates, and independently validate support counts.
- Also runs cumulative-depth Pattern Miner runs (since main branch publishes
  expanded-conjunct only at MAX-SIZE) and controlled aligned experiments.
"""

from __future__ import annotations

import csv
import datetime
import hashlib
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_patterns as vp


BENCH_DIR = Path("/home/hope/Projects/warmr-pattern-miner-benchmark")
WARMR_DIR = Path("/home/hope/Projects/warmr-experiment")
PM_DIR = Path("/home/hope/Projects/Pattern-miner-mm2")

ORIG_MORK_BIN = Path("/home/hope/.local/bin/mork")
MAIN_MORK_BIN = Path("/tmp/mork-build/MORK/target/release/mork")

OUT_DIR = BENCH_DIR / "results" / "independent-validation"
REPETITIONS = 5


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def git_info(repo: Path) -> Dict[str, Any]:
    def run_git(args: List[str]) -> str:
        res = subprocess.run(["git", "-C", str(repo)] + args, capture_output=True, text=True)
        return res.stdout.strip() if res.returncode == 0 else f"ERROR: {res.stderr.strip()}"

    remote_url = run_git(["remote", "get-url", "origin"])
    if "://" in remote_url and "@" in remote_url:
        scheme, rest = remote_url.split("://", 1)
        if "@" in rest:
            remote_url = f"{scheme}://{rest.split('@', 1)[1]}"

    return {
        "path": str(repo),
        "branch": run_git(["rev-parse", "--abbrev-ref", "HEAD"]),
        "commit": run_git(["rev-parse", "HEAD"]),
        "commit_short": run_git(["rev-parse", "--short", "HEAD"]),
        "commit_subject": run_git(["log", "-1", "--format=%s"]),
        "status_short": run_git(["status", "-s"]),
        "remote_origin": remote_url,
    }


def collect_environment(mork_bin: Path) -> Dict[str, Any]:
    def cmd_out(cmd: List[str]) -> str:
        res = subprocess.run(cmd, capture_output=True, text=True)
        return res.stdout.strip()

    repos = {
        "warmr_experiment": git_info(WARMR_DIR),
        "benchmark": git_info(BENCH_DIR),
        "pattern_miner_mm2": git_info(PM_DIR),
        "mork_host": git_info(Path("/home/hope/Projects/MORK")),
        "pathmap": git_info(Path("/home/hope/Projects/PathMap")),
        "mm2_helper": git_info(Path("/home/hope/Projects/MM2-Helper")),
        "mm2_stdlib": git_info(Path("/home/hope/Projects/mm2-stdlib")),
    }
    env = {
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "uname": cmd_out(["uname", "-a"]),
        "lscpu": cmd_out(["lscpu"]),
        "free_h": cmd_out(["free", "-h"]),
        "python_version": sys.version,
        "swipl_version": cmd_out(["swipl", "--version"]),
        "mork_original_bin": str(ORIG_MORK_BIN),
        "mork_original_sha256": sha256_file(ORIG_MORK_BIN.resolve()) if ORIG_MORK_BIN.exists() else None,
        "mork_main_bin": str(mork_bin),
        "mork_main_sha256": sha256_file(mork_bin) if mork_bin.exists() else None,
        "repos": repos,
    }
    return env


def run_timed(cmd: List[str], env_overrides: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    time_cmd = ["/usr/bin/time", "-v"] + cmd
    env = os.environ.copy()
    if env_overrides:
        env.update(env_overrides)
    start_wall = time.perf_counter()
    res = subprocess.run(time_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    end_wall = time.perf_counter()
    wall_time = end_wall - start_wall

    user_cpu = None
    sys_cpu = None
    max_rss_kb = None
    for line in res.stderr.splitlines():
        s = line.strip()
        if s.startswith("User time (seconds):"):
            user_cpu = float(s.split(":", 1)[1].strip())
        elif s.startswith("System time (seconds):"):
            sys_cpu = float(s.split(":", 1)[1].strip())
        elif s.startswith("Maximum resident set size (kbytes):"):
            max_rss_kb = int(s.split(":", 1)[1].strip())

    cpu_time = (user_cpu + sys_cpu) if (user_cpu is not None and sys_cpu is not None) else None
    return {
        "cmd": cmd,
        "returncode": res.returncode,
        "wall_time_s": wall_time,
        "wall_time_ms": wall_time * 1000.0,
        "user_cpu_s": user_cpu,
        "sys_cpu_s": sys_cpu,
        "cpu_time_s": cpu_time,
        "max_rss_kb": max_rss_kb,
        "stdout": res.stdout,
        "stderr": res.stderr,
    }


def summarize_reps(reps: List[Dict[str, Any]]) -> Dict[str, Any]:
    walls_ms = [r["wall_time_ms"] for r in reps]
    cpus = [r["cpu_time_s"] for r in reps if r["cpu_time_s"] is not None]
    rss = [r["max_rss_kb"] for r in reps if r["max_rss_kb"] is not None]
    return {
        "reps": len(reps),
        "all_succeeded": all(r["returncode"] == 0 for r in reps),
        "wall_median_ms": statistics.median(walls_ms),
        "wall_min_ms": min(walls_ms),
        "wall_max_ms": max(walls_ms),
        "cpu_median_s": statistics.median(cpus) if cpus else None,
        "cpu_min_s": min(cpus) if cpus else None,
        "cpu_max_s": max(cpus) if cpus else None,
        "rss_median_kb": statistics.median(rss) if rss else None,
        "rss_min_kb": min(rss) if rss else None,
        "rss_max_kb": max(rss) if rss else None,
    }


def build_pm_standalone_runner(
    runner_path: Path,
    dataset_path: Path,
    seed_patterns: List[str],
    min_support: int,
    max_size: int,
    support_mode: str = "cached",
) -> List[str]:
    utils_path = PM_DIR / "src/common-utils/utils.metta"
    ce_path = PM_DIR / "src/freq/components/conjunction-expansion-triplet.metta"
    with open(runner_path, "w", encoding="utf-8") as f:
        f.write(f";; TEST-AUX {dataset_path}\n")
        f.write(f";; TEST-AUX {utils_path}\n")
        f.write(f";; TEST-AUX {ce_path}\n\n")
        f.write("(INPUT DB db)\n")
        f.write(f"(INPUT MIN-SUPPORT {min_support})\n")
        f.write(f"(INPUT MAX-SIZE {max_size})\n")
        f.write(f"(INPUT SUPPORT-MODE {support_mode})\n\n")
        for sp in seed_patterns:
            f.write(f"(pattern 0 {sp})\n")
    return [
        str(MAIN_MORK_BIN),
        "run",
        str(runner_path),
        "--aux-path", str(dataset_path),
        "--aux-path", str(utils_path),
        "--aux-path", str(ce_path),
    ]


def build_pm_integrated_runner(
    runner_path: Path,
    dataset_path: Path,
    root_patterns: List[str],
    min_support: int,
    max_size: int,
    support_mode: str = "cached",
) -> List[str]:
    utils_path = PM_DIR / "src/common-utils/utils.metta"
    cand_path = PM_DIR / "src/freq/components/candidate-patterns.metta"
    iter_path = PM_DIR / "src/freq/components/iterative-miner.metta"
    ce_path = PM_DIR / "src/freq/components/conjunction-expansion-triplet.metta"
    freq_path = PM_DIR / "src/freq/frequent-pattern-miner.metta"
    with open(runner_path, "w", encoding="utf-8") as f:
        f.write(f";; TEST-AUX {dataset_path}\n")
        f.write(f";; TEST-AUX {utils_path}\n")
        f.write(f";; TEST-AUX {cand_path}\n")
        f.write(f";; TEST-AUX {iter_path}\n")
        f.write(f";; TEST-AUX {ce_path}\n")
        f.write(f";; TEST-AUX {freq_path}\n\n")
        f.write("(INPUT DB db)\n")
        f.write(f"(INPUT MIN-SUPPORT {min_support})\n")
        f.write(f"(INPUT MAX-SIZE {max_size})\n")
        f.write(f"(INPUT SUPPORT-MODE {support_mode})\n\n")
        f.write("(exec (freq f000 materialize-frequent-miner-facts)\n")
        f.write("  (, ($pred $a $b))\n")
        f.write("  (O (+ (FACT ($pred $a $b)))))\n\n")
        for idx, rp in enumerate(root_patterns):
            run_id = f"run_{idx}"
            f.write(f"(run-frequent-pattern-miner {run_id} {rp})\n")
            f.write(f"(exec (freq f001 call-frequent-pattern-miner-{idx})\n")
            f.write(f"  (, (run-frequent-pattern-miner {run_id} $pat)\n")
            f.write("     (DEF frequent-pattern-miner-fn $miner-p $miner-t))\n")
            f.write(f"  (O (+ (exec (freq f002 run-frequent-pattern-miner-{idx}) $miner-p $miner-t))))\n\n")
    return [
        str(MAIN_MORK_BIN),
        "run",
        str(runner_path),
        "--aux-path", str(dataset_path),
        "--aux-path", str(utils_path),
        "--aux-path", str(cand_path),
        "--aux-path", str(iter_path),
        "--aux-path", str(ce_path),
        "--aux-path", str(freq_path),
    ]


def save_rep_logs(run_dir: Path, prefix: str, rep_idx: int, run_data: Dict[str, Any], parsed: List[vp.ParsedPattern]) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"{prefix}_rep{rep_idx}.stdout").write_text(run_data["stdout"], encoding="utf-8")
    (run_dir / f"{prefix}_rep{rep_idx}.stderr").write_text(run_data["stderr"], encoding="utf-8")
    meta = {
        "rep": rep_idx,
        "cmd": run_data["cmd"],
        "returncode": run_data["returncode"],
        "wall_time_ms": run_data["wall_time_ms"],
        "user_cpu_s": run_data["user_cpu_s"],
        "sys_cpu_s": run_data["sys_cpu_s"],
        "cpu_time_s": run_data["cpu_time_s"],
        "max_rss_kb": run_data["max_rss_kb"],
        "raw_pattern_count": len(parsed),
        "patterns": [
            {
                "raw_line": p.raw_line,
                "canonical_str": p.canonical_str,
                "size": p.size,
                "reported_support": p.reported_support,
                "relative_support": list(p.relative_support) if p.relative_support else None,
            }
            for p in parsed
        ],
    }
    (run_dir / f"{prefix}_rep{rep_idx}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def run_config_system(
    cfg_tag: str,
    system_label: str,
    cmd: List[str],
    parser_fn,
    reps: int = REPETITIONS,
    env_overrides: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    run_dir = OUT_DIR / "raw_runs" / cfg_tag
    rep_records = []
    parsed_per_rep = []
    for r in range(1, reps + 1):
        res = run_timed(cmd, env_overrides=env_overrides)
        parsed = parser_fn(res["stdout"])
        save_rep_logs(run_dir, system_label, r, res, parsed)
        rep_records.append(res)
        parsed_per_rep.append(parsed)

    # Check whether all 5 repetitions yielded identical canonical pattern sets
    canon_sets = [sorted(p.canonical_str for p in plist) for plist in parsed_per_rep]
    deterministic = all(cs == canon_sets[0] for cs in canon_sets)
    summary = summarize_reps(rep_records)
    summary["system"] = system_label
    summary["tag"] = cfg_tag
    summary["deterministic_across_reps"] = deterministic
    summary["raw_patterns_count"] = len(parsed_per_rep[0])
    summary["unique_canonical_count"] = len({p.canonical_str for p in parsed_per_rep[0]})
    return {
        "summary": summary,
        "parsed_rep1": parsed_per_rep[0],
        "rep_records": [
            {
                "rep": idx + 1,
                "returncode": r["returncode"],
                "wall_time_ms": r["wall_time_ms"],
                "user_cpu_s": r["user_cpu_s"],
                "sys_cpu_s": r["sys_cpu_s"],
                "cpu_time_s": r["cpu_time_s"],
                "max_rss_kb": r["max_rss_kb"],
            }
            for idx, r in enumerate(rep_records)
        ],
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    runners_dir = OUT_DIR / "runners"
    runners_dir.mkdir(parents=True, exist_ok=True)
    comp_dir = OUT_DIR / "pattern_comparisons"
    comp_dir.mkdir(parents=True, exist_ok=True)

    # 0. Save environment info
    env_info = collect_environment(MAIN_MORK_BIN)
    (OUT_DIR / "environment.json").write_text(json.dumps(env_info, indent=2), encoding="utf-8")

    # 0b. Capture the exact failure of original MORK on Pattern-miner-mm2 main
    orig_test_cmd = [
        str(PM_DIR / "scripts/run-tests.sh"),
        "src/freq/tests/components/conjunction-expansion-test.metta",
    ]
    orig_test_res = subprocess.run(
        orig_test_cmd,
        cwd=str(PM_DIR),
        env={**os.environ, "MORK_BIN": str(ORIG_MORK_BIN)},
        capture_output=True,
        text=True,
    )
    (OUT_DIR / "mork_compatibility_failure.log").write_text(
        f"Command: MORK_BIN={ORIG_MORK_BIN} {' '.join(orig_test_cmd)}\n"
        f"Exit code: {orig_test_res.returncode}\n"
        f"--- STDOUT ---\n{orig_test_res.stdout}\n"
        f"--- STDERR ---\n{orig_test_res.stderr}\n",
        encoding="utf-8",
    )

    # Verify main-compatible MORK passes Pattern-miner-mm2 freq tests
    main_test_res = subprocess.run(
        [
            str(PM_DIR / "scripts/run-tests.sh"),
            "src/freq/tests/components/conjunction-expansion-test.metta",
            "src/freq/tests/frequent-pattern-miner-test.metta",
        ],
        cwd=str(PM_DIR),
        env={**os.environ, "MORK_BIN": str(MAIN_MORK_BIN)},
        capture_output=True,
        text=True,
    )
    (OUT_DIR / "pm_main_selftest.log").write_text(
        f"Exit code: {main_test_res.returncode}\n{main_test_res.stdout}\n{main_test_res.stderr}\n",
        encoding="utf-8",
    )

    # 1. Define the 7 baseline configurations
    parent_facts = WARMR_DIR / "data.metta"
    parent_keys = WARMR_DIR / "benchmarks/family-keys.metta"
    parent_bias = WARMR_DIR / "config/family-bias.metta"

    ugly_facts = WARMR_DIR / "benchmarks/ugly-sodaDrinker.metta"
    ugly_keys = WARMR_DIR / "benchmarks/ugly-sodaDrinker-keys.metta"
    ugly_bias = WARMR_DIR / "config/mm2-bias.metta"
    ugly_seeds = [
        "(Inheritance $x human)",
        "(Inheritance $x man)",
        "(Inheritance $x woman)",
        "(Inheritance $x ugly)",
        "(Inheritance $x sodaDrinker)",
    ]

    synth_seeds = ["(Parent $x $y)", "(Friend $x $y)", "(WorksWith $x $y)"]

    configs = [
        {
            "tag": "parent_5facts_d2",
            "dataset_name": "Parent (5 facts)",
            "facts": parent_facts,
            "keys": parent_keys,
            "bias": parent_bias,
            "min_support": 1,
            "max_depth": 2,
            "pm_seeds": ["(parent $x $y)"],
        },
        {
            "tag": "ugly_d1_s1",
            "dataset_name": "ugly-sodaDrinker",
            "facts": ugly_facts,
            "keys": ugly_keys,
            "bias": ugly_bias,
            "min_support": 1,
            "max_depth": 1,
            "pm_seeds": ugly_seeds,
        },
        {
            "tag": "ugly_d2_s2",
            "dataset_name": "ugly-sodaDrinker",
            "facts": ugly_facts,
            "keys": ugly_keys,
            "bias": ugly_bias,
            "min_support": 2,
            "max_depth": 2,
            "pm_seeds": ugly_seeds,
        },
        {
            "tag": "ugly_d3_s2",
            "dataset_name": "ugly-sodaDrinker",
            "facts": ugly_facts,
            "keys": ugly_keys,
            "bias": ugly_bias,
            "min_support": 2,
            "max_depth": 3,
            "pm_seeds": ugly_seeds,
        },
        {
            "tag": "small_d1_s2",
            "dataset_name": "Small",
            "facts": BENCH_DIR / "datasets/small/small.metta",
            "keys": BENCH_DIR / "datasets/small/small_keys.metta",
            "bias": BENCH_DIR / "datasets/small/small_bias.metta",
            "min_support": 2,
            "max_depth": 1,
            "pm_seeds": synth_seeds,
        },
        {
            "tag": "small_d2_s2",
            "dataset_name": "Small",
            "facts": BENCH_DIR / "datasets/small/small.metta",
            "keys": BENCH_DIR / "datasets/small/small_keys.metta",
            "bias": BENCH_DIR / "datasets/small/small_bias.metta",
            "min_support": 2,
            "max_depth": 2,
            "pm_seeds": synth_seeds,
        },
        {
            "tag": "medium_d1_s5",
            "dataset_name": "Medium",
            "facts": BENCH_DIR / "datasets/medium/medium.metta",
            "keys": BENCH_DIR / "datasets/medium/medium_keys.metta",
            "bias": BENCH_DIR / "datasets/medium/medium_bias.metta",
            "min_support": 5,
            "max_depth": 1,
            "pm_seeds": synth_seeds,
        },
    ]

    all_summaries = []
    all_comparisons = []

    for cfg in configs:
        tag = cfg["tag"]
        print(f"=== Running baseline config: {tag} ===", flush=True)

        # WARMR using main-compatible MORK (also record MORK_BIN env)
        w_cmd = [
            str(WARMR_DIR / "scripts/run-warmr.sh"),
            "--dataset", str(cfg["facts"]),
            "--keys", str(cfg["keys"]),
            "--bias", str(cfg["bias"]),
            "--min-support", str(cfg["min_support"]),
            "--max-length", str(cfg["max_depth"]),
            "--dataset-id", tag,
        ]
        w_res = run_config_system(
            tag,
            "WARMR",
            w_cmd,
            vp.parse_warmr_output,
            env_overrides={"MORK_BIN": str(MAIN_MORK_BIN)},
        )
        w_res["summary"]["dataset"] = cfg["facts"].name
        w_res["summary"]["min_support"] = cfg["min_support"]
        w_res["summary"]["max_depth"] = cfg["max_depth"]
        all_summaries.append(
            {
                **w_res["summary"],
                "rep_records": w_res["rep_records"],
            }
        )

        # Pattern Miner MM2 (main branch standalone conjunction-expansion-triplet.metta)
        runner_path = runners_dir / f"pm_{tag}.metta"
        pm_cmd = build_pm_standalone_runner(
            runner_path,
            cfg["facts"],
            cfg["pm_seeds"],
            cfg["min_support"],
            cfg["max_depth"],
        )
        pm_res = run_config_system(
            tag,
            "Pattern-miner-mm2",
            pm_cmd,
            vp.parse_pattern_miner_output,
        )
        pm_res["summary"]["dataset"] = cfg["facts"].name
        pm_res["summary"]["min_support"] = cfg["min_support"]
        pm_res["summary"]["max_depth"] = cfg["max_depth"]
        all_summaries.append(
            {
                **pm_res["summary"],
                "rep_records": pm_res["rep_records"],
            }
        )

        # Compare single-invocation Pattern Miner output vs WARMR output
        facts = vp.load_facts_metta(str(cfg["facts"]))
        keys = vp.load_warmr_keys_metta(str(cfg["keys"]))
        comp = vp.compare_pattern_sets(
            w_res["parsed_rep1"],
            pm_res["parsed_rep1"],
            facts=facts,
            warmr_keys=keys,
            min_support=cfg["min_support"],
        )
        comp_record: Dict[str, Any] = {
            "tag": tag,
            "dataset_name": cfg["dataset_name"],
            "min_support": cfg["min_support"],
            "max_depth": cfg["max_depth"],
            "single_run_main_comparison": comp,
        }

        # Cumulative-depth Pattern Miner comparison when max_depth > 1
        # (since main branch publishes expanded-conjunct ONLY at MAX-SIZE)
        if cfg["max_depth"] > 1:
            cum_pm_pats: List[vp.ParsedPattern] = []
            per_depth_counts: Dict[int, int] = {}
            for sub_d in range(1, cfg["max_depth"] + 1):
                sub_runner = runners_dir / f"pm_{tag}_cum_d{sub_d}.metta"
                sub_cmd = build_pm_standalone_runner(
                    sub_runner,
                    cfg["facts"],
                    cfg["pm_seeds"],
                    cfg["min_support"],
                    sub_d,
                )
                sub_out = run_timed(sub_cmd)
                sub_parsed = vp.parse_pattern_miner_output(sub_out["stdout"])
                save_rep_logs(OUT_DIR / "raw_runs" / tag, f"Pattern-miner-mm2_cum_d{sub_d}", 1, sub_out, sub_parsed)
                per_depth_counts[sub_d] = len(sub_parsed)
                cum_pm_pats.extend(sub_parsed)
            cum_comp = vp.compare_pattern_sets(
                w_res["parsed_rep1"],
                cum_pm_pats,
                facts=facts,
                warmr_keys=keys,
                min_support=cfg["min_support"],
            )
            comp_record["cumulative_depth_main_comparison"] = {
                "per_depth_raw_counts": per_depth_counts,
                "comparison": cum_comp,
            }

        (comp_dir / f"{tag}.json").write_text(json.dumps(comp_record, indent=2), encoding="utf-8")
        all_comparisons.append(comp_record)

    # Save baseline summary JSON & CSV
    (OUT_DIR / "baseline_runs_summary.json").write_text(json.dumps(all_summaries, indent=2), encoding="utf-8")
    csv_fields = [
        "system", "tag", "dataset", "max_depth", "min_support",
        "raw_patterns_count", "unique_canonical_count", "deterministic_across_reps",
        "wall_median_ms", "wall_min_ms", "wall_max_ms",
        "cpu_median_s", "cpu_min_s", "cpu_max_s",
        "rss_median_kb", "rss_min_kb", "rss_max_kb",
    ]
    with open(OUT_DIR / "baseline_runs_summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        for row in all_summaries:
            writer.writerow({k: row.get(k) for k in csv_fields})

    (comp_dir / "all_comparisons_summary.json").write_text(json.dumps(all_comparisons, indent=2), encoding="utf-8")

    # 2. Check WARMR with original /home/hope/.local/bin/mork on parent & ugly_d3_s2 for sanity
    orig_warmr_checks = {}
    for tag, facts, keys, bias, ms, ml in [
        ("parent_5facts_d2", parent_facts, parent_keys, parent_bias, 1, 2),
        ("ugly_d3_s2", ugly_facts, ugly_keys, ugly_bias, 2, 3),
    ]:
        w_cmd = [
            str(WARMR_DIR / "scripts/run-warmr.sh"),
            "--dataset", str(facts),
            "--keys", str(keys),
            "--bias", str(bias),
            "--min-support", str(ms),
            "--max-length", str(ml),
            "--dataset-id", tag,
        ]
        res = run_config_system(
            f"{tag}_orig_mork",
            "WARMR_orig_mork",
            w_cmd,
            vp.parse_warmr_output,
            env_overrides={"MORK_BIN": str(ORIG_MORK_BIN)},
        )
        orig_warmr_checks[tag] = {
            "summary": res["summary"],
            "rep_records": res["rep_records"],
        }
    (OUT_DIR / "warmr_orig_mork_check.json").write_text(json.dumps(orig_warmr_checks, indent=2), encoding="utf-8")

    print("Baseline independent validation completed!", flush=True)


if __name__ == "__main__":
    main()


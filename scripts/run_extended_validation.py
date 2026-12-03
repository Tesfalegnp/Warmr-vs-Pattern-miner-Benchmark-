#!/usr/bin/env python3
"""
scripts/run_extended_validation.py

Extends the independent WARMR vs Pattern-miner-MM2 benchmark validation to:
- Large dataset (5,000 facts, 400 people)
- Very Large dataset (10,000 facts, 800 people)

Executes:
1. Baseline-style d=1, min_support=5 (matching medium_d1_s5 in run_benchmarks.py)
   with 5 repetitions for both WARMR and Pattern-miner-MM2.
2. Aligned fair d=1, min_support=5 (all 6 predicates + all declared constants
   from *_bias.metta) with 5 repetitions for Pattern-miner-MM2.
3. Depth-2 scalability probe (with 60s timeout guard) on Large and Very Large
   for both WARMR and Pattern-miner-MM2, recording completion or timeout/failure.
4. Full pattern normalization, SAME / PARTIALLY SAME / DIFFERENT / ONLY / EMPTY /
   NOT COMPARABLE classification, independent support verification, complete
   raw pattern output files, and unified Small-through-Very-Large summary tables.
"""

from __future__ import annotations

import csv
import datetime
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
import run_independent_validation as riv


BENCH_DIR = riv.BENCH_DIR
WARMR_DIR = riv.WARMR_DIR
PM_DIR = riv.PM_DIR
MAIN_MORK_BIN = riv.MAIN_MORK_BIN

EXT_DIR = BENCH_DIR / "results" / "extended-validation"
REPETITIONS = 5
TIMEOUT_SECONDS = 60


def run_timed_with_timeout(
    cmd: List[str],
    timeout_s: int = TIMEOUT_SECONDS,
    env_overrides: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    time_cmd = ["/usr/bin/time", "-v"] + cmd
    env = os.environ.copy()
    if env_overrides:
        env.update(env_overrides)
    start_wall = time.perf_counter()
    timed_out = False
    try:
        res = subprocess.run(
            time_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
            timeout=timeout_s,
        )
        returncode = res.returncode
        stdout = res.stdout
        stderr = res.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        returncode = -1
        stdout = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
    end_wall = time.perf_counter()
    wall_time = end_wall - start_wall

    user_cpu = None
    sys_cpu = None
    max_rss_kb = None
    for line in stderr.splitlines():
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
        "returncode": returncode,
        "timed_out": timed_out,
        "wall_time_s": wall_time,
        "wall_time_ms": wall_time * 1000.0,
        "user_cpu_s": user_cpu,
        "sys_cpu_s": sys_cpu,
        "cpu_time_s": cpu_time,
        "max_rss_kb": max_rss_kb,
        "stdout": stdout,
        "stderr": stderr,
    }


def check_output_completeness(system_label: str, res: Dict[str, Any]) -> bool:
    if res["timed_out"] or res["returncode"] != 0:
        return False
    out = res["stdout"]
    if system_label.startswith("WARMR"):
        return "(warmr_search_status completed" in out
    return "result:" in out and "executing " in out


def save_rep(
    run_dir: Path,
    prefix: str,
    rep_idx: int,
    res: Dict[str, Any],
    parsed: List[vp.ParsedPattern],
    complete: bool,
) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"{prefix}_rep{rep_idx}.stdout").write_text(res["stdout"], encoding="utf-8")
    (run_dir / f"{prefix}_rep{rep_idx}.stderr").write_text(res["stderr"], encoding="utf-8")
    meta = {
        "rep": rep_idx,
        "cmd": res["cmd"],
        "returncode": res["returncode"],
        "timed_out": res["timed_out"],
        "output_complete": complete,
        "wall_time_ms": res["wall_time_ms"],
        "user_cpu_s": res["user_cpu_s"],
        "sys_cpu_s": res["sys_cpu_s"],
        "cpu_time_s": res["cpu_time_s"],
        "max_rss_kb": res["max_rss_kb"],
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


def run_suite_reps(
    tag: str,
    system_label: str,
    cmd: List[str],
    parser_fn,
    reps: int = REPETITIONS,
    timeout_s: int = TIMEOUT_SECONDS,
    env_overrides: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    run_dir = EXT_DIR / "raw_runs" / tag
    rep_records = []
    parsed_per_rep = []
    completeness_per_rep = []
    for r in range(1, reps + 1):
        res = run_timed_with_timeout(cmd, timeout_s=timeout_s, env_overrides=env_overrides)
        parsed = parser_fn(res["stdout"]) if not res["timed_out"] else []
        complete = check_output_completeness(system_label, res)
        save_rep(run_dir, system_label, r, res, parsed, complete)
        rep_records.append(res)
        parsed_per_rep.append(parsed)
        completeness_per_rep.append(complete)

    walls_ms = [r["wall_time_ms"] for r in rep_records]
    cpus = [r["cpu_time_s"] for r in rep_records if r["cpu_time_s"] is not None]
    rss = [r["max_rss_kb"] for r in rep_records if r["max_rss_kb"] is not None]
    canon_sets = [sorted(p.canonical_str for p in plist) for plist in parsed_per_rep]
    deterministic = all(cs == canon_sets[0] for cs in canon_sets)
    return {
        "summary": {
            "system": system_label,
            "tag": tag,
            "reps": reps,
            "all_succeeded": all(r["returncode"] == 0 and not r["timed_out"] for r in rep_records),
            "all_complete": all(completeness_per_rep),
            "any_timed_out": any(r["timed_out"] for r in rep_records),
            "exit_codes": [r["returncode"] for r in rep_records],
            "wall_times_ms": walls_ms,
            "wall_median_ms": statistics.median(walls_ms),
            "wall_min_ms": min(walls_ms),
            "wall_max_ms": max(walls_ms),
            "cpu_times_s": [r["cpu_time_s"] for r in rep_records],
            "cpu_median_s": statistics.median(cpus) if cpus else None,
            "cpu_min_s": min(cpus) if cpus else None,
            "cpu_max_s": max(cpus) if cpus else None,
            "rss_values_kb": [r["max_rss_kb"] for r in rep_records],
            "rss_median_kb": statistics.median(rss) if rss else None,
            "rss_min_kb": min(rss) if rss else None,
            "rss_max_kb": max(rss) if rss else None,
            "deterministic_across_reps": deterministic,
            "raw_patterns_count": len(parsed_per_rep[0]),
            "unique_canonical_count": len({p.canonical_str for p in parsed_per_rep[0]}),
        },
        "parsed_rep1": parsed_per_rep[0],
        "cmd": " ".join(cmd),
    }


def extract_aligned_seeds(bias_path: Path) -> List[str]:
    seeds = ["(Parent $x $y)", "(Friend $x $y)", "(WorksWith $x $y)"]
    for e in vp.load_facts_metta(str(bias_path)):
        if isinstance(e, list) and len(e) == 3 and e[0] == "type_constant":
            ctype, cval = e[1], e[2]
            if ctype == "org":
                seeds.append(f"(MemberOf $x {cval})")
            elif ctype == "location":
                seeds.append(f"(LivesIn $x {cval})")
            elif ctype == "skill":
                seeds.append(f"(HasSkill $x {cval})")
    return seeds


def write_pattern_output_file(path: Path, patterns: List[vp.ParsedPattern]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [p.raw_line for p in patterns]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def main() -> None:
    EXT_DIR.mkdir(parents=True, exist_ok=True)
    runners_dir = EXT_DIR / "runners"
    runners_dir.mkdir(parents=True, exist_ok=True)
    comp_dir = EXT_DIR / "pattern_comparisons"
    comp_dir.mkdir(parents=True, exist_ok=True)
    pat_out_dir = EXT_DIR / "pattern_outputs"
    pat_out_dir.mkdir(parents=True, exist_ok=True)

    # Save clean environment info (credentials stripped via riv.collect_environment)
    env_info = riv.collect_environment(MAIN_MORK_BIN)
    (EXT_DIR / "environment.json").write_text(json.dumps(env_info, indent=2), encoding="utf-8")

    baseline_seeds = ["(Parent $x $y)", "(Friend $x $y)", "(WorksWith $x $y)"]

    datasets = [
        {
            "name": "Large",
            "ds_key": "large",
            "facts": BENCH_DIR / "datasets/large/large.metta",
            "keys": BENCH_DIR / "datasets/large/large_keys.metta",
            "bias": BENCH_DIR / "datasets/large/large_bias.metta",
            "facts_count": 5000,
            "people_count": 400,
        },
        {
            "name": "Very Large",
            "ds_key": "very_large",
            "facts": BENCH_DIR / "datasets/very_large/very_large.metta",
            "keys": BENCH_DIR / "datasets/very_large/very_large_keys.metta",
            "bias": BENCH_DIR / "datasets/very_large/very_large_bias.metta",
            "facts_count": 10000,
            "people_count": 800,
        },
    ]

    summaries: List[Dict[str, Any]] = []
    comparisons: List[Dict[str, Any]] = []

    for ds in datasets:
        ds_key = ds["ds_key"]
        facts_loaded = vp.load_facts_metta(str(ds["facts"]))
        keys_loaded = vp.load_warmr_keys_metta(str(ds["keys"]))
        aligned_seeds = extract_aligned_seeds(ds["bias"])

        # ------------------------------------------------------------------
        # 1. Baseline-style d=1, min_support=5 (matching medium_d1_s5)
        # ------------------------------------------------------------------
        base_tag = f"{ds_key}_d1_s5"
        print(f"=== Running {base_tag} (5 reps each) ===", flush=True)

        w_cmd = [
            str(WARMR_DIR / "scripts/run-warmr.sh"),
            "--dataset", str(ds["facts"]),
            "--keys", str(ds["keys"]),
            "--bias", str(ds["bias"]),
            "--min-support", "5",
            "--max-length", "1",
            "--dataset-id", base_tag,
        ]
        w_res = run_suite_reps(
            base_tag,
            "WARMR",
            w_cmd,
            vp.parse_warmr_output,
            reps=REPETITIONS,
            env_overrides={"MORK_BIN": str(MAIN_MORK_BIN)},
        )
        w_res["summary"].update({
            "dataset": ds["facts"].name,
            "dataset_label": ds["name"],
            "facts_count": ds["facts_count"],
            "min_support": 5,
            "max_depth": 1,
            "mode": "baseline",
            "cmd": w_res["cmd"],
        })
        summaries.append(w_res["summary"])
        write_pattern_output_file(pat_out_dir / f"{base_tag}_warmr_patterns.txt", w_res["parsed_rep1"])

        pm_runner = runners_dir / f"pm_{base_tag}.metta"
        pm_cmd = riv.build_pm_standalone_runner(pm_runner, ds["facts"], baseline_seeds, 5, 1)
        pm_res = run_suite_reps(
            base_tag,
            "Pattern-miner-mm2",
            pm_cmd,
            vp.parse_pattern_miner_output,
            reps=REPETITIONS,
        )
        pm_res["summary"].update({
            "dataset": ds["facts"].name,
            "dataset_label": ds["name"],
            "facts_count": ds["facts_count"],
            "min_support": 5,
            "max_depth": 1,
            "mode": "baseline",
            "seeds_count": len(baseline_seeds),
            "cmd": pm_res["cmd"],
        })
        summaries.append(pm_res["summary"])
        write_pattern_output_file(pat_out_dir / f"{base_tag}_pm_patterns.txt", pm_res["parsed_rep1"])

        comp_base = vp.compare_pattern_sets(
            w_res["parsed_rep1"],
            pm_res["parsed_rep1"],
            facts=facts_loaded,
            warmr_keys=keys_loaded,
            min_support=5,
        )
        base_comp_rec = {
            "tag": base_tag,
            "dataset": ds["name"],
            "facts_count": ds["facts_count"],
            "max_depth": 1,
            "min_support": 5,
            "mode": "baseline",
            "warmr_summary": w_res["summary"],
            "pm_summary": pm_res["summary"],
            "comparison": comp_base,
        }
        (comp_dir / f"{base_tag}.json").write_text(json.dumps(base_comp_rec, indent=2), encoding="utf-8")
        comparisons.append(base_comp_rec)

        # ------------------------------------------------------------------
        # 2. Aligned fair d=1, min_support=5 (all 6 predicates + constants)
        # ------------------------------------------------------------------
        aligned_tag = f"{ds_key}_aligned_d1_s5"
        print(f"=== Running {aligned_tag} (PM aligned {len(aligned_seeds)} seeds, 5 reps) ===", flush=True)

        pm_aligned_runner = runners_dir / f"pm_{aligned_tag}.metta"
        pm_aligned_cmd = riv.build_pm_standalone_runner(pm_aligned_runner, ds["facts"], aligned_seeds, 5, 1)
        pm_aligned_res = run_suite_reps(
            aligned_tag,
            "Pattern-miner-mm2",
            pm_aligned_cmd,
            vp.parse_pattern_miner_output,
            reps=REPETITIONS,
        )
        pm_aligned_res["summary"].update({
            "dataset": ds["facts"].name,
            "dataset_label": ds["name"],
            "facts_count": ds["facts_count"],
            "min_support": 5,
            "max_depth": 1,
            "mode": "aligned",
            "seeds_count": len(aligned_seeds),
            "cmd": pm_aligned_res["cmd"],
        })
        summaries.append(pm_aligned_res["summary"])
        write_pattern_output_file(pat_out_dir / f"{aligned_tag}_pm_patterns.txt", pm_aligned_res["parsed_rep1"])
        write_pattern_output_file(pat_out_dir / f"{aligned_tag}_warmr_patterns.txt", w_res["parsed_rep1"])

        comp_aligned = vp.compare_pattern_sets(
            w_res["parsed_rep1"],
            pm_aligned_res["parsed_rep1"],
            facts=facts_loaded,
            warmr_keys=keys_loaded,
            min_support=5,
        )
        aligned_comp_rec = {
            "tag": aligned_tag,
            "dataset": ds["name"],
            "facts_count": ds["facts_count"],
            "max_depth": 1,
            "min_support": 5,
            "mode": "aligned",
            "warmr_summary": w_res["summary"],
            "pm_summary": pm_aligned_res["summary"],
            "comparison": comp_aligned,
        }
        (comp_dir / f"{aligned_tag}.json").write_text(json.dumps(aligned_comp_rec, indent=2), encoding="utf-8")
        comparisons.append(aligned_comp_rec)

        # ------------------------------------------------------------------
        # 3. Depth-2 scalability probe (baseline seeds, 1 rep probe then 5 reps if fast)
        # ------------------------------------------------------------------
        d2_tag = f"{ds_key}_d2_s5"
        print(f"=== Probing {d2_tag} (depth=2, timeout={TIMEOUT_SECONDS}s) ===", flush=True)
        w_d2_cmd = [
            str(WARMR_DIR / "scripts/run-warmr.sh"),
            "--dataset", str(ds["facts"]),
            "--keys", str(ds["keys"]),
            "--bias", str(ds["bias"]),
            "--min-support", "5",
            "--max-length", "2",
            "--dataset-id", d2_tag,
        ]
        w_d2_probe = run_suite_reps(
            d2_tag,
            "WARMR",
            w_d2_cmd,
            vp.parse_warmr_output,
            reps=1,
            timeout_s=TIMEOUT_SECONDS,
            env_overrides={"MORK_BIN": str(MAIN_MORK_BIN)},
        )
        pm_d2_runner = runners_dir / f"pm_{d2_tag}.metta"
        pm_d2_cmd = riv.build_pm_standalone_runner(pm_d2_runner, ds["facts"], baseline_seeds, 5, 2)
        pm_d2_probe = run_suite_reps(
            d2_tag,
            "Pattern-miner-mm2",
            pm_d2_cmd,
            vp.parse_pattern_miner_output,
            reps=1,
            timeout_s=TIMEOUT_SECONDS,
        )

        # If both probes finished within 15s each, run full 5 reps; otherwise keep the 1-rep probe result honestly
        if (
            w_d2_probe["summary"]["all_complete"]
            and pm_d2_probe["summary"]["all_complete"]
            and w_d2_probe["summary"]["wall_median_ms"] < 15000
            and pm_d2_probe["summary"]["wall_median_ms"] < 15000
        ):
            print(f"=== {d2_tag} probes fast; running 5 reps ===", flush=True)
            w_d2_probe = run_suite_reps(
                d2_tag,
                "WARMR",
                w_d2_cmd,
                vp.parse_warmr_output,
                reps=REPETITIONS,
                timeout_s=TIMEOUT_SECONDS,
                env_overrides={"MORK_BIN": str(MAIN_MORK_BIN)},
            )
            pm_d2_probe = run_suite_reps(
                d2_tag,
                "Pattern-miner-mm2",
                pm_d2_cmd,
                vp.parse_pattern_miner_output,
                reps=REPETITIONS,
                timeout_s=TIMEOUT_SECONDS,
            )

        w_d2_probe["summary"].update({
            "dataset": ds["facts"].name,
            "dataset_label": ds["name"],
            "facts_count": ds["facts_count"],
            "min_support": 5,
            "max_depth": 2,
            "mode": "depth2_probe",
            "cmd": w_d2_probe["cmd"],
        })
        pm_d2_probe["summary"].update({
            "dataset": ds["facts"].name,
            "dataset_label": ds["name"],
            "facts_count": ds["facts_count"],
            "min_support": 5,
            "max_depth": 2,
            "mode": "depth2_probe",
            "seeds_count": len(baseline_seeds),
            "cmd": pm_d2_probe["cmd"],
        })
        summaries.extend([w_d2_probe["summary"], pm_d2_probe["summary"]])
        write_pattern_output_file(pat_out_dir / f"{d2_tag}_warmr_patterns.txt", w_d2_probe["parsed_rep1"])
        write_pattern_output_file(pat_out_dir / f"{d2_tag}_pm_patterns.txt", pm_d2_probe["parsed_rep1"])

        both_ok = w_d2_probe["summary"]["all_complete"] and pm_d2_probe["summary"]["all_complete"]
        if both_ok:
            # For d=2 on large/very_large, check pattern comparison directly (and skip heavy Python d=2 valuation enumeration if huge, or run with fast check)
            comp_d2 = vp.compare_pattern_sets(
                w_d2_probe["parsed_rep1"],
                pm_d2_probe["parsed_rep1"],
                facts=None,
                warmr_keys=None,
                min_support=5,
            )
        else:
            comp_d2 = {
                "comparison_classification": "NOT COMPARABLE",
                "warmr_raw_count": len(w_d2_probe["parsed_rep1"]),
                "pm_raw_count": len(pm_d2_probe["parsed_rep1"]),
                "warmr_unique_count": len({p.canonical_str for p in w_d2_probe["parsed_rep1"]}),
                "pm_unique_count": len({p.canonical_str for p in pm_d2_probe["parsed_rep1"]}),
                "exact_common_count": None,
                "warmr_only_count": None,
                "pm_only_count": None,
                "jaccard_similarity": None,
                "reason": "One or both systems timed out or failed at depth=2",
            }
        d2_comp_rec = {
            "tag": d2_tag,
            "dataset": ds["name"],
            "facts_count": ds["facts_count"],
            "max_depth": 2,
            "min_support": 5,
            "mode": "depth2_probe",
            "warmr_summary": w_d2_probe["summary"],
            "pm_summary": pm_d2_probe["summary"],
            "comparison": comp_d2,
        }
        (comp_dir / f"{d2_tag}.json").write_text(json.dumps(d2_comp_rec, indent=2), encoding="utf-8")
        comparisons.append(d2_comp_rec)

    # Save extended summary JSON & CSV
    (EXT_DIR / "extended_runs_summary.json").write_text(json.dumps(summaries, indent=2), encoding="utf-8")
    csv_fields = [
        "system", "tag", "mode", "dataset", "facts_count", "max_depth", "min_support",
        "reps", "all_succeeded", "all_complete", "any_timed_out",
        "raw_patterns_count", "unique_canonical_count", "deterministic_across_reps",
        "wall_median_ms", "wall_min_ms", "wall_max_ms",
        "cpu_median_s", "cpu_min_s", "cpu_max_s",
        "rss_median_kb", "rss_min_kb", "rss_max_kb",
    ]
    with open(EXT_DIR / "extended_runs_summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        for row in summaries:
            writer.writerow({k: row.get(k) for k in csv_fields})

    (comp_dir / "extended_comparisons_summary.json").write_text(json.dumps(comparisons, indent=2), encoding="utf-8")

    # Build unified comparison table across all existing (results/independent-validation) + extended configs
    prev_comps = json.load(open(BENCH_DIR / "results/independent-validation/pattern_comparisons/all_comparisons_summary.json"))
    unified: List[Dict[str, Any]] = []
    for c in prev_comps:
        s = c["single_run_main_comparison"]
        unified.append({
            "tag": c["tag"],
            "scope": "existing_single_run",
            "warmr_unique": s["warmr_unique_count"],
            "pm_unique": s["pm_unique_count"],
            "pm_raw": s["pm_raw_count"],
            "common": s["exact_common_count"],
            "warmr_only": s["warmr_only_count"],
            "pm_only": s["pm_only_count"],
            "jaccard": s["jaccard_similarity"],
            "classification": vp.classify_pattern_comparison(
                s["warmr_unique_count"], s["pm_unique_count"], s["exact_common_count"], s["warmr_only_count"], s["pm_only_count"]
            ),
        })
        if "cumulative_depth_main_comparison" in c:
            cc = c["cumulative_depth_main_comparison"]["comparison"]
            unified.append({
                "tag": c["tag"],
                "scope": "existing_cumulative",
                "warmr_unique": cc["warmr_unique_count"],
                "pm_unique": cc["pm_unique_count"],
                "pm_raw": cc["pm_raw_count"],
                "common": cc["exact_common_count"],
                "warmr_only": cc["warmr_only_count"],
                "pm_only": cc["pm_only_count"],
                "jaccard": cc["jaccard_similarity"],
                "classification": vp.classify_pattern_comparison(
                    cc["warmr_unique_count"], cc["pm_unique_count"], cc["exact_common_count"], cc["warmr_only_count"], cc["pm_only_count"]
                ),
            })
    for c in comparisons:
        comp = c["comparison"]
        unified.append({
            "tag": c["tag"],
            "scope": c["mode"],
            "warmr_unique": comp["warmr_unique_count"],
            "pm_unique": comp["pm_unique_count"],
            "pm_raw": comp["pm_raw_count"],
            "common": comp["exact_common_count"],
            "warmr_only": comp["warmr_only_count"],
            "pm_only": comp["pm_only_count"],
            "jaccard": comp["jaccard_similarity"],
            "classification": comp["comparison_classification"],
        })
    (EXT_DIR / "unified_pattern_comparison.json").write_text(json.dumps(unified, indent=2), encoding="utf-8")
    with open(EXT_DIR / "unified_pattern_comparison.csv", "w", newline="", encoding="utf-8") as f:
        u_fields = ["tag", "scope", "warmr_unique", "pm_unique", "pm_raw", "common", "warmr_only", "pm_only", "jaccard", "classification"]
        writer = csv.DictWriter(f, fieldnames=u_fields)
        writer.writeheader()
        for row in unified:
            writer.writerow(row)

    print("Extended validation completed!", flush=True)


if __name__ == "__main__":
    main()

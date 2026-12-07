#!/usr/bin/env python3
"""
scripts/run_benchmark_suite.py

Unified, reproducible benchmark runner for WARMR vs Pattern-miner-mm2.
- Evaluates every dataset in benchmark_config.DATASETS at depths 1..4.
- Executes both Baseline and Aligned modes (omitting redundant Aligned runs
  where baseline seeds already match full WARMR bias, recorded explicitly as
  Not applicable).
- Runs 8 independent repetitions per feasible configuration.
- Records complete per-run JSON, stdout, stderr, wall-clock time, CPU time,
  peak RSS, candidate counts, raw/unique pattern counts, and run status.
- Separates measurement from post-hoc validation (see analyze_and_report.py).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark_config as cfg
import validate_patterns as vp


def sha256_file(path: Path) -> Optional[str]:
    if not path.exists():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def git_info(repo: Path) -> Dict[str, Any]:
    if not repo.exists():
        return {"path": str(repo), "error": "missing"}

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


def collect_environment() -> Dict[str, Any]:
    def cmd_out(cmd: List[str]) -> str:
        res = subprocess.run(cmd, capture_output=True, text=True)
        return res.stdout.strip()

    repos = {
        "benchmark": git_info(cfg.BENCH_DIR),
        "warmr_experiment": git_info(cfg.WARMR_DIR),
        "pattern_miner_mm2": git_info(cfg.PM_DIR),
        "mork": git_info(Path("/home/hope/Projects/MORK")),
        "pathmap": git_info(Path("/home/hope/Projects/PathMap")),
        "mm2_helper": git_info(Path("/home/hope/Projects/MM2-Helper")),
        "mm2_stdlib": git_info(Path("/home/hope/Projects/mm2-stdlib")),
    }
    return {
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "uname": cmd_out(["uname", "-a"]),
        "lscpu": cmd_out(["lscpu"]),
        "free_h": cmd_out(["free", "-h"]),
        "python_version": sys.version,
        "swipl_version": cmd_out(["swipl", "--version"]),
        "mork_bin": str(cfg.MORK_BIN),
        "mork_resolved": str(cfg.MORK_BIN.resolve()) if cfg.MORK_BIN.exists() else None,
        "mork_sha256": sha256_file(cfg.MORK_BIN.resolve()) if cfg.MORK_BIN.exists() else None,
        "timer_resolution_note": "Wall time uses time.perf_counter() (~nanosecond); /usr/bin/time -v reports CPU time at 0.01s resolution and peak RSS in KiB (1 MiB = 1024 KiB).",
        "repos": repos,
    }


def build_pm_standalone_runner(
    runner_path: Path,
    dataset_path: Path,
    seed_patterns: List[str],
    min_support: int,
    max_size: int,
    support_mode: str = "cached",
) -> List[str]:
    utils_path = cfg.PM_DIR / "src/common-utils/utils.metta"
    ce_path = cfg.PM_DIR / "src/freq/components/conjunction-expansion-triplet.metta"
    runner_path.parent.mkdir(parents=True, exist_ok=True)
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
        str(cfg.MORK_BIN),
        "run",
        str(runner_path),
        "--aux-path", str(dataset_path),
        "--aux-path", str(utils_path),
        "--aux-path", str(ce_path),
    ]


def build_warmr_cli_cmd(ds: cfg.DatasetSpec, depth: int, exp_id: str) -> List[str]:
    return [
        str(cfg.WARMR_DIR / "scripts/run-warmr.sh"),
        "--dataset", str(ds.facts_path),
        "--keys", str(ds.keys_path),
        "--bias", str(ds.bias_path),
        "--min-support", str(ds.min_support),
        "--max-length", str(depth),
        "--dataset-id", exp_id,
    ]


def extract_warmr_candidate_stats(ds: cfg.DatasetSpec, depth: int, exp_id: str, timeout_s: int) -> Dict[str, Any]:
    """
    Execute one direct MORK pass matching run-warmr.sh's --aux-path pipeline
    to inspect internal `(candidate ...)`, `(candidate_frequent ...)`,
    `(candidate_infrequent ...)`, and `(prune_branch ...)` counts without
    altering the timed run-warmr.sh invocations.
    """
    with tempfile.NamedTemporaryFile("w", suffix=".metta", delete=False, encoding="utf-8") as tf:
        tf.write(f"(INPUT MIN_SUPPORT {ds.min_support})\n")
        tf.write(f"(INPUT MAX_LENGTH {depth})\n")
        tf.write(f"(INPUT DATASET_ID {exp_id})\n")
        tf.write(f"(configured_limits (min_support {ds.min_support}) (max_length {depth}))\n")
        tmp_cfg = Path(tf.name)
    try:
        cmd = [
            str(cfg.MORK_BIN),
            "run",
            "--aux-path", str(cfg.WARMR_DIR / "src/language-bias.metta"),
            "--aux-path", str(cfg.WARMR_DIR / "src/canonicalize.metta"),
            "--aux-path", str(cfg.WARMR_DIR / "src/support-calc.metta"),
            "--aux-path", str(cfg.WARMR_DIR / "src/warmr.metta"),
            "--aux-path", str(cfg.WARMR_DIR / "src/pruning.metta"),
            "--aux-path", str(cfg.WARMR_DIR / "src/search-loop.metta"),
            "--aux-path", str(cfg.WARMR_DIR / "src/output.metta"),
            "--aux-path", str(ds.facts_path),
            "--aux-path", str(ds.keys_path),
            "--aux-path", str(ds.bias_path),
            str(tmp_cfg),
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout_s)
        if res.returncode != 0:
            return {"available": False, "error": f"returncode {res.returncode}"}
        cands_by_depth: Dict[int, int] = {}
        freq_count = 0
        infreq_count = 0
        prune_count = 0
        for line in res.stdout.splitlines():
            s = line.strip()
            if s.startswith("(candidate "):
                exprs = vp.parse_sexprs(s)
                if exprs and isinstance(exprs[0], list) and len(exprs[0]) >= 4:
                    c_len = int(exprs[0][2])
                    if c_len > 0:
                        cands_by_depth[c_len] = cands_by_depth.get(c_len, 0) + 1
            elif s.startswith("(candidate_frequent "):
                freq_count += 1
            elif s.startswith("(candidate_infrequent "):
                infreq_count += 1
            elif s.startswith("(prune_branch "):
                prune_count += 1
        return {
            "available": True,
            "total_candidates": sum(cands_by_depth.values()),
            "candidates_by_depth": {str(k): v for k, v in sorted(cands_by_depth.items())},
            "candidate_frequent_count": freq_count,
            "candidate_infrequent_count": infreq_count,
            "prune_branch_count": prune_count,
        }
    except subprocess.TimeoutExpired:
        return {"available": False, "error": "timeout"}
    finally:
        tmp_cfg.unlink(missing_ok=True)


def run_timed_with_timeout(
    cmd: List[str],
    timeout_s: int,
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
    wall_time_s = end_wall - start_wall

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

    cpu_time_s = (user_cpu + sys_cpu) if (user_cpu is not None and sys_cpu is not None) else None
    return {
        "cmd": cmd,
        "returncode": returncode,
        "timed_out": timed_out,
        "wall_time_s": wall_time_s,
        "wall_time_ms": wall_time_s * 1000.0,
        "user_cpu_s": user_cpu,
        "sys_cpu_s": sys_cpu,
        "cpu_time_s": cpu_time_s,
        "max_rss_kb": max_rss_kb,
        "max_rss_mib": (max_rss_kb / 1024.0) if max_rss_kb is not None else None,
        "stdout": stdout,
        "stderr": stderr,
    }


def classify_run_status(algorithm: str, res: Dict[str, Any]) -> Tuple[str, Optional[str]]:
    if res["timed_out"]:
        return "Timeout", f"Exceeded {cfg.DEFAULT_TIMEOUT_SECONDS}s wall-clock limit"
    stderr_lower = (res["stderr"] or "").lower()
    if "bad_alloc" in stderr_lower or "out of memory" in stderr_lower or "cannot allocate memory" in stderr_lower:
        return "Out of memory", "Memory allocation failure in stderr"
    if res["returncode"] != 0:
        return "Execution error", f"Non-zero exit code {res['returncode']}"
    out = res["stdout"]
    if algorithm == "WARMR":
        if "(warmr_search_status completed" not in out:
            return "Invalid output", "Missing (warmr_search_status completed ...) marker"
    else:
        if "result:" not in out or "executing " not in out:
            return "Invalid output", "Missing MORK execution summary/result marker"
    return "Completed", None


def compute_pattern_metrics(
    algorithm: str,
    stdout_text: str,
    status: str,
    warmr_cand_stats: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    if status != "Completed":
        return {
            "candidate_count": None,
            "candidates_by_depth": None,
            "raw_pattern_count": None,
            "unique_canonical_count": None,
            "duplicates_removed": None,
            "per_depth_raw_counts": None,
            "per_depth_unique_counts": None,
            "patterns": [],
        }

    if algorithm == "WARMR":
        parsed = vp.parse_warmr_output(stdout_text)
        cand_total = warmr_cand_stats.get("total_candidates") if warmr_cand_stats and warmr_cand_stats.get("available") else None
        cand_by_d = warmr_cand_stats.get("candidates_by_depth") if warmr_cand_stats and warmr_cand_stats.get("available") else None
    else:
        parsed = vp.parse_pattern_miner_output(stdout_text)
        sc_entries = vp.parse_pattern_miner_support_cache(stdout_text)
        cand_by_d_int: Dict[int, Set[str]] = {}
        for sz, cstr, _ in sc_entries:
            cand_by_d_int.setdefault(sz, set()).add(cstr)
        cand_by_d = {str(k): len(v) for k, v in sorted(cand_by_d_int.items())}
        cand_total = sum(len(v) for v in cand_by_d_int.values())

    unique_canon = {p.canonical_str for p in parsed}
    per_d_raw: Dict[int, int] = {}
    per_d_uniq: Dict[int, Set[str]] = {}
    for p in parsed:
        per_d_raw[p.size] = per_d_raw.get(p.size, 0) + 1
        per_d_uniq.setdefault(p.size, set()).add(p.canonical_str)

    return {
        "candidate_count": cand_total,
        "candidates_by_depth": cand_by_d,
        "raw_pattern_count": len(parsed),
        "unique_canonical_count": len(unique_canon),
        "duplicates_removed": len(parsed) - len(unique_canon),
        "per_depth_raw_counts": {str(k): v for k, v in sorted(per_d_raw.items())},
        "per_depth_unique_counts": {str(k): len(v) for k, v in sorted(per_d_uniq.items())},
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


def execute_experiment(
    ds: cfg.DatasetSpec,
    algorithm: str,
    mode: str,
    depth: int,
    reps: int,
    timeout_s: int,
    out_dir: Path,
    resume: bool,
) -> Dict[str, Any]:
    exp_id = cfg.make_experiment_id(ds.dataset_id, algorithm, mode, depth, ds.min_support)
    exp_dir = out_dir / "raw_runs" / exp_id
    state_file = exp_dir / "experiment_meta.json"

    if resume and state_file.exists():
        existing = json.loads(state_file.read_text(encoding="utf-8"))
        if existing.get("finalized") and existing.get("planned_reps") == reps:
            print(f"[SKIP cached] {exp_id} ({existing.get('status')})", flush=True)
            return existing

    # Handle Not applicable aligned configs (base_parent and ugly_sodaDrinker)
    if algorithm == "Pattern-miner-mm2" and mode == "aligned" and not ds.has_distinct_aligned_mode:
        exp_dir.mkdir(parents=True, exist_ok=True)
        meta = {
            "experiment_id": exp_id,
            "dataset": ds.dataset_id,
            "dataset_label": ds.label,
            "facts_count": ds.facts_count,
            "keys_count": ds.keys_count,
            "algorithm": algorithm,
            "mode": mode,
            "depth": depth,
            "min_support": ds.min_support,
            "planned_reps": reps,
            "executed_reps": 0,
            "status": "Not applicable",
            "status_reason": ds.aligned_note,
            "finalized": True,
            "rep_records": [],
        }
        state_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        print(f"[N/A] {exp_id}: {ds.aligned_note}", flush=True)
        return meta

    # Handle WARMR aligned vs baseline: WARMR only has one native bias mode;
    # aligned PM runs are paired against WARMR baseline for comparison.
    if algorithm == "WARMR" and mode == "aligned":
        exp_dir.mkdir(parents=True, exist_ok=True)
        meta = {
            "experiment_id": exp_id,
            "dataset": ds.dataset_id,
            "dataset_label": ds.label,
            "facts_count": ds.facts_count,
            "keys_count": ds.keys_count,
            "algorithm": algorithm,
            "mode": mode,
            "depth": depth,
            "min_support": ds.min_support,
            "planned_reps": reps,
            "executed_reps": 0,
            "status": "Not applicable",
            "status_reason": "WARMR runs under its full declarative bias in baseline mode; aligned Pattern-miner-mm2 is paired against that WARMR run.",
            "finalized": True,
            "rep_records": [],
        }
        state_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return meta

    exp_dir.mkdir(parents=True, exist_ok=True)

    if algorithm == "WARMR":
        cmd = build_warmr_cli_cmd(ds, depth, exp_id)
        env_overrides = {"MORK_BIN": str(cfg.MORK_BIN)}
        seeds_used = None
    else:
        if mode == "aligned":
            seeds_used = cfg.extract_aligned_seeds(ds, vp.parse_sexprs)
        else:
            seeds_used = list(ds.baseline_seeds)
        runner_path = out_dir / "runners" / f"{exp_id}.metta"
        cmd = build_pm_standalone_runner(
            runner_path,
            ds.facts_path,
            seeds_used,
            ds.min_support,
            depth,
        )
        env_overrides = None

    print(f"[RUN] {exp_id} (reps={reps}, timeout={timeout_s}s) ...", flush=True)

    warmr_cand_stats: Optional[Dict[str, Any]] = None
    rep_records: List[Dict[str, Any]] = []
    aborted_reason: Optional[str] = None

    for rep_idx in range(1, reps + 1):
        res = run_timed_with_timeout(cmd, timeout_s=timeout_s, env_overrides=env_overrides)
        status, status_reason = classify_run_status(algorithm, res)

        if rep_idx == 1 and status == "Completed" and algorithm == "WARMR":
            warmr_cand_stats = extract_warmr_candidate_stats(ds, depth, exp_id, timeout_s)
            (exp_dir / "warmr_candidate_stats.json").write_text(
                json.dumps(warmr_cand_stats, indent=2), encoding="utf-8"
            )

        pmetrics = compute_pattern_metrics(algorithm, res["stdout"], status, warmr_cand_stats)

        stdout_rel = f"raw_runs/{exp_id}/rep_{rep_idx}.stdout"
        stderr_rel = f"raw_runs/{exp_id}/rep_{rep_idx}.stderr"
        json_rel = f"raw_runs/{exp_id}/rep_{rep_idx}.json"
        (out_dir / stdout_rel).write_text(res["stdout"], encoding="utf-8")
        (out_dir / stderr_rel).write_text(res["stderr"], encoding="utf-8")

        rec: Dict[str, Any] = {
            "experiment_id": exp_id,
            "dataset": ds.dataset_id,
            "dataset_label": ds.label,
            "facts_count": ds.facts_count,
            "keys_count": ds.keys_count,
            "algorithm": algorithm,
            "mode": mode,
            "depth": depth,
            "min_support": ds.min_support,
            "rep": rep_idx,
            "status": status,
            "status_reason": status_reason,
            "returncode": res["returncode"],
            "wall_time_ms": res["wall_time_ms"],
            "wall_time_s": res["wall_time_s"],
            "user_cpu_s": res["user_cpu_s"],
            "sys_cpu_s": res["sys_cpu_s"],
            "cpu_time_s": res["cpu_time_s"],
            "max_rss_kb": res["max_rss_kb"],
            "max_rss_mib": res["max_rss_mib"],
            "candidate_count": pmetrics["candidate_count"],
            "candidates_by_depth": pmetrics["candidates_by_depth"],
            "raw_pattern_count": pmetrics["raw_pattern_count"],
            "unique_canonical_count": pmetrics["unique_canonical_count"],
            "duplicates_removed": pmetrics["duplicates_removed"],
            "per_depth_raw_counts": pmetrics["per_depth_raw_counts"],
            "per_depth_unique_counts": pmetrics["per_depth_unique_counts"],
            "stdout_ref": stdout_rel,
            "stderr_ref": stderr_rel,
            "record_ref": json_rel,
            "cmd": " ".join(cmd),
            "seeds_count": len(seeds_used) if seeds_used is not None else None,
            "patterns": pmetrics["patterns"],
        }
        (out_dir / json_rel).write_text(json.dumps(rec, indent=2), encoding="utf-8")
        rep_records.append(rec)

        print(
            f"  rep {rep_idx}/{reps}: status={status} wall={res['wall_time_ms']:.1f}ms "
            f"cpu={res['cpu_time_s']}s rss={res['max_rss_kb']}KB uniq_pats={pmetrics['unique_canonical_count']}",
            flush=True,
        )

        # If rep 1 timed out or hit OOM, record the failure honestly without wasting 7x timeout
        if status in ("Timeout", "Out of memory", "Execution error"):
            aborted_reason = f"Stopped after rep {rep_idx} failed with {status}: {status_reason}"
            break

    overall_status = rep_records[0]["status"] if len(rep_records) == 1 and aborted_reason else (
        "Completed" if all(r["status"] == "Completed" for r in rep_records) else rep_records[-1]["status"]
    )
    meta = {
        "experiment_id": exp_id,
        "dataset": ds.dataset_id,
        "dataset_label": ds.label,
        "facts_count": ds.facts_count,
        "keys_count": ds.keys_count,
        "algorithm": algorithm,
        "mode": mode,
        "depth": depth,
        "min_support": ds.min_support,
        "planned_reps": reps,
        "executed_reps": len(rep_records),
        "status": overall_status,
        "status_reason": aborted_reason or rep_records[0]["status_reason"],
        "seeds_count": len(seeds_used) if seeds_used is not None else None,
        "warmr_candidate_stats": warmr_cand_stats,
        "finalized": True,
        "rep_records": [{k: v for k, v in r.items() if k != "patterns"} for r in rep_records],
    }
    state_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="Run unified WARMR vs Pattern-miner-mm2 benchmark suite.")
    parser.add_argument("--datasets", nargs="*", default=[d.dataset_id for d in cfg.DATASETS],
                        help="Subset of dataset IDs to run.")
    parser.add_argument("--depths", nargs="*", type=int, default=cfg.DEPTHS,
                        help="Depths to run (default: 1 2 3 4).")
    parser.add_argument("--reps", type=int, default=cfg.DEFAULT_REPETITIONS,
                        help="Number of independent repetitions (default: 8).")
    parser.add_argument("--timeout", type=int, default=cfg.DEFAULT_TIMEOUT_SECONDS,
                        help="Per-run timeout in seconds (default: 60).")
    parser.add_argument("--no-resume", action="store_true",
                        help="Re-run even if finalized experiment_meta.json exists.")
    args = parser.parse_args()

    out_dir = cfg.RESULTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "runners").mkdir(parents=True, exist_ok=True)
    (out_dir / "raw_runs").mkdir(parents=True, exist_ok=True)

    env_info = collect_environment()
    (out_dir / "environment.json").write_text(json.dumps(env_info, indent=2), encoding="utf-8")

    all_meta: List[Dict[str, Any]] = []
    for ds_id in args.datasets:
        if ds_id not in cfg.DATASET_MAP:
            raise SystemExit(f"Unknown dataset_id: {ds_id}")
        ds = cfg.DATASET_MAP[ds_id]
        for depth in args.depths:
            # 1. WARMR (baseline/full bias)
            all_meta.append(
                execute_experiment(ds, "WARMR", "baseline", depth, args.reps, args.timeout, out_dir, not args.no_resume)
            )
            # 2. Pattern-miner-mm2 baseline
            all_meta.append(
                execute_experiment(ds, "Pattern-miner-mm2", "baseline", depth, args.reps, args.timeout, out_dir, not args.no_resume)
            )
            # 3. Pattern-miner-mm2 aligned (skipped as Not applicable if identical to baseline)
            all_meta.append(
                execute_experiment(ds, "Pattern-miner-mm2", "aligned", depth, args.reps, args.timeout, out_dir, not args.no_resume)
            )

    # Write combined run_records_index.json across all finalized experiments present on disk
    all_runs_flat: List[Dict[str, Any]] = []
    for exp_dir in sorted((out_dir / "raw_runs").iterdir()):
        meta_path = exp_dir / "experiment_meta.json"
        if meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            all_runs_flat.extend(meta.get("rep_records", []))
    (out_dir / "run_records.json").write_text(json.dumps(all_runs_flat, indent=2), encoding="utf-8")
    print(f"Saved {len(all_runs_flat)} per-run records to {out_dir / 'run_records.json'}", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
scripts/run_benchmark_suite.py

Long-running, resumable benchmark runner for WARMR vs Pattern-miner-mm2.
- Executes the exact per-dataset depth matrix from benchmark_config.DATASETS.
- Runs 5 independent repetitions per executable configuration in isolated
  temporary working directories.
- Unlimited execution timeout by default (timeout_s=None), allowing deep
  configurations to run until completion or a genuine resource limitation.
- Streams stdout/stderr directly to disk, polls live process-group RSS and
  host memory availability, writes periodic checkpoints/logs, preserves
  partial outputs on interruption/OOM, and supports full resumability.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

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

    lscpu_txt = cmd_out(["lscpu"])
    free_txt = cmd_out(["free", "-h"])
    cpu_model = "unknown"
    for line in lscpu_txt.splitlines():
        if line.startswith("Model name:"):
            cpu_model = line.split(":", 1)[1].strip()
            break
    mem_total = "unknown"
    for line in free_txt.splitlines():
        if line.startswith("Mem:"):
            mem_total = line.split()[1]
            break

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
        "cpu_model": cpu_model,
        "ram_total": mem_total,
        "lscpu": lscpu_txt,
        "free_h": free_txt,
        "python_version": sys.version,
        "swipl_version": cmd_out(["swipl", "--version"]),
        "mork_bin": str(cfg.MORK_BIN),
        "mork_resolved": str(cfg.MORK_BIN.resolve()) if cfg.MORK_BIN.exists() else None,
        "mork_sha256": sha256_file(cfg.MORK_BIN.resolve()) if cfg.MORK_BIN.exists() else None,
        "timer_resolution_note": "Wall time uses time.perf_counter() (~nanosecond); /usr/bin/time -v reports CPU time at 0.01s resolution and peak RSS in KiB (1 MiB = 1024 KiB).",
        "repos": repos,
    }


def write_configuration_files(out_dir: Path, reps: int, timeout_s: Optional[int], env_info: Dict[str, Any]) -> None:
    cfg_dir = out_dir / "configuration"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "environment.json").write_text(json.dumps(env_info, indent=2), encoding="utf-8")

    settings = {
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "repetitions": reps,
        "timeout_policy": "unlimited" if timeout_s is None else f"{timeout_s}s per run",
        "timeout_seconds_per_run": timeout_s,
        "warmr_dir": str(cfg.WARMR_DIR),
        "pm_dir": str(cfg.PM_DIR),
        "mork_bin": str(cfg.MORK_BIN),
        "pm_support_mode": "cached",
        "pm_module": "src/freq/components/conjunction-expansion-triplet.metta",
        "warmr_cli": "scripts/run-warmr.sh",
    }
    (cfg_dir / "benchmark_settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")

    matrix_entries: List[Dict[str, Any]] = []
    for ds, alg, mode, depth in cfg.iter_executable_configs():
        matrix_entries.append({
            "experiment_id": cfg.make_experiment_id(ds.dataset_id, alg, mode, depth, ds.min_support),
            "dataset": ds.dataset_id,
            "dataset_label": ds.label,
            "facts_path": str(ds.facts_path),
            "facts_count": ds.facts_count,
            "facts_size_bytes": ds.facts_path.stat().st_size,
            "keys_path": str(ds.keys_path),
            "keys_count": ds.keys_count,
            "bias_path": str(ds.bias_path),
            "min_support": ds.min_support,
            "algorithm": alg,
            "mode": mode,
            "depth": depth,
            "planned_reps": reps,
            "timeout_seconds": timeout_s,
            "timeout_policy": "unlimited" if timeout_s is None else f"{timeout_s}s",
        })
    (cfg_dir / "experiment_matrix.json").write_text(json.dumps(matrix_entries, indent=2), encoding="utf-8")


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


def read_meminfo_kb() -> Tuple[int, int]:
    """Return (MemAvailable_kB, SwapFree_kB) from /proc/meminfo."""
    mem_avail = 0
    swap_free = 0
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemAvailable:"):
                mem_avail = int(line.split()[1])
            elif line.startswith("SwapFree:"):
                swap_free = int(line.split()[1])
    except OSError:
        pass
    return mem_avail, swap_free


def read_pgid_rss_kb(pgid: int) -> int:
    """Sum VmRSS (kB) across all live processes belonging to process group `pgid`."""
    total_kb = 0
    try:
        for entry in Path("/proc").iterdir():
            if not entry.name.isdigit():
                continue
            try:
                stat_txt = (entry / "stat").read_text(encoding="utf-8", errors="ignore")
                rparen = stat_txt.rfind(")")
                if rparen == -1:
                    continue
                fields = stat_txt[rparen + 2:].split()
                proc_pgid = int(fields[2])
                if proc_pgid != pgid:
                    continue
                status_txt = (entry / "status").read_text(encoding="utf-8", errors="ignore")
                for line in status_txt.splitlines():
                    if line.startswith("VmRSS:"):
                        total_kb += int(line.split()[1])
                        break
            except (OSError, ValueError, IndexError):
                continue
    except OSError:
        pass
    return total_kb


def extract_warmr_candidate_stats(ds: cfg.DatasetSpec, depth: int, exp_id: str, timeout_s: Optional[int]) -> Dict[str, Any]:
    """
    Execute one direct MORK pass matching run-warmr.sh's --aux-path pipeline
    to inspect internal `(candidate ...)` counts without altering timed runs.
    """
    with tempfile.NamedTemporaryFile("w", suffix=".metta", delete=False, encoding="utf-8") as tf:
        tf.write(f"(INPUT MIN_SUPPORT {ds.min_support})\n")
        tf.write(f"(INPUT MAX_LENGTH {depth})\n")
        tf.write(f"(INPUT DATASET_ID {exp_id})\n")
        tf.write(f"(configured_limits (min_support {ds.min_support}) (max_length {depth}))\n")
        tmp_cfg = Path(tf.name)
    proc = None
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
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        stdout, _ = proc.communicate(timeout=timeout_s)
        if proc.returncode != 0:
            return {"available": False, "error": f"returncode {proc.returncode}"}
        cands_by_depth: Dict[int, int] = {}
        freq_count = 0
        infreq_count = 0
        prune_count = 0
        for line in stdout.splitlines():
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
        if proc is not None:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
        return {"available": False, "error": "timeout"}
    finally:
        tmp_cfg.unlink(missing_ok=True)


def run_supervised(
    cmd: List[str],
    run_id: str,
    stdout_path: Path,
    stderr_path: Path,
    time_v_path: Path,
    exec_log_path: Path,
    global_log_path: Path,
    checkpoint_path: Path,
    timeout_s: Optional[int],
    env_overrides: Optional[Dict[str, str]] = None,
    poll_interval_s: float = 5.0,
) -> Dict[str, Any]:
    """
    Execute `cmd` wrapped in `/usr/bin/time -v -o ...` with direct disk
    redirection, periodic live monitoring, checkpointing, and memory safety.
    """
    with tempfile.TemporaryDirectory(prefix="bench_run_") as tmp_dir:
        work_dir = Path(tmp_dir) / "work"
        work_dir.mkdir(parents=True, exist_ok=True)
        time_cmd = ["/usr/bin/time", "-v", "-o", str(time_v_path)] + cmd

        env = os.environ.copy()
        env["TMPDIR"] = str(work_dir)
        env["TMP"] = str(work_dir)
        env["TEMP"] = str(work_dir)
        if env_overrides:
            env.update(env_overrides)

        start_ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
        start_wall = time.perf_counter()
        timed_out = False
        oom_guarded = False
        oom_guard_reason: Optional[str] = None
        interrupted = False
        peak_rss_kb_observed = 0

        with open(stdout_path, "w", encoding="utf-8") as fout, open(stderr_path, "w", encoding="utf-8") as ferr:
            proc = subprocess.Popen(
                time_cmd,
                stdout=fout,
                stderr=ferr,
                cwd=str(cfg.BENCH_DIR),
                env=env,
                start_new_session=True,
            )
            pgid = os.getpgid(proc.pid)
            last_hb = 0.0

            def write_live_state(state_name: str, elapsed_s: float, cur_rss: int, mem_avail: int, swap_free: int) -> None:
                hb = (
                    f"run_id: {run_id}\n"
                    f"state: {state_name}\n"
                    f"started_utc: {start_ts}\n"
                    f"updated_utc: {datetime.datetime.now(datetime.timezone.utc).isoformat()}\n"
                    f"elapsed_s: {elapsed_s:.2f}\n"
                    f"current_rss_kb: {cur_rss}\n"
                    f"peak_rss_kb_observed: {peak_rss_kb_observed}\n"
                    f"host_mem_available_kb: {mem_avail}\n"
                    f"host_swap_free_kb: {swap_free}\n"
                    f"timeout_seconds: {timeout_s}\n"
                    f"cmd: {' '.join(cmd)}\n"
                )
                exec_log_path.write_text(hb, encoding="utf-8")
                global_log_path.write_text(hb, encoding="utf-8")
                checkpoint_path.write_text(json.dumps({
                    "run_id": run_id,
                    "state": state_name,
                    "started_utc": start_ts,
                    "updated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "elapsed_s": elapsed_s,
                    "current_rss_kb": cur_rss,
                    "peak_rss_kb_observed": peak_rss_kb_observed,
                    "host_mem_available_kb": mem_avail,
                    "host_swap_free_kb": swap_free,
                    "timeout_seconds": timeout_s,
                }, indent=2), encoding="utf-8")

            try:
                while True:
                    rc = proc.poll()
                    elapsed_s = time.perf_counter() - start_wall
                    cur_rss = read_pgid_rss_kb(pgid)
                    if cur_rss > peak_rss_kb_observed:
                        peak_rss_kb_observed = cur_rss
                    mem_avail, swap_free = read_meminfo_kb()

                    if rc is not None:
                        returncode = rc
                        break

                    if timeout_s is not None and elapsed_s >= timeout_s:
                        timed_out = True
                        try:
                            os.killpg(pgid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        returncode = proc.wait()
                        break

                    # Prevent OS-wide freeze if both physical RAM and swap are nearly exhausted
                    if cur_rss > 4_000_000 and mem_avail > 0 and mem_avail < 180_000 and swap_free < 300_000:
                        oom_guarded = True
                        oom_guard_reason = (
                            f"Host RAM+Swap near exhaustion (proc_rss={cur_rss/1024:.1f} MiB, "
                            f"MemAvailable={mem_avail/1024:.1f} MiB, SwapFree={swap_free/1024:.1f} MiB)"
                        )
                        try:
                            os.killpg(pgid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        returncode = proc.wait()
                        break

                    if elapsed_s - last_hb >= 15.0 or last_hb == 0.0:
                        write_live_state("Running", elapsed_s, cur_rss, mem_avail, swap_free)
                        last_hb = elapsed_s
                        if elapsed_s >= 30.0:
                            print(
                                f"    [heartbeat] {run_id}: elapsed={elapsed_s:.1f}s "
                                f"rss={cur_rss/1024:.1f}MiB peak={peak_rss_kb_observed/1024:.1f}MiB "
                                f"host_avail={mem_avail/1024:.0f}MiB",
                                flush=True,
                            )

                    time.sleep(poll_interval_s)
            except KeyboardInterrupt:
                interrupted = True
                try:
                    os.killpg(pgid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                returncode = proc.wait()

        end_wall = time.perf_counter()
        wall_time_s = end_wall - start_wall

    stdout = stdout_path.read_text(encoding="utf-8", errors="replace") if stdout_path.exists() else ""
    stderr = stderr_path.read_text(encoding="utf-8", errors="replace") if stderr_path.exists() else ""
    time_v_text = time_v_path.read_text(encoding="utf-8", errors="replace") if time_v_path.exists() else ""

    user_cpu = None
    sys_cpu = None
    max_rss_kb = None
    for line in time_v_text.splitlines():
        s = line.strip()
        if s.startswith("User time (seconds):"):
            user_cpu = float(s.split(":", 1)[1].strip())
        elif s.startswith("System time (seconds):"):
            sys_cpu = float(s.split(":", 1)[1].strip())
        elif s.startswith("Maximum resident set size (kbytes):"):
            max_rss_kb = int(s.split(":", 1)[1].strip())

    if max_rss_kb is None and peak_rss_kb_observed > 0:
        max_rss_kb = peak_rss_kb_observed

    cpu_time_s = (user_cpu + sys_cpu) if (user_cpu is not None and sys_cpu is not None) else None
    return {
        "cmd": cmd,
        "returncode": returncode,
        "timed_out": timed_out,
        "oom_guarded": oom_guarded,
        "oom_guard_reason": oom_guard_reason,
        "interrupted": interrupted,
        "wall_time_s": wall_time_s,
        "wall_time_ms": wall_time_s * 1000.0,
        "user_cpu_s": user_cpu,
        "sys_cpu_s": sys_cpu,
        "cpu_time_s": cpu_time_s,
        "max_rss_kb": max_rss_kb,
        "max_rss_mib": (max_rss_kb / 1024.0) if max_rss_kb is not None else None,
        "peak_rss_kb_observed": peak_rss_kb_observed,
        "stdout": stdout,
        "stderr": stderr,
        "time_v": time_v_text,
    }


def run_timed_with_timeout(
    cmd: List[str],
    timeout_s: Optional[int] = None,
    env_overrides: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Convenience wrapper around run_supervised for one-off controlled checks."""
    with tempfile.TemporaryDirectory(prefix="bench_ctrl_") as tmp_dir:
        td = Path(tmp_dir)
        return run_supervised(
            cmd=cmd,
            run_id="controlled_once",
            stdout_path=td / "stdout.txt",
            stderr_path=td / "stderr.txt",
            time_v_path=td / "time_v.txt",
            exec_log_path=td / "exec.log",
            global_log_path=td / "global.log",
            checkpoint_path=td / "chk.json",
            timeout_s=timeout_s,
            env_overrides=env_overrides,
            poll_interval_s=0.5,
        )


def classify_run_status(algorithm: str, res: Dict[str, Any], timeout_s: Optional[int]) -> Tuple[str, Optional[str]]:
    if res.get("interrupted"):
        return "Interrupted", "Run interrupted by user/signal"
    if res.get("oom_guarded"):
        return "Out of memory", res.get("oom_guard_reason") or "Host memory exhaustion guard triggered"
    if res["timed_out"]:
        return "Timeout", f"Exceeded {timeout_s}s configured safety limit"
    stderr_lower = (res["stderr"] or "").lower()
    if "bad_alloc" in stderr_lower or "out of memory" in stderr_lower or "cannot allocate memory" in stderr_lower:
        return "Out of memory", "Memory allocation failure in stderr"
    if res["returncode"] in (-9, 137):
        return "Out of memory", f"Process killed with SIGKILL (exit code {res['returncode']}, likely Linux OOM killer)"
    if res["returncode"] != 0:
        return "Failed", f"Non-zero exit code {res['returncode']}"
    out = res["stdout"]
    if algorithm == "WARMR":
        if "(warmr_search_status completed" not in out:
            return "Invalid output", "Missing (warmr_search_status completed ...) marker"
    else:
        if "result:" not in out or "executing " not in out:
            return "Invalid output", "Missing MORK execution summary/result marker"
    return "Completed", None


def extract_raw_pattern_lines(algorithm: str, stdout_text: str) -> List[str]:
    prefix = "(warmr_pattern" if algorithm == "WARMR" else "(expanded-conjunct"
    return [line.strip() for line in stdout_text.splitlines() if line.strip().startswith(prefix)]


def compute_pattern_metrics(
    algorithm: str,
    depth: int,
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
            "frequent_pattern_count": None,
            "exact_depth_raw_count": None,
            "exact_depth_unique_count": None,
            "cumulative_single_run_raw_count": None,
            "cumulative_single_run_unique_count": None,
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

    exact_raw = per_d_raw.get(depth, 0)
    exact_uniq = len(per_d_uniq.get(depth, set()))

    return {
        "candidate_count": cand_total,
        "candidates_by_depth": cand_by_d,
        "raw_pattern_count": len(parsed),
        "unique_canonical_count": len(unique_canon),
        "frequent_pattern_count": len(parsed),
        "exact_depth_raw_count": exact_raw,
        "exact_depth_unique_count": exact_uniq,
        "cumulative_single_run_raw_count": len(parsed) if algorithm == "WARMR" else None,
        "cumulative_single_run_unique_count": len(unique_canon) if algorithm == "WARMR" else None,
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
    timeout_s: Optional[int],
    out_dir: Path,
    env_info: Dict[str, Any],
    resume: bool,
    retry_timeouts: bool,
    stop_on_oom: bool,
) -> Dict[str, Any]:
    exp_id = cfg.make_experiment_id(ds.dataset_id, algorithm, mode, depth, ds.min_support)
    exp_dir = cfg.get_raw_config_dir(out_dir, ds.dataset_id, algorithm, mode, depth)
    state_file = exp_dir / "config_meta.json"
    chk_dir = out_dir / "checkpoints"
    glog_dir = out_dir / "execution_logs"
    partial_dir = out_dir / "partial_runs"
    chk_dir.mkdir(parents=True, exist_ok=True)
    glog_dir.mkdir(parents=True, exist_ok=True)
    partial_dir.mkdir(parents=True, exist_ok=True)

    existing_meta: Optional[Dict[str, Any]] = None
    if resume and state_file.exists():
        existing_meta = json.loads(state_file.read_text(encoding="utf-8"))
        st = existing_meta.get("status")
        if st == "Completed" and existing_meta.get("completed_reps") == reps:
            print(f"[SKIP completed] {exp_id} ({existing_meta.get('completed_reps')}/{reps})", flush=True)
            return existing_meta
        if st == "Timeout" and not retry_timeouts:
            print(f"[SKIP timeout] {exp_id}", flush=True)
            return existing_meta

    exp_dir.mkdir(parents=True, exist_ok=True)

    if algorithm == "WARMR":
        cmd = build_warmr_cli_cmd(ds, depth, exp_id)
        env_overrides = {"MORK_BIN": str(cfg.MORK_BIN)}
        seeds_used = None
        alg_repo = env_info["repos"]["warmr_experiment"]["path"]
        alg_commit = env_info["repos"]["warmr_experiment"]["commit"]
        bias_config = str(ds.bias_path.relative_to(cfg.BENCH_DIR))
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
        alg_repo = env_info["repos"]["pattern_miner_mm2"]["path"]
        alg_commit = env_info["repos"]["pattern_miner_mm2"]["commit"]
        bias_config = f"{len(seeds_used)} seeds ({mode})"

    timeout_label = "unlimited" if timeout_s is None else f"{timeout_s}s"
    print(f"[RUN] {exp_id} (reps={reps}, timeout={timeout_label}) ...", flush=True)

    warmr_cand_stats: Optional[Dict[str, Any]] = None
    if (exp_dir / "warmr_candidate_stats.json").exists():
        warmr_cand_stats = json.loads((exp_dir / "warmr_candidate_stats.json").read_text(encoding="utf-8"))

    rep_records: List[Dict[str, Any]] = []
    aborted_reason: Optional[str] = None
    dataset_bytes = ds.facts_path.stat().st_size

    for rep_idx in range(1, reps + 1):
        run_id = f"{exp_id}__run_{rep_idx}"
        run_dir = exp_dir / f"run_{rep_idx}"
        run_dir.mkdir(parents=True, exist_ok=True)
        meta_path = run_dir / "run_meta.json"

        # Resumability at per-run granularity
        if resume and meta_path.exists():
            prev_rec = json.loads(meta_path.read_text(encoding="utf-8"))
            if prev_rec.get("status") == "Completed":
                rep_records.append(prev_rec)
                print(f"  run {rep_idx}/{reps}: [SKIP completed] wall={prev_rec['wall_time_ms']:.1f}ms", flush=True)
                continue

        run_ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
        stdout_path = run_dir / "stdout.txt"
        stderr_path = run_dir / "stderr.txt"
        time_v_path = run_dir / "time_v.txt"
        exec_log_path = run_dir / "execution.log"
        raw_pat_path = run_dir / "raw_patterns.txt"
        canon_pat_path = run_dir / "canonical_patterns.json"
        global_log_path = glog_dir / f"{run_id}.log"
        checkpoint_path = chk_dir / f"{exp_id}.json"

        res = run_supervised(
            cmd=cmd,
            run_id=run_id,
            stdout_path=stdout_path,
            stderr_path=stderr_path,
            time_v_path=time_v_path,
            exec_log_path=exec_log_path,
            global_log_path=global_log_path,
            checkpoint_path=checkpoint_path,
            timeout_s=timeout_s,
            env_overrides=env_overrides,
        )
        status, status_reason = classify_run_status(algorithm, res, timeout_s)

        if rep_idx == 1 and status == "Completed" and algorithm == "WARMR" and warmr_cand_stats is None:
            warmr_cand_stats = extract_warmr_candidate_stats(ds, depth, exp_id, timeout_s)
            (exp_dir / "warmr_candidate_stats.json").write_text(
                json.dumps(warmr_cand_stats, indent=2), encoding="utf-8"
            )

        pmetrics = compute_pattern_metrics(algorithm, depth, res["stdout"], status, warmr_cand_stats)
        raw_lines = extract_raw_pattern_lines(algorithm, res["stdout"]) if status == "Completed" else []
        raw_pat_path.write_text("\n".join(raw_lines) + ("\n" if raw_lines else ""), encoding="utf-8")
        canon_pat_path.write_text(json.dumps(pmetrics["patterns"], indent=2), encoding="utf-8")

        exec_log = (
            f"run_id: {run_id}\n"
            f"timestamp_utc: {run_ts}\n"
            f"cmd: {' '.join(cmd)}\n"
            f"timeout_policy: {timeout_label}\n"
            f"timeout_seconds: {timeout_s}\n"
            f"status: {status}\n"
            f"status_reason: {status_reason}\n"
            f"returncode: {res['returncode']}\n"
            f"wall_time_ms: {res['wall_time_ms']:.3f}\n"
            f"cpu_time_s: {res['cpu_time_s']}\n"
            f"max_rss_kb: {res['max_rss_kb']}\n"
        )
        exec_log_path.write_text(exec_log, encoding="utf-8")
        global_log_path.write_text(exec_log, encoding="utf-8")

        if status != "Completed":
            p_snap = partial_dir / run_id
            p_snap.mkdir(parents=True, exist_ok=True)
            shutil.copy2(stdout_path, p_snap / "stdout.txt")
            shutil.copy2(stderr_path, p_snap / "stderr.txt")
            shutil.copy2(exec_log_path, p_snap / "execution.log")

        rec: Dict[str, Any] = {
            "experiment_id": exp_id,
            "run_id": run_id,
            "dataset": ds.dataset_id,
            "dataset_label": ds.label,
            "facts_path": str(ds.facts_path.relative_to(cfg.BENCH_DIR)),
            "keys_path": str(ds.keys_path.relative_to(cfg.BENCH_DIR)),
            "bias_path": str(ds.bias_path.relative_to(cfg.BENCH_DIR)),
            "dataset_size_bytes": dataset_bytes,
            "facts_count": ds.facts_count,
            "keys_count": ds.keys_count,
            "algorithm": algorithm,
            "algorithm_repo": alg_repo,
            "algorithm_commit": alg_commit,
            "mode": mode,
            "depth": depth,
            "min_support": ds.min_support,
            "bias_config": bias_config,
            "seeds_count": len(seeds_used) if seeds_used is not None else None,
            "seeds_used": seeds_used,
            "rep": rep_idx,
            "timestamp_utc": run_ts,
            "operating_environment": env_info["uname"],
            "cpu_model": env_info["cpu_model"],
            "ram_total": env_info["ram_total"],
            "timeout_policy": timeout_label,
            "timeout_seconds": timeout_s,
            "cmd": " ".join(cmd),
            "status": status,
            "status_reason": status_reason,
            "error_message": status_reason if status != "Completed" else None,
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
            "frequent_pattern_count": pmetrics["frequent_pattern_count"],
            "exact_depth_raw_count": pmetrics["exact_depth_raw_count"],
            "exact_depth_unique_count": pmetrics["exact_depth_unique_count"],
            "cumulative_single_run_raw_count": pmetrics["cumulative_single_run_raw_count"],
            "cumulative_single_run_unique_count": pmetrics["cumulative_single_run_unique_count"],
            "duplicates_removed": pmetrics["duplicates_removed"],
            "per_depth_raw_counts": pmetrics["per_depth_raw_counts"],
            "per_depth_unique_counts": pmetrics["per_depth_unique_counts"],
            "stdout_ref": str(stdout_path.relative_to(out_dir)),
            "stderr_ref": str(stderr_path.relative_to(out_dir)),
            "time_v_ref": str(time_v_path.relative_to(out_dir)),
            "execution_log_ref": str(exec_log_path.relative_to(out_dir)),
            "raw_patterns_ref": str(raw_pat_path.relative_to(out_dir)),
            "canonical_patterns_ref": str(canon_pat_path.relative_to(out_dir)),
            "record_ref": str(meta_path.relative_to(out_dir)),
        }
        meta_path.write_text(json.dumps(rec, indent=2), encoding="utf-8")
        rep_records.append(rec)

        print(
            f"  run {rep_idx}/{reps}: status={status} wall={res['wall_time_ms']:.1f}ms "
            f"cpu={res['cpu_time_s']}s rss={res['max_rss_kb']}KB uniq_pats={pmetrics['unique_canonical_count']}",
            flush=True,
        )

        # Save rolling checkpoint after each rep
        checkpoint_path.write_text(json.dumps({
            "experiment_id": exp_id,
            "last_completed_rep": rep_idx,
            "last_status": status,
            "updated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }, indent=2), encoding="utf-8")

        if status == "Interrupted":
            aborted_reason = f"Interrupted during run {rep_idx}"
            break
        if stop_on_oom and status in ("Out of memory", "Failed", "Timeout"):
            aborted_reason = f"Stopped after run {rep_idx} failed with {status}: {status_reason}"
            break

    completed_cnt = sum(1 for r in rep_records if r["status"] == "Completed")
    if completed_cnt == reps:
        overall_status = "Completed"
    elif completed_cnt > 0:
        overall_status = "Partial"
    else:
        overall_status = rep_records[-1]["status"]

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
        "completed_reps": completed_cnt,
        "timeout_policy": timeout_label,
        "timeout_seconds": timeout_s,
        "status": overall_status,
        "status_reason": aborted_reason or rep_records[-1]["status_reason"],
        "seeds_count": len(seeds_used) if seeds_used is not None else None,
        "warmr_candidate_stats": warmr_cand_stats,
        "finalized": overall_status != "Interrupted",
        "rep_records": rep_records,
    }
    state_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="Run long-running, resumable WARMR vs Pattern-miner-mm2 benchmark suite.")
    parser.add_argument("--datasets", nargs="*", default=[d.dataset_id for d in cfg.DATASETS],
                        help="Subset of dataset IDs to run.")
    parser.add_argument("--depths", nargs="*", type=int, default=None,
                        help="Optional depth override (defaults to per-dataset matrix depths).")
    parser.add_argument("--experiments", nargs="*", default=None,
                        help="Optional explicit list of experiment IDs to execute in order.")
    parser.add_argument("--reps", type=int, default=cfg.DEFAULT_REPETITIONS,
                        help="Number of independent repetitions (default: 5).")
    parser.add_argument("--timeout", type=int, default=0,
                        help="Optional per-run safety timeout in seconds (0 = unlimited, default).")
    parser.add_argument("--no-resume", action="store_true",
                        help="Re-run even if finalized Completed config_meta.json exists.")
    parser.add_argument("--no-retry-timeouts", action="store_true",
                        help="Skip configs previously marked Timeout.")
    parser.add_argument("--continue-on-oom", action="store_true",
                        help="Continue remaining reps even if a run hits Out of memory or Failed.")
    args = parser.parse_args()

    timeout_s: Optional[int] = None if args.timeout <= 0 else args.timeout
    out_dir = cfg.RESULTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("runners", "raw_runs", "execution_logs", "checkpoints", "partial_runs", "summary"):
        (out_dir / sub).mkdir(parents=True, exist_ok=True)

    env_info = collect_environment()
    write_configuration_files(out_dir, args.reps, timeout_s, env_info)

    # Build ordered worklist
    all_configs = cfg.iter_executable_configs()
    if args.experiments:
        by_eid = {cfg.make_experiment_id(ds.dataset_id, alg, mode, d, ds.min_support): (ds, alg, mode, d)
                  for ds, alg, mode, d in all_configs}
        worklist = []
        for eid in args.experiments:
            if eid not in by_eid:
                raise SystemExit(f"Unknown experiment_id: {eid}")
            worklist.append(by_eid[eid])
    else:
        ds_set = set(args.datasets)
        worklist = []
        for ds, alg, mode, d in all_configs:
            if ds.dataset_id not in ds_set:
                continue
            if args.depths is not None and d not in args.depths:
                continue
            worklist.append((ds, alg, mode, d))

    for ds, alg, mode, depth in worklist:
        execute_experiment(
            ds=ds,
            algorithm=alg,
            mode=mode,
            depth=depth,
            reps=args.reps,
            timeout_s=timeout_s,
            out_dir=out_dir,
            env_info=env_info,
            resume=not args.no_resume,
            retry_timeouts=not args.no_retry_timeouts,
            stop_on_oom=not args.continue_on_oom,
        )

    all_runs_flat: List[Dict[str, Any]] = []
    for ds, alg, mode, depth in cfg.iter_executable_configs():
        cdir = cfg.get_raw_config_dir(out_dir, ds.dataset_id, alg, mode, depth)
        mpath = cdir / "config_meta.json"
        if mpath.exists():
            meta = json.loads(mpath.read_text(encoding="utf-8"))
            all_runs_flat.extend(meta.get("rep_records", []))

    (out_dir / "summary" / "run_summary.json").write_text(json.dumps(all_runs_flat, indent=2), encoding="utf-8")
    print(f"Saved {len(all_runs_flat)} per-run records to {out_dir / 'summary' / 'run_summary.json'}", flush=True)


if __name__ == "__main__":
    main()

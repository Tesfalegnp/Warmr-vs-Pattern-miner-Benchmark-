#!/usr/bin/env python3
"""
scripts/run_full_pipeline_experiments.py

Executes:
  1. Track B: Full end-to-end native Pattern-miner-mm2 (`src/miner/pattern-miner.metta`)
     across SURP-MODE = none | isurp | isurp-old | jsd, paired with independent
     Native WARMR (`scripts/run-warmr.sh` --compat none) runs under shared datasets,
     with 5 independent repetitions, /usr/bin/time -v telemetry, and resumable manifests.
  2. Track C (Phase 7): Level-by-level candidate generation, unique candidates,
     evaluated candidates, accepted patterns, pruned candidates, and partition counts.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark_config as cfg
import exp_common as ec
import validate_patterns as vp


# Paired Track B matrix: (dataset_id, min_support, depth, surp_modes)
TRACK_B_SPECS: List[Tuple[str, int, int, List[str]]] = [
    ("parent", 1, 1, ["none"]),
    ("parent", 1, 2, ["none", "isurp", "isurp-old", "jsd"]),
    ("ugly_soda_drinker", 5, 1, ["none"]),
    ("ugly_soda_drinker", 5, 2, ["none", "isurp", "jsd"]),
    ("ugly_soda_drinker", 5, 3, ["none", "isurp", "isurp-old", "jsd"]),
    ("ugly_soda_drinker", 2, 1, ["none"]),
    ("ugly_soda_drinker", 2, 2, ["none", "isurp", "jsd"]),
    ("ugly_soda_drinker", 2, 3, ["none"]),
    ("small", 2, 1, ["none"]),
    ("small", 2, 2, ["none", "isurp", "jsd"]),
    ("small", 2, 3, ["none"]),
    ("medium", 5, 1, ["none"]),
]


def host_metadata() -> Dict[str, Any]:
    def out(cmd: List[str]) -> str:
        r = subprocess.run(cmd, capture_output=True, text=True)
        return r.stdout.strip()
    lscpu_txt = out(["lscpu"])
    cpu_model = "unknown"
    for line in lscpu_txt.splitlines():
        if line.startswith("Model name:"):
            cpu_model = line.split(":", 1)[1].strip()
            break
    return {
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "uname": out(["uname", "-a"]),
        "cpu_model": cpu_model,
        "free_h": out(["free", "-h"]),
        "mork_bin": str(cfg.MORK_BIN),
        "mork_sha256": ec.sha256_file(cfg.MORK_BIN.resolve()) if cfg.MORK_BIN.exists() else None,
    }


def run_warmr_track_b(reps: int, resume: bool = True) -> List[Dict[str, Any]]:
    seen_pairs: List[Tuple[str, int, int]] = sorted({(d, s, dep) for d, s, dep, _ in TRACK_B_SPECS})
    results: List[Dict[str, Any]] = []
    env_info = host_metadata()

    for ds_id, min_supp, depth in seen_pairs:
        ds = cfg.DATASET_MAP[ds_id]
        exp_id = f"trackB__{ds_id}__warmr__native__d{depth}_s{min_supp}"
        exp_root = ec.EXP_RAW_WARMR_DIR / exp_id
        meta_path = exp_root / "config_meta.json"
        if resume and meta_path.exists():
            existing = json.loads(meta_path.read_text(encoding="utf-8"))
            if existing.get("completed_reps") == reps and len(existing.get("rep_records", [])) == reps:
                print(f"[SKIP WARMR] {exp_id} already completed ({reps}/{reps})", flush=True)
                results.append(existing)
                continue

        exp_root.mkdir(parents=True, exist_ok=True)
        cmd = [
            str(cfg.WARMR_DIR / "scripts/run-warmr.sh"),
            "--dataset", str(ds.facts_path),
            "--keys", str(ds.keys_path),
            "--bias", str(ds.bias_path),
            "--min-support", str(min_supp),
            "--max-length", str(depth),
            "--dataset-id", exp_id,
        ]
        rep_records: List[Dict[str, Any]] = []
        for rep in range(1, reps + 1):
            rdir = exp_root / f"run_{rep}"
            log_dir = ec.EXP_LOGS_WARMR_DIR / exp_id / f"run_{rep}"
            stdout_p = rdir / "stdout.txt"
            stderr_p = log_dir / "stderr.txt"
            time_p = log_dir / "time_v.txt"
            t_start = datetime.datetime.now(datetime.timezone.utc).isoformat()
            res = ec.run_timed_command(
                cmd, stdout_p, stderr_p, time_p, timeout_s=120,
                env_overrides={"MORK_BIN": str(cfg.MORK_BIN)}
            )
            t_end = datetime.datetime.now(datetime.timezone.utc).isoformat()
            parsed = vp.parse_warmr_output(stdout_p.read_text(encoding="utf-8", errors="replace")) if res["status"] == "Completed" else []
            uniq = len({p.canonical_str for p in parsed})
            rec = {
                "experiment_id": exp_id,
                "track": "TrackB_FullPipeline",
                "algorithm": "WARMR",
                "mode": "native",
                "surp_mode": "none",
                "dataset": ds_id,
                "facts_path": str(ds.facts_path),
                "facts_sha256": ec.sha256_file(ds.facts_path),
                "keys_sha256": ec.sha256_file(ds.keys_path),
                "bias_sha256": ec.sha256_file(ds.bias_path),
                "min_support": min_supp,
                "depth": depth,
                "rep": rep,
                "start_utc": t_start,
                "end_utc": t_end,
                "cmd": " ".join(cmd),
                "raw_pattern_count": len(parsed),
                "unique_canonical_count": uniq,
                "stdout_ref": str(stdout_p.relative_to(ec.EXP_DIR)),
                "stderr_ref": str(stderr_p.relative_to(ec.EXP_DIR)),
                "time_v_ref": str(time_p.relative_to(ec.EXP_DIR)),
                **res,
            }
            (rdir / "run_meta.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
            rep_records.append(rec)

        comp_cnt = sum(1 for r in rep_records if r["status"] == "Completed")
        cfg_meta = {
            "experiment_id": exp_id,
            "track": "TrackB_FullPipeline",
            "algorithm": "WARMR",
            "mode": "native",
            "surp_mode": "none",
            "dataset": ds_id,
            "min_support": min_supp,
            "depth": depth,
            "planned_reps": reps,
            "completed_reps": comp_cnt,
            "environment": env_info,
            "rep_records": rep_records,
        }
        meta_path.write_text(json.dumps(cfg_meta, indent=2), encoding="utf-8")
        print(f"[DONE WARMR] {exp_id}: {comp_cnt}/{reps} completed, patterns={rep_records[0]['unique_canonical_count']}", flush=True)
        results.append(cfg_meta)
    return results


def run_pm_track_b(reps: int, resume: bool = True) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    env_info = host_metadata()

    for ds_id, min_supp, depth, surp_modes in TRACK_B_SPECS:
        ds = cfg.DATASET_MAP[ds_id]
        roots = ec.get_pm_root_patterns(ds)
        for surp_mode in surp_modes:
            exp_id = f"trackB__{ds_id}__pm_full__{surp_mode}__d{depth}_s{min_supp}"
            exp_root = ec.EXP_RAW_PM_DIR / exp_id
            meta_path = exp_root / "config_meta.json"
            if resume and meta_path.exists():
                existing = json.loads(meta_path.read_text(encoding="utf-8"))
                if existing.get("completed_reps") == reps and len(existing.get("rep_records", [])) == reps:
                    print(f"[SKIP PM-FULL] {exp_id} already completed ({reps}/{reps})", flush=True)
                    results.append(existing)
                    continue

            exp_root.mkdir(parents=True, exist_ok=True)
            runner_path = ec.EXP_CONFIGS_DIR / f"{exp_id}.metta"
            cmd = ec.build_pm_full_runner(
                runner_path=runner_path,
                dataset_path=ds.facts_path,
                root_patterns=roots,
                min_support=min_supp,
                max_size=depth,
                db_size=ds.facts_count,
                surp_mode=surp_mode,
                support_mode="cached",
                normalization="TRUE",
                steps=500000,
            )
            rep_records: List[Dict[str, Any]] = []
            for rep in range(1, reps + 1):
                rdir = exp_root / f"run_{rep}"
                log_dir = ec.EXP_LOGS_PM_DIR / exp_id / f"run_{rep}"
                stdout_p = rdir / "stdout.txt"
                stderr_p = log_dir / "stderr.txt"
                time_p = log_dir / "time_v.txt"
                t_start = datetime.datetime.now(datetime.timezone.utc).isoformat()
                res = ec.run_timed_command(cmd, stdout_p, stderr_p, time_p, timeout_s=120)
                t_end = datetime.datetime.now(datetime.timezone.utc).isoformat()
                parsed = ec.parse_full_pm_output(stdout_p.read_text(encoding="utf-8", errors="replace"), surp_mode) if res["status"] == "Completed" else []
                uniq = len({p.canonical_str for p in parsed})
                rec = {
                    "experiment_id": exp_id,
                    "track": "TrackB_FullPipeline",
                    "algorithm": "Pattern-miner-mm2",
                    "mode": "full_pipeline",
                    "surp_mode": surp_mode,
                    "dataset": ds_id,
                    "facts_path": str(ds.facts_path),
                    "facts_sha256": ec.sha256_file(ds.facts_path),
                    "runner_path": str(runner_path),
                    "db_size": ds.facts_count,
                    "min_support": min_supp,
                    "depth": depth,
                    "roots": roots,
                    "rep": rep,
                    "start_utc": t_start,
                    "end_utc": t_end,
                    "cmd": " ".join(cmd),
                    "raw_pattern_count": len(parsed),
                    "unique_canonical_count": uniq,
                    "stdout_ref": str(stdout_p.relative_to(ec.EXP_DIR)),
                    "stderr_ref": str(stderr_p.relative_to(ec.EXP_DIR)),
                    "time_v_ref": str(time_p.relative_to(ec.EXP_DIR)),
                    **res,
                }
                (rdir / "run_meta.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
                rep_records.append(rec)

            comp_cnt = sum(1 for r in rep_records if r["status"] == "Completed")
            cfg_meta = {
                "experiment_id": exp_id,
                "track": "TrackB_FullPipeline",
                "algorithm": "Pattern-miner-mm2",
                "mode": "full_pipeline",
                "surp_mode": surp_mode,
                "dataset": ds_id,
                "min_support": min_supp,
                "depth": depth,
                "db_size": ds.facts_count,
                "planned_reps": reps,
                "completed_reps": comp_cnt,
                "environment": env_info,
                "rep_records": rep_records,
            }
            meta_path.write_text(json.dumps(cfg_meta, indent=2), encoding="utf-8")
            print(f"[DONE PM-FULL] {exp_id}: {comp_cnt}/{reps} completed, raw={rep_records[0]['raw_pattern_count']}, uniq={rep_records[0]['unique_canonical_count']}", flush=True)
            results.append(cfg_meta)
    return results


def extract_warmr_level_stats(ds: cfg.DatasetSpec, min_supp: int, max_len: int) -> Dict[int, Dict[str, int]]:
    """Run native WARMR MORK pipeline and count candidates, unique, frequent, pruned per level."""
    with tempfile.NamedTemporaryFile("w", suffix=".metta", delete=False, encoding="utf-8") as tf:
        tf.write(f"(INPUT MIN_SUPPORT {min_supp})\n")
        tf.write(f"(INPUT MAX_LENGTH {max_len})\n")
        tf.write(f"(INPUT DATASET_ID level_probe_{ds.dataset_id})\n")
        tf.write(f"(configured_limits (min_support {min_supp}) (max_length {max_len}))\n")
        tmp_cfg = Path(tf.name)
    try:
        cmd = [
            str(cfg.MORK_BIN), "run",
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
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        cand_id_level: Dict[str, int] = {}
        cand_id_canon: Dict[str, str] = {}
        freq_cids: set[str] = set()
        infreq_cids: set[str] = set()
        pruned_cids: set[str] = set()
        pool_by_level: Dict[int, set[str]] = {}
        raw_cands_by_level: Counter[int] = Counter()

        for line in res.stdout.splitlines():
            s = line.strip()
            if s.startswith("(candidate "):
                exprs = vp.parse_sexprs(s)
                if exprs and isinstance(exprs[0], list) and len(exprs[0]) >= 4:
                    rec = exprs[0]
                    cid = vp.sexpr_to_str(rec[1])
                    lvl = int(rec[2])
                    if lvl >= 1:
                        cand_id_level[cid] = lvl
                        raw_cands_by_level[lvl] += 1
                        body = rec[3] if isinstance(rec[3], list) else [rec[3]]
                        cand_id_canon[cid] = vp.canonicalize_conjunction(body)["canonical_str"]
            elif s.startswith("(candidate_pool "):
                exprs = vp.parse_sexprs(s)
                if exprs and isinstance(exprs[0], list) and len(exprs[0]) == 3:
                    lvl = int(exprs[0][1])
                    body = exprs[0][2] if isinstance(exprs[0][2], list) else [exprs[0][2]]
                    pool_by_level.setdefault(lvl, set()).add(vp.canonicalize_conjunction(body)["canonical_str"])
            elif s.startswith("(candidate_frequent "):
                exprs = vp.parse_sexprs(s)
                if exprs and isinstance(exprs[0], list) and len(exprs[0]) >= 2:
                    freq_cids.add(vp.sexpr_to_str(exprs[0][1]))
            elif s.startswith("(candidate_infrequent "):
                exprs = vp.parse_sexprs(s)
                if exprs and isinstance(exprs[0], list) and len(exprs[0]) >= 2:
                    infreq_cids.add(vp.sexpr_to_str(exprs[0][1]))
            elif s.startswith("(prune_branch "):
                exprs = vp.parse_sexprs(s)
                if exprs and isinstance(exprs[0], list) and len(exprs[0]) >= 2:
                    pruned_cids.add(vp.sexpr_to_str(exprs[0][1]))

        per_level: Dict[int, Dict[str, int]] = {}
        for lvl in range(1, max_len + 1):
            cids_l = [cid for cid, l in cand_id_level.items() if l == lvl]
            uniq_c = {cand_id_canon[cid] for cid in cids_l if cid in cand_id_canon}
            acc_l = [cid for cid in cids_l if cid in freq_cids]
            pruned_l = [cid for cid in cids_l if cid in pruned_cids or cid in infreq_cids]
            per_level[lvl] = {
                "candidates_generated": len(cids_l),
                "unique_candidates": len(uniq_c),
                "evaluated_candidates": len(cids_l),
                "accepted_patterns": len(acc_l),
                "accepted_unique_patterns": len({cand_id_canon[cid] for cid in acc_l if cid in cand_id_canon}),
                "pruned_candidates": len(pruned_l),
                "pool_size": len(pool_by_level.get(lvl, set())),
            }
        return per_level
    finally:
        tmp_cfg.unlink(missing_ok=True)


def run_track_c_level_probes() -> List[Dict[str, Any]]:
    """
    Phase 7: Probe per-level candidate generation, unique candidates, evaluated
    candidates, accepted patterns, and pruned candidates for both algorithms.
    """
    probe_specs = [
        ("parent", 1, 2),
        ("ugly_soda_drinker", 2, 3),
        ("ugly_soda_drinker", 5, 3),
        ("small", 2, 3),
        ("medium", 5, 3),
    ]
    rows: List[Dict[str, Any]] = []
    for ds_id, min_supp, max_len in probe_specs:
        ds = cfg.DATASET_MAP[ds_id]
        w_levels = extract_warmr_level_stats(ds, min_supp, max_len)
        for lvl, st in sorted(w_levels.items()):
            rows.append({
                "dataset": ds_id,
                "dataset_label": ds.label,
                "min_support": min_supp,
                "algorithm": "WARMR",
                "mode": "native",
                "level": lvl,
                **st,
                "bell_partitions_count": 0,
            })

        # Pattern-miner-mm2 standalone (aligned seeds) level-by-level via support-cache + expanded-conjunct
        seeds = cfg.extract_aligned_seeds(ds, vp.parse_sexprs)
        with tempfile.TemporaryDirectory(prefix="pm_lvl_") as td:
            rpath = Path(td) / f"pm_lvl_{ds_id}.metta"
            utils_path = cfg.PM_DIR / "src/common-utils/utils.metta"
            ce_path = cfg.PM_DIR / "src/freq/components/conjunction-expansion-triplet.metta"
            with open(rpath, "w", encoding="utf-8") as f:
                f.write(f";; TEST-AUX {ds.facts_path}\n;; TEST-AUX {utils_path}\n;; TEST-AUX {ce_path}\n\n")
                f.write(f"(INPUT DB db)\n(INPUT MIN-SUPPORT {min_supp})\n(INPUT MAX-SIZE {max_len})\n(INPUT SUPPORT-MODE cached)\n\n")
                for sp in seeds:
                    f.write(f"(pattern 0 {sp})\n")
            cmd = [
                str(cfg.MORK_BIN), "run", str(rpath),
                "--aux-path", str(ds.facts_path),
                "--aux-path", str(utils_path),
                "--aux-path", str(ce_path),
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            cache_entries = vp.parse_pattern_miner_support_cache(res.stdout)
            # Also count raw support-cache lines per size
            raw_cache_by_size: Counter[int] = Counter()
            uniq_cache_by_size: Dict[int, set[str]] = {}
            acc_cache_by_size: Dict[int, set[str]] = {}
            pruned_cache_by_size: Dict[int, set[str]] = {}
            for sz, canon_s, supp in cache_entries:
                raw_cache_by_size[sz] += 1
                uniq_cache_by_size.setdefault(sz, set()).add(canon_s)
                if supp >= min_supp:
                    acc_cache_by_size.setdefault(sz, set()).add(canon_s)
                else:
                    pruned_cache_by_size.setdefault(sz, set()).add(canon_s)

            # Bell number minus 1 non-trivial partitions for k conjuncts: B_1-1=0, B_2-1=1, B_3-1=4, B_4-1=14, B_5-1=51
            bell_minus_1 = {1: 0, 2: 1, 3: 4, 4: 14, 5: 51}
            for lvl in range(1, max_len + 1):
                raw_c = raw_cache_by_size[lvl]
                uniq_c = len(uniq_cache_by_size.get(lvl, set()))
                acc_u = len(acc_cache_by_size.get(lvl, set()))
                pru_u = len(pruned_cache_by_size.get(lvl, set()))
                rows.append({
                    "dataset": ds_id,
                    "dataset_label": ds.label,
                    "min_support": min_supp,
                    "algorithm": "Pattern-miner-mm2",
                    "mode": "standalone_aligned" if ds.has_distinct_aligned_mode else "standalone_baseline",
                    "level": lvl,
                    "candidates_generated": raw_c,
                    "unique_candidates": uniq_c,
                    "evaluated_candidates": raw_c,
                    "accepted_patterns": sum(1 for sz, _, sp in cache_entries if sz == lvl and sp >= min_supp),
                    "accepted_unique_patterns": acc_u,
                    "pruned_candidates": sum(1 for sz, _, sp in cache_entries if sz == lvl and sp < min_supp),
                    "pool_size": uniq_c,
                    "bell_partitions_count": bell_minus_1.get(lvl, None),
                })

    out_p = ec.EXP_METRICS_DIR / "level_generation_probes.json"
    out_p.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(f"[DONE Track C] Saved {len(rows)} level-generation rows to {out_p}", flush=True)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Track B full-pipeline experiments and Track C level probes.")
    parser.add_argument("--reps", type=int, default=5)
    parser.add_argument("--no-resume", action="store_true")
    parser.add_argument("--only", choices=["all", "warmr", "pm", "levels"], default="all")
    args = parser.parse_args()

    ec.ensure_experiment_dirs()
    resume = not args.no_resume

    manifest: Dict[str, Any] = {
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "reps": args.reps,
        "warmr_configs": [],
        "pm_full_configs": [],
    }
    if args.only in ("all", "warmr"):
        manifest["warmr_configs"] = run_warmr_track_b(args.reps, resume=resume)
    if args.only in ("all", "pm"):
        manifest["pm_full_configs"] = run_pm_track_b(args.reps, resume=resume)
    if args.only in ("all", "levels"):
        run_track_c_level_probes()

    (ec.EXP_MANIFESTS_DIR / "track_b_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("Track B & C execution complete.", flush=True)


if __name__ == "__main__":
    main()

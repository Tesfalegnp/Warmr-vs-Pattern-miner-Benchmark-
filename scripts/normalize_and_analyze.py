#!/usr/bin/env python3
"""
scripts/normalize_and_analyze.py

Phase 5: Pattern output normalization into common comparison representation
         under experiments/normalized_results/.
Phase 6: Comprehensive metric comparison (discovery, performance, search-space
         efficiency, pattern quality incl. ISurp/JSD, and scalability).
Phase 7: Level-by-level candidate generation, partitions, and pruning summary.
Phase 9: Statistical analysis (mean, median, stddev, 95% CIs, effect sizes,
         Mann-Whitney U & Wilcoxon signed-rank tests with sample-size caveats).
"""

from __future__ import annotations

import csv
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark_config as cfg
import exp_common as ec
import validate_patterns as vp


def agg(vals: Sequence[float]) -> Dict[str, Optional[float]]:
    if not vals:
        return {"n": 0, "mean": None, "median": None, "stddev": None, "min": None, "max": None, "ci95_low": None, "ci95_high": None}
    n = len(vals)
    m = float(statistics.mean(vals))
    med = float(statistics.median(vals))
    sd = float(statistics.stdev(vals)) if n >= 2 else 0.0
    mn = float(min(vals))
    mx = float(max(vals))
    if n >= 2 and sd > 0:
        t_crit = float(stats.t.ppf(0.975, df=n - 1))
        half = t_crit * sd / math.sqrt(n)
        ci_lo, ci_hi = m - half, m + half
    else:
        ci_lo, ci_hi = m, m
    return {"n": n, "mean": m, "median": med, "stddev": sd, "min": mn, "max": mx, "ci95_low": ci_lo, "ci95_high": ci_hi}


def cliffs_delta(x: Sequence[float], y: Sequence[float]) -> float:
    """Compute Cliff's delta effect size in [-1, 1] (P(x > y) - P(x < y))."""
    if not x or not y:
        return 0.0
    gt = sum(1 for a in x for b in y if a > b)
    lt = sum(1 for a in x for b in y if a < b)
    return (gt - lt) / (len(x) * len(y))


def hedges_g(x: Sequence[float], y: Sequence[float]) -> Optional[float]:
    n1, n2 = len(x), len(y)
    if n1 < 2 or n2 < 2:
        return None
    s1 = statistics.stdev(x)
    s2 = statistics.stdev(y)
    sp = math.sqrt(((n1 - 1) * s1 * s1 + (n2 - 1) * s2 * s2) / (n1 + n2 - 2))
    if sp == 0:
        return 0.0
    d = (statistics.mean(x) - statistics.mean(y)) / sp
    j = 1.0 - (3.0 / (4.0 * (n1 + n2) - 9.0))
    return d * j


def _predicate_multiset_signature(canon_body: Sequence[Any]) -> Tuple[Tuple[str, ...], int]:
    preds: List[str] = []
    vids: Set[int] = set()
    for lit in canon_body:
        if isinstance(lit, list) and len(lit) >= 1:
            preds.append(str(lit[0]))
        for el in (lit if isinstance(lit, list) else [lit]):
            v = vp.is_var_term(el)
            if v is not None:
                vids.add(v)
    return tuple(sorted(preds)), len(vids)


def normalize_all_records() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    """
    Load Track A (results/final_benchmark) and Track B (experiments/raw_results)
    completed configurations, normalize every unique pattern into the Phase 5 schema,
    and build matched / PM-only / WARMR-only / uncertain_matches buckets.
    """
    ds_facts_idx: Dict[str, Tuple[List[Any], vp.FactIndex, List[Any]]] = {}
    for ds in cfg.DATASETS:
        facts = vp.load_facts_metta(str(ds.facts_path))
        idx = vp.FactIndex(facts)
        keys = vp.load_warmr_keys_metta(str(ds.keys_path))
        ds_facts_idx[ds.dataset_id] = (facts, idx, keys)

    pm_norm_records: List[Dict[str, Any]] = []
    warmr_norm_records: List[Dict[str, Any]] = []

    # 1. Track A: results/final_benchmark/raw_runs/
    track_a_metas: Dict[str, Dict[str, Any]] = {}
    for ds, alg, mode, depth in cfg.iter_executable_configs():
        eid = cfg.make_experiment_id(ds.dataset_id, alg, mode, depth, ds.min_support)
        cdir = cfg.get_raw_config_dir(cfg.RESULTS_DIR, ds.dataset_id, alg, mode, depth)
        mpath = cdir / "config_meta.json"
        if mpath.exists():
            meta = json.loads(mpath.read_text(encoding="utf-8"))
            track_a_metas[eid] = meta
            comp_reps = [r for r in meta.get("rep_records", []) if r.get("status") == "Completed"]
            if not comp_reps:
                continue
            r0 = comp_reps[0]
            mean_wall = float(statistics.mean(float(r["wall_time_ms"]) for r in comp_reps))
            stdout_txt = (cfg.RESULTS_DIR / r0["stdout_ref"]).read_text(encoding="utf-8")
            _, idx, _ = ds_facts_idx[ds.dataset_id]
            if alg == "WARMR":
                parsed = vp.parse_warmr_output(stdout_txt)
                seen_w: Dict[str, vp.ParsedPattern] = {}
                for p in parsed:
                    if p.canonical_str not in seen_w:
                        seen_w[p.canonical_str] = p
                for p in seen_w.values():
                    nv, nr = ec.count_vars_and_rels(p.canonical_body)
                    rel_sup = (p.relative_support[0] / p.relative_support[1]) if (p.relative_support and p.relative_support[1] > 0) else None
                    warmr_norm_records.append({
                        "track": "TrackA_Component",
                        "experiment_id": eid,
                        "algorithm": "WARMR",
                        "mode": mode,
                        "surp_mode": "none",
                        "dataset": ds.dataset_id,
                        "min_support": ds.min_support,
                        "pattern_id": p.pattern_id,
                        "pattern": p.canonical_str,
                        "pattern_length": p.size,
                        "num_variables": nv,
                        "num_relations": nr,
                        "support_count": p.reported_support,
                        "relative_support": rel_sup,
                        "confidence": None,
                        "interestingness": None,
                        "isurp": None,
                        "isurp_old": None,
                        "jsd": None,
                        "independent_isurp": None,
                        "mining_level": p.size,
                        "generation_depth": depth,
                        "runtime_ms": mean_wall,
                        "raw_pattern": vp.sexpr_to_str(p.raw_body),
                        "normalization_explanation": "Stripped (const ...) wrappers, ordered literals via min permutation, alpha-normalized (var 0..m).",
                        "source_ref": r0["stdout_ref"],
                    })
            else:
                parsed = vp.parse_pattern_miner_output(stdout_txt)
                seen_pm: Dict[str, vp.ParsedPattern] = {}
                for p in parsed:
                    if p.canonical_str not in seen_pm:
                        seen_pm[p.canonical_str] = p
                compute_indep = len(seen_pm) <= 300 and depth >= 2
                for p in seen_pm.values():
                    nv, nr = ec.count_vars_and_rels(p.canonical_body)
                    ind_isurp = ec.compute_independent_isurp(p.canonical_body, p.reported_support, idx, ds.facts_count) if compute_indep else None
                    pm_norm_records.append({
                        "track": "TrackA_Component",
                        "experiment_id": eid,
                        "algorithm": "Pattern-miner-mm2",
                        "mode": mode,
                        "surp_mode": "none",
                        "dataset": ds.dataset_id,
                        "min_support": ds.min_support,
                        "pattern_id": p.canonical_str,
                        "pattern": p.canonical_str,
                        "pattern_length": p.size,
                        "num_variables": nv,
                        "num_relations": nr,
                        "support_count": p.reported_support,
                        "relative_support": None,
                        "confidence": None,
                        "interestingness": None,
                        "isurp": None,
                        "isurp_old": None,
                        "jsd": None,
                        "independent_isurp": ind_isurp,
                        "mining_level": p.size,
                        "generation_depth": depth,
                        "runtime_ms": mean_wall,
                        "raw_pattern": vp.sexpr_to_str(p.raw_body),
                        "normalization_explanation": "Ordered literals via min permutation, alpha-normalized (var 0..m) to collapse pre-alpha sort duplicates.",
                        "source_ref": r0["stdout_ref"],
                    })

    # 2. Track B: experiments/raw_results/
    track_b_metas: Dict[str, Dict[str, Any]] = {}
    for sub_dir in (ec.EXP_RAW_WARMR_DIR, ec.EXP_RAW_PM_DIR):
        if not sub_dir.exists():
            continue
        for mpath in sorted(sub_dir.glob("*/config_meta.json")):
            meta = json.loads(mpath.read_text(encoding="utf-8"))
            eid = meta["experiment_id"]
            track_b_metas[eid] = meta
            comp_reps = [r for r in meta.get("rep_records", []) if r.get("status") == "Completed"]
            if not comp_reps:
                continue
            r0 = comp_reps[0]
            ds_id = meta["dataset"]
            ds = cfg.DATASET_MAP[ds_id]
            depth = int(meta["depth"])
            min_supp = int(meta["min_support"])
            mean_wall = float(statistics.mean(float(r["wall_time_ms"]) for r in comp_reps))
            stdout_txt = (ec.EXP_DIR / r0["stdout_ref"]).read_text(encoding="utf-8")

            if meta["algorithm"] == "WARMR":
                parsed = vp.parse_warmr_output(stdout_txt)
                seen_w = {}
                for p in parsed:
                    if p.canonical_str not in seen_w:
                        seen_w[p.canonical_str] = p
                for p in seen_w.values():
                    nv, nr = ec.count_vars_and_rels(p.canonical_body)
                    rel_sup = (p.relative_support[0] / p.relative_support[1]) if (p.relative_support and p.relative_support[1] > 0) else None
                    warmr_norm_records.append({
                        "track": "TrackB_FullPipeline",
                        "experiment_id": eid,
                        "algorithm": "WARMR",
                        "mode": "native",
                        "surp_mode": "none",
                        "dataset": ds_id,
                        "min_support": min_supp,
                        "pattern_id": p.pattern_id,
                        "pattern": p.canonical_str,
                        "pattern_length": p.size,
                        "num_variables": nv,
                        "num_relations": nr,
                        "support_count": p.reported_support,
                        "relative_support": rel_sup,
                        "confidence": None,
                        "interestingness": None,
                        "isurp": None,
                        "isurp_old": None,
                        "jsd": None,
                        "independent_isurp": None,
                        "mining_level": p.size,
                        "generation_depth": depth,
                        "runtime_ms": mean_wall,
                        "raw_pattern": vp.sexpr_to_str(p.raw_body),
                        "normalization_explanation": "Stripped (const ...) wrappers, ordered literals via min permutation, alpha-normalized (var 0..m).",
                        "source_ref": f"experiments/{r0['stdout_ref']}",
                    })
            else:
                surp_mode = meta["surp_mode"]
                parsed_full = ec.parse_full_pm_output(stdout_txt, surp_mode)
                seen_full: Dict[str, ec.FullPMPattern] = {}
                for p in parsed_full:
                    if p.canonical_str not in seen_full:
                        seen_full[p.canonical_str] = p
                for p in seen_full.values():
                    pm_norm_records.append({
                        "track": "TrackB_FullPipeline",
                        "experiment_id": eid,
                        "algorithm": "Pattern-miner-mm2",
                        "mode": "full_pipeline",
                        "surp_mode": surp_mode,
                        "dataset": ds_id,
                        "min_support": min_supp,
                        "pattern_id": p.canonical_str,
                        "pattern": p.canonical_str,
                        "pattern_length": p.size,
                        "num_variables": p.num_variables,
                        "num_relations": p.num_relations,
                        "support_count": p.support,
                        "relative_support": None,
                        "confidence": None,
                        "interestingness": p.score,
                        "isurp": p.score if surp_mode == "isurp" else None,
                        "isurp_old": p.score if surp_mode == "isurp-old" else None,
                        "jsd": p.score if surp_mode == "jsd" else None,
                        "independent_isurp": None,
                        "mining_level": p.size,
                        "generation_depth": depth,
                        "runtime_ms": mean_wall,
                        "raw_pattern": p.raw_line,
                        "normalization_explanation": "Converted $vars -> (var k), ordered literals via min permutation, alpha-normalized (var 0..m).",
                        "source_ref": f"experiments/{r0['stdout_ref']}",
                    })

    # Write PM and WARMR normalized pattern files
    (ec.EXP_NORM_DIR / "pattern_miner_patterns.json").write_text(json.dumps(pm_norm_records, indent=2), encoding="utf-8")
    (ec.EXP_NORM_DIR / "warmr_patterns.json").write_text(json.dumps(warmr_norm_records, indent=2), encoding="utf-8")

    # Build paired comparisons across Track A and Track B (none mode)
    matched: List[Dict[str, Any]] = []
    pm_only: List[Dict[str, Any]] = []
    warmr_only: List[Dict[str, Any]] = []
    uncertain: List[Dict[str, Any]] = []

    # Group by (track, dataset, min_support, mode, depth)
    pm_by_key: Dict[Tuple[str, str, int, str, int], Dict[str, Dict[str, Any]]] = defaultdict(dict)
    w_by_key: Dict[Tuple[str, str, int, int], Dict[str, Dict[str, Any]]] = defaultdict(dict)
    for r in pm_norm_records:
        if r["track"] == "TrackB_FullPipeline" and r["surp_mode"] != "none":
            continue
        pm_by_key[(r["track"], r["dataset"], r["min_support"], r["mode"], r["generation_depth"])][r["pattern"]] = r
    for r in warmr_norm_records:
        w_by_key[(r["track"], r["dataset"], r["min_support"], r["generation_depth"])][r["pattern"]] = r

    for (track, ds_id, min_s, mode, depth), pm_map in sorted(pm_by_key.items()):
        w_map = w_by_key.get((track, ds_id, min_s, depth), {})
        if not w_map:
            continue
        # Compare exact-depth for PM vs WARMR exact-depth, AND also cumulative for Track A
        w_exact = {pat: rec for pat, rec in w_map.items() if rec["pattern_length"] == depth}
        shared_pats = sorted(set(pm_map.keys()) & set(w_exact.keys()))
        pm_only_pats = sorted(set(pm_map.keys()) - set(w_exact.keys()))
        w_only_pats = sorted(set(w_exact.keys()) - set(pm_map.keys()))

        for pat in shared_pats:
            matched.append({
                "track": track,
                "dataset": ds_id,
                "min_support": min_s,
                "pm_mode": mode,
                "depth": depth,
                "pattern": pat,
                "pattern_length": pm_map[pat]["pattern_length"],
                "warmr_support_keys": w_exact[pat]["support_count"],
                "warmr_relative_support": w_exact[pat]["relative_support"],
                "pm_support_valuations": pm_map[pat]["support_count"],
                "support_difference_note": "WARMR counts distinct positive_example keys; PM counts complete homomorphic valuations.",
            })

        # Check uncertain matches: patterns in pm_only & w_only with same predicate multiset + var count (or k > 7 heuristic)
        w_sig_index: Dict[Tuple[Tuple[str, ...], int], List[str]] = defaultdict(list)
        for wp in w_only_pats:
            body = vp.parse_sexprs(wp)[0]
            w_sig_index[_predicate_multiset_signature(body)].append(wp)

        for ppat in pm_only_pats:
            pbody = vp.parse_sexprs(ppat)[0]
            sig = _predicate_multiset_signature(pbody)
            if ppat and pm_map[ppat]["pattern_length"] > 7:
                uncertain.append({
                    "track": track,
                    "dataset": ds_id,
                    "depth": depth,
                    "pm_pattern": ppat,
                    "reason": "Pattern length > 7 uses greedy sort instead of exhaustive k! permutation check.",
                })
            elif sig in w_sig_index:
                uncertain.append({
                    "track": track,
                    "dataset": ds_id,
                    "pm_mode": mode,
                    "depth": depth,
                    "pm_pattern": ppat,
                    "candidate_warmr_patterns": w_sig_index[sig],
                    "classification": "structurally_different_same_predicate_signature",
                    "reason": "Same predicate multiset and variable count, but distinct join topology (e.g. fan-out vs directed chain or constant slot).",
                })
            pm_only.append({
                "track": track,
                "dataset": ds_id,
                "min_support": min_s,
                "pm_mode": mode,
                "depth": depth,
                "pattern": ppat,
                "pattern_length": pm_map[ppat]["pattern_length"],
                "pm_support_valuations": pm_map[ppat]["support_count"],
            })

        for wpat in w_only_pats:
            warmr_only.append({
                "track": track,
                "dataset": ds_id,
                "min_support": min_s,
                "pm_mode": mode,
                "depth": depth,
                "pattern": wpat,
                "pattern_length": w_exact[wpat]["pattern_length"],
                "warmr_support_keys": w_exact[wpat]["support_count"],
                "warmr_relative_support": w_exact[wpat]["relative_support"],
            })

    (ec.EXP_NORM_DIR / "matched_patterns.json").write_text(json.dumps(matched, indent=2), encoding="utf-8")
    (ec.EXP_NORM_DIR / "pattern_miner_only_patterns.json").write_text(json.dumps(pm_only, indent=2), encoding="utf-8")
    (ec.EXP_NORM_DIR / "warmr_only_patterns.json").write_text(json.dumps(warmr_only, indent=2), encoding="utf-8")
    (ec.EXP_NORM_DIR / "uncertain_matches.json").write_text(json.dumps(uncertain, indent=2), encoding="utf-8")

    return pm_norm_records, warmr_norm_records, matched, {"track_a": track_a_metas, "track_b": track_b_metas}


def compute_track_b_metrics_and_quality(
    pm_norm_records: List[Dict[str, Any]],
    warmr_norm_records: List[Dict[str, Any]],
    track_b_metas: Dict[str, Dict[str, Any]],
) -> None:
    """Compute Track B performance, discovery, and ISurp/JSD quality metrics."""
    # 1. Track B configuration summary + statistical comparison
    perf_rows: List[Dict[str, Any]] = []
    for eid, meta in sorted(track_b_metas.items()):
        comp = [r for r in meta.get("rep_records", []) if r.get("status") == "Completed"]
        if not comp:
            continue
        walls = [float(r["wall_time_ms"]) for r in comp]
        cpus = [float(r["cpu_time_s"]) for r in comp if r.get("cpu_time_s") is not None]
        rss = [float(r["max_rss_mib"]) for r in comp if r.get("max_rss_mib") is not None]
        w_a = agg(walls)
        c_a = agg(cpus)
        r_a = agg(rss)
        pat_cnt = int(comp[0]["unique_canonical_count"])
        pps = (pat_cnt / (w_a["mean"] / 1000.0)) if (w_a["mean"] and w_a["mean"] > 0) else None
        cpu_util = ((c_a["mean"] / (w_a["mean"] / 1000.0)) * 100.0) if (c_a["mean"] is not None and w_a["mean"] and w_a["mean"] > 0) else None
        perf_rows.append({
            "experiment_id": eid,
            "track": "TrackB_FullPipeline",
            "dataset": meta["dataset"],
            "algorithm": meta["algorithm"],
            "mode": meta["mode"],
            "surp_mode": meta["surp_mode"],
            "depth": meta["depth"],
            "min_support": meta["min_support"],
            "completed_reps": len(comp),
            "wall_mean_ms": w_a["mean"],
            "wall_median_ms": w_a["median"],
            "wall_stddev_ms": w_a["stddev"],
            "wall_min_ms": w_a["min"],
            "wall_max_ms": w_a["max"],
            "wall_ci95_low_ms": w_a["ci95_low"],
            "wall_ci95_high_ms": w_a["ci95_high"],
            "cpu_mean_s": c_a["mean"],
            "cpu_util_pct": cpu_util,
            "rss_mean_mib": r_a["mean"],
            "rss_stddev_mib": r_a["stddev"],
            "rss_ci95_low_mib": r_a["ci95_low"],
            "rss_ci95_high_mib": r_a["ci95_high"],
            "raw_pattern_count": int(comp[0]["raw_pattern_count"]),
            "unique_pattern_count": pat_cnt,
            "patterns_per_sec": pps,
        })

    (ec.EXP_METRICS_DIR / "track_b_performance.json").write_text(json.dumps(perf_rows, indent=2), encoding="utf-8")
    if perf_rows:
        with open(ec.EXP_METRICS_DIR / "track_b_performance.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(perf_rows[0].keys()))
            w.writeheader()
            w.writerows(perf_rows)

    # 2. Track B Discovery Overlap (full_pipeline none vs WARMR)
    disc_rows: List[Dict[str, Any]] = []
    pm_groups = defaultdict(list)
    w_groups = defaultdict(list)
    for r in pm_norm_records:
        if r["track"] == "TrackB_FullPipeline" and r["surp_mode"] == "none":
            pm_groups[(r["dataset"], r["min_support"], r["generation_depth"])].append(r)
    for r in warmr_norm_records:
        if r["track"] == "TrackB_FullPipeline":
            w_groups[(r["dataset"], r["min_support"], r["generation_depth"])].append(r)

    for (ds_id, min_s, depth), pm_recs in sorted(pm_groups.items()):
        w_recs = w_groups.get((ds_id, min_s, depth), [])
        pm_set = {r["pattern"] for r in pm_recs}
        w_exact_set = {r["pattern"] for r in w_recs if r["pattern_length"] == depth}
        w_cum_set = {r["pattern"] for r in w_recs}
        for view, w_set in [("exact_depth", w_exact_set), ("cumulative_vs_pm_exact", w_cum_set)]:
            shared = len(pm_set & w_set)
            union = len(pm_set | w_set)
            jacc = (shared / union) if union > 0 else None
            overlap_pct = (100.0 * shared / len(w_set)) if len(w_set) > 0 else None
            disc_rows.append({
                "track": "TrackB_FullPipeline",
                "view": view,
                "dataset": ds_id,
                "min_support": min_s,
                "depth": depth,
                "warmr_unique": len(w_set),
                "pm_full_unique": len(pm_set),
                "shared": shared,
                "warmr_only": len(w_set - pm_set),
                "pm_only": len(pm_set - w_set),
                "union": union,
                "jaccard": jacc,
                "warmr_coverage_pct": overlap_pct,
            })

    (ec.EXP_METRICS_DIR / "track_b_discovery.json").write_text(json.dumps(disc_rows, indent=2), encoding="utf-8")
    if disc_rows:
        with open(ec.EXP_METRICS_DIR / "track_b_discovery.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(disc_rows[0].keys()))
            w.writeheader()
            w.writerows(disc_rows)

    # 3. Pattern Quality (ISurp, ISurp-old, JSD distributions & rank correlations on Track B)
    by_case_surp: Dict[Tuple[str, int, int], Dict[str, Dict[str, Dict[str, Any]]]] = defaultdict(lambda: defaultdict(dict))
    for r in pm_norm_records:
        if r["track"] == "TrackB_FullPipeline" and r["surp_mode"] in ("isurp", "isurp-old", "jsd"):
            by_case_surp[(r["dataset"], r["min_support"], r["generation_depth"])][r["surp_mode"]][r["pattern"]] = r

    quality_rows: List[Dict[str, Any]] = []
    corr_rows: List[Dict[str, Any]] = []
    for (ds_id, min_s, depth), mode_map in sorted(by_case_surp.items()):
        for smode, pat_map in sorted(mode_map.items()):
            scores = [float(rec["interestingness"]) for rec in pat_map.values() if rec["interestingness"] is not None]
            supps = [float(rec["support_count"]) for rec in pat_map.values()]
            if not scores:
                continue
            sc_a = agg(scores)
            su_a = agg(supps)
            top_item = max(pat_map.values(), key=lambda x: float(x["interestingness"]))
            low_item = min(pat_map.values(), key=lambda x: float(x["interestingness"]))
            quality_rows.append({
                "dataset": ds_id,
                "min_support": min_s,
                "depth": depth,
                "surp_mode": smode,
                "pattern_count": len(scores),
                "score_mean": sc_a["mean"],
                "score_median": sc_a["median"],
                "score_stddev": sc_a["stddev"],
                "score_min": sc_a["min"],
                "score_max": sc_a["max"],
                "support_mean": su_a["mean"],
                "support_median": su_a["median"],
                "top_pattern": top_item["pattern"],
                "top_score": top_item["interestingness"],
                "top_support": top_item["support_count"],
                "bottom_pattern": low_item["pattern"],
                "bottom_score": low_item["interestingness"],
                "bottom_support": low_item["support_count"],
            })

        # Pairwise rank correlation between isurp, isurp-old, jsd on shared patterns
        modes_avail = sorted(mode_map.keys())
        for i in range(len(modes_avail)):
            for j in range(i + 1, len(modes_avail)):
                m1, m2 = modes_avail[i], modes_avail[j]
                common_p = sorted(set(mode_map[m1].keys()) & set(mode_map[m2].keys()))
                if len(common_p) >= 3:
                    v1 = [float(mode_map[m1][p]["interestingness"]) for p in common_p]
                    v2 = [float(mode_map[m2][p]["interestingness"]) for p in common_p]
                    if len(set(v1)) > 1 and len(set(v2)) > 1:
                        rho, p_rho = stats.spearmanr(v1, v2)
                        tau, p_tau = stats.kendalltau(v1, v2)
                        corr_rows.append({
                            "dataset": ds_id,
                            "min_support": min_s,
                            "depth": depth,
                            "mode_a": m1,
                            "mode_b": m2,
                            "n_patterns": len(common_p),
                            "spearman_rho": float(rho),
                            "spearman_p": float(p_rho),
                            "kendall_tau": float(tau),
                            "kendall_p": float(p_tau),
                        })

    (ec.EXP_METRICS_DIR / "pattern_quality_metrics.json").write_text(
        json.dumps({"distributions": quality_rows, "rank_correlations": corr_rows}, indent=2), encoding="utf-8"
    )
    if quality_rows:
        with open(ec.EXP_METRICS_DIR / "pattern_quality_metrics.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(quality_rows[0].keys()))
            w.writeheader()
            w.writerows(quality_rows)
    if corr_rows:
        with open(ec.EXP_METRICS_DIR / "surprisingness_rank_correlations.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(corr_rows[0].keys()))
            w.writeheader()
            w.writerows(corr_rows)


def compute_track_a_comprehensive_and_stats() -> None:
    """
    Build unified metrics & Phase 9 statistical analysis over Track A (52 completed
    5-rep configs in results/final_benchmark/summary/configuration_summary.json)
    AND Phase 7 level-generation comparison.
    """
    cfg_sum_path = cfg.SUMMARY_DIR / "configuration_summary.json"
    comp_sum_path = cfg.SUMMARY_DIR / "comparison_summary.json"
    if not cfg_sum_path.exists():
        return

    cfg_rows = json.loads(cfg_sum_path.read_text(encoding="utf-8"))
    comp_rows = json.loads(comp_sum_path.read_text(encoding="utf-8"))

    # 1. Search-space efficiency metrics (Track A)
    sse_rows: List[Dict[str, Any]] = []
    for r in cfg_rows:
        cands = r.get("candidate_count")
        uniq_p = r.get("unique_canonical_count")
        raw_p = r.get("raw_pattern_count")
        dups = r.get("duplicates_removed")
        wall_ms = r.get("wall_mean_ms")
        cpu_s = r.get("cpu_mean_s")
        ratio = (cands / uniq_p) if (cands is not None and uniq_p and uniq_p > 0) else None
        pruned_est = (cands - raw_p) if (cands is not None and raw_p is not None and r["algorithm"] == "WARMR") else None
        pruning_pct = (100.0 * pruned_est / cands) if (pruned_est is not None and cands and cands > 0) else None
        pps = (uniq_p / (wall_ms / 1000.0)) if (uniq_p is not None and wall_ms and wall_ms > 0) else None
        cpu_util = ((cpu_s / (wall_ms / 1000.0)) * 100.0) if (cpu_s is not None and wall_ms and wall_ms > 0) else None
        sse_rows.append({
            "experiment_id": r["experiment_id"],
            "dataset": r["dataset"],
            "dataset_label": r["dataset_label"],
            "facts_count": r["facts_count"],
            "algorithm": r["algorithm"],
            "mode": r["mode"],
            "depth": r["depth"],
            "status": r["status"],
            "candidates_reported": cands,
            "candidate_metric_note": "WARMR=distinct candidate records across 1..d; PM=support-cache entries across 1..d",
            "raw_patterns": raw_p,
            "unique_patterns": uniq_p,
            "duplicate_patterns": dups,
            "candidate_to_pattern_ratio": ratio,
            "pruned_or_non_emitted": pruned_est,
            "pruning_pct": pruning_pct,
            "wall_mean_ms": wall_ms,
            "rss_mean_mib": r.get("rss_mean_mib"),
            "cpu_util_pct": cpu_util,
            "patterns_per_sec": pps,
        })

    (ec.EXP_METRICS_DIR / "search_space_efficiency.json").write_text(json.dumps(sse_rows, indent=2), encoding="utf-8")
    with open(ec.EXP_METRICS_DIR / "search_space_efficiency.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(sse_rows[0].keys()))
        w.writeheader()
        w.writerows(sse_rows)

    # 2. Phase 9 Statistical Analysis across all paired (dataset, mode, depth) with 5 completed reps
    idx_cfg = {(r["dataset"], r["algorithm"], r["mode"], int(r["depth"])): r for r in cfg_rows}
    stat_rows: List[Dict[str, Any]] = []
    for ds in cfg.DATASETS:
        modes = ["baseline", "aligned"] if ds.has_distinct_aligned_mode else ["baseline"]
        for mode in modes:
            for depth in ds.depths:
                wr = idx_cfg.get((ds.dataset_id, "WARMR", "native", depth))
                pr = idx_cfg.get((ds.dataset_id, "Pattern-miner-mm2", mode, depth))
                if not wr or not pr:
                    continue
                if wr["status"] != "Completed" or pr["status"] != "Completed":
                    continue
                w_walls = wr["wall_individual_ms"]
                p_walls = pr["wall_individual_ms"]
                w_rss = wr["rss_individual_mib"]
                p_rss = pr["rss_individual_mib"]

                wa = agg(w_walls)
                pa = agg(p_walls)
                wra = agg(w_rss)
                pra = agg(p_rss)

                # Non-parametric Mann-Whitney U (independent 5 vs 5 runs) & Cliff's delta & Hedges' g
                u_stat, p_mwu_wall = stats.mannwhitneyu(w_walls, p_walls, alternative="two-sided")
                _, p_mwu_rss = stats.mannwhitneyu(w_rss, p_rss, alternative="two-sided")
                # Also paired Wilcoxon signed-rank on rep index 1..5 (for completeness, noting runs are independent)
                try:
                    w_diff = [a - b for a, b in zip(w_walls, p_walls)]
                    _, p_wilcoxon_wall = stats.wilcoxon(w_diff) if any(d != 0 for d in w_diff) else (0.0, 1.0)
                except Exception:
                    p_wilcoxon_wall = None

                speedup = (wa["mean"] / pa["mean"]) if (wa["mean"] and pa["mean"] and pa["mean"] > 0) else None
                stat_rows.append({
                    "dataset": ds.dataset_id,
                    "dataset_label": ds.label,
                    "pm_mode": mode,
                    "depth": depth,
                    "n_warmr": len(w_walls),
                    "n_pm": len(p_walls),
                    "warmr_wall_mean_ms": wa["mean"],
                    "warmr_wall_median_ms": wa["median"],
                    "warmr_wall_stddev_ms": wa["stddev"],
                    "warmr_wall_ci95_low_ms": wa["ci95_low"],
                    "warmr_wall_ci95_high_ms": wa["ci95_high"],
                    "pm_wall_mean_ms": pa["mean"],
                    "pm_wall_median_ms": pa["median"],
                    "pm_wall_stddev_ms": pa["stddev"],
                    "pm_wall_ci95_low_ms": pa["ci95_low"],
                    "pm_wall_ci95_high_ms": pa["ci95_high"],
                    "runtime_ratio_warmr_over_pm": speedup,
                    "wall_cliffs_delta_w_vs_pm": cliffs_delta(w_walls, p_walls),
                    "wall_hedges_g_w_vs_pm": hedges_g(w_walls, p_walls),
                    "wall_mannwhitney_u": float(u_stat),
                    "wall_mannwhitney_p": float(p_mwu_wall),
                    "wall_wilcoxon_p": float(p_wilcoxon_wall) if p_wilcoxon_wall is not None else None,
                    "warmr_rss_mean_mib": wra["mean"],
                    "warmr_rss_ci95_low_mib": wra["ci95_low"],
                    "warmr_rss_ci95_high_mib": wra["ci95_high"],
                    "pm_rss_mean_mib": pra["mean"],
                    "pm_rss_ci95_low_mib": pra["ci95_low"],
                    "pm_rss_ci95_high_mib": pra["ci95_high"],
                    "rss_cliffs_delta_w_vs_pm": cliffs_delta(w_rss, p_rss),
                    "rss_hedges_g_w_vs_pm": hedges_g(w_rss, p_rss),
                    "rss_mannwhitney_p": float(p_mwu_rss),
                    "stat_note": "With n1=n2=5, minimum two-sided Mann-Whitney p-value is 2/C(10,5)=0.007937; Wilcoxon min two-sided p is 0.0625.",
                })

    (ec.EXP_METRICS_DIR / "statistical_analysis.json").write_text(json.dumps(stat_rows, indent=2), encoding="utf-8")
    with open(ec.EXP_METRICS_DIR / "statistical_analysis.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(stat_rows[0].keys()))
        w.writeheader()
        w.writerows(stat_rows)

    # 3. Copy Track A summaries & newly computed tables into experiments/tables/ and results/tables/
    for src in (cfg.SUMMARY_DIR / "configuration_summary.csv", cfg.SUMMARY_DIR / "comparison_summary.csv",
                cfg.SUMMARY_DIR / "dataset_summary.csv", cfg.SUMMARY_DIR / "depth_summary.csv"):
        if src.exists():
            txt = src.read_text(encoding="utf-8")
            (ec.EXP_TABLES_DIR / src.name).write_text(txt, encoding="utf-8")
            (ec.RESULTS_TABLES_DIR / src.name).write_text(txt, encoding="utf-8")

    for src in ec.EXP_METRICS_DIR.glob("*.csv"):
        txt = src.read_text(encoding="utf-8")
        (ec.EXP_TABLES_DIR / src.name).write_text(txt, encoding="utf-8")
        (ec.RESULTS_TABLES_DIR / src.name).write_text(txt, encoding="utf-8")

    # Convert level_generation_probes.json -> level_generation_comparison.csv/json
    lvl_p = ec.EXP_METRICS_DIR / "level_generation_probes.json"
    if lvl_p.exists():
        lvl_rows = json.loads(lvl_p.read_text(encoding="utf-8"))
        (ec.EXP_METRICS_DIR / "level_generation_comparison.json").write_text(json.dumps(lvl_rows, indent=2), encoding="utf-8")
        if lvl_rows:
            with open(ec.EXP_METRICS_DIR / "level_generation_comparison.csv", "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(lvl_rows[0].keys()))
                w.writeheader()
                w.writerows(lvl_rows)
            txt = (ec.EXP_METRICS_DIR / "level_generation_comparison.csv").read_text(encoding="utf-8")
            (ec.EXP_TABLES_DIR / "level_generation_comparison.csv").write_text(txt, encoding="utf-8")
            (ec.RESULTS_TABLES_DIR / "level_generation_comparison.csv").write_text(txt, encoding="utf-8")


def main() -> None:
    ec.ensure_experiment_dirs()
    print("[Phase 5] Normalizing Track A and Track B outputs...", flush=True)
    pm_recs, w_recs, matched, metas = normalize_all_records()
    print(f"  PM normalized records: {len(pm_recs)}, WARMR normalized records: {len(w_recs)}, Matched entries: {len(matched)}", flush=True)
    print("[Phase 6] Computing Track B discovery, performance, and ISurp/JSD quality metrics...", flush=True)
    compute_track_b_metrics_and_quality(pm_recs, w_recs, metas["track_b"])
    print("[Phase 6/7/9] Computing Track A search-space efficiency, level comparison, and statistical tests...", flush=True)
    compute_track_a_comprehensive_and_stats()
    print("Normalization & comprehensive analysis complete.", flush=True)


if __name__ == "__main__":
    main()

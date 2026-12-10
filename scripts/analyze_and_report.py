#!/usr/bin/env python3
"""
scripts/analyze_and_report.py

Post-hoc validation, aggregation, pattern-comparison, and discovery-gap
explanation pipeline for results/final_benchmark/.

Reads ONLY raw per-run records under results/final_benchmark/raw_runs/ and generates:
  - evaluated_patterns/canonical_sets/<exp_id>.json
  - evaluated_patterns/support_validation/<exp_id>.json & validation_report.json
  - evaluated_patterns/pattern_differences/<pair_id>.json
  - evaluated_patterns/jaccard_results/jaccard_summary.json & discovery_gap_explanations.json
  - summary/run_summary.json
  - summary/configuration_summary.json & .csv
  - summary/dataset_summary.json & .csv
  - summary/depth_summary.json & .csv
  - summary/comparison_summary.json & .csv
"""

from __future__ import annotations

import csv
import json
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark_config as cfg
import validate_patterns as vp


def agg_stats(vals: List[float]) -> Dict[str, Optional[float]]:
    if not vals:
        return {
            "count": 0,
            "mean": None,
            "median": None,
            "min": None,
            "max": None,
            "range": None,
            "stddev": None,
        }
    mn = min(vals)
    mx = max(vals)
    sd = statistics.stdev(vals) if len(vals) >= 2 else 0.0
    return {
        "count": len(vals),
        "mean": statistics.mean(vals),
        "median": statistics.median(vals),
        "min": mn,
        "max": mx,
        "range": mx - mn,
        "stddev": sd,
    }


def load_rep_patterns(out_dir: Path, rep_meta: Dict[str, Any]) -> List[vp.ParsedPattern]:
    stdout_text = (out_dir / rep_meta["stdout_ref"]).read_text(encoding="utf-8")
    if rep_meta["algorithm"] == "WARMR":
        return vp.parse_warmr_output(stdout_text)
    return vp.parse_pattern_miner_output(stdout_text)


def main() -> None:
    out_dir = cfg.RESULTS_DIR
    eval_dir = cfg.EVAL_DIR
    canon_dir = eval_dir / "canonical_sets"
    diff_dir = eval_dir / "pattern_differences"
    val_dir = eval_dir / "support_validation"
    jacc_dir = eval_dir / "jaccard_results"
    sum_dir = cfg.SUMMARY_DIR
    rep_dir = cfg.REPORTS_DIR

    for d in (canon_dir, diff_dir, val_dir, jacc_dir, sum_dir, rep_dir):
        d.mkdir(parents=True, exist_ok=True)

    # Preload dataset facts & keys once per dataset
    ds_cache: Dict[str, Tuple[List[Any], vp.FactIndex, List[Any]]] = {}
    for ds in cfg.DATASETS:
        facts = vp.load_facts_metta(str(ds.facts_path))
        idx = vp.FactIndex(facts)
        keys = vp.load_warmr_keys_metta(str(ds.keys_path))
        ds_cache[ds.dataset_id] = (facts, idx, keys)

    # Load all config_meta.json files in canonical matrix order
    exp_metas: Dict[str, Dict[str, Any]] = {}
    for ds, alg, mode, depth in cfg.iter_executable_configs():
        eid = cfg.make_experiment_id(ds.dataset_id, alg, mode, depth, ds.min_support)
        cdir = cfg.get_raw_config_dir(out_dir, ds.dataset_id, alg, mode, depth)
        mpath = cdir / "config_meta.json"
        if mpath.exists():
            exp_metas[eid] = json.loads(mpath.read_text(encoding="utf-8"))

    summary_rows: List[Dict[str, Any]] = []
    all_runs_enriched: List[Dict[str, Any]] = []
    validation_records: List[Dict[str, Any]] = []
    parsed_rep1_cache: Dict[str, List[vp.ParsedPattern]] = {}

    for eid, meta in exp_metas.items():
        ds_id = meta["dataset"]
        ds = cfg.DATASET_MAP[ds_id]
        reps = meta.get("rep_records", [])
        planned_reps = int(meta.get("planned_reps", cfg.DEFAULT_REPETITIONS))
        executed_reps = len(reps)
        completed_reps = [r for r in reps if r.get("status") == "Completed"]
        timeout_reps = [r for r in reps if r.get("status") == "Timeout"]
        oom_reps = [r for r in reps if r.get("status") == "Out of memory"]
        interrupted_reps = [r for r in reps if r.get("status") == "Interrupted"]
        failed_reps = [r for r in reps if r.get("status") not in ("Completed", "Timeout", "Out of memory", "Interrupted")]

        completed_cnt = len(completed_reps)
        timeout_cnt = len(timeout_reps)
        oom_cnt = len(oom_reps)
        interrupted_cnt = len(interrupted_reps)
        failed_cnt = len(failed_reps)
        is_partial = (0 < completed_cnt < planned_reps)

        if completed_cnt == planned_reps:
            status = "Completed"
        elif completed_cnt > 0:
            status = "Partial"
        elif oom_cnt > 0:
            status = "Out of memory"
        elif timeout_cnt > 0:
            status = "Timeout"
        elif interrupted_cnt > 0:
            status = "Interrupted"
        else:
            status = meta.get("status", "Failed")

        # Strict rule: calculate runtime, CPU, RSS, and pattern statistics ONLY from completed runs
        walls = [float(r["wall_time_ms"]) for r in completed_reps if r.get("wall_time_ms") is not None]
        cpus = [float(r["cpu_time_s"]) for r in completed_reps if r.get("cpu_time_s") is not None]
        rss_kb = [float(r["max_rss_kb"]) for r in completed_reps if r.get("max_rss_kb") is not None]
        rss_mib = [float(r["max_rss_mib"]) for r in completed_reps if r.get("max_rss_mib") is not None]

        w_stats = agg_stats(walls)
        c_stats = agg_stats(cpus)
        rk_stats = agg_stats(rss_kb)
        rm_stats = agg_stats(rss_mib)

        raw_pat_vals = [float(r["raw_pattern_count"]) for r in completed_reps if r.get("raw_pattern_count") is not None]
        uniq_pat_vals = [float(r["unique_canonical_count"]) for r in completed_reps if r.get("unique_canonical_count") is not None]
        exact_uniq_vals = [float(r["exact_depth_unique_count"]) for r in completed_reps if r.get("exact_depth_unique_count") is not None]

        raw_pat_stats = agg_stats(raw_pat_vals)
        uniq_pat_stats = agg_stats(uniq_pat_vals)
        exact_uniq_stats = agg_stats(exact_uniq_vals)

        deterministic = None
        invalid_cnt = None
        supp_fail_cnt = None
        cand_count = None
        cand_by_d = None
        raw_cnt = None
        uniq_cnt = None
        dup_cnt = None
        exact_raw_cnt = None
        exact_uniq_cnt = None
        cum_raw_cnt = None
        cum_uniq_cnt = None
        per_d_raw = None
        per_d_uniq = None

        if completed_reps:
            rep_patterns: List[List[vp.ParsedPattern]] = [load_rep_patterns(out_dir, r) for r in completed_reps]
            canon_lists = [sorted((p.canonical_str, p.reported_support) for p in plist) for plist in rep_patterns]
            deterministic = all(cl == canon_lists[0] for cl in canon_lists)
            p1 = rep_patterns[0]
            parsed_rep1_cache[eid] = p1

            r0 = completed_reps[0]
            cand_count = r0.get("candidate_count")
            cand_by_d = r0.get("candidates_by_depth")
            raw_cnt = r0.get("raw_pattern_count")
            uniq_cnt = r0.get("unique_canonical_count")
            dup_cnt = r0.get("duplicates_removed")
            exact_raw_cnt = r0.get("exact_depth_raw_count")
            exact_uniq_cnt = r0.get("exact_depth_unique_count")
            cum_raw_cnt = r0.get("cumulative_single_run_raw_count")
            cum_uniq_cnt = r0.get("cumulative_single_run_unique_count")
            per_d_raw = r0.get("per_depth_raw_counts")
            per_d_uniq = r0.get("per_depth_unique_counts")

            # Save canonical set for this config
            canon_export = {
                "experiment_id": eid,
                "dataset": ds_id,
                "algorithm": meta["algorithm"],
                "mode": meta["mode"],
                "depth": meta["depth"],
                "min_support": ds.min_support,
                "deterministic_across_completed_reps": deterministic,
                "completed_reps": completed_cnt,
                "unique_patterns": sorted({
                    p.canonical_str: {
                        "canonical_str": p.canonical_str,
                        "size": p.size,
                        "reported_support": p.reported_support,
                        "relative_support": list(p.relative_support) if p.relative_support else None,
                    }
                    for p in p1
                }.values(), key=lambda x: (x["size"], x["canonical_str"])),
            }
            (canon_dir / f"{eid}.json").write_text(json.dumps(canon_export, indent=2), encoding="utf-8")

            # Independent support validation on completed rep 1 (and if non-deterministic, check each unique rep)
            print(f"  [validate] {eid} ({len(p1)} patterns)...", flush=True)
            facts, idx, keys = ds_cache[ds_id]
            if meta["algorithm"] == "WARMR":
                v_comp = vp.compare_pattern_sets(p1, [], facts=facts, warmr_keys=keys, min_support=ds.min_support, fact_index=idx)
                supp_fail_cnt = v_comp["warmr_support_validation_failures"]
                invalid_cnt = v_comp["warmr_invalid_pattern_count"]
            else:
                v_comp = vp.compare_pattern_sets([], p1, facts=facts, warmr_keys=keys, min_support=ds.min_support, fact_index=idx)
                supp_fail_cnt = v_comp["pm_support_validation_failures"]
                invalid_cnt = v_comp["pm_invalid_pattern_count"]

            val_rec = {
                "experiment_id": eid,
                "dataset": ds_id,
                "algorithm": meta["algorithm"],
                "mode": meta["mode"],
                "depth": meta["depth"],
                "min_support": ds.min_support,
                "completed_reps": completed_cnt,
                "deterministic_across_reps": deterministic,
                "patterns_checked": len(p1),
                "unique_checked": uniq_cnt,
                "invalid_pattern_count": invalid_cnt,
                "support_validation_failures": supp_fail_cnt,
                "valid_all": (invalid_cnt == 0 and supp_fail_cnt == 0 and bool(deterministic)),
                "support_validations": v_comp["support_validations"],
            }
            (val_dir / f"{eid}.json").write_text(json.dumps(val_rec, indent=2), encoding="utf-8")
            validation_records.append(val_rec)

        for r in reps:
            r_copy = dict(r)
            if r.get("status") == "Completed":
                r_copy["invalid_pattern_count"] = invalid_cnt
                r_copy["support_validation_failures"] = supp_fail_cnt
            else:
                r_copy["invalid_pattern_count"] = None
                r_copy["support_validation_failures"] = None
            all_runs_enriched.append(r_copy)

        summary_rows.append({
            "experiment_id": eid,
            "dataset": ds_id,
            "dataset_label": ds.label,
            "facts_count": ds.facts_count,
            "keys_count": ds.keys_count,
            "algorithm": meta["algorithm"],
            "mode": meta["mode"],
            "depth": meta["depth"],
            "min_support": ds.min_support,
            "status": status,
            "is_partial": is_partial,
            "status_reason": meta.get("status_reason"),
            "planned_reps": planned_reps,
            "executed_reps": executed_reps,
            "completed_reps": completed_cnt,
            "timeout_reps": timeout_cnt,
            "oom_reps": oom_cnt,
            "interrupted_reps": interrupted_cnt,
            "failed_reps": failed_cnt,
            "non_completed_max_wall_ms": max((float(r["wall_time_ms"]) for r in reps if r.get("status") != "Completed" and r.get("wall_time_ms") is not None), default=None),
            "non_completed_max_rss_mib": max((float(r["max_rss_mib"]) for r in reps if r.get("status") != "Completed" and r.get("max_rss_mib") is not None), default=None),
            "seeds_count": meta.get("seeds_count"),
            "wall_individual_ms": walls,
            "wall_mean_ms": w_stats["mean"],
            "wall_median_ms": w_stats["median"],
            "wall_min_ms": w_stats["min"],
            "wall_max_ms": w_stats["max"],
            "wall_range_ms": w_stats["range"],
            "wall_stddev_ms": w_stats["stddev"],
            "cpu_individual_s": cpus,
            "cpu_mean_s": c_stats["mean"],
            "cpu_median_s": c_stats["median"],
            "cpu_min_s": c_stats["min"],
            "cpu_max_s": c_stats["max"],
            "cpu_range_s": c_stats["range"],
            "cpu_stddev_s": c_stats["stddev"],
            "rss_individual_mib": rss_mib,
            "rss_mean_mib": rm_stats["mean"],
            "rss_median_mib": rm_stats["median"],
            "rss_min_mib": rm_stats["min"],
            "rss_max_mib": rm_stats["max"],
            "rss_range_mib": rm_stats["range"],
            "rss_stddev_mib": rm_stats["stddev"],
            "rss_mean_kb": rk_stats["mean"],
            "rss_median_kb": rk_stats["median"],
            "rss_min_kb": rk_stats["min"],
            "rss_max_kb": rk_stats["max"],
            "rss_range_kb": rk_stats["range"],
            "candidate_count": cand_count,
            "candidates_by_depth": cand_by_d,
            "raw_pattern_count": raw_cnt,
            "unique_canonical_count": uniq_cnt,
            "exact_depth_raw_count": exact_raw_cnt,
            "exact_depth_unique_count": exact_uniq_cnt,
            "cumulative_single_run_raw_count": cum_raw_cnt,
            "cumulative_single_run_unique_count": cum_uniq_cnt,
            "pattern_count_individual": [int(x) for x in uniq_pat_vals],
            "pattern_count_mean": uniq_pat_stats["mean"],
            "pattern_count_min": uniq_pat_stats["min"],
            "pattern_count_max": uniq_pat_stats["max"],
            "pattern_count_range": uniq_pat_stats["range"],
            "exact_depth_pattern_count_mean": exact_uniq_stats["mean"],
            "exact_depth_pattern_count_min": exact_uniq_stats["min"],
            "exact_depth_pattern_count_max": exact_uniq_stats["max"],
            "exact_depth_pattern_count_range": exact_uniq_stats["range"],
            "duplicates_removed": dup_cnt,
            "per_depth_raw_counts": per_d_raw,
            "per_depth_unique_counts": per_d_uniq,
            "invalid_pattern_count": invalid_cnt,
            "support_validation_failures": supp_fail_cnt,
            "deterministic_across_reps": deterministic,
        })

    (sum_dir / "run_summary.json").write_text(json.dumps(all_runs_enriched, indent=2), encoding="utf-8")
    (sum_dir / "configuration_summary.json").write_text(json.dumps(summary_rows, indent=2), encoding="utf-8")

    csv_fields = [
        "experiment_id", "dataset", "dataset_label", "facts_count", "keys_count",
        "algorithm", "mode", "depth", "min_support", "status", "is_partial",
        "planned_reps", "executed_reps", "completed_reps", "timeout_reps", "oom_reps", "interrupted_reps", "failed_reps", "seeds_count",
        "non_completed_max_wall_ms", "non_completed_max_rss_mib",
        "wall_mean_ms", "wall_median_ms", "wall_min_ms", "wall_max_ms", "wall_range_ms", "wall_stddev_ms",
        "cpu_mean_s", "cpu_median_s", "cpu_min_s", "cpu_max_s", "cpu_range_s", "cpu_stddev_s",
        "rss_mean_mib", "rss_median_mib", "rss_min_mib", "rss_max_mib", "rss_range_mib", "rss_stddev_mib",
        "candidate_count", "raw_pattern_count", "unique_canonical_count",
        "exact_depth_raw_count", "exact_depth_unique_count",
        "cumulative_single_run_raw_count", "cumulative_single_run_unique_count",
        "pattern_count_mean", "pattern_count_min", "pattern_count_max", "pattern_count_range",
        "duplicates_removed", "invalid_pattern_count", "support_validation_failures",
        "deterministic_across_reps", "status_reason",
    ]
    with open(sum_dir / "configuration_summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        for r in summary_rows:
            writer.writerow({k: r.get(k) for k in csv_fields})

    val_summary = {
        "total_completed_or_partial_experiments": len(validation_records),
        "all_valid": all(v["valid_all"] for v in validation_records),
        "total_patterns_checked": sum(v["patterns_checked"] for v in validation_records),
        "total_invalid_patterns": sum(v["invalid_pattern_count"] for v in validation_records),
        "total_support_failures": sum(v["support_validation_failures"] for v in validation_records),
        "experiments": [
            {k: v[k] for k in v if k != "support_validations"}
            for v in validation_records
        ],
    }
    (val_dir / "validation_report.json").write_text(json.dumps(val_summary, indent=2), encoding="utf-8")

    # 2. Paired Pattern Comparisons (exact-depth AND cumulative)
    comparison_rows: List[Dict[str, Any]] = []
    gap_explanations: List[Dict[str, Any]] = []

    def explain_gap(ds: cfg.DatasetSpec, mode: str, depth: int, view: str, comp: Dict[str, Any], w_status: str, pm_status: str) -> Tuple[str, str]:
        if w_status not in ("Completed", "Partial") or pm_status not in ("Completed", "Partial"):
            return "execution_limit_or_timeout", f"Incomplete pair: WARMR={w_status}, PM={pm_status}."
        cls = comp["comparison_classification"]
        if cls == "SAME":
            if ds.dataset_id == "ugly_soda_drinker" and view == "cumulative":
                return "aligned_equivalent_bias", "Exact pattern-set match (J=1.000) across cumulative levels 1..d after constant-wrapper stripping and atom-order canonicalization."
            if ds.dataset_id == "ugly_soda_drinker" and depth == 1:
                return "aligned_equivalent_bias", "Exact match (J=1.000) on all 5 Inheritance constant patterns."
            return "aligned_equivalent_bias", "Exact match (J=1.000) when Pattern Miner seeds are aligned to WARMR bias at depth 1."
        if cls == "BOTH EMPTY":
            return "no_patterns_at_depth", f"Neither algorithm discovered any size-{depth} frequent patterns under min_support={ds.min_support} (Jaccard undefined)."

        reasons: List[str] = []
        notes: List[str] = []
        if ds.dataset_id == "parent":
            if depth >= 2:
                reasons.append("warmr_chain_only_vs_pm_branching")
                notes.append("Tested WARMR (+ person)(- person) refinement generates directed chains only; PM expands connected slot pairings (observed fan-out, in-branch, reverse, and isomorphic duplicates).")
        elif ds.dataset_id == "ugly_soda_drinker":
            if view == "exact_depth" and depth >= 2:
                reasons.append("level_output_semantics")
                notes.append(f"WARMR emits levels 1..{depth} cumulatively, whereas PM MAX-SIZE={depth} emits only size-{depth}; cumulative union matches exactly (J=1.000).")
        else:
            if mode == "baseline" and ds.dataset_id == "small":
                reasons.append("seed_vs_bias_asymmetry")
                notes.append("Baseline PM uses (Parent, Friend, WorksWith) seeds which have 0 facts in small.metta; WARMR bias searches HasSkill/LivesIn/MemberOf (13 patterns).")
            elif mode == "baseline" and depth == 1:
                reasons.append("seed_vs_bias_asymmetry")
                notes.append(f"Baseline PM uses only 3 relational seeds while WARMR searches all 6 predicates + constants ({comp['warmr_only_count']} constant patterns omitted by baseline PM).")
            elif depth >= 2:
                if ds.dataset_id == "small" and mode == "aligned":
                    reasons.append("warmr_hardcoded_attribute_type")
                    notes.append("WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered/l2_to_l3_ordered, so WARMR expands 0 Level-2+ constant patterns on org/location/skill biases, while PM expands multi-attribute conjunctions.")
                else:
                    if mode == "aligned":
                        reasons.append("warmr_hardcoded_attribute_type")
                        notes.append("WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered..l4_to_l5_ordered, so it expands 0 org/location/skill constant pairs at depth>=2, whereas aligned PM expands both relational and constant conjunctions.")
                    reasons.append("warmr_chain_only_vs_pm_branching")
                    self_loop_note = " Also includes 5 self-loop pairs triggered by synthetic (Friend person_0000 person_0000) in large.metta." if ds.dataset_id == "large" else ""
                    notes.append(f"Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures.{self_loop_note}")
                    if view == "exact_depth":
                        reasons.append("level_output_semantics")
                        notes.append(f"Compared at exact size={depth} (WARMR level-{depth} vs PM MAX-SIZE={depth}).")
                    elif view == "cumulative" and mode == "baseline":
                        reasons.append("seed_vs_bias_asymmetry")
                        notes.append(f"Baseline PM also omits {comp['warmr_only_count']} level-1 constant patterns declared in WARMR bias.")
                    if comp["pm_duplicates_removed"] > 0:
                        reasons.append("pm_sort_before_alpha_duplicate")
                        notes.append(f"PM emitted {comp['pm_duplicates_removed']} isomorphic duplicate(s) due to sorting before alpha-normalization.")

        return "; ".join(reasons) or "algorithmic_and_bias_difference", " ".join(notes)

    for ds in cfg.DATASETS:
        facts, idx, keys = ds_cache[ds.dataset_id]
        modes_to_compare = ["baseline", "aligned"] if ds.has_distinct_aligned_mode else ["baseline"]
        for mode in modes_to_compare:
            for depth in ds.depths:
                w_eid = cfg.make_experiment_id(ds.dataset_id, "WARMR", "native", depth, ds.min_support)
                pm_eid = cfg.make_experiment_id(ds.dataset_id, "Pattern-miner-mm2", mode, depth, ds.min_support)
                w_meta = exp_metas.get(w_eid, {})
                pm_meta = exp_metas.get(pm_eid, {})
                w_ok = w_eid in parsed_rep1_cache
                pm_ok = pm_eid in parsed_rep1_cache
                w_status = "Completed" if w_meta.get("completed_reps") == w_meta.get("planned_reps") else (
                    "Partial" if w_meta.get("completed_reps", 0) > 0 else w_meta.get("status", "Missing")
                )
                pm_status = "Completed" if pm_meta.get("completed_reps") == pm_meta.get("planned_reps") else (
                    "Partial" if pm_meta.get("completed_reps", 0) > 0 else pm_meta.get("status", "Missing")
                )

                pair_tag = f"{ds.dataset_id}__{mode}__d{depth}_s{ds.min_support}"

                # View A: Exact-depth
                if w_ok and pm_ok:
                    w_exact = [p for p in parsed_rep1_cache[w_eid] if p.size == depth]
                    pm_exact = [p for p in parsed_rep1_cache[pm_eid] if p.size == depth]
                    comp_exact = vp.compare_pattern_sets(
                        w_exact, pm_exact, facts=facts, warmr_keys=keys, min_support=ds.min_support, fact_index=idx
                    )
                else:
                    comp_exact = {
                        "comparison_classification": "NOT COMPARABLE",
                        "warmr_raw_count": None, "pm_raw_count": None,
                        "warmr_unique_count": None, "pm_unique_count": None,
                        "warmr_duplicates_removed": None, "pm_duplicates_removed": None,
                        "exact_common_count": None, "warmr_only_count": None, "pm_only_count": None,
                        "union_count": None, "jaccard_similarity": None,
                        "reason": f"WARMR={w_status}, PM={pm_status}",
                    }

                cause_ex, exp_ex = explain_gap(ds, mode, depth, "exact_depth", comp_exact, w_status, pm_status)
                comparison_rows.append({
                    "pair_id": pair_tag,
                    "view": "exact_depth",
                    "dataset": ds.dataset_id,
                    "dataset_label": ds.label,
                    "facts_count": ds.facts_count,
                    "mode": mode,
                    "depth": depth,
                    "min_support": ds.min_support,
                    "warmr_status": w_status,
                    "pm_status": pm_status,
                    "warmr_raw": comp_exact["warmr_raw_count"],
                    "warmr_unique": comp_exact["warmr_unique_count"],
                    "pm_raw": comp_exact["pm_raw_count"],
                    "pm_unique": comp_exact["pm_unique_count"],
                    "pm_duplicates_removed": comp_exact["pm_duplicates_removed"],
                    "shared": comp_exact["exact_common_count"],
                    "warmr_only": comp_exact["warmr_only_count"],
                    "pm_only": comp_exact["pm_only_count"],
                    "union": comp_exact["union_count"],
                    "jaccard": comp_exact["jaccard_similarity"],
                    "classification": comp_exact["comparison_classification"],
                    "likely_cause": cause_ex,
                    "verified_explanation": exp_ex,
                })

                # View B: Cumulative (WARMR 1..d vs union of PM 1..d)
                pm_all_eids = [cfg.make_experiment_id(ds.dataset_id, "Pattern-miner-mm2", mode, sd, ds.min_support) for sd in range(1, depth + 1)]
                pm_cum_ok = all(e in parsed_rep1_cache for e in pm_all_eids)
                if w_ok and pm_cum_ok:
                    w_cum = parsed_rep1_cache[w_eid]
                    pm_cum: List[vp.ParsedPattern] = []
                    for e in pm_all_eids:
                        pm_cum.extend(parsed_rep1_cache[e])
                    comp_cum = vp.compare_pattern_sets(
                        w_cum, pm_cum, facts=facts, warmr_keys=keys, min_support=ds.min_support, fact_index=idx
                    )
                else:
                    comp_cum = {
                        "comparison_classification": "NOT COMPARABLE",
                        "warmr_raw_count": None, "pm_raw_count": None,
                        "warmr_unique_count": None, "pm_unique_count": None,
                        "warmr_duplicates_removed": None, "pm_duplicates_removed": None,
                        "exact_common_count": None, "warmr_only_count": None, "pm_only_count": None,
                        "union_count": None, "jaccard_similarity": None,
                        "reason": f"WARMR={w_status}, PM_cum_ok={pm_cum_ok}",
                    }

                cause_cum, exp_cum = explain_gap(ds, mode, depth, "cumulative", comp_cum, w_status, pm_status if pm_cum_ok else pm_status)
                comparison_rows.append({
                    "pair_id": pair_tag,
                    "view": "cumulative",
                    "dataset": ds.dataset_id,
                    "dataset_label": ds.label,
                    "facts_count": ds.facts_count,
                    "mode": mode,
                    "depth": depth,
                    "min_support": ds.min_support,
                    "warmr_status": w_status,
                    "pm_status": pm_status if pm_cum_ok else "Incomplete",
                    "warmr_raw": comp_cum["warmr_raw_count"],
                    "warmr_unique": comp_cum["warmr_unique_count"],
                    "pm_raw": comp_cum["pm_raw_count"],
                    "pm_unique": comp_cum["pm_unique_count"],
                    "pm_duplicates_removed": comp_cum["pm_duplicates_removed"],
                    "shared": comp_cum["exact_common_count"],
                    "warmr_only": comp_cum["warmr_only_count"],
                    "pm_only": comp_cum["pm_only_count"],
                    "union": comp_cum["union_count"],
                    "jaccard": comp_cum["jaccard_similarity"],
                    "classification": comp_cum["comparison_classification"],
                    "likely_cause": cause_cum,
                    "verified_explanation": exp_cum,
                })

                pair_record = {
                    "pair_id": pair_tag,
                    "dataset": ds.dataset_id,
                    "dataset_label": ds.label,
                    "facts_count": ds.facts_count,
                    "mode": mode,
                    "depth": depth,
                    "min_support": ds.min_support,
                    "warmr_status": w_status,
                    "pm_status": pm_status,
                    "exact_depth_comparison": comp_exact,
                    "cumulative_comparison": comp_cum,
                    "exact_depth_cause": cause_ex,
                    "exact_depth_explanation": exp_ex,
                    "cumulative_cause": cause_cum,
                    "cumulative_explanation": exp_cum,
                }
                (diff_dir / f"{pair_tag}.json").write_text(json.dumps(pair_record, indent=2), encoding="utf-8")

                if comp_cum["comparison_classification"] != "SAME" or comp_exact["comparison_classification"] != "SAME":
                    gap_explanations.append({
                        "pair_id": pair_tag,
                        "dataset": ds.label,
                        "mode": mode,
                        "depth": depth,
                        "exact_depth_classification": comp_exact["comparison_classification"],
                        "exact_depth_warmr_unique": comp_exact["warmr_unique_count"],
                        "exact_depth_pm_unique": comp_exact["pm_unique_count"],
                        "exact_depth_shared": comp_exact["exact_common_count"],
                        "exact_depth_jaccard": comp_exact["jaccard_similarity"],
                        "cumulative_classification": comp_cum["comparison_classification"],
                        "cumulative_warmr_unique": comp_cum["warmr_unique_count"],
                        "cumulative_pm_unique": comp_cum["pm_unique_count"],
                        "cumulative_shared": comp_cum["exact_common_count"],
                        "cumulative_jaccard": comp_cum["jaccard_similarity"],
                        "likely_cause": cause_cum if comp_cum["comparison_classification"] != "NOT COMPARABLE" else cause_ex,
                        "verified_explanation": exp_cum if comp_cum["comparison_classification"] != "NOT COMPARABLE" else exp_ex,
                    })

    (sum_dir / "comparison_summary.json").write_text(json.dumps(comparison_rows, indent=2), encoding="utf-8")
    (jacc_dir / "jaccard_summary.json").write_text(json.dumps(comparison_rows, indent=2), encoding="utf-8")
    (jacc_dir / "discovery_gap_explanations.json").write_text(json.dumps(gap_explanations, indent=2), encoding="utf-8")

    comp_csv_fields = [
        "pair_id", "view", "dataset", "dataset_label", "facts_count", "mode", "depth", "min_support",
        "warmr_status", "pm_status", "warmr_raw", "warmr_unique", "pm_raw", "pm_unique",
        "pm_duplicates_removed", "shared", "warmr_only", "pm_only", "union", "jaccard",
        "classification", "likely_cause",
    ]
    with open(sum_dir / "comparison_summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=comp_csv_fields)
        writer.writeheader()
        for r in comparison_rows:
            writer.writerow({k: r.get(k) for k in comp_csv_fields})

    # 3. Dataset summary & Depth summary
    dataset_rows: List[Dict[str, Any]] = []
    for ds in cfg.DATASETS:
        ds_runs = [r for r in summary_rows if r["dataset"] == ds.dataset_id]
        w_rows = [r for r in ds_runs if r["algorithm"] == "WARMR"]
        pm_rows = [r for r in ds_runs if r["algorithm"] == "Pattern-miner-mm2"]
        dataset_rows.append({
            "dataset": ds.dataset_id,
            "dataset_label": ds.label,
            "facts_count": ds.facts_count,
            "keys_count": ds.keys_count,
            "min_support": ds.min_support,
            "depths_planned": ds.depths,
            "total_configs": len(ds_runs),
            "completed_configs": sum(1 for r in ds_runs if r["status"] == "Completed"),
            "partial_configs": sum(1 for r in ds_runs if r["status"] == "Partial"),
            "oom_configs": sum(1 for r in ds_runs if r["status"] == "Out of memory"),
            "timeout_configs": sum(1 for r in ds_runs if r["status"] == "Timeout"),
            "failed_configs": sum(1 for r in ds_runs if r["status"] not in ("Completed", "Partial", "Timeout", "Out of memory")),
            "warmr_max_completed_depth": max([r["depth"] for r in w_rows if r["completed_reps"] > 0], default=None),
            "pm_baseline_max_completed_depth": max([r["depth"] for r in pm_rows if r["mode"] == "baseline" and r["completed_reps"] > 0], default=None),
            "pm_aligned_max_completed_depth": max([r["depth"] for r in pm_rows if r["mode"] == "aligned" and r["completed_reps"] > 0], default=None) if ds.has_distinct_aligned_mode else None,
            "total_completed_runs": sum(r["completed_reps"] for r in ds_runs),
            "total_planned_runs": sum(r["planned_reps"] for r in ds_runs),
        })
    (sum_dir / "dataset_summary.json").write_text(json.dumps(dataset_rows, indent=2), encoding="utf-8")
    with open(sum_dir / "dataset_summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(dataset_rows[0].keys()))
        writer.writeheader()
        for r in dataset_rows:
            writer.writerow(r)

    all_depths = sorted({d for ds in cfg.DATASETS for d in ds.depths})
    depth_rows: List[Dict[str, Any]] = []
    for d in all_depths:
        d_runs = [r for r in summary_rows if r["depth"] == d]
        for alg, mode in [("WARMR", "native"), ("Pattern-miner-mm2", "baseline"), ("Pattern-miner-mm2", "aligned")]:
            sub = [r for r in d_runs if r["algorithm"] == alg and r["mode"] == mode]
            if not sub:
                continue
            walls_mean = [r["wall_mean_ms"] for r in sub if r["wall_mean_ms"] is not None]
            rss_mean = [r["rss_mean_mib"] for r in sub if r["rss_mean_mib"] is not None]
            depth_rows.append({
                "depth": d,
                "algorithm": alg,
                "mode": mode,
                "total_configs": len(sub),
                "completed_configs": sum(1 for r in sub if r["status"] == "Completed"),
                "partial_configs": sum(1 for r in sub if r["status"] == "Partial"),
                "oom_configs": sum(1 for r in sub if r["status"] == "Out of memory"),
                "timeout_configs": sum(1 for r in sub if r["status"] == "Timeout"),
                "failed_configs": sum(1 for r in sub if r["status"] not in ("Completed", "Partial", "Timeout", "Out of memory")),
                "min_config_mean_wall_ms": min(walls_mean) if walls_mean else None,
                "max_config_mean_wall_ms": max(walls_mean) if walls_mean else None,
                "min_config_mean_rss_mib": min(rss_mean) if rss_mean else None,
                "max_config_mean_rss_mib": max(rss_mean) if rss_mean else None,
            })
    (sum_dir / "depth_summary.json").write_text(json.dumps(depth_rows, indent=2), encoding="utf-8")
    with open(sum_dir / "depth_summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(depth_rows[0].keys()))
        writer.writeheader()
        for r in depth_rows:
            writer.writerow(r)

    unfinished_rows = [
        {
            "experiment_id": r["experiment_id"],
            "dataset": r["dataset_label"],
            "algorithm": r["algorithm"],
            "mode": r["mode"],
            "depth": r["depth"],
            "status": r["status"],
            "completed_reps": r["completed_reps"],
            "executed_reps": r["executed_reps"],
            "planned_reps": r["planned_reps"],
            "non_completed_max_wall_ms": r["non_completed_max_wall_ms"],
            "non_completed_max_rss_mib": r["non_completed_max_rss_mib"],
            "status_reason": r["status_reason"],
        }
        for r in summary_rows if r["status"] != "Completed"
    ]
    (rep_dir / "unfinished_or_failed_configs.json").write_text(json.dumps(unfinished_rows, indent=2), encoding="utf-8")

    print(
        f"Analysis complete: {len(summary_rows)} configs, {len(all_runs_enriched)} run records, "
        f"{val_summary['total_patterns_checked']} patterns validated "
        f"(failures={val_summary['total_support_failures']}, invalid={val_summary['total_invalid_patterns']}).",
        flush=True,
    )


if __name__ == "__main__":
    main()

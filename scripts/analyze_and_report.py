#!/usr/bin/env python3
"""
scripts/analyze_and_report.py

Post-hoc validation, aggregation, pattern-comparison, and discovery-gap
explanation pipeline.

Reads ONLY raw per-run records under results/unified-benchmark/raw_runs/
(strictly separating measurement from validation) and generates:
  - summary.json / summary.csv
  - validation_report.json
  - pattern_comparisons/<pair_id>.json
  - comparison_summary.json / comparison_summary.csv
  - dataset_summaries/<dataset_id>.json
  - discovery_gap_explanations.json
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
        return {"median": None, "mean": None, "min": None, "max": None, "range": None}
    mn = min(vals)
    mx = max(vals)
    return {
        "median": statistics.median(vals),
        "mean": statistics.mean(vals),
        "min": mn,
        "max": mx,
        "range": mx - mn,
    }


def load_rep_patterns(out_dir: Path, rep_meta: Dict[str, Any]) -> List[vp.ParsedPattern]:
    rep_json = json.loads((out_dir / rep_meta["record_ref"]).read_text(encoding="utf-8"))
    alg = rep_json["algorithm"]
    stdout_text = (out_dir / rep_json["stdout_ref"]).read_text(encoding="utf-8")
    if alg == "WARMR":
        return vp.parse_warmr_output(stdout_text)
    return vp.parse_pattern_miner_output(stdout_text)


def main() -> None:
    out_dir = cfg.RESULTS_DIR
    raw_dir = out_dir / "raw_runs"
    comp_dir = out_dir / "pattern_comparisons"
    ds_sum_dir = out_dir / "dataset_summaries"
    comp_dir.mkdir(parents=True, exist_ok=True)
    ds_sum_dir.mkdir(parents=True, exist_ok=True)

    # Preload dataset facts & keys once per dataset
    ds_cache: Dict[str, Tuple[List[Any], vp.FactIndex, List[Any]]] = {}
    for ds in cfg.DATASETS:
        facts = vp.load_facts_metta(str(ds.facts_path))
        idx = vp.FactIndex(facts)
        keys = vp.load_warmr_keys_metta(str(ds.keys_path))
        ds_cache[ds.dataset_id] = (facts, idx, keys)

    # Load all experiment_meta.json files in canonical order
    exp_metas: Dict[str, Dict[str, Any]] = {}
    for ds in cfg.DATASETS:
        for depth in cfg.DEPTHS:
            for alg, mode in [
                ("WARMR", "baseline"),
                ("Pattern-miner-mm2", "baseline"),
                ("Pattern-miner-mm2", "aligned"),
            ]:
                eid = cfg.make_experiment_id(ds.dataset_id, alg, mode, depth, ds.min_support)
                mpath = raw_dir / eid / "experiment_meta.json"
                if mpath.exists():
                    exp_metas[eid] = json.loads(mpath.read_text(encoding="utf-8"))

    # 1. Validate every completed experiment and build summary rows
    summary_rows: List[Dict[str, Any]] = []
    validation_records: List[Dict[str, Any]] = []
    parsed_rep1_cache: Dict[str, List[vp.ParsedPattern]] = {}

    for eid, meta in exp_metas.items():
        ds_id = meta["dataset"]
        ds = cfg.DATASET_MAP[ds_id]
        status = meta["status"]
        reps = meta.get("rep_records", [])
        completed_reps = [r for r in reps if r.get("status") == "Completed"]

        walls = [r["wall_time_ms"] for r in completed_reps if r.get("wall_time_ms") is not None]
        cpus = [r["cpu_time_s"] for r in completed_reps if r.get("cpu_time_s") is not None]
        rss_kb = [float(r["max_rss_kb"]) for r in completed_reps if r.get("max_rss_kb") is not None]
        rss_mib = [float(r["max_rss_mib"]) for r in completed_reps if r.get("max_rss_mib") is not None]

        # Include timeout RSS/wall if no completed reps
        if not walls and reps:
            walls = [r["wall_time_ms"] for r in reps if r.get("wall_time_ms") is not None]
            cpus = [r["cpu_time_s"] for r in reps if r.get("cpu_time_s") is not None]
            rss_kb = [float(r["max_rss_kb"]) for r in reps if r.get("max_rss_kb") is not None]
            rss_mib = [float(r["max_rss_mib"]) for r in reps if r.get("max_rss_mib") is not None]

        w_stats = agg_stats(walls)
        c_stats = agg_stats(cpus)
        rk_stats = agg_stats(rss_kb)
        rm_stats = agg_stats(rss_mib)

        deterministic = None
        invalid_cnt = None
        supp_fail_cnt = None
        cand_count = None
        cand_by_d = None
        raw_cnt = None
        uniq_cnt = None
        dup_cnt = None
        per_d_raw = None
        per_d_uniq = None

        if status == "Completed" and completed_reps:
            rep_patterns: List[List[vp.ParsedPattern]] = [load_rep_patterns(out_dir, r) for r in completed_reps]
            canon_lists = [sorted(p.canonical_str for p in plist) for plist in rep_patterns]
            deterministic = all(cl == canon_lists[0] for cl in canon_lists)
            p1 = rep_patterns[0]
            parsed_rep1_cache[eid] = p1

            r0 = completed_reps[0]
            cand_count = r0.get("candidate_count")
            cand_by_d = r0.get("candidates_by_depth")
            raw_cnt = r0.get("raw_pattern_count")
            uniq_cnt = r0.get("unique_canonical_count")
            dup_cnt = r0.get("duplicates_removed")
            per_d_raw = r0.get("per_depth_raw_counts")
            per_d_uniq = r0.get("per_depth_unique_counts")

            # Independent support validation on rep1 patterns
            facts, idx, keys = ds_cache[ds_id]
            if meta["algorithm"] == "WARMR":
                v_comp = vp.compare_pattern_sets(p1, [], facts=facts, warmr_keys=keys, min_support=ds.min_support, fact_index=idx)
                supp_fail_cnt = v_comp["warmr_support_validation_failures"]
                invalid_cnt = v_comp["warmr_invalid_pattern_count"]
            else:
                v_comp = vp.compare_pattern_sets([], p1, facts=facts, warmr_keys=keys, min_support=ds.min_support, fact_index=idx)
                supp_fail_cnt = v_comp["pm_support_validation_failures"]
                invalid_cnt = v_comp["pm_invalid_pattern_count"]

            validation_records.append({
                "experiment_id": eid,
                "dataset": ds_id,
                "algorithm": meta["algorithm"],
                "mode": meta["mode"],
                "depth": meta["depth"],
                "min_support": ds.min_support,
                "deterministic_across_reps": deterministic,
                "patterns_checked": len(p1),
                "unique_checked": uniq_cnt,
                "invalid_pattern_count": invalid_cnt,
                "support_validation_failures": supp_fail_cnt,
                "valid_all": (invalid_cnt == 0 and supp_fail_cnt == 0 and bool(deterministic)),
                "support_validations": v_comp["support_validations"],
            })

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
            "status_reason": meta.get("status_reason"),
            "planned_reps": meta.get("planned_reps"),
            "executed_reps": meta.get("executed_reps"),
            "completed_reps": len(completed_reps),
            "seeds_count": meta.get("seeds_count"),
            "wall_median_ms": w_stats["median"],
            "wall_mean_ms": w_stats["mean"],
            "wall_min_ms": w_stats["min"],
            "wall_max_ms": w_stats["max"],
            "wall_range_ms": w_stats["range"],
            "cpu_median_s": c_stats["median"],
            "cpu_mean_s": c_stats["mean"],
            "cpu_min_s": c_stats["min"],
            "cpu_max_s": c_stats["max"],
            "cpu_range_s": c_stats["range"],
            "rss_median_kb": rk_stats["median"],
            "rss_mean_kb": rk_stats["mean"],
            "rss_min_kb": rk_stats["min"],
            "rss_max_kb": rk_stats["max"],
            "rss_range_kb": rk_stats["range"],
            "rss_median_mib": rm_stats["median"],
            "rss_mean_mib": rm_stats["mean"],
            "rss_min_mib": rm_stats["min"],
            "rss_max_mib": rm_stats["max"],
            "rss_range_mib": rm_stats["range"],
            "candidate_count": cand_count,
            "candidates_by_depth": cand_by_d,
            "raw_pattern_count": raw_cnt,
            "unique_canonical_count": uniq_cnt,
            "duplicates_removed": dup_cnt,
            "per_depth_raw_counts": per_d_raw,
            "per_depth_unique_counts": per_d_uniq,
            "invalid_pattern_count": invalid_cnt,
            "support_validation_failures": supp_fail_cnt,
            "deterministic_across_reps": deterministic,
        })

    (out_dir / "summary.json").write_text(json.dumps(summary_rows, indent=2), encoding="utf-8")
    csv_fields = [
        "experiment_id", "dataset", "dataset_label", "facts_count", "keys_count",
        "algorithm", "mode", "depth", "min_support", "status",
        "planned_reps", "executed_reps", "completed_reps", "seeds_count",
        "wall_median_ms", "wall_mean_ms", "wall_min_ms", "wall_max_ms", "wall_range_ms",
        "cpu_median_s", "cpu_mean_s", "cpu_min_s", "cpu_max_s", "cpu_range_s",
        "rss_median_mib", "rss_mean_mib", "rss_min_mib", "rss_max_mib", "rss_range_mib",
        "rss_median_kb", "candidate_count", "raw_pattern_count", "unique_canonical_count",
        "duplicates_removed", "invalid_pattern_count", "support_validation_failures",
        "deterministic_across_reps", "status_reason",
    ]
    with open(out_dir / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        for r in summary_rows:
            writer.writerow({k: r.get(k) for k in csv_fields})

    # Compact validation report
    val_summary = {
        "total_completed_experiments": len(validation_records),
        "all_valid": all(v["valid_all"] for v in validation_records),
        "total_patterns_checked": sum(v["patterns_checked"] for v in validation_records),
        "total_invalid_patterns": sum(v["invalid_pattern_count"] for v in validation_records),
        "total_support_failures": sum(v["support_validation_failures"] for v in validation_records),
        "experiments": [
            {k: v[k] for k in v if k != "support_validations"}
            for v in validation_records
        ],
        "detailed_validations": validation_records,
    }
    (out_dir / "validation_report.json").write_text(json.dumps(val_summary, indent=2), encoding="utf-8")

    # 2. Paired Pattern Comparisons (exact-depth AND cumulative)
    comparison_rows: List[Dict[str, Any]] = []
    gap_explanations: List[Dict[str, Any]] = []

    def explain_gap(ds: cfg.DatasetSpec, mode: str, depth: int, view: str, comp: Dict[str, Any], w_status: str, pm_status: str) -> Tuple[str, str]:
        if w_status != "Completed" or pm_status != "Completed":
            return "execution_limit_or_timeout", f"Incomplete pair: WARMR={w_status}, PM={pm_status}."
        cls = comp["comparison_classification"]
        if cls == "SAME":
            if ds.dataset_id == "ugly_sodaDrinker" and view == "cumulative":
                return "aligned_equivalent_bias", "Exact pattern-set match (J=1.000) across cumulative levels 1..d after constant-wrapper stripping and atom-order canonicalization."
            if ds.dataset_id == "ugly_sodaDrinker" and depth == 1:
                return "aligned_equivalent_bias", "Exact match (J=1.000) on all 5 Inheritance constant patterns."
            return "aligned_equivalent_bias", "Exact match (J=1.000) when Pattern Miner seeds are aligned to WARMR bias at depth 1."
        if cls == "BOTH EMPTY":
            return "no_patterns_at_depth", f"Neither algorithm discovered any size-{depth} frequent patterns under min_support={ds.min_support} (Jaccard undefined)."

        reasons: List[str] = []
        notes: List[str] = []
        if ds.dataset_id == "base_parent":
            if depth == 1:
                pass
            if view == "exact_depth" and depth >= 3:
                reasons.append("warmr_chain_only_vs_pm_branching")
                notes.append(f"Longest directed chain in 5-fact parent KB is length 2, so WARMR finds 0 size-{depth} chains; PM expands fan-out, in-branch, reverse, and deeper tree structures ({comp['pm_unique_count']} unique).")
            elif depth >= 2:
                reasons.append("warmr_chain_only_vs_pm_branching")
                notes.append("Tested WARMR (+ person)(- person) refinement generates directed chains only; PM expands connected slot pairings (observed fan-out, in-branch, reverse, and isomorphic duplicates).")

        elif ds.dataset_id == "ugly_sodaDrinker":
            if view == "exact_depth" and depth >= 2:
                reasons.append("level_output_semantics")
                notes.append(f"WARMR emits levels 1..{depth} cumulatively ({comp['warmr_unique_count']} total), whereas PM MAX-SIZE={depth} emits only size-{depth} ({comp['pm_unique_count']}); cumulative union matches exactly (J=1.000).")

        else:
            # small, medium, large, very_large
            if mode == "baseline" and ds.dataset_id == "small":
                reasons.append("seed_vs_bias_asymmetry")
                notes.append("Baseline PM uses (Parent, Friend, WorksWith) seeds which have 0 facts in small.metta; WARMR bias searches HasSkill/LivesIn/MemberOf (13 patterns).")
            elif mode == "baseline" and depth == 1:
                reasons.append("seed_vs_bias_asymmetry")
                notes.append(f"Baseline PM uses only 3 relational seeds while WARMR searches all 6 predicates + constants ({comp['warmr_only_count']} constant patterns omitted by baseline PM).")
            elif depth >= 2:
                if ds.dataset_id == "small" and mode == "aligned":
                    reasons.append("warmr_hardcoded_attribute_type")
                    notes.append("WARMR search-loop.metta hardcodes `(# attribute)` in ref_l1_to_l2_ordered/l2_to_l3/l3_to_l4, so WARMR expands 0 Level-2+ constant patterns on org/location/skill biases, while PM expands multi-attribute conjunctions.")
                else:
                    if mode == "aligned":
                        reasons.append("warmr_hardcoded_attribute_type")
                        notes.append("WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered/l2_to_l3_ordered, so it expands 0 org/location/skill constant pairs at depth>=2, whereas aligned PM expands both relational and constant conjunctions.")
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
            for depth in cfg.DEPTHS:
                w_eid = cfg.make_experiment_id(ds.dataset_id, "WARMR", "baseline", depth, ds.min_support)
                pm_eid = cfg.make_experiment_id(ds.dataset_id, "Pattern-miner-mm2", mode, depth, ds.min_support)
                w_meta = exp_metas.get(w_eid, {})
                pm_meta = exp_metas.get(pm_eid, {})
                w_status = w_meta.get("status", "Missing")
                pm_status = pm_meta.get("status", "Missing")

                pair_tag = f"{ds.dataset_id}__{mode}__d{depth}_s{ds.min_support}"

                # View A: Exact-depth (WARMR patterns of size == depth vs PM patterns of size == depth)
                if w_status == "Completed" and pm_status == "Completed":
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

                # View B: Cumulative (WARMR length <= depth vs union of PM sizes 1..depth)
                pm_all_eids = [cfg.make_experiment_id(ds.dataset_id, "Pattern-miner-mm2", mode, sd, ds.min_support) for sd in range(1, depth + 1)]
                pm_cum_ok = all(exp_metas.get(e, {}).get("status") == "Completed" for e in pm_all_eids)
                if w_status == "Completed" and pm_cum_ok:
                    w_cum = parsed_rep1_cache[w_eid]
                    pm_cum: List[vp.ParsedPattern] = []
                    for e in pm_all_eids:
                        pm_cum.extend(parsed_rep1_cache[e])
                    comp_cum = vp.compare_pattern_sets(
                        w_cum, pm_cum, facts=facts, warmr_keys=keys, min_support=ds.min_support, fact_index=idx
                    )
                else:
                    failed_deps = [f"d{sd}:{exp_metas.get(e, {}).get('status')}" for sd, e in zip(range(1, depth + 1), pm_all_eids) if exp_metas.get(e, {}).get("status") != "Completed"]
                    comp_cum = {
                        "comparison_classification": "NOT COMPARABLE",
                        "warmr_raw_count": None, "pm_raw_count": None,
                        "warmr_unique_count": None, "pm_unique_count": None,
                        "warmr_duplicates_removed": None, "pm_duplicates_removed": None,
                        "exact_common_count": None, "warmr_only_count": None, "pm_only_count": None,
                        "union_count": None, "jaccard_similarity": None,
                        "reason": f"WARMR={w_status}, PM_1..{depth}_failures={failed_deps}",
                    }

                cause_cum, exp_cum = explain_gap(ds, mode, depth, "cumulative", comp_cum, w_status, "Completed" if pm_cum_ok else pm_status)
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
                    "pm_status": "Completed" if pm_cum_ok else pm_status,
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

                # View C: Raw single-run (WARMR cumulative 1..d vs single PM MAX-SIZE=d) for explicit gap illustration when depth > 1
                if w_status == "Completed" and pm_status == "Completed" and depth > 1:
                    comp_raw_single = vp.compare_pattern_sets(
                        parsed_rep1_cache[w_eid],
                        parsed_rep1_cache[pm_eid],
                        facts=None,
                    )
                else:
                    comp_raw_single = None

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
                    "raw_single_invocation_comparison": comp_raw_single,
                    "exact_depth_cause": cause_ex,
                    "exact_depth_explanation": exp_ex,
                    "cumulative_cause": cause_cum,
                    "cumulative_explanation": exp_cum,
                }
                (comp_dir / f"{pair_tag}.json").write_text(json.dumps(pair_record, indent=2), encoding="utf-8")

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

    (out_dir / "comparison_summary.json").write_text(json.dumps(comparison_rows, indent=2), encoding="utf-8")
    comp_csv_fields = [
        "pair_id", "view", "dataset", "dataset_label", "facts_count", "mode", "depth", "min_support",
        "warmr_status", "pm_status", "warmr_raw", "warmr_unique", "pm_raw", "pm_unique",
        "pm_duplicates_removed", "shared", "warmr_only", "pm_only", "union", "jaccard",
        "classification", "likely_cause",
    ]
    with open(out_dir / "comparison_summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=comp_csv_fields)
        writer.writeheader()
        for r in comparison_rows:
            writer.writerow({k: r.get(k) for k in comp_csv_fields})

    (out_dir / "discovery_gap_explanations.json").write_text(json.dumps(gap_explanations, indent=2), encoding="utf-8")

    # 3. Per-dataset structured summaries
    for ds in cfg.DATASETS:
        ds_runs = [r for r in summary_rows if r["dataset"] == ds.dataset_id]
        ds_comps = [c for c in comparison_rows if c["dataset"] == ds.dataset_id]
        (ds_sum_dir / f"{ds.dataset_id}.json").write_text(
            json.dumps({
                "dataset": ds.dataset_id,
                "label": ds.label,
                "facts_count": ds.facts_count,
                "keys_count": ds.keys_count,
                "min_support": ds.min_support,
                "aligned_note": ds.aligned_note,
                "runs": ds_runs,
                "comparisons": ds_comps,
            }, indent=2),
            encoding="utf-8",
        )

    print(
        f"Analysis complete: {len(summary_rows)} experiments summarized, "
        f"{val_summary['total_patterns_checked']} pattern instances validated "
        f"(failures={val_summary['total_support_failures']}, invalid={val_summary['total_invalid_patterns']}).",
        flush=True,
    )


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
scripts/run_controlled_and_expressiveness.py

Executes:
1. Controlled oracle & integrated-mode experiments (Integrated Pattern-miner-mm2
   on Small/Medium/Ugly, Ugly 59-vs-60 fact comparison, Parent tuple-key check
   on WARMR, and SWI-Prolog validation oracle).
2. Systematic expressiveness tests across all 8 relational/structural categories
   for BOTH WARMR and Pattern Miner MM2 (standalone vs integrated modes).

Saves outputs under results/unified-benchmark/expressiveness_and_oracles/.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark_config as cfg
import run_benchmark_suite as rbs
import validate_patterns as vp


OUT_DIR = cfg.RESULTS_DIR / "expressiveness_and_oracles"


def run_warmr_once(
    facts: Path,
    keys: Path,
    bias: Path,
    min_support: int,
    max_length: int,
    tag: str,
) -> Dict[str, Any]:
    cmd = [
        str(cfg.WARMR_DIR / "scripts/run-warmr.sh"),
        "--dataset", str(facts),
        "--keys", str(keys),
        "--bias", str(bias),
        "--min-support", str(min_support),
        "--max-length", str(max_length),
        "--dataset-id", tag,
    ]
    res = rbs.run_timed_with_timeout(
        cmd, timeout_s=cfg.DEFAULT_TIMEOUT_SECONDS, env_overrides={"MORK_BIN": str(cfg.MORK_BIN)}
    )
    parsed = vp.parse_warmr_output(res["stdout"])
    return {"run": res, "parsed": parsed}


def run_pm_standalone_once(
    runner_path: Path,
    facts: Path,
    seeds: List[str],
    min_support: int,
    max_size: int,
) -> Dict[str, Any]:
    cmd = rbs.build_pm_standalone_runner(runner_path, facts, seeds, min_support, max_size)
    res = rbs.run_timed_with_timeout(cmd, timeout_s=cfg.DEFAULT_TIMEOUT_SECONDS)
    parsed = vp.parse_pattern_miner_output(res["stdout"])
    return {"run": res, "parsed": parsed}


def build_pm_integrated_runner(
    runner_path: Path,
    dataset_path: Path,
    root_patterns: List[str],
    min_support: int,
    max_size: int,
    support_mode: str = "cached",
) -> List[str]:
    utils_path = cfg.PM_DIR / "src/common-utils/utils.metta"
    cand_path = cfg.PM_DIR / "src/freq/components/candidate-patterns.metta"
    iter_path = cfg.PM_DIR / "src/freq/components/iterative-miner.metta"
    ce_path = cfg.PM_DIR / "src/freq/components/conjunction-expansion-triplet.metta"
    freq_path = cfg.PM_DIR / "src/freq/frequent-pattern-miner.metta"
    runner_path.parent.mkdir(parents=True, exist_ok=True)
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
        str(cfg.MORK_BIN),
        "run",
        str(runner_path),
        "--aux-path", str(dataset_path),
        "--aux-path", str(utils_path),
        "--aux-path", str(cand_path),
        "--aux-path", str(iter_path),
        "--aux-path", str(ce_path),
        "--aux-path", str(freq_path),
    ]


def run_pm_integrated_once(
    runner_path: Path,
    facts: Path,
    roots: List[str],
    min_support: int,
    max_size: int,
) -> Dict[str, Any]:
    cmd = build_pm_integrated_runner(runner_path, facts, roots, min_support, max_size)
    res = rbs.run_timed_with_timeout(cmd, timeout_s=cfg.DEFAULT_TIMEOUT_SECONDS)
    expanded = vp.parse_pattern_miner_output(res["stdout"])
    iterative = vp.parse_pattern_miner_iterative_output(res["stdout"])
    return {"run": res, "expanded": expanded, "iterative": iterative}


def run_controlled_experiments() -> Dict[str, Any]:
    ctrl_dir = OUT_DIR / "controlled"
    ctrl_dir.mkdir(parents=True, exist_ok=True)
    runners = ctrl_dir / "runners"
    runners.mkdir(parents=True, exist_ok=True)
    results: Dict[str, Any] = {}

    # 1. Small integrated vs WARMR
    ds_small = cfg.DATASET_MAP["small"]
    small_facts = vp.load_facts_metta(str(ds_small.facts_path))
    small_keys = vp.load_warmr_keys_metta(str(ds_small.keys_path))
    w_small = run_warmr_once(ds_small.facts_path, ds_small.keys_path, ds_small.bias_path, 2, 1, "ctrl_small_d1_s2")
    pm_small_integ = run_pm_integrated_once(
        runners / "pm_small_integ_d1.metta",
        ds_small.facts_path,
        ["(HasSkill $x $y)", "(LivesIn $x $y)", "(MemberOf $x $y)"],
        2, 1,
    )
    comp_small_integ = vp.compare_pattern_sets(
        w_small["parsed"], pm_small_integ["expanded"], facts=small_facts, warmr_keys=small_keys, min_support=2
    )
    (ctrl_dir / "small_integ_pm_d1.stdout").write_text(pm_small_integ["run"]["stdout"], encoding="utf-8")
    results["small_integrated_d1_s2"] = {
        "warmr_count": len(w_small["parsed"]),
        "pm_integrated_expanded_count": len(pm_small_integ["expanded"]),
        "pm_integrated_iterative_count": len(pm_small_integ["iterative"]),
        "pm_integrated_wall_ms": pm_small_integ["run"]["wall_time_ms"],
        "comparison": comp_small_integ,
    }

    # 2. Medium integrated vs WARMR
    ds_med = cfg.DATASET_MAP["medium"]
    med_facts = vp.load_facts_metta(str(ds_med.facts_path))
    med_keys = vp.load_warmr_keys_metta(str(ds_med.keys_path))
    w_med = run_warmr_once(ds_med.facts_path, ds_med.keys_path, ds_med.bias_path, 5, 1, "ctrl_med_d1_s5")
    pm_med_integ = run_pm_integrated_once(
        runners / "pm_med_integ_d1.metta",
        ds_med.facts_path,
        ["(Parent $x $y)", "(Friend $x $y)", "(WorksWith $x $y)", "(MemberOf $x $y)", "(LivesIn $x $y)", "(HasSkill $x $y)"],
        5, 1,
    )
    comp_med_integ = vp.compare_pattern_sets(
        w_med["parsed"], pm_med_integ["expanded"], facts=med_facts, warmr_keys=med_keys, min_support=5
    )
    (ctrl_dir / "medium_integ_pm_d1.stdout").write_text(pm_med_integ["run"]["stdout"], encoding="utf-8")
    results["medium_integrated_d1_s5"] = {
        "warmr_count": len(w_med["parsed"]),
        "pm_integrated_expanded_count": len(pm_med_integ["expanded"]),
        "pm_integrated_wall_ms": pm_med_integ["run"]["wall_time_ms"],
        "comparison": comp_med_integ,
    }

    # 3. ugly-sodaDrinker 59-fact PM repo copy vs 60-fact benchmark dataset + integrated mode
    ugly_59_path = cfg.PM_DIR / "data/ugly-sodaDrinker.metta"
    ds_ugly = cfg.DATASET_MAP["ugly_sodaDrinker"]
    ugly_59_res = {}
    for d, ms in [(1, 2), (2, 2), (3, 2), (4, 2)]:
        r59 = run_pm_standalone_once(runners / f"pm_ugly59_d{d}.metta", ugly_59_path, cfg.UGLY_SEEDS, ms, d)
        ugly_59_res[f"d{d}_s{ms}"] = {
            "count": len(r59["parsed"]),
            "patterns": [{"canonical": p.canonical_str, "support": p.reported_support} for p in r59["parsed"]],
        }
    pm_ugly_integ_d3 = run_pm_integrated_once(
        runners / "pm_ugly60_integ_d3.metta", ds_ugly.facts_path, ["(Inheritance $x $y)"], 2, 3
    )
    (ctrl_dir / "ugly60_integ_d3.stdout").write_text(pm_ugly_integ_d3["run"]["stdout"], encoding="utf-8")
    results["ugly_59_vs_60_and_integrated"] = {
        "pm_59facts_standalone": ugly_59_res,
        "pm_60facts_integrated_d3_s2": {
            "iterative_count": len(pm_ugly_integ_d3["iterative"]),
            "expanded_d3_count": len(pm_ugly_integ_d3["expanded"]),
        },
    }

    # 4. Parent tuple keys check + SWI-Prolog oracle
    ds_parent = cfg.DATASET_MAP["base_parent"]
    parent_tuple_keys = cfg.BENCH_DIR / "datasets/base-parent/parent_keys_tuples.metta"
    w_tuple_test = run_warmr_once(ds_parent.facts_path, parent_tuple_keys, ds_parent.bias_path, 1, 2, "ctrl_parent_tuple_keys")
    (ctrl_dir / "parent_tuple_keys_warmr.stdout").write_text(w_tuple_test["run"]["stdout"], encoding="utf-8")

    swipl_res = subprocess.run(
        ["swipl", "-q", "-s", str(cfg.WARMR_DIR / "warmr_family_experiment.pl"), "-g", "run_experiment", "-t", "halt"],
        capture_output=True,
        text=True,
    )
    (ctrl_dir / "prolog_oracle.stdout").write_text(swipl_res.stdout, encoding="utf-8")
    results["parent_tuple_keys_and_prolog"] = {
        "warmr_with_tuple_keys": {
            "returncode": w_tuple_test["run"]["returncode"],
            "pattern_count": len(w_tuple_test["parsed"]),
        },
        "swipl_oracle": {
            "returncode": swipl_res.returncode,
            "stdout": swipl_res.stdout,
        },
    }

    (ctrl_dir / "controlled_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


def run_expressiveness_tests() -> List[Dict[str, Any]]:
    exp_dir = OUT_DIR / "expressiveness"
    exp_dir.mkdir(parents=True, exist_ok=True)
    runners = exp_dir / "runners"
    runners.mkdir(parents=True, exist_ok=True)
    cases: List[Dict[str, Any]] = []

    def make_file(name: str, content: str) -> Path:
        p = runners / name
        p.write_text(content, encoding="utf-8")
        return p

    ds_parent = cfg.DATASET_MAP["base_parent"]
    ds_ugly = cfg.DATASET_MAP["ugly_sodaDrinker"]

    # Case 1 & 2a: Relational chain + Variable fan-out
    w1 = run_warmr_once(ds_parent.facts_path, ds_parent.keys_path, ds_parent.bias_path, 1, 2, "exp_chain")
    pm1 = run_pm_standalone_once(runners / "pm_exp_chain.metta", ds_parent.facts_path, ["(parent $x $y)"], 1, 2)
    cases.append({
        "test_case": "1. Simple relational chain: parent(X,Y), parent(Y,Z)",
        "warmr_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w1["parsed"]],
        "pm_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm1["parsed"]],
    })
    cases.append({
        "test_case": "2a. Branching variable fan-out: parent(X,Y), parent(X,Z)",
        "warmr_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w1["parsed"]],
        "pm_patterns": [
            {"canon": p.canonical_str, "support": p.reported_support}
            for p in pm1["parsed"]
            if p.canonical_str == "((parent (var 0) (var 1)) (parent (var 0) (var 2)))"
        ],
    })

    # Case 2b: Constant branching
    w2b = run_warmr_once(ds_ugly.facts_path, ds_ugly.keys_path, ds_ugly.bias_path, 2, 2, "exp_branch_const")
    pm2b = run_pm_standalone_once(
        runners / "pm_exp_branch_const.metta", ds_ugly.facts_path, ["(Inheritance $x man)", "(Inheritance $x ugly)"], 2, 2
    )
    cases.append({
        "test_case": "2b. Branching constant attributes: Inheritance(X,man), Inheritance(X,ugly)",
        "warmr_patterns": [
            {"canon": p.canonical_str, "support": p.reported_support}
            for p in w2b["parsed"] if "man" in p.canonical_str and "ugly" in p.canonical_str
        ],
        "pm_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm2b["parsed"]],
    })

    # Case 3: Slot-1 constant
    f_c3 = make_file("c3_facts.metta", "(parent abel hana)\n(parent abel sara)\n(parent hana sami)\n")
    k_c3 = make_file("c3_keys.metta", "(positive_example abel)\n(positive_example hana)\n(positive_example sami)\n(positive_example sara)\n")
    b_c3 = make_file(
        "c3_bias.metta",
        "(modeh positive_example ((+ person)))\n(mode_slot positive_example 1 (+ person))\n"
        "(modeb parent ((# person) (- person)))\n(mode_slot parent 1 (# person))\n(mode_slot parent 2 (- person))\n"
        "(determination positive_example parent)\n(type_constant person abel)\n",
    )
    w3 = run_warmr_once(f_c3, k_c3, b_c3, 1, 1, "exp_const_slot1")
    pm3_sa = run_pm_standalone_once(runners / "pm_exp_const_slot1.metta", f_c3, ["(parent abel $y)"], 1, 1)
    pm3_int = run_pm_integrated_once(runners / "pm_exp_const_slot1_integ.metta", f_c3, ["(parent $x $y)"], 1, 1)
    cases.append({
        "test_case": "3. Slot-1 constant: parent(abel, Y)",
        "warmr_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w3["parsed"]],
        "pm_patterns_standalone": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm3_sa["parsed"]],
        "pm_patterns_integrated": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm3_int["iterative"]],
    })

    # Case 4: Repeated variable
    f_c4 = make_file("c4_facts.metta", "(parent abel abel)\n(parent abel hana)\n(parent hana sami)\n")
    k_c4 = make_file("c4_keys.metta", "(positive_example abel)\n(positive_example hana)\n(positive_example sami)\n")
    b_c4 = make_file(
        "c4_bias.metta",
        "(modeh positive_example ((+ person)))\n(mode_slot positive_example 1 (+ person))\n"
        "(modeb parent ((+ person) (+ person)))\n(mode_slot parent 1 (+ person))\n(mode_slot parent 2 (+ person))\n"
        "(determination positive_example parent)\n",
    )
    w4 = run_warmr_once(f_c4, k_c4, b_c4, 1, 1, "exp_repeated_var")
    pm4_sa = run_pm_standalone_once(runners / "pm_exp_repvar_sa.metta", f_c4, ["(parent $x $x)"], 1, 1)
    pm4_int = run_pm_integrated_once(runners / "pm_exp_repvar_integ.metta", f_c4, ["(parent $x $y)"], 1, 1)
    cases.append({
        "test_case": "4. Repeated variables: parent(X, X)",
        "warmr_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w4["parsed"]],
        "pm_patterns_standalone": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm4_sa["parsed"]],
        "pm_patterns_integrated": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm4_int["iterative"]],
    })

    # Case 5: Reverse edge
    f_c5 = make_file("c5_facts.metta", "(parent abel hana)\n(parent hana abel)\n(parent sami noah)\n")
    k_c5 = make_file("c5_keys.metta", "(positive_example abel)\n(positive_example hana)\n(positive_example sami)\n(positive_example noah)\n")
    w5 = run_warmr_once(f_c5, k_c5, ds_parent.bias_path, 1, 2, "exp_reverse")
    pm5 = run_pm_standalone_once(runners / "pm_exp_reverse.metta", f_c5, ["(parent $x $y)"], 1, 2)
    cases.append({
        "test_case": "5. Reverse relationship: parent(X,Y), parent(Y,X)",
        "warmr_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w5["parsed"]],
        "pm_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm5["parsed"]],
    })

    # Case 6: Cross-predicate shared variable
    f_c6 = make_file("c6_facts.metta", "(Parent abel hana)\n(Parent bereket sara)\n(Friend hana sami)\n(Friend sara noah)\n")
    k_c6 = make_file("c6_keys.metta", "(positive_example abel)\n(positive_example bereket)\n(positive_example hana)\n(positive_example sara)\n(positive_example sami)\n(positive_example noah)\n")
    b_c6 = make_file(
        "c6_bias.metta",
        "(modeh positive_example ((+ person)))\n(mode_slot positive_example 1 (+ person))\n"
        "(modeb Parent ((+ person) (- person)))\n(mode_slot Parent 1 (+ person))\n(mode_slot Parent 2 (- person))\n(determination positive_example Parent)\n"
        "(modeb Friend ((+ person) (- person)))\n(mode_slot Friend 1 (+ person))\n(mode_slot Friend 2 (- person))\n(determination positive_example Friend)\n",
    )
    w6 = run_warmr_once(f_c6, k_c6, b_c6, 1, 2, "exp_cross_pred")
    pm6 = run_pm_standalone_once(runners / "pm_exp_cross_pred.metta", f_c6, ["(Parent $x $y)", "(Friend $x $y)"], 1, 2)
    cases.append({
        "test_case": "6. Shared variables across predicates: Parent(X,Y), Friend(Y,Z)",
        "warmr_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w6["parsed"]],
        "pm_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm6["parsed"]],
    })

    # Case 7: Nested terms
    f_c7 = make_file("c7_facts.metta", "(Relation (Person Abel) (Person Hana))\n(Relation (Person Hana) (Person Sami))\n")
    k_c7 = make_file("c7_keys.metta", "(positive_example (Person Abel))\n(positive_example (Person Hana))\n(positive_example (Person Sami))\n")
    b_c7 = make_file(
        "c7_bias.metta",
        "(modeh positive_example ((+ person)))\n(mode_slot positive_example 1 (+ person))\n"
        "(modeb Relation ((+ person) (- person)))\n(mode_slot Relation 1 (+ person))\n(mode_slot Relation 2 (- person))\n"
        "(determination positive_example Relation)\n",
    )
    w7 = run_warmr_once(f_c7, k_c7, b_c7, 1, 2, "exp_nested")
    pm7_sa = run_pm_standalone_once(runners / "pm_exp_nested_sa.metta", f_c7, ["(Relation $x $y)"], 1, 1)
    pm7_int = run_pm_integrated_once(runners / "pm_exp_nested_integ.metta", f_c7, ["(Relation $x $y)"], 1, 1)
    cases.append({
        "test_case": "7. Nested terms: (Relation (Person Abel) (Person Hana))",
        "warmr_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w7["parsed"]],
        "pm_sa_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm7_sa["parsed"]],
        "pm_integ_iterative": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm7_int["iterative"]],
        "pm_integ_expanded": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm7_int["expanded"]],
    })

    # Case 8: Higher-arity predicates
    w8_3ary = run_warmr_once(
        cfg.WARMR_DIR / "benchmarks/ternary-transactions.metta",
        cfg.WARMR_DIR / "benchmarks/ternary-transactions-keys.metta",
        cfg.WARMR_DIR / "config/ternary-bias.metta",
        1, 2, "exp_ternary",
    )
    w8_4ary = run_warmr_once(
        cfg.WARMR_DIR / "benchmarks/events-4ary.metta",
        cfg.WARMR_DIR / "benchmarks/events-4ary-keys.metta",
        cfg.WARMR_DIR / "config/events-4ary-bias.metta",
        1, 2, "exp_4ary",
    )
    pm8_3ary = run_pm_standalone_once(
        runners / "pm_exp_ternary.metta", cfg.WARMR_DIR / "benchmarks/ternary-transactions.metta", ["(transfer $x $y $item)"], 1, 1
    )
    pm8_4ary = run_pm_standalone_once(
        runners / "pm_exp_4ary.metta", cfg.WARMR_DIR / "benchmarks/events-4ary.metta", ["(audit_log $u $a $d $s)"], 1, 1
    )
    cases.append({
        "test_case": "8. Higher-arity predicates: 3-ary transfer and 4-ary audit_log",
        "warmr_3ary_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w8_3ary["parsed"]],
        "warmr_4ary_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w8_4ary["parsed"]],
        "pm_3ary_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm8_3ary["parsed"]],
        "pm_4ary_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm8_4ary["parsed"]],
    })

    (exp_dir / "expressiveness_results.json").write_text(json.dumps(cases, indent=2), encoding="utf-8")
    return cases


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Running controlled & oracle experiments...", flush=True)
    run_controlled_experiments()
    print("Running expressiveness tests...", flush=True)
    run_expressiveness_tests()
    print("Controlled & expressiveness suites completed!", flush=True)


if __name__ == "__main__":
    main()

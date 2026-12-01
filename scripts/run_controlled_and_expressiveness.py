#!/usr/bin/env python3
"""
scripts/run_controlled_and_expressiveness.py

Executes:
1. Controlled aligned experiments (Small aligned, Medium aligned, Ugly 59 vs 60 facts,
   Parent tuple-key check, and SWI-Prolog validation oracle).
2. Systematic expressiveness tests across all 8 required relational/structural categories
   for BOTH WARMR and Pattern Miner MM2 (distinguishing standalone vs integrated modes).

Saves all outputs, commands, raw logs, and independent validations under
results/independent-validation/.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_patterns as vp
import run_independent_validation as riv


BENCH_DIR = riv.BENCH_DIR
WARMR_DIR = riv.WARMR_DIR
PM_DIR = riv.PM_DIR
MAIN_MORK_BIN = riv.MAIN_MORK_BIN
OUT_DIR = riv.OUT_DIR


def run_warmr_once(
    facts: Path,
    keys: Path,
    bias: Path,
    min_support: int,
    max_length: int,
    tag: str,
) -> Dict[str, Any]:
    cmd = [
        str(WARMR_DIR / "scripts/run-warmr.sh"),
        "--dataset", str(facts),
        "--keys", str(keys),
        "--bias", str(bias),
        "--min-support", str(min_support),
        "--max-length", str(max_length),
        "--dataset-id", tag,
    ]
    res = riv.run_timed(cmd, env_overrides={"MORK_BIN": str(MAIN_MORK_BIN)})
    parsed = vp.parse_warmr_output(res["stdout"])
    return {"run": res, "parsed": parsed}


def run_pm_standalone_once(
    runner_path: Path,
    facts: Path,
    seeds: List[str],
    min_support: int,
    max_size: int,
) -> Dict[str, Any]:
    cmd = riv.build_pm_standalone_runner(runner_path, facts, seeds, min_support, max_size)
    res = riv.run_timed(cmd)
    parsed = vp.parse_pattern_miner_output(res["stdout"])
    return {"run": res, "parsed": parsed}


def run_pm_integrated_once(
    runner_path: Path,
    facts: Path,
    roots: List[str],
    min_support: int,
    max_size: int,
) -> Dict[str, Any]:
    cmd = riv.build_pm_integrated_runner(runner_path, facts, roots, min_support, max_size)
    res = riv.run_timed(cmd)
    expanded = vp.parse_pattern_miner_output(res["stdout"])
    iterative = vp.parse_pattern_miner_iterative_output(res["stdout"])
    return {"run": res, "expanded": expanded, "iterative": iterative}


def run_controlled_experiments() -> Dict[str, Any]:
    ctrl_dir = OUT_DIR / "controlled_experiments"
    ctrl_dir.mkdir(parents=True, exist_ok=True)
    runners = ctrl_dir / "runners"
    runners.mkdir(parents=True, exist_ok=True)
    results: Dict[str, Any] = {}

    # ------------------------------------------------------------------
    # C1. Small aligned: constant-grounded standalone seeds + integrated
    # ------------------------------------------------------------------
    small_facts_path = BENCH_DIR / "datasets/small/small.metta"
    small_keys_path = BENCH_DIR / "datasets/small/small_keys.metta"
    small_bias_path = BENCH_DIR / "datasets/small/small_bias.metta"
    small_facts = vp.load_facts_metta(str(small_facts_path))
    small_keys = vp.load_warmr_keys_metta(str(small_keys_path))

    # Extract all constant seeds matching small_bias.metta
    small_const_seeds: List[str] = []
    for e in vp.load_facts_metta(str(small_bias_path)):
        if isinstance(e, list) and len(e) == 3 and e[0] == "type_constant":
            ctype, cval = e[1], e[2]
            if ctype == "org":
                small_const_seeds.append(f"(MemberOf $x {cval})")
            elif ctype == "location":
                small_const_seeds.append(f"(LivesIn $x {cval})")
            elif ctype == "skill":
                small_const_seeds.append(f"(HasSkill $x {cval})")

    w_small = run_warmr_once(small_facts_path, small_keys_path, small_bias_path, 2, 1, "ctrl_small_d1_s2")
    pm_small_const = run_pm_standalone_once(runners / "pm_small_const_d1.metta", small_facts_path, small_const_seeds, 2, 1)
    pm_small_integ = run_pm_integrated_once(
        runners / "pm_small_integ_d1.metta",
        small_facts_path,
        ["(HasSkill $x $y)", "(LivesIn $x $y)", "(MemberOf $x $y)"],
        2,
        1,
    )
    comp_small_const = vp.compare_pattern_sets(w_small["parsed"], pm_small_const["parsed"], facts=small_facts, warmr_keys=small_keys, min_support=2)
    comp_small_integ = vp.compare_pattern_sets(w_small["parsed"], pm_small_integ["expanded"], facts=small_facts, warmr_keys=small_keys, min_support=2)

    (ctrl_dir / "small_const_pm_d1.stdout").write_text(pm_small_const["run"]["stdout"], encoding="utf-8")
    (ctrl_dir / "small_integ_pm_d1.stdout").write_text(pm_small_integ["run"]["stdout"], encoding="utf-8")
    results["small_aligned_d1_s2"] = {
        "warmr_count": len(w_small["parsed"]),
        "pm_standalone_const_seeds_count": len(small_const_seeds),
        "pm_standalone_const_output_count": len(pm_small_const["parsed"]),
        "pm_integrated_expanded_count": len(pm_small_integ["expanded"]),
        "pm_integrated_iterative_count": len(pm_small_integ["iterative"]),
        "comparison_warmr_vs_pm_const_seeds": comp_small_const,
        "comparison_warmr_vs_pm_integrated": comp_small_integ,
    }

    # ------------------------------------------------------------------
    # C2. Medium aligned: all 6 predicates + all 25 constant seeds
    # ------------------------------------------------------------------
    med_facts_path = BENCH_DIR / "datasets/medium/medium.metta"
    med_keys_path = BENCH_DIR / "datasets/medium/medium_keys.metta"
    med_bias_path = BENCH_DIR / "datasets/medium/medium_bias.metta"
    med_facts = vp.load_facts_metta(str(med_facts_path))
    med_keys = vp.load_warmr_keys_metta(str(med_keys_path))

    med_aligned_seeds = ["(Parent $x $y)", "(Friend $x $y)", "(WorksWith $x $y)"]
    for e in vp.load_facts_metta(str(med_bias_path)):
        if isinstance(e, list) and len(e) == 3 and e[0] == "type_constant":
            ctype, cval = e[1], e[2]
            if ctype == "org":
                med_aligned_seeds.append(f"(MemberOf $x {cval})")
            elif ctype == "location":
                med_aligned_seeds.append(f"(LivesIn $x {cval})")
            elif ctype == "skill":
                med_aligned_seeds.append(f"(HasSkill $x {cval})")

    w_med = run_warmr_once(med_facts_path, med_keys_path, med_bias_path, 5, 1, "ctrl_med_d1_s5")
    pm_med_aligned = run_pm_standalone_once(runners / "pm_med_aligned_d1.metta", med_facts_path, med_aligned_seeds, 5, 1)
    pm_med_integ = run_pm_integrated_once(
        runners / "pm_med_integ_d1.metta",
        med_facts_path,
        ["(Parent $x $y)", "(Friend $x $y)", "(WorksWith $x $y)", "(MemberOf $x $y)", "(LivesIn $x $y)", "(HasSkill $x $y)"],
        5,
        1,
    )
    comp_med_aligned = vp.compare_pattern_sets(w_med["parsed"], pm_med_aligned["parsed"], facts=med_facts, warmr_keys=med_keys, min_support=5)
    comp_med_integ = vp.compare_pattern_sets(w_med["parsed"], pm_med_integ["expanded"], facts=med_facts, warmr_keys=med_keys, min_support=5)

    (ctrl_dir / "medium_aligned_pm_d1.stdout").write_text(pm_med_aligned["run"]["stdout"], encoding="utf-8")
    (ctrl_dir / "medium_integ_pm_d1.stdout").write_text(pm_med_integ["run"]["stdout"], encoding="utf-8")
    results["medium_aligned_d1_s5"] = {
        "warmr_count": len(w_med["parsed"]),
        "pm_aligned_seeds_count": len(med_aligned_seeds),
        "pm_aligned_output_count": len(pm_med_aligned["parsed"]),
        "pm_aligned_wall_ms": pm_med_aligned["run"]["wall_time_ms"],
        "pm_integrated_expanded_count": len(pm_med_integ["expanded"]),
        "pm_integrated_wall_ms": pm_med_integ["run"]["wall_time_ms"],
        "comparison_warmr_vs_pm_aligned": comp_med_aligned,
        "comparison_warmr_vs_pm_integrated": comp_med_integ,
    }

    # ------------------------------------------------------------------
    # C3. ugly-sodaDrinker: PM repo 59-fact file vs WARMR 60-fact file, plus integrated mode
    # ------------------------------------------------------------------
    ugly_59_path = PM_DIR / "data/ugly-sodaDrinker.metta"
    ugly_60_path = WARMR_DIR / "benchmarks/ugly-sodaDrinker.metta"
    ugly_seeds = [
        "(Inheritance $x human)",
        "(Inheritance $x man)",
        "(Inheritance $x woman)",
        "(Inheritance $x ugly)",
        "(Inheritance $x sodaDrinker)",
    ]
    ugly_59_res = {}
    for d, ms in [(1, 1), (2, 2), (3, 2)]:
        r59 = run_pm_standalone_once(runners / f"pm_ugly59_d{d}.metta", ugly_59_path, ugly_seeds, ms, d)
        ugly_59_res[f"d{d}_s{ms}"] = {
            "count": len(r59["parsed"]),
            "patterns": [{"canonical": p.canonical_str, "support": p.reported_support} for p in r59["parsed"]],
        }
    pm_ugly_integ_d3 = run_pm_integrated_once(runners / "pm_ugly60_integ_d3.metta", ugly_60_path, ["(Inheritance $x $y)"], 2, 3)
    (ctrl_dir / "ugly60_integ_d3.stdout").write_text(pm_ugly_integ_d3["run"]["stdout"], encoding="utf-8")
    results["ugly_59_vs_60_and_integrated"] = {
        "pm_59facts_standalone": ugly_59_res,
        "pm_60facts_integrated_d3_s2": {
            "iterative_count": len(pm_ugly_integ_d3["iterative"]),
            "expanded_d3_count": len(pm_ugly_integ_d3["expanded"]),
            "iterative_patterns": [{"canonical": p.canonical_str, "support": p.reported_support} for p in pm_ugly_integ_d3["iterative"]],
            "expanded_d3_patterns": [{"canonical": p.canonical_str, "support": p.reported_support} for p in pm_ugly_integ_d3["expanded"]],
        },
    }

    # ------------------------------------------------------------------
    # C4. Parent: tuple keys check on WARMR + SWI-Prolog oracle check
    # ------------------------------------------------------------------
    parent_lc = BENCH_DIR / "datasets/base-parent/parent_lowercase.metta"
    parent_tuple_keys = BENCH_DIR / "datasets/base-parent/parent_keys_tuples.metta"
    parent_bias = WARMR_DIR / "config/family-bias.metta"
    w_tuple_test = run_warmr_once(parent_lc, parent_tuple_keys, parent_bias, 1, 2, "ctrl_parent_tuple_keys")
    (ctrl_dir / "parent_tuple_keys_warmr.stdout").write_text(w_tuple_test["run"]["stdout"], encoding="utf-8")

    swipl_res = subprocess.run(
        ["swipl", "-q", "-s", str(WARMR_DIR / "warmr_family_experiment.pl"), "-g", "run_experiment", "-t", "halt"],
        capture_output=True,
        text=True,
    )
    (ctrl_dir / "prolog_oracle.stdout").write_text(swipl_res.stdout, encoding="utf-8")
    results["parent_tuple_keys_and_prolog"] = {
        "warmr_with_tuple_keys": {
            "returncode": w_tuple_test["run"]["returncode"],
            "pattern_count": len(w_tuple_test["parsed"]),
            "patterns": [p.raw_line for p in w_tuple_test["parsed"]],
            "stdout_tail": w_tuple_test["run"]["stdout"].splitlines()[-10:],
        },
        "swipl_oracle": {
            "returncode": swipl_res.returncode,
            "stdout": swipl_res.stdout,
        },
    }

    (ctrl_dir / "controlled_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


def run_expressiveness_tests() -> List[Dict[str, Any]]:
    exp_dir = OUT_DIR / "expressiveness_tests"
    exp_dir.mkdir(parents=True, exist_ok=True)
    runners = exp_dir / "runners"
    runners.mkdir(parents=True, exist_ok=True)
    cases: List[Dict[str, Any]] = []

    def make_file(name: str, content: str) -> Path:
        p = runners / name
        p.write_text(content, encoding="utf-8")
        return p

    # Case 1: Simple relational chain Parent(X,Y), Parent(Y,Z)
    f_parent = WARMR_DIR / "data.metta"
    k_parent = WARMR_DIR / "benchmarks/family-keys.metta"
    b_parent = WARMR_DIR / "config/family-bias.metta"
    w1 = run_warmr_once(f_parent, k_parent, b_parent, 1, 2, "exp_chain")
    pm1 = run_pm_standalone_once(runners / "pm_exp_chain.metta", f_parent, ["(parent $x $y)"], 1, 2)
    cases.append({
        "test_case": "1. Simple relational chain: parent(X,Y), parent(Y,Z)",
        "dataset": str(f_parent),
        "expected": "Both discover ((parent (var 0) (var 1)) (parent (var 1) (var 2))); WARMR support=2 (keys abel,bereket), PM support=3 (valuations)",
        "warmr_cmd": " ".join(w1["run"]["cmd"]),
        "warmr_exit": w1["run"]["returncode"],
        "warmr_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w1["parsed"]],
        "pm_cmd": " ".join(pm1["run"]["cmd"]),
        "pm_exit": pm1["run"]["returncode"],
        "pm_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm1["parsed"]],
    })

    # Case 2: Branching patterns (Sibling fan-out parent(X,Y), parent(X,Z) & attribute branching)
    cases.append({
        "test_case": "2a. Branching variable fan-out: parent(X,Y), parent(X,Z)",
        "dataset": str(f_parent),
        "expected": "WARMR omits (redundant under key-projection and - mode only chains on var 1); PM discovers ((parent (var 0) (var 1)) (parent (var 0) (var 2))) support=7",
        "warmr_cmd": " ".join(w1["run"]["cmd"]),
        "warmr_exit": w1["run"]["returncode"],
        "warmr_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w1["parsed"]],
        "pm_cmd": " ".join(pm1["run"]["cmd"]),
        "pm_exit": pm1["run"]["returncode"],
        "pm_patterns": [
            {"canon": p.canonical_str, "support": p.reported_support}
            for p in pm1["parsed"]
            if p.canonical_str == "((parent (var 0) (var 1)) (parent (var 0) (var 2)))"
        ],
    })

    w2b = run_warmr_once(
        WARMR_DIR / "benchmarks/ugly-sodaDrinker.metta",
        WARMR_DIR / "benchmarks/ugly-sodaDrinker-keys.metta",
        WARMR_DIR / "config/mm2-bias.metta",
        2, 2, "exp_branch_const",
    )
    pm2b = run_pm_standalone_once(
        runners / "pm_exp_branch_const.metta",
        WARMR_DIR / "benchmarks/ugly-sodaDrinker.metta",
        ["(Inheritance $x man)", "(Inheritance $x ugly)"],
        2, 2,
    )
    cases.append({
        "test_case": "2b. Branching constant attributes: Inheritance(X,man), Inheritance(X,ugly)",
        "dataset": str(WARMR_DIR / "benchmarks/ugly-sodaDrinker.metta"),
        "expected": "Both discover ((Inheritance (var 0) man) (Inheritance (var 0) ugly)) with support=5",
        "warmr_cmd": " ".join(w2b["run"]["cmd"]),
        "warmr_exit": w2b["run"]["returncode"],
        "warmr_patterns": [
            {"canon": p.canonical_str, "support": p.reported_support}
            for p in w2b["parsed"]
            if "man" in p.canonical_str and "ugly" in p.canonical_str
        ],
        "pm_cmd": " ".join(pm2b["run"]["cmd"]),
        "pm_exit": pm2b["run"]["returncode"],
        "pm_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm2b["parsed"]],
    })

    # Case 3: Constants (both slot-2 # constant and slot-1 ground constant)
    # Test slot-2 constant on ugly-sodaDrinker, AND test slot-1 constant (parent abel Y)
    f_c3 = make_file("c3_facts.metta", "(parent abel hana)\n(parent abel sara)\n(parent hana sami)\n")
    k_c3 = make_file("c3_keys.metta", "(positive_example abel)\n(positive_example hana)\n(positive_example sami)\n(positive_example sara)\n")
    b_c3 = make_file(
        "c3_bias.metta",
        "(modeh positive_example ((+ person)))\n"
        "(mode_slot positive_example 1 (+ person))\n"
        "(modeb parent ((# person) (- person)))\n"
        "(mode_slot parent 1 (# person))\n"
        "(mode_slot parent 2 (- person))\n"
        "(determination positive_example parent)\n"
        "(type_constant person abel)\n",
    )
    w3_slot1 = run_warmr_once(f_c3, k_c3, b_c3, 1, 1, "exp_const_slot1")
    pm3_slot1 = run_pm_standalone_once(runners / "pm_exp_const_slot1.metta", f_c3, ["(parent abel $y)"], 1, 1)
    pm3_slot1_integ = run_pm_integrated_once(runners / "pm_exp_const_slot1_integ.metta", f_c3, ["(parent $x $y)"], 1, 1)
    cases.append({
        "test_case": "3. Constants (slot-2 # vs slot-1 ground constant parent(abel, Y))",
        "dataset": str(f_c3),
        "expected": "Slot-2 constant supported by both (see 2b). Slot-1 constant: WARMR search-loop ref_root_* has no (#,+/-) rule; PM standalone supports (parent abel (var 0)) support=2 and integrated discovers (parent abel (var 1)) support=2",
        "warmr_cmd": " ".join(w3_slot1["run"]["cmd"]),
        "warmr_exit": w3_slot1["run"]["returncode"],
        "warmr_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w3_slot1["parsed"]],
        "pm_cmd": " ".join(pm3_slot1["run"]["cmd"]),
        "pm_exit": pm3_slot1["run"]["returncode"],
        "pm_patterns_standalone": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm3_slot1["parsed"]],
        "pm_patterns_integrated": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm3_slot1_integ["iterative"]],
    })

    # Case 4: Repeated variables Parent(X, X)
    f_c4 = make_file("c4_facts.metta", "(parent abel abel)\n(parent abel hana)\n(parent hana sami)\n")
    k_c4 = make_file("c4_keys.metta", "(positive_example abel)\n(positive_example hana)\n(positive_example sami)\n")
    b_c4 = make_file(
        "c4_bias.metta",
        "(modeh positive_example ((+ person)))\n"
        "(mode_slot positive_example 1 (+ person))\n"
        "(modeb parent ((+ person) (+ person)))\n"
        "(mode_slot parent 1 (+ person))\n"
        "(mode_slot parent 2 (+ person))\n"
        "(determination positive_example parent)\n",
    )
    w4 = run_warmr_once(f_c4, k_c4, b_c4, 1, 1, "exp_repeated_var")
    pm4_sa = run_pm_standalone_once(runners / "pm_exp_repvar_sa.metta", f_c4, ["(parent $x $x)"], 1, 1)
    pm4_integ = run_pm_integrated_once(runners / "pm_exp_repvar_integ.metta", f_c4, ["(parent $x $y)"], 1, 1)
    cases.append({
        "test_case": "4. Repeated variables: parent(X, X)",
        "dataset": str(f_c4),
        "expected": "WARMR search-loop ref_root_* has no (+,+) rule (returns 0); PM standalone discovers ((parent (var 0) (var 0))) support=1 (and integrated discovers from (parent $x $y) if specialized)",
        "warmr_cmd": " ".join(w4["run"]["cmd"]),
        "warmr_exit": w4["run"]["returncode"],
        "warmr_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w4["parsed"]],
        "pm_cmd": " ".join(pm4_sa["run"]["cmd"]),
        "pm_exit": pm4_sa["run"]["returncode"],
        "pm_patterns_standalone": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm4_sa["parsed"]],
        "pm_patterns_integrated": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm4_integ["iterative"]],
    })

    # Case 5: Reverse relationships Parent(X,Y), Parent(Y,X)
    f_c5 = make_file("c5_facts.metta", "(parent abel hana)\n(parent hana abel)\n(parent sami noah)\n")
    k_c5 = make_file("c5_keys.metta", "(positive_example abel)\n(positive_example hana)\n(positive_example sami)\n(positive_example noah)\n")
    b_c5 = b_parent
    w5 = run_warmr_once(f_c5, k_c5, b_c5, 1, 2, "exp_reverse")
    pm5 = run_pm_standalone_once(runners / "pm_exp_reverse.metta", f_c5, ["(parent $x $y)"], 1, 2)
    cases.append({
        "test_case": "5. Reverse relationship: parent(X,Y), parent(Y,X)",
        "dataset": str(f_c5),
        "expected": "WARMR only generates chain parent(var 0, var 1), parent(var 1, var 2) (no (+,+) reverse rule); PM discovers ((parent (var 0) (var 1)) (parent (var 1) (var 0))) support=2",
        "warmr_cmd": " ".join(w5["run"]["cmd"]),
        "warmr_exit": w5["run"]["returncode"],
        "warmr_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w5["parsed"]],
        "pm_cmd": " ".join(pm5["run"]["cmd"]),
        "pm_exit": pm5["run"]["returncode"],
        "pm_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm5["parsed"]],
    })

    # Case 6: Shared variables across predicates: Parent(X,Y), Friend(Y,Z)
    f_c6 = make_file(
        "c6_facts.metta",
        "(Parent abel hana)\n(Parent bereket sara)\n(Friend hana sami)\n(Friend sara noah)\n",
    )
    k_c6 = make_file(
        "c6_keys.metta",
        "(positive_example abel)\n(positive_example bereket)\n(positive_example hana)\n(positive_example sara)\n(positive_example sami)\n(positive_example noah)\n",
    )
    b_c6 = make_file(
        "c6_bias.metta",
        "(modeh positive_example ((+ person)))\n"
        "(mode_slot positive_example 1 (+ person))\n"
        "(modeb Parent ((+ person) (- person)))\n"
        "(mode_slot Parent 1 (+ person))\n"
        "(mode_slot Parent 2 (- person))\n"
        "(determination positive_example Parent)\n"
        "(modeb Friend ((+ person) (- person)))\n"
        "(mode_slot Friend 1 (+ person))\n"
        "(mode_slot Friend 2 (- person))\n"
        "(determination positive_example Friend)\n",
    )
    w6 = run_warmr_once(f_c6, k_c6, b_c6, 1, 2, "exp_cross_pred")
    pm6 = run_pm_standalone_once(runners / "pm_exp_cross_pred.metta", f_c6, ["(Parent $x $y)", "(Friend $x $y)"], 1, 2)
    cases.append({
        "test_case": "6. Shared variables across predicates: Parent(X,Y), Friend(Y,Z)",
        "dataset": str(f_c6),
        "expected": "Both discover ((Friend (var 1) (var 2)) (Parent (var 0) (var 1))) [equivalent to Parent(0,1),Friend(1,2)] with support=2",
        "warmr_cmd": " ".join(w6["run"]["cmd"]),
        "warmr_exit": w6["run"]["returncode"],
        "warmr_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w6["parsed"]],
        "pm_cmd": " ".join(pm6["run"]["cmd"]),
        "pm_exit": pm6["run"]["returncode"],
        "pm_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm6["parsed"]],
    })

    # Case 7: Nested terms: (Relation (Person Abel) (Person Hana))
    f_c7 = make_file(
        "c7_facts.metta",
        "(Relation (Person Abel) (Person Hana))\n"
        "(Relation (Person Hana) (Person Sami))\n",
    )
    k_c7 = make_file(
        "c7_keys.metta",
        "(positive_example (Person Abel))\n"
        "(positive_example (Person Hana))\n"
        "(positive_example (Person Sami))\n",
    )
    b_c7 = make_file(
        "c7_bias.metta",
        "(modeh positive_example ((+ person)))\n"
        "(mode_slot positive_example 1 (+ person))\n"
        "(modeb Relation ((+ person) (- person)))\n"
        "(mode_slot Relation 1 (+ person))\n"
        "(mode_slot Relation 2 (- person))\n"
        "(determination positive_example Relation)\n",
    )
    w7 = run_warmr_once(f_c7, k_c7, b_c7, 1, 2, "exp_nested")
    pm7_sa = run_pm_standalone_once(runners / "pm_exp_nested_sa.metta", f_c7, ["(Relation $x $y)"], 1, 1)
    pm7_integ = run_pm_integrated_once(runners / "pm_exp_nested_integ.metta", f_c7, ["(Relation $x $y)"], 1, 1)
    cases.append({
        "test_case": "7. Nested terms: (Relation (Person Abel) (Person Hana))",
        "dataset": str(f_c7),
        "expected": "WARMR treats (Person X) only as opaque term if key matches (no internal Person/1 abstraction); PM integrated performs shallow abstraction to (Relation (Person (var 1)) (Person (var 2)))",
        "warmr_cmd": " ".join(w7["run"]["cmd"]),
        "warmr_exit": w7["run"]["returncode"],
        "warmr_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w7["parsed"]],
        "pm_sa_cmd": " ".join(pm7_sa["run"]["cmd"]),
        "pm_sa_exit": pm7_sa["run"]["returncode"],
        "pm_sa_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm7_sa["parsed"]],
        "pm_integ_cmd": " ".join(pm7_integ["run"]["cmd"]),
        "pm_integ_exit": pm7_integ["run"]["returncode"],
        "pm_integ_iterative": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm7_integ["iterative"]],
        "pm_integ_expanded": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm7_integ["expanded"]],
    })

    # Case 8: Higher-arity predicates (3-ary & 4-ary)
    w8_3ary = run_warmr_once(
        WARMR_DIR / "benchmarks/ternary-transactions.metta",
        WARMR_DIR / "benchmarks/ternary-transactions-keys.metta",
        WARMR_DIR / "config/ternary-bias.metta",
        1, 2, "exp_ternary",
    )
    w8_4ary = run_warmr_once(
        WARMR_DIR / "benchmarks/events-4ary.metta",
        WARMR_DIR / "benchmarks/events-4ary-keys.metta",
        WARMR_DIR / "config/events-4ary-bias.metta",
        1, 2, "exp_4ary",
    )
    pm8_3ary = run_pm_standalone_once(
        runners / "pm_exp_ternary.metta",
        WARMR_DIR / "benchmarks/ternary-transactions.metta",
        ["(transfer $x $y $item)"],
        1, 1,
    )
    pm8_4ary = run_pm_standalone_once(
        runners / "pm_exp_4ary.metta",
        WARMR_DIR / "benchmarks/events-4ary.metta",
        ["(audit_log $u $a $d $s)"],
        1, 1,
    )
    cases.append({
        "test_case": "8. Higher-arity predicates: 3-ary transfer and 4-ary audit_log",
        "dataset": f"{WARMR_DIR / 'benchmarks/ternary-transactions.metta'} ; {WARMR_DIR / 'benchmarks/events-4ary.metta'}",
        "expected": "WARMR discovers ternary and 4-ary patterns; PM conjunction-expansion-triplet only matches 3-element triplets ($pred $left $right) and returns 0 patterns for 3-ary/4-ary",
        "warmr_3ary_exit": w8_3ary["run"]["returncode"],
        "warmr_3ary_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w8_3ary["parsed"]],
        "warmr_4ary_exit": w8_4ary["run"]["returncode"],
        "warmr_4ary_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in w8_4ary["parsed"]],
        "pm_3ary_exit": pm8_3ary["run"]["returncode"],
        "pm_3ary_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm8_3ary["parsed"]],
        "pm_4ary_exit": pm8_4ary["run"]["returncode"],
        "pm_4ary_patterns": [{"canon": p.canonical_str, "support": p.reported_support} for p in pm8_4ary["parsed"]],
    })

    (exp_dir / "expressiveness_results.json").write_text(json.dumps(cases, indent=2), encoding="utf-8")
    return cases


def main() -> None:
    print("Running controlled experiments...", flush=True)
    run_controlled_experiments()
    print("Running expressiveness tests...", flush=True)
    run_expressiveness_tests()
    print("Controlled & expressiveness suites completed!", flush=True)


if __name__ == "__main__":
    main()


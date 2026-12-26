#!/usr/bin/env python3
"""
tests/test_benchmark_pipeline.py

Phase 13 automated unit & integration tests validating:
  - S-expression parsing & variable-renaming canonical equivalence
  - Independent support calculation (homomorphic valuations & WARMR key support)
  - Independent ISurp calculation against live MORK output
  - Jaccard similarity & missing-value handling
  - Dataset manifest SHA-256 integrity
  - Normalized outputs & metric consistency across CSV/JSON/report artifacts
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import pytest

BENCH_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH_DIR / "scripts"))

import benchmark_config as cfg
import exp_common as ec
import normalize_and_analyze as na
import validate_patterns as vp


def test_alpha_equivalence_canonicalization():
    # Same pattern up to variable renaming & literal ordering
    p1 = vp.parse_sexprs("((Parent (var 2) (var 0)) (Friend (var 0) (var 5)))")[0]
    p2 = vp.parse_sexprs("((Friend (var 1) (var 3)) (Parent (var 4) (var 1)))")[0]
    c1 = vp.canonicalize_conjunction(p1)
    c2 = vp.canonicalize_conjunction(p2)
    assert c1["canonical_str"] == c2["canonical_str"]


def test_non_equivalent_topologies_stay_distinct():
    # Fan-out vs directed chain must NOT be collapsed despite same predicates & length
    fanout = vp.parse_sexprs("((parent (var 0) (var 1)) (parent (var 0) (var 2)))")[0]
    chain = vp.parse_sexprs("((parent (var 0) (var 1)) (parent (var 1) (var 2)))")[0]
    assert vp.canonicalize_conjunction(fanout)["canonical_str"] != vp.canonicalize_conjunction(chain)["canonical_str"]


def test_const_wrapper_stripping():
    w_body = vp.parse_sexprs("((Inheritance (var 0) (const man)) (Inheritance (var 0) (const ugly)))")[0]
    pm_body = vp.parse_sexprs("((Inheritance (var 0) ugly) (Inheritance (var 0) man))")[0]
    assert vp.canonicalize_conjunction(w_body)["canonical_str"] == vp.canonicalize_conjunction(pm_body)["canonical_str"]


def test_full_pm_parser_named_vars_and_scores():
    sample_none = "(frequent-pattern (, (parent $a $b) (parent $a $c)) 7)\n"
    sample_isurp = (
        "(frequent-with-surprisingness ((Inheritance (var 0) (var 1)) (Inheritance (var 0) (var 2)) "
        "(Inheritance (var 0) ugly)) (, (Inheritance $a $b) (Inheritance $a $c) (Inheritance $a ugly)) 125 0.72)\n"
    )
    recs_none = ec.parse_full_pm_output(sample_none, "none")
    assert len(recs_none) == 1
    assert recs_none[0].support == 7
    assert recs_none[0].score is None
    assert recs_none[0].num_variables == 3
    assert recs_none[0].num_relations == 2

    recs_isurp = ec.parse_full_pm_output(sample_isurp, "isurp")
    assert len(recs_isurp) == 1
    assert recs_isurp[0].support == 125
    assert abs(recs_isurp[0].score - 0.72) < 1e-12


def test_support_validation_on_parent_dataset():
    ds = cfg.DATASET_MAP["parent"]
    facts = vp.load_facts_metta(str(ds.facts_path))
    keys = vp.load_warmr_keys_metta(str(ds.keys_path))
    idx = vp.FactIndex(facts)
    chain = vp.parse_sexprs("((parent (var 0) (var 1)) (parent (var 1) (var 2)))")[0]
    fanout = vp.parse_sexprs("((parent (var 0) (var 1)) (parent (var 0) (var 2)))")[0]
    assert vp.count_complete_valuations(chain, idx) == 3
    assert vp.count_complete_valuations(fanout, idx) == 7
    k_supp, tot, _ = vp.count_warmr_key_support(chain, idx, keys)
    assert k_supp == 2
    assert tot == 7


def test_independent_isurp_matches_mork_ugly():
    # Verify independent ISurp calculation matches Track B MORK output on ugly-sodaDrinker d=3 s=5
    ds = cfg.DATASET_MAP["ugly_soda_drinker"]
    facts = vp.load_facts_metta(str(ds.facts_path))
    idx = vp.FactIndex(facts)
    stdout_p = ec.EXP_RAW_PM_DIR / "trackB__ugly_soda_drinker__pm_full__isurp__d3_s5/run_1/stdout.txt"
    if not stdout_p.exists():
        pytest.skip("Track B ugly_soda_drinker isurp output not present")
    recs = ec.parse_full_pm_output(stdout_p.read_text(encoding="utf-8"), "isurp")
    assert len(recs) == 22
    for r in recs:
        ind = ec.compute_independent_isurp(r.canonical_body, r.support, idx, ds.facts_count, normalized=True)
        assert ind is not None
        assert abs(ind - r.score) < 1e-9


def test_jaccard_and_empty_classification():
    assert vp.classify_pattern_comparison(0, 0, 0, 0, 0) == "BOTH EMPTY"
    assert vp.classify_pattern_comparison(5, 5, 5, 0, 0) == "SAME"
    assert vp.classify_pattern_comparison(5, 3, 0, 5, 3) == "DIFFERENT"


def test_dataset_manifest_checksums():
    mpath = ec.EXP_DATASETS_DIR / "manifest.json"
    assert mpath.exists()
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    assert len(manifest["shared_benchmark_datasets"]) == 6
    for entry in manifest["shared_benchmark_datasets"]:
        fp = Path(entry["facts_path"])
        assert fp.exists()
        assert hashlib.sha256(fp.read_bytes()).hexdigest() == entry["sha256_facts"]


def test_normalized_results_and_metrics_exist():
    for fname in (
        "pattern_miner_patterns.json",
        "warmr_patterns.json",
        "matched_patterns.json",
        "pattern_miner_only_patterns.json",
        "warmr_only_patterns.json",
        "uncertain_matches.json",
    ):
        assert (ec.EXP_NORM_DIR / fname).exists()

    # Verify statistical analysis CSV has valid non-empty rows and bounded p-values
    stat_csv = ec.EXP_METRICS_DIR / "statistical_analysis.csv"
    assert stat_csv.exists()
    with open(stat_csv, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 20
    for row in rows:
        p = float(row["wall_mannwhitney_p"])
        assert 0.007 <= p <= 1.0
        d = float(row["wall_cliffs_delta_w_vs_pm"])
        assert -1.0 <= d <= 1.0


def test_statistical_helpers():
    delta = na.cliffs_delta([10.0, 12.0, 11.0], [1.0, 2.0, 3.0])
    assert delta == 1.0
    g = na.hedges_g([10.0, 11.0, 12.0, 10.5, 11.5], [1.0, 2.0, 3.0, 1.5, 2.5])
    assert g is not None and g > 5.0

#!/usr/bin/env python3
"""
scripts/benchmark_config.py

Centralized configuration for the WARMR vs Pattern-miner-mm2 benchmark.
Single source of truth for paths, dataset definitions, depth matrix,
repetition count, timeout limit, and experiment IDs.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

BENCH_DIR = Path(__file__).resolve().parents[1]
WARMR_DIR = Path(os.environ.get("WARMR_DIR", "/home/hope/Projects/warmr-experiment"))
PM_DIR = Path(os.environ.get("PM_DIR", "/home/hope/Projects/Pattern-miner-mm2"))
MORK_BIN = Path(os.environ.get("MORK_BIN", "/home/hope/.local/bin/mork"))

RESULTS_DIR = BENCH_DIR / "results" / "unified-benchmark"
DOCS_DIR = BENCH_DIR / "docs"
PLOTS_DIR = BENCH_DIR / "results" / "plots"

DEFAULT_REPETITIONS = 8
DEFAULT_TIMEOUT_SECONDS = 60
DEPTHS: List[int] = [1, 2, 3, 4]

VALID_STATUSES = (
    "Completed",
    "Timeout",
    "Out of memory",
    "Unsupported depth",
    "Execution error",
    "Invalid output",
    "Not applicable",
)


@dataclass(frozen=True)
class DatasetSpec:
    dataset_id: str
    label: str
    facts_path: Path
    keys_path: Path
    bias_path: Path
    facts_count: int
    keys_count: int
    min_support: int
    baseline_seeds: List[str]
    has_distinct_aligned_mode: bool
    aligned_note: str


SYNTH_BASELINE_SEEDS = [
    "(Parent $x $y)",
    "(Friend $x $y)",
    "(WorksWith $x $y)",
]

UGLY_SEEDS = [
    "(Inheritance $x human)",
    "(Inheritance $x man)",
    "(Inheritance $x woman)",
    "(Inheritance $x ugly)",
    "(Inheritance $x sodaDrinker)",
]


DATASETS: List[DatasetSpec] = [
    DatasetSpec(
        dataset_id="base_parent",
        label="Base Parent",
        facts_path=BENCH_DIR / "datasets/base-parent/parent_lowercase.metta",
        keys_path=BENCH_DIR / "datasets/base-parent/parent_keys_individuals.metta",
        bias_path=BENCH_DIR / "datasets/base-parent/parent_bias.metta",
        facts_count=5,
        keys_count=7,
        min_support=1,
        baseline_seeds=["(parent $x $y)"],
        has_distinct_aligned_mode=False,
        aligned_note="Single relation parent/2 without constants; baseline seeds already equal the full WARMR bias.",
    ),
    DatasetSpec(
        dataset_id="ugly_sodaDrinker",
        label="ugly-sodaDrinker",
        facts_path=BENCH_DIR / "datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta",
        keys_path=BENCH_DIR / "datasets/ugly-sodaDrinker/ugly-sodaDrinker_keys.metta",
        bias_path=BENCH_DIR / "datasets/ugly-sodaDrinker/ugly-sodaDrinker_bias.metta",
        facts_count=60,
        keys_count=20,
        min_support=2,
        baseline_seeds=UGLY_SEEDS,
        has_distinct_aligned_mode=False,
        aligned_note="Baseline seeds already enumerate all 5 attribute constants from ugly-sodaDrinker_bias.metta.",
    ),
    DatasetSpec(
        dataset_id="small",
        label="Small",
        facts_path=BENCH_DIR / "datasets/small/small.metta",
        keys_path=BENCH_DIR / "datasets/small/small_keys.metta",
        bias_path=BENCH_DIR / "datasets/small/small_bias.metta",
        facts_count=100,
        keys_count=30,
        min_support=2,
        baseline_seeds=SYNTH_BASELINE_SEEDS,
        has_distinct_aligned_mode=True,
        aligned_note="Aligned mode adds all constant-grounded MemberOf/LivesIn/HasSkill seeds from small_bias.metta.",
    ),
    DatasetSpec(
        dataset_id="medium",
        label="Medium",
        facts_path=BENCH_DIR / "datasets/medium/medium.metta",
        keys_path=BENCH_DIR / "datasets/medium/medium_keys.metta",
        bias_path=BENCH_DIR / "datasets/medium/medium_bias.metta",
        facts_count=1000,
        keys_count=150,
        min_support=5,
        baseline_seeds=SYNTH_BASELINE_SEEDS,
        has_distinct_aligned_mode=True,
        aligned_note="Aligned mode adds all 25 constant-grounded seeds from medium_bias.metta (28 total seeds).",
    ),
    DatasetSpec(
        dataset_id="large",
        label="Large",
        facts_path=BENCH_DIR / "datasets/large/large.metta",
        keys_path=BENCH_DIR / "datasets/large/large_keys.metta",
        bias_path=BENCH_DIR / "datasets/large/large_bias.metta",
        facts_count=5000,
        keys_count=400,
        min_support=5,
        baseline_seeds=SYNTH_BASELINE_SEEDS,
        has_distinct_aligned_mode=True,
        aligned_note="Aligned mode adds all 54 constant-grounded seeds from large_bias.metta (57 total seeds).",
    ),
    DatasetSpec(
        dataset_id="very_large",
        label="Very Large",
        facts_path=BENCH_DIR / "datasets/very_large/very_large.metta",
        keys_path=BENCH_DIR / "datasets/very_large/very_large_keys.metta",
        bias_path=BENCH_DIR / "datasets/very_large/very_large_bias.metta",
        facts_count=10000,
        keys_count=800,
        min_support=5,
        baseline_seeds=SYNTH_BASELINE_SEEDS,
        has_distinct_aligned_mode=True,
        aligned_note="Aligned mode adds all 101 constant-grounded seeds from very_large_bias.metta (104 total seeds).",
    ),
]

DATASET_MAP: Dict[str, DatasetSpec] = {d.dataset_id: d for d in DATASETS}


def extract_aligned_seeds(ds: DatasetSpec, parse_sexprs_fn) -> List[str]:
    """Derive Pattern-miner-mm2 seeds matching WARMR's full bias declarations."""
    if not ds.has_distinct_aligned_mode:
        return list(ds.baseline_seeds)

    seeds = list(ds.baseline_seeds)
    text = ds.bias_path.read_text(encoding="utf-8")
    for expr in parse_sexprs_fn(text):
        if isinstance(expr, list) and len(expr) == 3 and expr[0] == "type_constant":
            ctype, cval = expr[1], expr[2]
            if ctype == "org":
                seeds.append(f"(MemberOf $x {cval})")
            elif ctype == "location":
                seeds.append(f"(LivesIn $x {cval})")
            elif ctype == "skill":
                seeds.append(f"(HasSkill $x {cval})")
    return seeds


def make_experiment_id(dataset_id: str, algorithm: str, mode: str, depth: int, min_support: int) -> str:
    alg_short = "warmr" if algorithm == "WARMR" else "pm"
    return f"{dataset_id}__{alg_short}__{mode}__d{depth}_s{min_support}"

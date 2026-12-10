#!/usr/bin/env python3
"""
scripts/benchmark_config.py

Centralized configuration for the WARMR vs Pattern-miner-mm2 benchmark.
Single source of truth for paths, dataset definitions, per-dataset depth
matrix, repetition count (5), per-run timeout limit (180s), and experiment IDs.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

BENCH_DIR = Path(__file__).resolve().parents[1]
WARMR_DIR = Path(os.environ.get("WARMR_DIR", "/home/hope/Projects/warmr-experiment"))
PM_DIR = Path(os.environ.get("PM_DIR", "/home/hope/Projects/Pattern-miner-mm2"))
MORK_BIN = Path(os.environ.get("MORK_BIN", "/home/hope/.local/bin/mork"))

RESULTS_DIR = BENCH_DIR / "results" / "final_benchmark"
CONFIG_DIR = RESULTS_DIR / "configuration"
RAW_RUNS_DIR = RESULTS_DIR / "raw_runs"
RUNNERS_DIR = RESULTS_DIR / "runners"
EXECUTION_LOGS_DIR = RESULTS_DIR / "execution_logs"
CHECKPOINTS_DIR = RESULTS_DIR / "checkpoints"
PARTIAL_RUNS_DIR = RESULTS_DIR / "partial_runs"
EVAL_DIR = RESULTS_DIR / "evaluated_patterns"
SUMMARY_DIR = RESULTS_DIR / "summary"
PLOTS_DIR = RESULTS_DIR / "plots"
REPORTS_DIR = RESULTS_DIR / "reports"
DOCS_DIR = BENCH_DIR / "docs"

DEFAULT_REPETITIONS = 5
DEFAULT_TIMEOUT_SECONDS: Optional[int] = None

VALID_STATUSES = (
    "Completed",
    "Partial",
    "Running",
    "Interrupted",
    "Out of memory",
    "Timeout",
    "Unsupported",
    "Failed",
    "Invalid output",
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
    depths: List[int]
    baseline_seeds: List[str]
    has_distinct_aligned_mode: bool
    aligned_note: str
    representation_note: str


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
        dataset_id="parent",
        label="Parent",
        facts_path=BENCH_DIR / "datasets/base-parent/parent_lowercase.metta",
        keys_path=BENCH_DIR / "datasets/base-parent/parent_keys_individuals.metta",
        bias_path=BENCH_DIR / "datasets/base-parent/parent_bias.metta",
        facts_count=5,
        keys_count=7,
        min_support=1,
        depths=[1, 2],
        baseline_seeds=["(parent $x $y)"],
        has_distinct_aligned_mode=False,
        aligned_note="Single relation parent/2 without constants; baseline seed (parent $x $y) already equals WARMR full bias.",
        representation_note="Uses lowercase parent_lowercase.metta (5 facts) matching parent_bias.metta and parent_keys_individuals.metta (7 keys); parent.metta is the title-case copy of the same 5 facts.",
    ),
    DatasetSpec(
        dataset_id="ugly_soda_drinker",
        label="Ugly-sodaDrinker",
        facts_path=BENCH_DIR / "datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta",
        keys_path=BENCH_DIR / "datasets/ugly-sodaDrinker/ugly-sodaDrinker_keys.metta",
        bias_path=BENCH_DIR / "datasets/ugly-sodaDrinker/ugly-sodaDrinker_bias.metta",
        facts_count=60,
        keys_count=20,
        min_support=2,
        depths=[1, 2, 3],
        baseline_seeds=UGLY_SEEDS,
        has_distinct_aligned_mode=False,
        aligned_note="Baseline seeds already enumerate all 5 attribute constants from ugly-sodaDrinker_bias.metta.",
        representation_note="Both algorithms read the exact 60-fact ugly-sodaDrinker.metta; WARMR uses 20 individual keys in ugly-sodaDrinker_keys.metta.",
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
        depths=[1, 2, 3],
        baseline_seeds=SYNTH_BASELINE_SEEDS,
        has_distinct_aligned_mode=True,
        aligned_note="Aligned mode adds all 14 constant-grounded MemberOf/LivesIn/HasSkill seeds from small_bias.metta (17 total seeds).",
        representation_note="100-fact deterministic KB (truncated lexicographically during generation, containing HasSkill, LivesIn, and MemberOf); 30 person keys.",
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
        depths=[1, 2, 3, 4],
        baseline_seeds=SYNTH_BASELINE_SEEDS,
        has_distinct_aligned_mode=True,
        aligned_note="Aligned mode adds all 25 constant-grounded seeds from medium_bias.metta (28 total seeds).",
        representation_note="1,000-fact synthetic KB across all 6 predicates (Parent, Friend, WorksWith, MemberOf, LivesIn, HasSkill); 150 person keys.",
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
        depths=[1, 2, 3, 4],
        baseline_seeds=SYNTH_BASELINE_SEEDS,
        has_distinct_aligned_mode=True,
        aligned_note="Aligned mode adds all 54 constant-grounded seeds from large_bias.metta (57 total seeds).",
        representation_note="5,000-fact synthetic KB across all 6 predicates; 400 person keys.",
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
        depths=[1, 2, 3, 4, 5],
        baseline_seeds=SYNTH_BASELINE_SEEDS,
        has_distinct_aligned_mode=True,
        aligned_note="Aligned mode adds all 101 constant-grounded seeds from very_large_bias.metta (104 total seeds).",
        representation_note="10,000-fact synthetic KB across all 6 predicates; 800 person keys.",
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


def get_raw_config_dir(out_dir: Path, dataset_id: str, algorithm: str, mode: str, depth: int) -> Path:
    if algorithm == "WARMR":
        return out_dir / "raw_runs" / dataset_id / "warmr" / f"depth_{depth}"
    return out_dir / "raw_runs" / dataset_id / "pattern_miner" / mode / f"depth_{depth}"


def iter_executable_configs() -> List[Tuple[DatasetSpec, str, str, int]]:
    """Return ordered list of all executable (dataset, algorithm, mode, depth) configurations."""
    configs: List[Tuple[DatasetSpec, str, str, int]] = []
    for ds in DATASETS:
        for depth in ds.depths:
            configs.append((ds, "WARMR", "native", depth))
            configs.append((ds, "Pattern-miner-mm2", "baseline", depth))
            if ds.has_distinct_aligned_mode:
                configs.append((ds, "Pattern-miner-mm2", "aligned", depth))
    return configs

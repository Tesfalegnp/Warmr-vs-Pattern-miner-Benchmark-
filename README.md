# WARMR vs Pattern-miner-mm2 Benchmark

A reproducible, scientifically aligned benchmark comparing **WARMR** (`warmr-experiment`) and **Pattern-miner-mm2** (`conjunction-expansion-triplet.metta` & `frequent-pattern-miner.metta`) on the MORK/MM2 engine across **6 datasets** (`5` to `10,000` facts), **depths 1–4**, **Baseline and Aligned** modes, and **8 independent repetitions** per configuration.

> **Full Technical Report:** [`docs/BENCHMARK_REPORT.md`](docs/BENCHMARK_REPORT.md)  
> **Copy-Paste Demo Commands:** [`DEMO_RUN_COMMANDS.md`](DEMO_RUN_COMMANDS.md)

## Key Findings

- **Independent Correctness Verification:** All `6538` emitted pattern instances across `52` completed 8-repetition configurations passed independent relational validation (`0` support mismatches, `0` invalid patterns).
- **Exact Parity When Aligned at Depth 1 (`J = 1.000`):** Aligning Pattern-miner-mm2's seeds to WARMR's `*_bias.metta` yields exact canonical pattern agreement on `Small` (13/13), `Medium` (28/28), `Large` (57/57), and `Very Large` (104/104). On `ugly-sodaDrinker`, cumulative pattern sets match **100% across all four depths `1..4`** (`5`, `14`, `20`, `21` patterns).
- **Why Deeper Relational Outputs Diverge:** At `d >= 2`, WARMR only generates directed linear chains (plus hardcoded `attribute` constants), whereas Pattern-miner-mm2 generates all connected graph motifs (fan-out stars, in-branches, reverse cycles, parallel edges, and constant-relational combinations) and retains occasional isomorphic duplicates caused by sorting atoms before alpha-renaming.
- **Runtime & Memory Crossover:** Pattern-miner-mm2 is faster at `d=1` across all dataset sizes, but WARMR scales far better at `d >= 2` on dense graphs: WARMR keeps peak RSS between `7.9–10.4 MiB` and completes `Medium d=4` (`763 ms`), `Large d=3` (`5.31 s`), and `Very Large d=3` (`10.29 s`), whereas Pattern-miner-mm2 hits `145.4 MiB` / `31.13 s` at `Very Large d=2` aligned and times out (>60 s) at `d=3` on `Large` and `Very Large`.
- **Distinct Support Definitions:** WARMR counts distinct `positive_example` keys with at least one matching proof; Pattern-miner-mm2 counts all complete homomorphic variable assignments (`count-fast`).

## Visual Overview

### 1. Unified Experimental Matrix (6 Datasets × Depths 1–4 × Baseline & Aligned)

![Unified Experimental Matrix](results/plots/01_experimental_matrix_status.png)

### 2. Runtime & Peak Memory Scaling vs Dataset Size (`d=1` and `d=2`)

![Runtime and Memory vs Dataset Size](results/plots/02_runtime_memory_vs_dataset_size.png)

### 3. Shared vs Algorithm-Specific Patterns & Jaccard Overlap

![Shared vs Algorithm-Specific Patterns](results/plots/05b_shared_vs_specific_patterns.png)

## Summary Results (8 Repetitions, 60 s Timeout)

| Dataset (`Facts`) | Depth | Mode | WARMR Median Wall (RSS) | PM Median Wall (RSS) | Exact-Depth Uniq (W / PM / Shared) | Exact-Depth Jaccard | Cumulative Jaccard (`1..d`) |
|---|---:|---|---:|---:|---:|---:|---:|
| **Base Parent** (`5`) | 1 | baseline | 116.7 ms (7.96 MiB) | 11.7 ms (6.78 MiB) | 1 / 1 / 1 | 1.000 | 1.000 |
| **Base Parent** (`5`) | 2 | baseline | 119.5 ms (7.94 MiB) | 35.5 ms (7.07 MiB) | 1 / 3 / 1 | 0.333 | 0.500 |
| **Base Parent** (`5`) | 3 | baseline | 117.3 ms (7.91 MiB) | 146.3 ms (7.21 MiB) | 0 / 6 / 0 | 0.000 | 0.200 |
| **Base Parent** (`5`) | 4 | baseline | 117.5 ms (7.94 MiB) | 737.5 ms (7.71 MiB) | 0 / 19 / 0 | 0.000 | 0.069 |
| **ugly-sodaDrinker** (`60`) | 1 | baseline | 125.5 ms (7.94 MiB) | 17.3 ms (6.85 MiB) | 5 / 5 / 5 | 1.000 | 1.000 |
| **ugly-sodaDrinker** (`60`) | 2 | baseline | 132.2 ms (8.00 MiB) | 69.2 ms (7.55 MiB) | 9 / 9 / 9 | 1.000 | 1.000 |
| **ugly-sodaDrinker** (`60`) | 3 | baseline | 133.7 ms (7.94 MiB) | 154.9 ms (7.92 MiB) | 6 / 6 / 6 | 1.000 | 1.000 |
| **ugly-sodaDrinker** (`60`) | 4 | baseline | 135.8 ms (7.99 MiB) | 216.3 ms (8.29 MiB) | 1 / 1 / 1 | 1.000 | 1.000 |
| **Small** (`100`) | 1 | baseline | 135.0 ms (7.95 MiB) | 12.2 ms (6.78 MiB) | 13 / 0 / 0 | 0.000 | 0.000 |
| **Small** (`100`) | 2 | baseline | 126.4 ms (7.91 MiB) | 13.8 ms (6.80 MiB) | 0 / 0 / 0 | undefined | 0.000 |
| **Small** (`100`) | 3 | baseline | 129.2 ms (7.93 MiB) | 13.6 ms (6.83 MiB) | 0 / 0 / 0 | undefined | 0.000 |
| **Small** (`100`) | 4 | baseline | 128.0 ms (7.97 MiB) | 12.3 ms (6.86 MiB) | 0 / 0 / 0 | undefined | 0.000 |
| **Small** (`100`) | 1 | aligned | 135.0 ms (7.95 MiB) | 30.6 ms (6.97 MiB) | 13 / 13 / 13 | 1.000 | 1.000 |
| **Small** (`100`) | 2 | aligned | 126.4 ms (7.91 MiB) | 530.4 ms (9.98 MiB) | 0 / 37 / 0 | 0.000 | 0.260 |
| **Small** (`100`) | 3 | aligned | 129.2 ms (7.93 MiB) | 2.13 s (18.10 MiB) | 0 / 18 / 0 | 0.000 | 0.191 |
| **Small** (`100`) | 4 | aligned | 128.0 ms (7.97 MiB) | 3.32 s (21.79 MiB) | 0 / 3 / 0 | 0.000 | 0.183 |
| **Medium** (`1,000`) | 1 | baseline | 168.0 ms (7.99 MiB) | 15.6 ms (7.01 MiB) | 28 / 3 / 3 | 0.107 | 0.107 |
| **Medium** (`1,000`) | 2 | baseline | 191.6 ms (7.95 MiB) | 212.4 ms (7.36 MiB) | 9 / 23 / 9 | 0.391 | 0.235 |
| **Medium** (`1,000`) | 3 | baseline | 315.8 ms (8.00 MiB) | 6.98 s (9.26 MiB) | 27 / 184 / 27 | 0.147 | 0.166 |
| **Medium** (`1,000`) | 4 | baseline | 763.0 ms (7.93 MiB) | Timeout (>60s) | Not comparable | — | — |
| **Medium** (`1,000`) | 1 | aligned | 168.0 ms (7.99 MiB) | 47.5 ms (7.16 MiB) | 28 / 28 / 28 | 1.000 | 1.000 |
| **Medium** (`1,000`) | 2 | aligned | 191.6 ms (7.95 MiB) | 1.83 s (17.37 MiB) | 9 / 247 / 9 | 0.036 | 0.135 |
| **Medium** (`1,000`) | 3 | aligned | 315.8 ms (8.00 MiB) | 44.76 s (114.03 MiB) | 27 / 2445 / 27 | 0.011 | 0.024 |
| **Medium** (`1,000`) | 4 | aligned | 763.0 ms (7.93 MiB) | Timeout (>60s) | Not comparable | — | — |
| **Large** (`5,000`) | 1 | baseline | 376.7 ms (7.94 MiB) | 28.6 ms (7.43 MiB) | 57 / 3 / 3 | 0.053 | 0.053 |
| **Large** (`5,000`) | 2 | baseline | 712.4 ms (8.00 MiB) | 2.48 s (7.79 MiB) | 9 / 32 / 9 | 0.281 | 0.135 |
| **Large** (`5,000`) | 3 | baseline | 5.31 s (8.13 MiB) | Timeout (>60s) | Not comparable | — | — |
| **Large** (`5,000`) | 4 | baseline | Timeout (>60s) | Timeout (>60s) | Not comparable | — | — |
| **Large** (`5,000`) | 1 | aligned | 376.7 ms (7.94 MiB) | 103.0 ms (7.61 MiB) | 57 / 57 / 57 | 1.000 | 1.000 |
| **Large** (`5,000`) | 2 | aligned | 712.4 ms (8.00 MiB) | 9.64 s (48.94 MiB) | 9 / 549 / 9 | 0.016 | 0.109 |
| **Large** (`5,000`) | 3 | aligned | 5.31 s (8.13 MiB) | Timeout (>60s) | Not comparable | — | — |
| **Large** (`5,000`) | 4 | aligned | Timeout (>60s) | Timeout (>60s) | Not comparable | — | — |
| **Very Large** (`10,000`) | 1 | baseline | 759.3 ms (9.83 MiB) | 46.6 ms (8.17 MiB) | 104 / 3 / 3 | 0.029 | 0.029 |
| **Very Large** (`10,000`) | 2 | baseline | 1.47 s (9.92 MiB) | 8.30 s (8.29 MiB) | 9 / 27 / 9 | 0.333 | 0.092 |
| **Very Large** (`10,000`) | 3 | baseline | 10.29 s (10.36 MiB) | Timeout (>60s) | Not comparable | — | — |
| **Very Large** (`10,000`) | 4 | baseline | Timeout (>60s) | Timeout (>60s) | Not comparable | — | — |
| **Very Large** (`10,000`) | 1 | aligned | 759.3 ms (9.83 MiB) | 181.9 ms (8.16 MiB) | 104 / 104 / 104 | 1.000 | 1.000 |
| **Very Large** (`10,000`) | 2 | aligned | 1.47 s (9.92 MiB) | 31.13 s (145.36 MiB) | 9 / 973 / 9 | 0.009 | 0.105 |
| **Very Large** (`10,000`) | 3 | aligned | 10.29 s (10.36 MiB) | Timeout (>60s) | Not comparable | — | — |
| **Very Large** (`10,000`) | 4 | aligned | Timeout (>60s) | Timeout (>60s) | Not comparable | — | — |

## Repository Structure

```text
.
├── datasets/                              # All 6 centralized datasets + SHA-256 manifest.json
├── docs/
│   └── BENCHMARK_REPORT.md                # Full 11-section validated benchmark report
├── scripts/
│   ├── benchmark_config.py                # Single source of truth for datasets, depths, reps, timeout
│   ├── validate_patterns.py               # Canonicalizer, comparator & Tree-DP/MRV support validator
│   ├── run_benchmark_suite.py             # Unified 8-repetition runner (raw logs + per-run JSON)
│   ├── analyze_and_report.py              # Post-hoc validation, summaries & discovery-gap analysis
│   ├── generate_benchmark_plots.py        # Generates all 9 charts & architecture diagram
│   ├── run_controlled_and_expressiveness.py # SWI-Prolog oracle, integrated PM & 8 expressiveness tests
│   ├── generate_datasets.py               # Deterministic synthetic KB generator
│   └── generate_docs.py                   # Generates report, README, and demo commands from results
├── results/
│   ├── unified-benchmark/                 # Complete 8-rep raw runs, summaries, comparisons & validations
│   ├── plots/                             # 9 verified PNG charts & architecture diagram
│   ├── benchmark-summary.csv / .json      # Historical initial study output (preserved)
│   └── representation_tests.txt           # Historical initial expressiveness output (preserved)
└── report/                                # Historical initial report (preserved)
```

## Quick Reproduction

Prerequisites: `~/Projects/warmr-experiment`, `~/Projects/Pattern-miner-mm2`, `/home/hope/.local/bin/mork` (with `count-fast`), `/usr/bin/time`, Python 3 (`matplotlib`), and `swipl`.

```bash
python3 scripts/run_benchmark_suite.py --reps 8 --timeout 60
python3 scripts/analyze_and_report.py
python3 scripts/run_controlled_and_expressiveness.py
MPLCONFIGDIR=/tmp/mpl python3 scripts/generate_benchmark_plots.py
python3 scripts/generate_docs.py
```

## License

This project is licensed under the MIT License. See [`LICENSE`](LICENSE).

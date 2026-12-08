# WARMR vs Pattern-miner-mm2 Benchmark

A reproducible empirical benchmark comparing **WARMR** (`warmr-experiment` `2a59963`) and **Pattern-miner-mm2** (`Pattern-miner-mm2` `153afda`, standalone `conjunction-expansion-triplet.metta`) on the MORK/MM2 engine across **6 datasets** (`5` to `10,000` facts), **5 independent repetitions** per configuration, and a **180-second per-run timeout**.

> **Full Technical Report:** [`docs/BENCHMARK_REPORT.md`](docs/BENCHMARK_REPORT.md)  
> **Phase 1 Repository Audit:** [`docs/AUDIT_EXISTING_BENCHMARK.md`](docs/AUDIT_EXISTING_BENCHMARK.md)  
> **Copy-Paste Reproduction Commands:** [`DEMO_RUN_COMMANDS.md`](DEMO_RUN_COMMANDS.md)

## Benchmark Matrix & Methodology

| Dataset | Facts | Keys | Min Support | Required Maximum Depths | Pattern-Miner Modes |
|---|---:|---:|---:|---|---|
| **Parent** | 5 | 7 | 1 | `[1, 2]` | Baseline (equiv. Aligned) |
| **Ugly-sodaDrinker** | 60 | 20 | 2 | `[1, 2, 3]` | Baseline (equiv. Aligned) |
| **Small** | 100 | 30 | 2 | `[1, 2, 3]` | Baseline & Aligned |
| **Medium** | 1,000 | 150 | 5 | `[1, 2, 3, 4]` | Baseline & Aligned |
| **Large** | 5,000 | 400 | 5 | `[1, 2, 3, 4]` | Baseline & Aligned |
| **Very Large** | 10,000 | 800 | 5 | `[1, 2, 3, 4, 5]` | Baseline & Aligned |

- **Execution Summary (`58` planned configurations, `290` planned runs at `5` reps × `180 s` timeout):** **`45` Completed (`5/5`)**, **`0` Partial**, **`13` Timeout (`0/5`; >180 s)** — **`225/290`** runs completed cleanly.
- **Independent Validation:** `6812` emitted pattern instances verified across all completed configurations (`0` support mismatches, `0` invalid patterns under each miner's own support semantics).
- **Support & Depth Semantics:** WARMR counts distinct `positive_example` keys and emits cumulative levels `1..d`; Pattern-miner-mm2 (`count-fast`) counts complete homomorphic valuations and emits exact-depth (`size == d`) patterns.

## Visual Overview

![Dataset Coverage Matrix](results/final_benchmark/plots/01_dataset_coverage_matrix.png)

![Runtime by Dataset and Depth](results/final_benchmark/plots/03_runtime_by_dataset_and_depth.png)

![Shared vs Specific Patterns](results/final_benchmark/plots/12_shared_vs_specific_patterns.png)

## Summary Results (5 Repetitions, 180 s Timeout)

| Dataset | Depth | PM Mode | WARMR Mean (Range; Median; Reps) | PM Mean (Range; Median; Reps) | Exact-Depth Uniq (W / PM / Shared) | Exact Jaccard | Cumulative Jaccard |
|---|---:|---|---:|---:|---:|---:|---:|
| **Parent** | 1 | baseline | 191.3 ms (110.7 ms–323.4 ms; med 183.9 ms; 5/5) | 70.6 ms (12.2 ms–303.5 ms; med 12.4 ms; 5/5) | 1 / 1 / 1 | 1.000 | 1.000 |
| **Parent** | 2 | baseline | 165.2 ms (122.3 ms–253.6 ms; med 136.7 ms; 5/5) | 43.4 ms (31.9 ms–54.4 ms; med 45.5 ms; 5/5) | 1 / 3 / 1 | 0.333 | 0.500 |
| **Ugly-sodaDrinker** | 1 | baseline | 162.8 ms (116.3 ms–336.2 ms; med 121.7 ms; 5/5) | 15.9 ms (14.7 ms–19.2 ms; med 15.2 ms; 5/5) | 5 / 5 / 5 | 1.000 | 1.000 |
| **Ugly-sodaDrinker** | 2 | baseline | 124.8 ms (118.0 ms–140.2 ms; med 121.7 ms; 5/5) | 63.5 ms (60.0 ms–67.2 ms; med 64.1 ms; 5/5) | 9 / 9 / 9 | 1.000 | 1.000 |
| **Ugly-sodaDrinker** | 3 | baseline | 136.9 ms (130.8 ms–150.2 ms; med 134.8 ms; 5/5) | 186.9 ms (159.0 ms–227.0 ms; med 184.7 ms; 5/5) | 6 / 6 / 6 | 1.000 | 1.000 |
| **Small** | 1 | baseline | 126.8 ms (122.3 ms–130.2 ms; med 128.7 ms; 5/5) | 12.9 ms (12.3 ms–14.1 ms; med 12.6 ms; 5/5) | 13 / 0 / 0 | 0.000 | 0.000 |
| **Small** | 2 | baseline | 132.7 ms (122.6 ms–160.0 ms; med 126.2 ms; 5/5) | 13.4 ms (11.8 ms–16.1 ms; med 13.0 ms; 5/5) | 0 / 0 / 0 | undefined | 0.000 |
| **Small** | 3 | baseline | 123.7 ms (120.1 ms–128.2 ms; med 122.6 ms; 5/5) | 12.4 ms (11.6 ms–13.3 ms; med 12.1 ms; 5/5) | 0 / 0 / 0 | undefined | 0.000 |
| **Small** | 1 | aligned | 126.8 ms (122.3 ms–130.2 ms; med 128.7 ms; 5/5) | 29.2 ms (27.5 ms–31.3 ms; med 29.0 ms; 5/5) | 13 / 13 / 13 | 1.000 | 1.000 |
| **Small** | 2 | aligned | 132.7 ms (122.6 ms–160.0 ms; med 126.2 ms; 5/5) | 547.8 ms (486.3 ms–618.7 ms; med 560.1 ms; 5/5) | 0 / 37 / 0 | 0.000 | 0.260 |
| **Small** | 3 | aligned | 123.7 ms (120.1 ms–128.2 ms; med 122.6 ms; 5/5) | 2.44 s (2.07 s–2.93 s; med 2.41 s; 5/5) | 0 / 18 / 0 | 0.000 | 0.191 |
| **Medium** | 1 | baseline | 191.3 ms (176.9 ms–213.6 ms; med 184.8 ms; 5/5) | 19.6 ms (17.3 ms–22.9 ms; med 18.6 ms; 5/5) | 28 / 3 / 3 | 0.107 | 0.107 |
| **Medium** | 2 | baseline | 233.1 ms (198.8 ms–294.7 ms; med 228.1 ms; 5/5) | 238.0 ms (205.1 ms–326.5 ms; med 218.6 ms; 5/5) | 9 / 23 / 9 | 0.391 | 0.235 |
| **Medium** | 3 | baseline | 274.3 ms (257.1 ms–288.9 ms; med 269.4 ms; 5/5) | 6.37 s (6.26 s–6.56 s; med 6.29 s; 5/5) | 27 / 184 / 27 | 0.147 | 0.166 |
| **Medium** | 4 | baseline | 859.1 ms (752.3 ms–1.24 s; med 757.3 ms; 5/5) | Timeout (0/5; >180s) | Not comparable | — | — |
| **Medium** | 1 | aligned | 191.3 ms (176.9 ms–213.6 ms; med 184.8 ms; 5/5) | 52.8 ms (48.3 ms–62.0 ms; med 51.3 ms; 5/5) | 28 / 28 / 28 | 1.000 | 1.000 |
| **Medium** | 2 | aligned | 233.1 ms (198.8 ms–294.7 ms; med 228.1 ms; 5/5) | 1.92 s (1.86 s–2.02 s; med 1.89 s; 5/5) | 9 / 247 / 9 | 0.036 | 0.135 |
| **Medium** | 3 | aligned | 274.3 ms (257.1 ms–288.9 ms; med 269.4 ms; 5/5) | 47.90 s (42.71 s–56.34 s; med 45.44 s; 5/5) | 27 / 2445 / 27 | 0.011 | 0.024 |
| **Medium** | 4 | aligned | 859.1 ms (752.3 ms–1.24 s; med 757.3 ms; 5/5) | Timeout (0/5; >180s) | Not comparable | — | — |
| **Large** | 1 | baseline | 614.5 ms (500.5 ms–743.2 ms; med 612.3 ms; 5/5) | 51.7 ms (36.7 ms–63.8 ms; med 52.7 ms; 5/5) | 57 / 3 / 3 | 0.053 | 0.053 |
| **Large** | 2 | baseline | 808.9 ms (682.2 ms–1.10 s; med 690.2 ms; 5/5) | 2.32 s (2.26 s–2.44 s; med 2.29 s; 5/5) | 9 / 32 / 9 | 0.281 | 0.135 |
| **Large** | 3 | baseline | 5.46 s (5.29 s–5.57 s; med 5.52 s; 5/5) | Timeout (0/5; >180s) | Not comparable | — | — |
| **Large** | 4 | baseline | 56.29 s (51.29 s–64.19 s; med 54.00 s; 5/5) | Timeout (0/5; >180s) | Not comparable | — | — |
| **Large** | 1 | aligned | 614.5 ms (500.5 ms–743.2 ms; med 612.3 ms; 5/5) | 178.6 ms (150.4 ms–248.2 ms; med 158.5 ms; 5/5) | 57 / 57 / 57 | 1.000 | 1.000 |
| **Large** | 2 | aligned | 808.9 ms (682.2 ms–1.10 s; med 690.2 ms; 5/5) | 9.20 s (8.71 s–9.61 s; med 9.31 s; 5/5) | 9 / 549 / 9 | 0.016 | 0.109 |
| **Large** | 3 | aligned | 5.46 s (5.29 s–5.57 s; med 5.52 s; 5/5) | Timeout (0/5; >180s) | Not comparable | — | — |
| **Large** | 4 | aligned | 56.29 s (51.29 s–64.19 s; med 54.00 s; 5/5) | Timeout (0/5; >180s) | Not comparable | — | — |
| **Very Large** | 1 | baseline | 850.8 ms (740.1 ms–962.2 ms; med 898.1 ms; 5/5) | 103.4 ms (38.1 ms–355.9 ms; med 41.3 ms; 5/5) | 104 / 3 / 3 | 0.029 | 0.029 |
| **Very Large** | 2 | baseline | 1.48 s (1.41 s–1.59 s; med 1.46 s; 5/5) | 8.35 s (7.95 s–9.11 s; med 8.25 s; 5/5) | 9 / 27 / 9 | 0.333 | 0.092 |
| **Very Large** | 3 | baseline | 10.34 s (10.10 s–10.63 s; med 10.31 s; 5/5) | Timeout (0/5; >180s) | Not comparable | — | — |
| **Very Large** | 4 | baseline | 106.77 s (103.75 s–109.82 s; med 107.66 s; 5/5) | Timeout (0/5; >180s) | Not comparable | — | — |
| **Very Large** | 5 | baseline | Timeout (0/5; >180s) | Timeout (0/5; >180s) | Not comparable | — | — |
| **Very Large** | 1 | aligned | 850.8 ms (740.1 ms–962.2 ms; med 898.1 ms; 5/5) | 181.2 ms (178.8 ms–183.9 ms; med 181.7 ms; 5/5) | 104 / 104 / 104 | 1.000 | 1.000 |
| **Very Large** | 2 | aligned | 1.48 s (1.41 s–1.59 s; med 1.46 s; 5/5) | 33.96 s (31.63 s–36.82 s; med 34.32 s; 5/5) | 9 / 973 / 9 | 0.009 | 0.105 |
| **Very Large** | 3 | aligned | 10.34 s (10.10 s–10.63 s; med 10.31 s; 5/5) | Timeout (0/5; >180s) | Not comparable | — | — |
| **Very Large** | 4 | aligned | 106.77 s (103.75 s–109.82 s; med 107.66 s; 5/5) | Timeout (0/5; >180s) | Not comparable | — | — |
| **Very Large** | 5 | aligned | Timeout (0/5; >180s) | Timeout (0/5; >180s) | Not comparable | — | — |

## Main Discovery Differences

- **Aligned Depth-1 & Attribute Parity:** Aligned depth-1 runs (`Small`–`Very Large`) and all `Ugly-sodaDrinker` depths (`1–3`) yield identical canonical pattern sets (`J = 1.000`).
- **Relational Depth Divergence (`d >= 2`):** Tested WARMR expands binary relations via directed chains only and hardcodes `(# attribute)` for constant branching, whereas Pattern-miner-mm2 expands connected binary-triplet structures (fan-out, in-branch, reverse, parallel, and constant-relational conjunctions) with occasional isomorphic duplicates from pre-alpha sorting.

## Raw Records & Directory Structure

- **Raw Per-Run Records:** [`results/final_benchmark/raw_runs/`](results/final_benchmark/raw_runs/)
- **Summary Tables:** [`results/final_benchmark/summary/`](results/final_benchmark/summary/) (`configuration_summary.csv`, `dataset_summary.csv`, `depth_summary.csv`, `comparison_summary.csv`, `run_summary.json`)
- **Pattern Validation & Comparisons:** [`results/final_benchmark/evaluated_patterns/`](results/final_benchmark/evaluated_patterns/)
- **All 13 Charts:** [`results/final_benchmark/plots/`](results/final_benchmark/plots/)
- **Archived Historical Runs:** [`results/archive/`](results/archive/)

## Reproduction

```bash
python3 scripts/run_benchmark_suite.py --reps 5 --timeout 180
python3 scripts/analyze_and_report.py
python3 scripts/run_controlled_and_expressiveness.py
MPLCONFIGDIR=/tmp/mpl python3 scripts/generate_benchmark_plots.py
python3 scripts/generate_docs.py
```

## License

Licensed under the MIT License ([`LICENSE`](LICENSE)).

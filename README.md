# WARMR vs Pattern-miner-mm2 Benchmark

A reproducible empirical benchmark comparing **WARMR** (`warmr-experiment` `2a59963`) and **Pattern-miner-mm2** (`Pattern-miner-mm2` `153afda`, standalone `conjunction-expansion-triplet.metta`) on the MORK/MM2 engine across **6 datasets** (`5` to `10,000` facts), **5 independent repetitions** per configuration, and an **unlimited execution policy** (no arbitrary short timeout terminating deep experiments).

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

- **Execution Summary (`58` planned configurations, `290` planned runs at `5` reps, `unlimited`):** **`52` Completed (`5/5`)**, **`0` Partial**, **`0` Out of memory**, **`6` Other unfinished** — **`260/290`** runs completed cleanly.
- **Independent Validation:** `91665` emitted pattern instances verified across all completed configurations (`0` support mismatches, `0` invalid patterns under each miner's own support semantics).
- **Support & Depth Semantics:** WARMR counts distinct `positive_example` keys and emits cumulative levels `1..d`; Pattern-miner-mm2 (`count-fast`) counts complete homomorphic valuations and emits exact-depth (`size == d`) patterns.

## Visual Overview

![Dataset Coverage Matrix](results/final_benchmark/plots/01_dataset_coverage_matrix.png)

![Completed vs Unfinished Configs](results/final_benchmark/plots/02_completed_vs_unfinished_configs.png)

![Runtime by Dataset and Depth](results/final_benchmark/plots/03_runtime_by_dataset_and_depth.png)

![Peak Memory by Dataset and Depth](results/final_benchmark/plots/05_peak_memory_by_dataset_and_depth.png)

![Pattern Count vs Depth](results/final_benchmark/plots/09_pattern_count_vs_depth.png)

![Jaccard vs Depth](results/final_benchmark/plots/11_jaccard_vs_depth.png)

![Shared vs Specific Patterns](results/final_benchmark/plots/12_shared_vs_specific_patterns.png)

## Summary Results (5 Repetitions, Unlimited Timeout Policy)

| Dataset | Depth | PM Mode | WARMR Mean Runtime (Range; Med; Reps) | PM Mean Runtime (Range; Med; Reps) | WARMR RSS | PM RSS | Exact Uniq (W / PM / Shared) | Exact J | Cumul. J |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| **Parent** | 1 | baseline | 191.3 ms (110.7 ms–323.4 ms; med 183.9 ms; 5/5) | 70.6 ms (12.2 ms–303.5 ms; med 12.4 ms; 5/5) | 7.91 MiB | 6.74 MiB | 1 / 1 / 1 | 1.000 | 1.000 |
| **Parent** | 2 | baseline | 165.2 ms (122.3 ms–253.6 ms; med 136.7 ms; 5/5) | 43.4 ms (31.9 ms–54.4 ms; med 45.5 ms; 5/5) | 7.93 MiB | 7.11 MiB | 1 / 3 / 1 | 0.333 | 0.500 |
| **Ugly-sodaDrinker** | 1 | baseline | 162.8 ms (116.3 ms–336.2 ms; med 121.7 ms; 5/5) | 15.9 ms (14.7 ms–19.2 ms; med 15.2 ms; 5/5) | 7.97 MiB | 6.83 MiB | 5 / 5 / 5 | 1.000 | 1.000 |
| **Ugly-sodaDrinker** | 2 | baseline | 124.8 ms (118.0 ms–140.2 ms; med 121.7 ms; 5/5) | 63.5 ms (60.0 ms–67.2 ms; med 64.1 ms; 5/5) | 7.96 MiB | 7.52 MiB | 9 / 9 / 9 | 1.000 | 1.000 |
| **Ugly-sodaDrinker** | 3 | baseline | 136.9 ms (130.8 ms–150.2 ms; med 134.8 ms; 5/5) | 186.9 ms (159.0 ms–227.0 ms; med 184.7 ms; 5/5) | 8.01 MiB | 7.96 MiB | 6 / 6 / 6 | 1.000 | 1.000 |
| **Small** | 1 | baseline | 126.8 ms (122.3 ms–130.2 ms; med 128.7 ms; 5/5) | 12.9 ms (12.3 ms–14.1 ms; med 12.6 ms; 5/5) | 7.95 MiB | 6.82 MiB | 13 / 0 / 0 | 0.000 | 0.000 |
| **Small** | 2 | baseline | 132.7 ms (122.6 ms–160.0 ms; med 126.2 ms; 5/5) | 13.4 ms (11.8 ms–16.1 ms; med 13.0 ms; 5/5) | 7.96 MiB | 6.85 MiB | 0 / 0 / 0 | undefined | 0.000 |
| **Small** | 3 | baseline | 123.7 ms (120.1 ms–128.2 ms; med 122.6 ms; 5/5) | 12.4 ms (11.6 ms–13.3 ms; med 12.1 ms; 5/5) | 7.93 MiB | 6.83 MiB | 0 / 0 / 0 | undefined | 0.000 |
| **Small** | 1 | aligned | 126.8 ms (122.3 ms–130.2 ms; med 128.7 ms; 5/5) | 29.2 ms (27.5 ms–31.3 ms; med 29.0 ms; 5/5) | 7.95 MiB | 6.98 MiB | 13 / 13 / 13 | 1.000 | 1.000 |
| **Small** | 2 | aligned | 132.7 ms (122.6 ms–160.0 ms; med 126.2 ms; 5/5) | 547.8 ms (486.3 ms–618.7 ms; med 560.1 ms; 5/5) | 7.96 MiB | 9.96 MiB | 0 / 37 / 0 | 0.000 | 0.260 |
| **Small** | 3 | aligned | 123.7 ms (120.1 ms–128.2 ms; med 122.6 ms; 5/5) | 2.44 s (2.07 s–2.93 s; med 2.41 s; 5/5) | 7.93 MiB | 18.06 MiB | 0 / 18 / 0 | 0.000 | 0.191 |
| **Medium** | 1 | baseline | 191.3 ms (176.9 ms–213.6 ms; med 184.8 ms; 5/5) | 19.6 ms (17.3 ms–22.9 ms; med 18.6 ms; 5/5) | 7.92 MiB | 7.04 MiB | 28 / 3 / 3 | 0.107 | 0.107 |
| **Medium** | 2 | baseline | 233.1 ms (198.8 ms–294.7 ms; med 228.1 ms; 5/5) | 238.0 ms (205.1 ms–326.5 ms; med 218.6 ms; 5/5) | 7.95 MiB | 7.37 MiB | 9 / 23 / 9 | 0.391 | 0.235 |
| **Medium** | 3 | baseline | 274.3 ms (257.1 ms–288.9 ms; med 269.4 ms; 5/5) | 6.37 s (6.26 s–6.56 s; med 6.29 s; 5/5) | 7.92 MiB | 9.33 MiB | 27 / 184 / 27 | 0.147 | 0.166 |
| **Medium** | 4 | baseline | 859.1 ms (752.3 ms–1.24 s; med 757.3 ms; 5/5) | 9.80 min (587.8 s) (9.16 min (549.6 s)–10.42 min (625.0 s); med 9.84 min (590.2 s); 5/5) | 8.00 MiB | 39.54 MiB | 81 / 1919 / 81 | 0.042 | 0.056 |
| **Medium** | 1 | aligned | 191.3 ms (176.9 ms–213.6 ms; med 184.8 ms; 5/5) | 52.8 ms (48.3 ms–62.0 ms; med 51.3 ms; 5/5) | 7.92 MiB | 7.09 MiB | 28 / 28 / 28 | 1.000 | 1.000 |
| **Medium** | 2 | aligned | 233.1 ms (198.8 ms–294.7 ms; med 228.1 ms; 5/5) | 1.92 s (1.86 s–2.02 s; med 1.89 s; 5/5) | 7.95 MiB | 17.24 MiB | 9 / 247 / 9 | 0.036 | 0.135 |
| **Medium** | 3 | aligned | 274.3 ms (257.1 ms–288.9 ms; med 269.4 ms; 5/5) | 47.90 s (42.71 s–56.34 s; med 45.44 s; 5/5) | 7.92 MiB | 114.06 MiB | 27 / 2445 / 27 | 0.011 | 0.024 |
| **Medium** | 4 | aligned | 859.1 ms (752.3 ms–1.24 s; med 757.3 ms; 5/5) | 30.07 min (1804.3 s) (29.53 min (1772.1 s)–30.38 min (1822.7 s); med 30.20 min (1812.2 s); 5/5) | 8.00 MiB | 1389.15 MiB | 81 / 30247 / 81 | 0.003 | 0.004 |
| **Large** | 1 | baseline | 614.5 ms (500.5 ms–743.2 ms; med 612.3 ms; 5/5) | 51.7 ms (36.7 ms–63.8 ms; med 52.7 ms; 5/5) | 7.91 MiB | 7.44 MiB | 57 / 3 / 3 | 0.053 | 0.053 |
| **Large** | 2 | baseline | 808.9 ms (682.2 ms–1.10 s; med 690.2 ms; 5/5) | 2.32 s (2.26 s–2.44 s; med 2.29 s; 5/5) | 7.95 MiB | 7.83 MiB | 9 / 32 / 9 | 0.281 | 0.135 |
| **Large** | 3 | baseline | 5.46 s (5.29 s–5.57 s; med 5.52 s; 5/5) | 5.09 min (305.5 s) (4.89 min (293.1 s)–5.29 min (317.5 s); med 5.04 min (302.4 s); 5/5) | 8.06 MiB | 10.26 MiB | 27 / 328 / 27 | 0.082 | 0.094 |
| **Large** | 4 | baseline | 56.29 s (51.29 s–1.07 min (64.2 s); med 54.00 s; 5/5) | Interrupted (0/5; stopped at 133.02 min (7981.4 s); peak 57.3 MiB) | 9.31 MiB | 57.30 MiB | Not comparable | — | — |
| **Large** | 1 | aligned | 614.5 ms (500.5 ms–743.2 ms; med 612.3 ms; 5/5) | 178.6 ms (150.4 ms–248.2 ms; med 158.5 ms; 5/5) | 7.91 MiB | 7.50 MiB | 57 / 57 / 57 | 1.000 | 1.000 |
| **Large** | 2 | aligned | 808.9 ms (682.2 ms–1.10 s; med 690.2 ms; 5/5) | 9.20 s (8.71 s–9.61 s; med 9.31 s; 5/5) | 7.95 MiB | 48.89 MiB | 9 / 549 / 9 | 0.016 | 0.109 |
| **Large** | 3 | aligned | 5.46 s (5.29 s–5.57 s; med 5.52 s; 5/5) | 12.15 min (729.0 s) (11.83 min (709.8 s)–12.42 min (745.0 s); med 12.25 min (735.1 s); 5/5) | 8.06 MiB | 471.73 MiB | 27 / 9171 / 27 | 0.003 | 0.010 |
| **Large** | 4 | aligned | 56.29 s (51.29 s–1.07 min (64.2 s); med 54.00 s; 5/5) | Timeout (0/5; stopped at 3.00 min (180.2 s)) | 9.31 MiB | — | Not comparable | — | — |
| **Very Large** | 1 | baseline | 850.8 ms (740.1 ms–962.2 ms; med 898.1 ms; 5/5) | 103.4 ms (38.1 ms–355.9 ms; med 41.3 ms; 5/5) | 9.84 MiB | 8.20 MiB | 104 / 3 / 3 | 0.029 | 0.029 |
| **Very Large** | 2 | baseline | 1.48 s (1.41 s–1.59 s; med 1.46 s; 5/5) | 8.35 s (7.95 s–9.11 s; med 8.25 s; 5/5) | 9.68 MiB | 8.38 MiB | 9 / 27 / 9 | 0.333 | 0.092 |
| **Very Large** | 3 | baseline | 10.34 s (10.10 s–10.63 s; med 10.31 s; 5/5) | 22.61 min (1356.5 s) (21.68 min (1301.0 s)–23.18 min (1390.9 s); med 22.75 min (1364.8 s); 5/5) | 10.38 MiB | 10.23 MiB | 27 / 282 / 27 | 0.096 | 0.094 |
| **Very Large** | 4 | baseline | 1.78 min (106.8 s) (1.73 min (103.8 s)–1.83 min (109.8 s); med 1.79 min (107.7 s); 5/5) | Timeout (0/5; stopped at 3.00 min (180.1 s)) | 12.40 MiB | — | Not comparable | — | — |
| **Very Large** | 5 | baseline | 17.47 min (1048.2 s) (17.20 min (1032.2 s)–17.62 min (1057.1 s); med 17.54 min (1052.3 s); 5/5) | Timeout (0/5; stopped at 3.00 min (180.1 s)) | 19.85 MiB | — | Not comparable | — | — |
| **Very Large** | 1 | aligned | 850.8 ms (740.1 ms–962.2 ms; med 898.1 ms; 5/5) | 181.2 ms (178.8 ms–183.9 ms; med 181.7 ms; 5/5) | 9.84 MiB | 8.21 MiB | 104 / 104 / 104 | 1.000 | 1.000 |
| **Very Large** | 2 | aligned | 1.48 s (1.41 s–1.59 s; med 1.46 s; 5/5) | 33.96 s (31.63 s–36.82 s; med 34.32 s; 5/5) | 9.68 MiB | 145.30 MiB | 9 / 973 / 9 | 0.009 | 0.105 |
| **Very Large** | 3 | aligned | 10.34 s (10.10 s–10.63 s; med 10.31 s; 5/5) | 61.50 min (3690.1 s) (59.99 min (3599.5 s)–64.86 min (3891.4 s); med 61.17 min (3670.2 s); 5/5) | 10.38 MiB | 1495.58 MiB | 27 / 15855 / 27 | 0.002 | 0.008 |
| **Very Large** | 4 | aligned | 1.78 min (106.8 s) (1.73 min (103.8 s)–1.83 min (109.8 s); med 1.79 min (107.7 s); 5/5) | Timeout (0/5; stopped at 3.01 min (180.4 s)) | 12.40 MiB | — | Not comparable | — | — |
| **Very Large** | 5 | aligned | 17.47 min (1048.2 s) (17.20 min (1032.2 s)–17.62 min (1057.1 s); med 17.54 min (1052.3 s); 5/5) | Timeout (0/5; stopped at 3.01 min (180.4 s)) | 19.85 MiB | — | Not comparable | — | — |

## Remaining Unfinished / Cancelled Configurations

The 6 deepest Pattern-miner-mm2 configurations (`0/5` completed) are excluded from completed-run averages:

| Experiment ID | Dataset | Mode | Depth | Status | Observed Elapsed / Peak RSS | Notes |
|---|---|---|---:|---|---|---|
| `large__pm__baseline__d4_s5` | Large | baseline | 4 | Interrupted | 133.02 min (7981.4 s) / 57.30 MiB | Cancelled/stopped by user after 7,981.36 s (2h 13m) during unlimited-timeout run_1 (peak RSS 58,680 KB / 57.30 MiB; prior Dec 8 180 s run also timed out at 180.10 s) |
| `large__pm__aligned__d4_s5` | Large | aligned | 4 | Timeout | 3.00 min (180.2 s) / — | Prior 180 s run timed out at 180.21 s; unlimited-timeout rerun was not executed (queue stopped/cancelled by user during large__pm__baseline__d4_s5) |
| `very_large__pm__baseline__d4_s5` | Very Large | baseline | 4 | Timeout | 3.00 min (180.1 s) / — | Prior 180 s run timed out at 180.10 s; unlimited-timeout rerun was not executed (queue stopped/cancelled by user during large__pm__baseline__d4_s5) |
| `very_large__pm__aligned__d4_s5` | Very Large | aligned | 4 | Timeout | 3.01 min (180.4 s) / — | Prior 180 s run timed out at 180.35 s; unlimited-timeout rerun was not executed (queue stopped/cancelled by user during large__pm__baseline__d4_s5) |
| `very_large__pm__baseline__d5_s5` | Very Large | baseline | 5 | Timeout | 3.00 min (180.1 s) / — | Prior 180 s run timed out at 180.10 s; unlimited-timeout rerun was not executed (queue stopped/cancelled by user during large__pm__baseline__d4_s5) |
| `very_large__pm__aligned__d5_s5` | Very Large | aligned | 5 | Timeout | 3.01 min (180.4 s) / — | Prior 180 s run timed out at 180.40 s; unlimited-timeout rerun was not executed (queue stopped/cancelled by user during large__pm__baseline__d4_s5) |

## Main Discovery Differences

- **Aligned Depth-1 & Attribute Parity:** Aligned depth-1 runs (`Small`–`Very Large`) and all `Ugly-sodaDrinker` depths (`1–3`) yield identical canonical pattern sets (`J = 1.000`).
- **Relational Depth Divergence (`d >= 2`):** Tested WARMR expands binary relations via directed chains only and hardcodes `(# attribute)` for constant branching, whereas Pattern-miner-mm2 expands connected binary-triplet structures (fan-out, in-branch, reverse, parallel, and constant-relational conjunctions) with occasional isomorphic duplicates from pre-alpha sorting.

## Raw Records & Directory Structure

- **Raw Per-Run Records:** [`results/final_benchmark/raw_runs/`](results/final_benchmark/raw_runs/)
- **Execution Logs, Checkpoints & Partial Runs:** `results/final_benchmark/execution_logs/`, `checkpoints/`, `partial_runs/`
- **Summary Tables:** [`results/final_benchmark/summary/`](results/final_benchmark/summary/) (`configuration_summary.csv`, `dataset_summary.csv`, `depth_summary.csv`, `comparison_summary.csv`, `run_summary.json`)
- **Pattern Validation & Comparisons:** [`results/final_benchmark/evaluated_patterns/`](results/final_benchmark/evaluated_patterns/)
- **All 13 Charts & Failure Reports:** [`results/final_benchmark/plots/`](results/final_benchmark/plots/), [`results/final_benchmark/reports/`](results/final_benchmark/reports/)
- **Archived Historical Runs:** [`results/archive/`](results/archive/)

## Reproduction

```bash
python3 scripts/run_benchmark_suite.py --reps 5 --timeout 0
python3 scripts/analyze_and_report.py
python3 scripts/run_controlled_and_expressiveness.py
MPLCONFIGDIR=/tmp/mpl python3 scripts/generate_benchmark_plots.py
python3 scripts/generate_docs.py
```

## License

Licensed under the MIT License ([`LICENSE`](LICENSE)).

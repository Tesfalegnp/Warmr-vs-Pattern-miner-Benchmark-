# WARMR vs Pattern-miner-mm2 Benchmark

![WARMR vs Pattern-miner-mm2 benchmark cover](docs/assets/cover_page.gif)

A reproducible benchmark of **WARMR** and **Pattern-miner-mm2** (standalone `conjunction-expansion-triplet.metta`) on the MORK/MM2 engine. It covers **6 datasets** (`5` to `10,000` facts), with **5 independent repetitions** per configuration. The final rerun used an **unlimited timeout policy**; a small number of incomplete records came from earlier timeout-limited runs.

> **Full Technical Report:** [`docs/BENCHMARK_REPORT.md`](docs/BENCHMARK_REPORT.md)  
> **WARMR-to-PM Adoption Roadmap:** [`docs/ADOPT_WARMR_IDEAS_IN_PATTERN_MINER.md`](docs/ADOPT_WARMR_IDEAS_IN_PATTERN_MINER.md)<br>
> **Copy-Paste Reproduction Commands:** [`DEMO_RUN_COMMANDS.md`](DEMO_RUN_COMMANDS.md)

## Main Findings

- **Depth 1:** Pattern-miner-mm2 had lower mean runtime than WARMR on all six datasets in the recorded runs. These are measurements of the tested configurations, not a universal ranking.
- **Deeper patterns:** The miners search different pattern shapes. WARMR primarily extends directed chains; Pattern-miner-mm2 explores more connected joins, which can create many more candidates and sharply increase runtime and memory at greater depth.
- **Pattern agreement:** Agreement depends on dataset, depth, and seed mode. Aligned runs match at depth 1 on Small through Very Large, and the Ugly-sodaDrinker baseline matches at all tested depths. Deeper relational results often differ.
- **Interpret results together:** Runtime, memory, and pattern overlap answer different questions. Support definitions also differ, so their support counts are not directly comparable.

See the [technical report](docs/BENCHMARK_REPORT.md) for the full result tables, definitions, figures, validation, and limitations.

## Datasets and Coverage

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

## Figures

Coverage and completion show which planned configurations finished; runtime and memory plots show cost by dataset and depth; the pattern and Jaccard plots show output volume and overlap.

![Dataset Coverage Matrix](results/final_benchmark/plots/01_dataset_coverage_matrix.png)

![Completed vs Unfinished Configs](results/final_benchmark/plots/02_completed_vs_unfinished_configs.png)

![Runtime by Dataset and Depth](results/final_benchmark/plots/03_runtime_by_dataset_and_depth.png)

![Peak Memory by Dataset and Depth](results/final_benchmark/plots/05_peak_memory_by_dataset_and_depth.png)

![Pattern Count vs Depth](results/final_benchmark/plots/09_pattern_count_vs_depth.png)

![Jaccard vs Depth](results/final_benchmark/plots/11_jaccard_vs_depth.png)

![Shared vs Specific Patterns](results/final_benchmark/plots/12_shared_vs_specific_patterns.png)

## Detailed Results

The README stays focused on the main conclusions. Full per-configuration runtime, memory, pattern counts, and similarity values are in the [technical report](docs/BENCHMARK_REPORT.md) and machine-readable summaries under `results/final_benchmark/summary/`.

## Remaining Unfinished / Cancelled Configurations

Six Pattern-miner-mm2 configurations did not complete all five repetitions. They are excluded from completed-run averages:

| Dataset | Mode | Depth | Status | Observed elapsed / peak RSS |
|---|---|---:|---|---|
| Large | baseline | 4 | Interrupted | 133.02 min (7981.4 s) / 57.30 MiB |
| Large | aligned | 4 | Timeout | 3.00 min (180.2 s) / — |
| Very Large | baseline | 4 | Timeout | 3.00 min (180.1 s) / — |
| Very Large | aligned | 4 | Timeout | 3.01 min (180.4 s) / — |
| Very Large | baseline | 5 | Timeout | 3.00 min (180.1 s) / — |
| Very Large | aligned | 5 | Timeout | 3.01 min (180.4 s) / — |

## Reproduction and Data

- **Raw Per-Run Records:** [`results/final_benchmark/raw_runs/`](results/final_benchmark/raw_runs/)
- **Execution Logs, Checkpoints & Partial Runs:** `results/final_benchmark/execution_logs/`, `checkpoints/`, `partial_runs/`
- **Summary Tables:** [`results/final_benchmark/summary/`](results/final_benchmark/summary/) (`configuration_summary.csv`, `dataset_summary.csv`, `depth_summary.csv`, `comparison_summary.csv`, `run_summary.json`)
- **Pattern Validation & Comparisons:** [`results/final_benchmark/evaluated_patterns/`](results/final_benchmark/evaluated_patterns/)
- **All 13 Charts & Failure Reports:** [`results/final_benchmark/plots/`](results/final_benchmark/plots/), [`results/final_benchmark/reports/`](results/final_benchmark/reports/)
- **Archived Historical Runs:** [`results/archive/`](results/archive/)

```bash
python3 scripts/run_benchmark_suite.py --reps 5 --timeout 0
python3 scripts/analyze_and_report.py
python3 scripts/run_controlled_and_expressiveness.py
MPLCONFIGDIR=/tmp/mpl python3 scripts/generate_benchmark_plots.py
python3 scripts/generate_docs.py
```

## License

Licensed under the MIT License ([`LICENSE`](LICENSE)).

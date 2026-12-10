# WARMR vs Pattern-miner-mm2: Complete Benchmark Technical Report

**Generated from verified run records:** `2026-12-10T05:58:58.781806+00:00`  
**Host:** `Linux hope-laptop 7.0.0-44-generic #44-Ubuntu SMP PREEMPT_DYNAMIC Fri Nov  6 02:38:04 UTC 2026 x86_64 GNU/Linux` | CPU: `AMD A12-9720P RADEON R7, 12 COMPUTE CORES 4C+8G` | RAM: `6.2Gi`  
**MORK binary:** `/home/hope/Projects/MORK/target/release/mork` (SHA-256 `e33e50905266...`)  
**Execution Policy:** `5` independent repetitions per configuration; the final rerun used `unlimited` timeout policy. Earlier timeout-limited records are identified as such below.
**Matrix Totals (`58` planned configurations, `290` planned runs):** `52` Completed (`5/5`), `0` Partial (`1–4/5`), `0` Out of memory, `6` Other unfinished/failed; **`260/266`** executed runs completed.

## 1. Executive Summary

This technical report compares **WARMR** and **Pattern-miner-mm2** (standalone `conjunction-expansion-triplet.metta`) on the MORK/MM2 engine across **6 datasets** (`5` to `10,000` facts) and per-dataset maximum depths (`1–2` through `1–5`). The final rerun used an unlimited timeout; some incomplete records were carried forward from earlier timeout-limited runs, as detailed below.

- **Coverage & Validation:** `52/58` configurations completed all `5/5` runs (`260` completed runs). All `91665` emitted pattern instances across completed/partial configurations passed independent support validation (`0` mismatches, `0` invalid patterns) under each miner's own semantics.
- **WARMR Scalability:** WARMR completed `21/21` planned configurations with flat peak RSS (`7.91–19.85 MiB` mean).
- **Pattern-miner-mm2 Scalability:** Pattern-miner-mm2 completed `31/37` configurations with mean peak RSS from `6.74` to `1495.58 MiB`. It was faster than WARMR at depth 1 on all 6 datasets, while deeper relational runs took minutes to hours. One Large depth-4 baseline run was manually stopped after `7,981.4 s`; five other depth-4/5 configurations retain earlier timeout-limited results and were not rerun.
- **Discovery Overlap:** Aligned depth-1 runs (`Small`–`Very Large`) and all `Ugly-sodaDrinker` depths (`1–3`) produced exact canonical pattern agreement (`J = 1.000`), whereas deeper relational comparisons (`d >= 2`) diverge due to WARMR's directed-chain and hardcoded `(# attribute)` bias rules vs. Pattern-miner-mm2's connected binary-triplet expansion.

### How to Read the Comparison

The benchmark compares two different pattern-search designs, not interchangeable implementations of one identical search space. Dataset, minimum support, and requested depth are held to the recorded matrix; the miners still differ in what they generate and how they count support. Read runtime and memory alongside the pattern-overlap results, not as a standalone winner score.

- **Depth** is the number of literals (facts/conditions) in a pattern. WARMR reports all frequent sizes up to the requested maximum; Pattern-miner-mm2 reports patterns at that exact size. Cumulative comparisons combine Pattern-miner-mm2's separate exact-size runs.
- **Support** is how often a pattern is considered frequent. WARMR counts distinct example keys; Pattern-miner-mm2 counts complete variable assignments. These values are not directly interchangeable.
- **Baseline vs. aligned** describes Pattern-miner-mm2's starting predicates. Baseline uses its minimal relational seeds; aligned adds the constants represented in WARMR's declared bias. This isolates some search-space differences, but does not make the algorithms identical.
- **Jaccard** measures overlap between canonical pattern sets: `shared / (all unique patterns in either set)`. `1.000` means the sets match; `0.000` means no patterns are shared. An undefined value means both compared sets are empty.

## 2. How the Algorithms Search

![Conceptual Architecture & End-to-End Pipeline](../results/final_benchmark/plots/13_architecture_and_discovery_pipeline.png)

In everyday terms, **WARMR grows patterns one step at a time along directed relation chains**, using its declared language bias to decide which conditions may be added. **Pattern-miner-mm2 grows connected groups of relations by joining triplets through existing variables or introducing new variables/constants.** Its broader set of possible joins can produce many more candidates, especially as depth increases.

Both prune candidates that fail their own minimum-support test. Because their candidate-generation rules and support definitions differ, a runtime difference does not by itself show that one algorithm is faster at solving an identical task. The aligned mode helps compare a more similar starting vocabulary; it does not remove the deeper search-rule differences.

### WARMR (`warmr-experiment/src/`)
1. **Declarative Language Bias (`language-bias.metta`):** Compiles `modeh` (`positive_example (+ person)`), `modeb` slot modes (`+` input, `-` output, `#` constant), `determination`, and `type_constant` declarations.
2. **Level-Wise BFS Refinement (`warmr.metta`, `search-loop.metta`):** Starts from root `(var 0)`. Level 1 instantiates `modeb` predicates; Levels 2–8 expand frequent candidates via directed output-variable chaining (`ref_l1_to_l2_chain`..`ref_l7_to_l8_chain`) or ordered `(# attribute)` constant branching (`ref_l1_to_l2_ordered`..`ref_l4_to_l5_ordered`).
3. **Key-Projected Support (`support-calc.metta`):** Joins candidates with `(positive_example $k)` and deduplicates `(key_witness $qid $k)` in AtomSpace.
4. **Anti-Monotonic Pruning & Cumulative Emission (`pruning.metta`, `output.metta`):** Infrequent candidates receive `prune_branch`; `emit_warmr_pattern` outputs all frequent patterns across levels `1..MAX_LENGTH`.

### Pattern-miner-mm2 (`Pattern-miner-mm2/src/freq/`)
1. **Seed Normalization (`conjunction-expansion-triplet.metta`):** Normalizes `(pattern 0 ($pred $left $right))` seeds with `vars_to_indices` and queues size-1 counting.
2. **Connected Triplet Expansion (`ce-build-fn`):** Pairs each frequent conjunction below `MAX-SIZE` with every normalized base triplet via existing variable slots, fresh variables (`max+1`), or constants while preserving connectedness, applying size-3 `ce-drop-abstract-*` checks.
3. **Sort-Before-Alpha Canonicalization (`utils.metta`):** Executes `sort-atom` on raw indexed atoms *before* `indices_to_vars` -> `vars_to_indices`, allowing isomorphic variable renumberings to appear as distinct raw outputs.
4. **Homomorphic Valuation Counting (`count-fast` + `support-cache`):** Counts all complete variable assignments satisfying the conjunction via `count-fast` and caches results in `(support-cache <cand> <support>)`.
5. **Exact-Depth Emission (`ce-save-pass-fn`):** Publishes `(expanded-conjunct $size $cand $support)` only when `$size == MAX-SIZE`.

## 3. Dataset Descriptions and Sizes

| Dataset | ID | Facts | File Size | Keys (`positive_example`) | Min Support | Predicates | Representation & Source |
|---|---|---:|---:|---:|---:|---|---|
| **Parent** | `parent` | 5 | 100 B | 7 | 1 | parent | Uses lowercase parent_lowercase.metta (5 facts) matching parent_bias.metta and parent_keys_individuals.metta (7 keys); parent.metta is the title-case copy of the same 5 facts. |
| **Ugly-sodaDrinker** | `ugly_soda_drinker` | 60 | 1,603 B | 20 | 2 | Inheritance | Both algorithms read the exact 60-fact ugly-sodaDrinker.metta; WARMR uses 20 individual keys in ugly-sodaDrinker_keys.metta. |
| **Small** | `small` | 100 | 2,948 B | 30 | 2 | HasSkill, LivesIn, MemberOf | 100-fact deterministic KB (truncated lexicographically during generation, containing HasSkill, LivesIn, and MemberOf); 30 person keys. |
| **Medium** | `medium` | 1,000 | 31,046 B | 150 | 5 | Parent, Friend, WorksWith, MemberOf, LivesIn, HasSkill | 1,000-fact synthetic KB across all 6 predicates (Parent, Friend, WorksWith, MemberOf, LivesIn, HasSkill); 150 person keys. |
| **Large** | `large` | 5,000 | 162,078 B | 400 | 5 | Parent, Friend, WorksWith, MemberOf, LivesIn, HasSkill | 5,000-fact synthetic KB across all 6 predicates; 400 person keys. |
| **Very Large** | `very_large` | 10,000 | 324,599 B | 800 | 5 | Parent, Friend, WorksWith, MemberOf, LivesIn, HasSkill | 10,000-fact synthetic KB across all 6 predicates; 800 person keys. |

## 4. Experiment Matrix

Per-dataset depth requirements: **Parent** `[1, 2]`, **Ugly-sodaDrinker** `[1, 2, 3]`, **Small** `[1, 2, 3]`, **Medium** `[1, 2, 3, 4]`, **Large** `[1, 2, 3, 4]`, **Very Large** `[1, 2, 3, 4, 5]`. Each executable configuration schedules **5 independent repetitions**.

![Dataset Coverage Matrix](../results/final_benchmark/plots/01_dataset_coverage_matrix.png)

![Completed vs Failed vs Unfinished Configurations](../results/final_benchmark/plots/02_completed_vs_unfinished_configs.png)

| Dataset | Depths Planned | WARMR (native) | PM Baseline | PM Aligned | Total Configs | Completed Runs / Planned |
|---|---|---|---|---|---:|---:|
| **Parent** | `[1, 2]` | 2/2 completed | 2/2 completed | Not distinct (equiv. Baseline) | 4 | 20/20 |
| **Ugly-sodaDrinker** | `[1, 2, 3]` | 3/3 completed | 3/3 completed | Not distinct (equiv. Baseline) | 6 | 30/30 |
| **Small** | `[1, 2, 3]` | 3/3 completed | 3/3 completed | 3/3 completed | 9 | 45/45 |
| **Medium** | `[1, 2, 3, 4]` | 4/4 completed | 4/4 completed | 4/4 completed | 12 | 60/60 |
| **Large** | `[1, 2, 3, 4]` | 4/4 completed | 3/4 completed | 3/4 completed | 12 | 50/60 |
| **Very Large** | `[1, 2, 3, 4, 5]` | 5/5 completed | 3/5 completed | 3/5 completed | 15 | 55/75 |

## 5. Depth Semantics

- **WARMR (`--max-length d`):** Explores BFS levels `1..d` and emits `(warmr_pattern ...)` for **every frequent pattern with length `1 <= len <= d`** in a single execution.
- **Pattern-miner-mm2 (`INPUT MAX-SIZE d`):** Expands candidates from size `1` up to `d` internally (caching all evaluated sizes in `support-cache`), but emits `(expanded-conjunct d ...)` **strictly at exact size `size == d`**. Cumulative comparison at depth `d` takes the canonical union of Pattern-miner-mm2 runs across `MAX-SIZE = 1..d`.

## 6. Support Definitions

- **WARMR (Key-Projected Support):** Joins candidate literals with `(positive_example $k)` and deduplicates `(key_witness $qid $k)` in AtomSpace, measuring **distinct matching example keys** (`<= |keys|`).
- **Pattern-miner-mm2 (Homomorphic Valuation Support):** Uses `count-fast` to count **all complete variable substitutions** satisfying the conjunction across the database.

## 7. Baseline and Aligned Methodology

- **WARMR Native Reference:** Executes once per `(dataset, depth)` using its declarative `*_bias.metta` (`mode = native`).
- **Pattern-miner-mm2 Baseline:** Uses native/minimal relational seeds (`(parent $x $y)` on Parent; 5 `Inheritance` seeds on Ugly-sodaDrinker; `(Parent $x $y)`, `(Friend $x $y)`, `(WorksWith $x $y)` on Small–Very Large).
- **Pattern-miner-mm2 Aligned:** Adds every `type_constant`-grounded `MemberOf`, `LivesIn`, and `HasSkill` seed from WARMR's `*_bias.metta` on `Small` (`17` seeds), `Medium` (`28`), `Large` (`57`), and `Very Large` (`104`). On `Parent` and `Ugly-sodaDrinker`, baseline seeds already match WARMR's full bias, so redundant aligned runs are omitted.

## 8. Five-Run Execution Methodology

Every executable configuration runs **5 independent sequential repetitions** (`run_1` through `run_5`) in isolated subprocesses (`start_new_session=True`, isolated `TMPDIR`) with direct-to-disk `stdout.txt`/`stderr.txt` streaming, `/usr/bin/time -v` metrics, and `time.perf_counter()` wall timing.

## 9. Execution Policy and Incomplete Runs

The final rerun used an **unlimited** timeout policy. Process-group RSS (`VmRSS` summed across `/proc` children) and host `MemAvailable`/`SwapFree` were polled every `5 s`, with heartbeats written to `execution_logs/` and `checkpoints/`. The incomplete configurations below include both one manually interrupted long run and configurations carried forward from earlier 180-second timeout-limited runs; their elapsed times are not evidence that an unlimited run finished or reached a resource limit. Incomplete runs are excluded from completed-run averages, and their partial outputs are retained.

## 10. Runtime Results

![Runtime by Dataset and Depth](../results/final_benchmark/plots/03_runtime_by_dataset_and_depth.png)

![Mean Runtime with Observed Range](../results/final_benchmark/plots/04_mean_runtime_with_range.png)

| Dataset | Algorithm / Mode | Depth | Mean Runtime | Observed Range | Median | Stddev | CPU Mean | Completed Runs |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Parent | WARMR (native) | 1 | 191.3 ms | 110.7 ms–323.4 ms | 183.9 ms | 82.3 ms | 0.11 s | 5/5 |
| Parent | PM (baseline) | 1 | 70.6 ms | 12.2 ms–303.5 ms | 12.4 ms | 130.2 ms | <0.01 s | 5/5 |
| Parent | WARMR (native) | 2 | 165.2 ms | 122.3 ms–253.6 ms | 136.7 ms | 54.7 ms | 0.12 s | 5/5 |
| Parent | PM (baseline) | 2 | 43.4 ms | 31.9 ms–54.4 ms | 45.5 ms | 10.2 ms | 0.03 s | 5/5 |
| Ugly-sodaDrinker | WARMR (native) | 1 | 162.8 ms | 116.3 ms–336.2 ms | 121.7 ms | 97.0 ms | 0.12 s | 5/5 |
| Ugly-sodaDrinker | PM (baseline) | 1 | 15.9 ms | 14.7 ms–19.2 ms | 15.2 ms | 1.9 ms | <0.01 s | 5/5 |
| Ugly-sodaDrinker | WARMR (native) | 2 | 124.8 ms | 118.0 ms–140.2 ms | 121.7 ms | 8.8 ms | 0.12 s | 5/5 |
| Ugly-sodaDrinker | PM (baseline) | 2 | 63.5 ms | 60.0 ms–67.2 ms | 64.1 ms | 2.7 ms | 0.05 s | 5/5 |
| Ugly-sodaDrinker | WARMR (native) | 3 | 136.9 ms | 130.8 ms–150.2 ms | 134.8 ms | 7.8 ms | 0.13 s | 5/5 |
| Ugly-sodaDrinker | PM (baseline) | 3 | 186.9 ms | 159.0 ms–227.0 ms | 184.7 ms | 28.5 ms | 0.15 s | 5/5 |
| Small | WARMR (native) | 1 | 126.8 ms | 122.3 ms–130.2 ms | 128.7 ms | 3.7 ms | 0.12 s | 5/5 |
| Small | PM (baseline) | 1 | 12.9 ms | 12.3 ms–14.1 ms | 12.6 ms | 0.8 ms | <0.01 s | 5/5 |
| Small | PM (aligned) | 1 | 29.2 ms | 27.5 ms–31.3 ms | 29.0 ms | 1.4 ms | 0.02 s | 5/5 |
| Small | WARMR (native) | 2 | 132.7 ms | 122.6 ms–160.0 ms | 126.2 ms | 15.4 ms | 0.12 s | 5/5 |
| Small | PM (baseline) | 2 | 13.4 ms | 11.8 ms–16.1 ms | 13.0 ms | 1.6 ms | <0.01 s | 5/5 |
| Small | PM (aligned) | 2 | 547.8 ms | 486.3 ms–618.7 ms | 560.1 ms | 56.9 ms | 0.53 s | 5/5 |
| Small | WARMR (native) | 3 | 123.7 ms | 120.1 ms–128.2 ms | 122.6 ms | 3.9 ms | 0.12 s | 5/5 |
| Small | PM (baseline) | 3 | 12.4 ms | 11.6 ms–13.3 ms | 12.1 ms | 0.8 ms | <0.01 s | 5/5 |
| Small | PM (aligned) | 3 | 2.44 s | 2.07 s–2.93 s | 2.41 s | 312.6 ms | 2.28 s | 5/5 |
| Medium | WARMR (native) | 1 | 191.3 ms | 176.9 ms–213.6 ms | 184.8 ms | 16.3 ms | 0.18 s | 5/5 |
| Medium | PM (baseline) | 1 | 19.6 ms | 17.3 ms–22.9 ms | 18.6 ms | 2.3 ms | 0.01 s | 5/5 |
| Medium | PM (aligned) | 1 | 52.8 ms | 48.3 ms–62.0 ms | 51.3 ms | 5.5 ms | 0.04 s | 5/5 |
| Medium | WARMR (native) | 2 | 233.1 ms | 198.8 ms–294.7 ms | 228.1 ms | 37.3 ms | 0.20 s | 5/5 |
| Medium | PM (baseline) | 2 | 238.0 ms | 205.1 ms–326.5 ms | 218.6 ms | 50.0 ms | 0.21 s | 5/5 |
| Medium | PM (aligned) | 2 | 1.92 s | 1.86 s–2.02 s | 1.89 s | 63.4 ms | 1.86 s | 5/5 |
| Medium | WARMR (native) | 3 | 274.3 ms | 257.1 ms–288.9 ms | 269.4 ms | 13.5 ms | 0.28 s | 5/5 |
| Medium | PM (baseline) | 3 | 6.37 s | 6.26 s–6.56 s | 6.29 s | 128.8 ms | 6.33 s | 5/5 |
| Medium | PM (aligned) | 3 | 47.90 s | 42.71 s–56.34 s | 45.44 s | 5.95 s | 45.32 s | 5/5 |
| Medium | WARMR (native) | 4 | 859.1 ms | 752.3 ms–1.24 s | 757.3 ms | 213.5 ms | 0.78 s | 5/5 |
| Medium | PM (baseline) | 4 | 9.80 min (587.8 s) | 9.16 min (549.6 s)–10.42 min (625.0 s) | 9.84 min (590.2 s) | 29.41 s | 9.59 min | 5/5 |
| Medium | PM (aligned) | 4 | 30.07 min (1804.3 s) | 29.53 min (1772.1 s)–30.38 min (1822.7 s) | 30.20 min (1812.2 s) | 21.89 s | 29.98 min | 5/5 |
| Large | WARMR (native) | 1 | 614.5 ms | 500.5 ms–743.2 ms | 612.3 ms | 92.9 ms | 0.44 s | 5/5 |
| Large | PM (baseline) | 1 | 51.7 ms | 36.7 ms–63.8 ms | 52.7 ms | 10.2 ms | 0.02 s | 5/5 |
| Large | PM (aligned) | 1 | 178.6 ms | 150.4 ms–248.2 ms | 158.5 ms | 41.1 ms | 0.10 s | 5/5 |
| Large | WARMR (native) | 2 | 808.9 ms | 682.2 ms–1.10 s | 690.2 ms | 185.4 ms | 0.74 s | 5/5 |
| Large | PM (baseline) | 2 | 2.32 s | 2.26 s–2.44 s | 2.29 s | 72.0 ms | 2.27 s | 5/5 |
| Large | PM (aligned) | 2 | 9.20 s | 8.71 s–9.61 s | 9.31 s | 408.2 ms | 8.99 s | 5/5 |
| Large | WARMR (native) | 3 | 5.46 s | 5.29 s–5.57 s | 5.52 s | 118.2 ms | 5.43 s | 5/5 |
| Large | PM (baseline) | 3 | 5.09 min (305.5 s) | 4.89 min (293.1 s)–5.29 min (317.5 s) | 5.04 min (302.4 s) | 9.49 s | 5.02 min | 5/5 |
| Large | PM (aligned) | 3 | 12.15 min (729.0 s) | 11.83 min (709.8 s)–12.42 min (745.0 s) | 12.25 min (735.1 s) | 15.70 s | 12.09 min | 5/5 |
| Large | WARMR (native) | 4 | 56.29 s | 51.29 s–1.07 min (64.2 s) | 54.00 s | 5.68 s | 55.53 s | 5/5 |
| Large | PM (baseline) | 4 | Interrupted (0/5; stopped at 133.02 min (7981.4 s); peak 57.3 MiB) | — | — | — | — | 0/5 |
| Large | PM (aligned) | 4 | Timeout (0/5; stopped at 3.00 min (180.2 s)) | — | — | — | — | 0/5 |
| Very Large | WARMR (native) | 1 | 850.8 ms | 740.1 ms–962.2 ms | 898.1 ms | 100.4 ms | 0.77 s | 5/5 |
| Very Large | PM (baseline) | 1 | 103.4 ms | 38.1 ms–355.9 ms | 41.3 ms | 141.1 ms | 0.03 s | 5/5 |
| Very Large | PM (aligned) | 1 | 181.2 ms | 178.8 ms–183.9 ms | 181.7 ms | 2.0 ms | 0.17 s | 5/5 |
| Very Large | WARMR (native) | 2 | 1.48 s | 1.41 s–1.59 s | 1.46 s | 72.1 ms | 1.48 s | 5/5 |
| Very Large | PM (baseline) | 2 | 8.35 s | 7.95 s–9.11 s | 8.25 s | 445.9 ms | 8.24 s | 5/5 |
| Very Large | PM (aligned) | 2 | 33.96 s | 31.63 s–36.82 s | 34.32 s | 2.05 s | 33.23 s | 5/5 |
| Very Large | WARMR (native) | 3 | 10.34 s | 10.10 s–10.63 s | 10.31 s | 200.0 ms | 10.33 s | 5/5 |
| Very Large | PM (baseline) | 3 | 22.61 min (1356.5 s) | 21.68 min (1301.0 s)–23.18 min (1390.9 s) | 22.75 min (1364.8 s) | 33.24 s | 22.44 min | 5/5 |
| Very Large | PM (aligned) | 3 | 61.50 min (3690.1 s) | 59.99 min (3599.5 s)–64.86 min (3891.4 s) | 61.17 min (3670.2 s) | 1.96 min (117.3 s) | 61.36 min | 5/5 |
| Very Large | WARMR (native) | 4 | 1.78 min (106.8 s) | 1.73 min (103.8 s)–1.83 min (109.8 s) | 1.79 min (107.7 s) | 2.51 s | 1.78 min | 5/5 |
| Very Large | PM (baseline) | 4 | Timeout (0/5; stopped at 3.00 min (180.1 s)) | — | — | — | — | 0/5 |
| Very Large | PM (aligned) | 4 | Timeout (0/5; stopped at 3.01 min (180.4 s)) | — | — | — | — | 0/5 |
| Very Large | WARMR (native) | 5 | 17.47 min (1048.2 s) | 17.20 min (1032.2 s)–17.62 min (1057.1 s) | 17.54 min (1052.3 s) | 9.63 s | 17.40 min | 5/5 |
| Very Large | PM (baseline) | 5 | Timeout (0/5; stopped at 3.00 min (180.1 s)) | — | — | — | — | 0/5 |
| Very Large | PM (aligned) | 5 | Timeout (0/5; stopped at 3.01 min (180.4 s)) | — | — | — | — | 0/5 |

## 11. Memory Results

![Peak Memory by Dataset and Depth](../results/final_benchmark/plots/05_peak_memory_by_dataset_and_depth.png)

![Mean Peak Memory with Observed Range](../results/final_benchmark/plots/06_mean_peak_memory_with_range.png)

| Dataset | Algorithm / Mode | Depth | Mean Peak RSS | Observed Range | Median | Stddev | Completed Runs |
|---|---|---:|---:|---:|---:|---:|---:|
| Parent | WARMR (native) | 1 | 7.91 MiB | 7.87–8.04 MiB | 7.88 MiB | 0.07 MiB | 5/5 |
| Parent | PM (baseline) | 1 | 6.74 MiB | 6.62–6.80 MiB | 6.78 MiB | 0.07 MiB | 5/5 |
| Parent | WARMR (native) | 2 | 7.93 MiB | 7.86–7.99 MiB | 7.92 MiB | 0.06 MiB | 5/5 |
| Parent | PM (baseline) | 2 | 7.11 MiB | 6.98–7.22 MiB | 7.11 MiB | 0.08 MiB | 5/5 |
| Ugly-sodaDrinker | WARMR (native) | 1 | 7.97 MiB | 7.93–8.05 MiB | 7.93 MiB | 0.06 MiB | 5/5 |
| Ugly-sodaDrinker | PM (baseline) | 1 | 6.83 MiB | 6.78–6.89 MiB | 6.82 MiB | 0.04 MiB | 5/5 |
| Ugly-sodaDrinker | WARMR (native) | 2 | 7.96 MiB | 7.87–8.18 MiB | 7.93 MiB | 0.13 MiB | 5/5 |
| Ugly-sodaDrinker | PM (baseline) | 2 | 7.52 MiB | 7.36–7.59 MiB | 7.55 MiB | 0.10 MiB | 5/5 |
| Ugly-sodaDrinker | WARMR (native) | 3 | 8.01 MiB | 7.89–8.05 MiB | 8.04 MiB | 0.07 MiB | 5/5 |
| Ugly-sodaDrinker | PM (baseline) | 3 | 7.96 MiB | 7.87–8.06 MiB | 7.95 MiB | 0.07 MiB | 5/5 |
| Small | WARMR (native) | 1 | 7.95 MiB | 7.80–8.11 MiB | 7.99 MiB | 0.12 MiB | 5/5 |
| Small | PM (baseline) | 1 | 6.82 MiB | 6.77–6.89 MiB | 6.82 MiB | 0.05 MiB | 5/5 |
| Small | PM (aligned) | 1 | 6.98 MiB | 6.91–7.08 MiB | 6.98 MiB | 0.06 MiB | 5/5 |
| Small | WARMR (native) | 2 | 7.96 MiB | 7.91–7.99 MiB | 7.98 MiB | 0.04 MiB | 5/5 |
| Small | PM (baseline) | 2 | 6.85 MiB | 6.84–6.87 MiB | 6.85 MiB | 0.01 MiB | 5/5 |
| Small | PM (aligned) | 2 | 9.96 MiB | 9.89–10.02 MiB | 9.98 MiB | 0.06 MiB | 5/5 |
| Small | WARMR (native) | 3 | 7.93 MiB | 7.87–7.99 MiB | 7.93 MiB | 0.06 MiB | 5/5 |
| Small | PM (baseline) | 3 | 6.83 MiB | 6.81–6.89 MiB | 6.82 MiB | 0.03 MiB | 5/5 |
| Small | PM (aligned) | 3 | 18.06 MiB | 17.95–18.30 MiB | 18.00 MiB | 0.15 MiB | 5/5 |
| Medium | WARMR (native) | 1 | 7.92 MiB | 7.78–8.18 MiB | 7.87 MiB | 0.15 MiB | 5/5 |
| Medium | PM (baseline) | 1 | 7.04 MiB | 6.98–7.09 MiB | 7.02 MiB | 0.05 MiB | 5/5 |
| Medium | PM (aligned) | 1 | 7.09 MiB | 7.07–7.12 MiB | 7.10 MiB | 0.02 MiB | 5/5 |
| Medium | WARMR (native) | 2 | 7.95 MiB | 7.86–8.12 MiB | 7.93 MiB | 0.11 MiB | 5/5 |
| Medium | PM (baseline) | 2 | 7.37 MiB | 7.18–7.48 MiB | 7.41 MiB | 0.12 MiB | 5/5 |
| Medium | PM (aligned) | 2 | 17.24 MiB | 17.06–17.37 MiB | 17.22 MiB | 0.12 MiB | 5/5 |
| Medium | WARMR (native) | 3 | 7.92 MiB | 7.89–7.98 MiB | 7.91 MiB | 0.04 MiB | 5/5 |
| Medium | PM (baseline) | 3 | 9.33 MiB | 9.21–9.40 MiB | 9.35 MiB | 0.08 MiB | 5/5 |
| Medium | PM (aligned) | 3 | 114.06 MiB | 113.53–114.35 MiB | 114.12 MiB | 0.33 MiB | 5/5 |
| Medium | WARMR (native) | 4 | 8.00 MiB | 7.82–8.16 MiB | 8.01 MiB | 0.12 MiB | 5/5 |
| Medium | PM (baseline) | 4 | 39.54 MiB | 38.90–40.35 MiB | 39.34 MiB | 0.65 MiB | 5/5 |
| Medium | PM (aligned) | 4 | 1389.15 MiB | 1388.93–1389.34 MiB | 1389.17 MiB | 0.20 MiB | 5/5 |
| Large | WARMR (native) | 1 | 7.91 MiB | 7.82–7.99 MiB | 7.91 MiB | 0.07 MiB | 5/5 |
| Large | PM (baseline) | 1 | 7.44 MiB | 7.38–7.51 MiB | 7.43 MiB | 0.05 MiB | 5/5 |
| Large | PM (aligned) | 1 | 7.50 MiB | 7.30–7.62 MiB | 7.52 MiB | 0.12 MiB | 5/5 |
| Large | WARMR (native) | 2 | 7.95 MiB | 7.83–8.05 MiB | 7.99 MiB | 0.10 MiB | 5/5 |
| Large | PM (baseline) | 2 | 7.83 MiB | 7.76–7.90 MiB | 7.84 MiB | 0.06 MiB | 5/5 |
| Large | PM (aligned) | 2 | 48.89 MiB | 48.70–49.22 MiB | 48.86 MiB | 0.21 MiB | 5/5 |
| Large | WARMR (native) | 3 | 8.06 MiB | 8.04–8.09 MiB | 8.05 MiB | 0.03 MiB | 5/5 |
| Large | PM (baseline) | 3 | 10.26 MiB | 10.10–10.55 MiB | 10.19 MiB | 0.20 MiB | 5/5 |
| Large | PM (aligned) | 3 | 471.73 MiB | 470.11–473.67 MiB | 471.41 MiB | 1.40 MiB | 5/5 |
| Large | WARMR (native) | 4 | 9.31 MiB | 9.08–9.52 MiB | 9.34 MiB | 0.18 MiB | 5/5 |
| Large | PM (baseline) | 4 | Interrupted (0/5; stopped at 133.02 min (7981.4 s); peak 57.3 MiB) | — | — | — | 0/5 |
| Large | PM (aligned) | 4 | Timeout (0/5; stopped at 3.00 min (180.2 s)) | — | — | — | 0/5 |
| Very Large | WARMR (native) | 1 | 9.84 MiB | 9.73–9.94 MiB | 9.82 MiB | 0.08 MiB | 5/5 |
| Very Large | PM (baseline) | 1 | 8.20 MiB | 7.99–8.30 MiB | 8.27 MiB | 0.13 MiB | 5/5 |
| Very Large | PM (aligned) | 1 | 8.21 MiB | 8.12–8.30 MiB | 8.19 MiB | 0.07 MiB | 5/5 |
| Very Large | WARMR (native) | 2 | 9.68 MiB | 9.26–9.96 MiB | 9.70 MiB | 0.27 MiB | 5/5 |
| Very Large | PM (baseline) | 2 | 8.38 MiB | 8.31–8.51 MiB | 8.35 MiB | 0.08 MiB | 5/5 |
| Very Large | PM (aligned) | 2 | 145.30 MiB | 145.21–145.41 MiB | 145.25 MiB | 0.10 MiB | 5/5 |
| Very Large | WARMR (native) | 3 | 10.38 MiB | 10.36–10.40 MiB | 10.38 MiB | 0.02 MiB | 5/5 |
| Very Large | PM (baseline) | 3 | 10.23 MiB | 9.98–10.43 MiB | 10.23 MiB | 0.17 MiB | 5/5 |
| Very Large | PM (aligned) | 3 | 1495.58 MiB | 1494.76–1497.65 MiB | 1494.88 MiB | 1.24 MiB | 5/5 |
| Very Large | WARMR (native) | 4 | 12.40 MiB | 12.25–12.52 MiB | 12.46 MiB | 0.12 MiB | 5/5 |
| Very Large | PM (baseline) | 4 | Timeout (0/5; stopped at 3.00 min (180.1 s)) | — | — | — | 0/5 |
| Very Large | PM (aligned) | 4 | Timeout (0/5; stopped at 3.01 min (180.4 s)) | — | — | — | 0/5 |
| Very Large | WARMR (native) | 5 | 19.85 MiB | 19.65–19.99 MiB | 19.86 MiB | 0.14 MiB | 5/5 |
| Very Large | PM (baseline) | 5 | Timeout (0/5; stopped at 3.00 min (180.1 s)) | — | — | — | 0/5 |
| Very Large | PM (aligned) | 5 | Timeout (0/5; stopped at 3.01 min (180.4 s)) | — | — | — | 0/5 |

## 12. Pattern Discovery Results

![Pattern Count vs Depth](../results/final_benchmark/plots/09_pattern_count_vs_depth.png)

![Pattern Count vs Dataset Size](../results/final_benchmark/plots/10_pattern_count_vs_dataset_size.png)

| Dataset | Algorithm / Mode | Depth | Candidates | Raw Frequent | Unique Canonical | Duplicates | Exact-Depth Unique | Mean (Min–Max) | Deterministic | Completed |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| Parent | WARMR (native) | 1 | 1 | 1 | 1 | 0 | 1 | 1.0 (1–1) | Yes | 5/5 |
| Parent | PM (baseline) | 1 | 1 | 1 | 1 | 0 | 1 | 1.0 (1–1) | Yes | 5/5 |
| Parent | WARMR (native) | 2 | 2 | 2 | 2 | 0 | 1 | 2.0 (2–2) | Yes | 5/5 |
| Parent | PM (baseline) | 2 | 7 | 4 | 3 | 1 | 3 | 3.0 (3–3) | Yes | 5/5 |
| Ugly-sodaDrinker | WARMR (native) | 1 | 5 | 5 | 5 | 0 | 5 | 5.0 (5–5) | Yes | 5/5 |
| Ugly-sodaDrinker | PM (baseline) | 1 | 5 | 5 | 5 | 0 | 5 | 5.0 (5–5) | Yes | 5/5 |
| Ugly-sodaDrinker | WARMR (native) | 2 | 15 | 14 | 14 | 0 | 9 | 14.0 (14–14) | Yes | 5/5 |
| Ugly-sodaDrinker | PM (baseline) | 2 | 15 | 9 | 9 | 0 | 9 | 9.0 (9–9) | Yes | 5/5 |
| Ugly-sodaDrinker | WARMR (native) | 3 | 23 | 20 | 20 | 0 | 6 | 20.0 (20–20) | Yes | 5/5 |
| Ugly-sodaDrinker | PM (baseline) | 3 | 25 | 6 | 6 | 0 | 6 | 6.0 (6–6) | Yes | 5/5 |
| Small | WARMR (native) | 1 | 17 | 13 | 13 | 0 | 13 | 13.0 (13–13) | Yes | 5/5 |
| Small | PM (baseline) | 1 | 3 | 0 | 0 | 0 | 0 | 0.0 (0–0) | Yes | 5/5 |
| Small | PM (aligned) | 1 | 17 | 13 | 13 | 0 | 13 | 13.0 (13–13) | Yes | 5/5 |
| Small | WARMR (native) | 2 | 17 | 13 | 13 | 0 | 0 | 13.0 (13–13) | Yes | 5/5 |
| Small | PM (baseline) | 2 | 3 | 0 | 0 | 0 | 0 | 0.0 (0–0) | Yes | 5/5 |
| Small | PM (aligned) | 2 | 225 | 37 | 37 | 0 | 37 | 37.0 (37–37) | Yes | 5/5 |
| Small | WARMR (native) | 3 | 17 | 13 | 13 | 0 | 0 | 13.0 (13–13) | Yes | 5/5 |
| Small | PM (baseline) | 3 | 3 | 0 | 0 | 0 | 0 | 0.0 (0–0) | Yes | 5/5 |
| Small | PM (aligned) | 3 | 834 | 18 | 18 | 0 | 18 | 18.0 (18–18) | Yes | 5/5 |
| Medium | WARMR (native) | 1 | 28 | 28 | 28 | 0 | 28 | 28.0 (28–28) | Yes | 5/5 |
| Medium | PM (baseline) | 1 | 3 | 3 | 3 | 0 | 3 | 3.0 (3–3) | Yes | 5/5 |
| Medium | PM (aligned) | 1 | 28 | 28 | 28 | 0 | 28 | 28.0 (28–28) | Yes | 5/5 |
| Medium | WARMR (native) | 2 | 37 | 37 | 37 | 0 | 9 | 37.0 (37–37) | Yes | 5/5 |
| Medium | PM (baseline) | 2 | 51 | 26 | 23 | 3 | 23 | 23.0 (23–23) | Yes | 5/5 |
| Medium | PM (aligned) | 2 | 601 | 250 | 247 | 3 | 247 | 247.0 (247–247) | Yes | 5/5 |
| Medium | WARMR (native) | 3 | 64 | 64 | 64 | 0 | 27 | 64.0 (64–64) | Yes | 5/5 |
| Medium | PM (baseline) | 3 | 512 | 313 | 184 | 129 | 184 | 184.0 (184–184) | Yes | 5/5 |
| Medium | PM (aligned) | 3 | 8865 | 3016 | 2445 | 571 | 2445 | 2445.0 (2445–2445) | Yes | 5/5 |
| Medium | WARMR (native) | 4 | 145 | 145 | 145 | 0 | 81 | 145.0 (145–145) | Yes | 5/5 |
| Medium | PM (baseline) | 4 | 6256 | 4438 | 1919 | 2519 | 1919 | 1919.0 (1919–1919) | Yes | 5/5 |
| Medium | PM (aligned) | 4 | 138834 | 50610 | 30247 | 20363 | 30247 | 30247.0 (30247–30247) | Yes | 5/5 |
| Large | WARMR (native) | 1 | 57 | 57 | 57 | 0 | 57 | 57.0 (57–57) | Yes | 5/5 |
| Large | PM (baseline) | 1 | 3 | 3 | 3 | 0 | 3 | 3.0 (3–3) | Yes | 5/5 |
| Large | PM (aligned) | 1 | 57 | 57 | 57 | 0 | 57 | 57.0 (57–57) | Yes | 5/5 |
| Large | WARMR (native) | 2 | 66 | 66 | 66 | 0 | 9 | 66.0 (66–66) | Yes | 5/5 |
| Large | PM (baseline) | 2 | 51 | 35 | 32 | 3 | 32 | 32.0 (32–32) | Yes | 5/5 |
| Large | PM (aligned) | 2 | 2022 | 552 | 549 | 3 | 549 | 549.0 (549–549) | Yes | 5/5 |
| Large | WARMR (native) | 3 | 93 | 93 | 93 | 0 | 27 | 93.0 (93–93) | Yes | 5/5 |
| Large | PM (baseline) | 3 | 568 | 543 | 328 | 215 | 328 | 328.0 (328–328) | Yes | 5/5 |
| Large | PM (aligned) | 3 | 33450 | 10450 | 9171 | 1279 | 9171 | 9171.0 (9171–9171) | Yes | 5/5 |
| Large | WARMR (native) | 4 | 174 | 174 | 174 | 0 | 81 | 174.0 (174–174) | Yes | 5/5 |
| Large | PM (baseline) | 4 | — | — | — | — | — | — | — | 0/5 (Interrupted) |
| Large | PM (aligned) | 4 | — | — | — | — | — | — | — | 0/5 (Timeout) |
| Very Large | WARMR (native) | 1 | 104 | 104 | 104 | 0 | 104 | 104.0 (104–104) | Yes | 5/5 |
| Very Large | PM (baseline) | 1 | 3 | 3 | 3 | 0 | 3 | 3.0 (3–3) | Yes | 5/5 |
| Very Large | PM (aligned) | 1 | 104 | 104 | 104 | 0 | 104 | 104.0 (104–104) | Yes | 5/5 |
| Very Large | WARMR (native) | 2 | 113 | 113 | 113 | 0 | 9 | 113.0 (113–113) | Yes | 5/5 |
| Very Large | PM (baseline) | 2 | 51 | 30 | 27 | 3 | 27 | 27.0 (27–27) | Yes | 5/5 |
| Very Large | PM (aligned) | 2 | 6111 | 976 | 973 | 3 | 973 | 973.0 (973–973) | Yes | 5/5 |
| Very Large | WARMR (native) | 3 | 140 | 140 | 140 | 0 | 27 | 140.0 (140–140) | Yes | 5/5 |
| Very Large | PM (baseline) | 3 | 541 | 475 | 282 | 193 | 282 | 282.0 (282–282) | Yes | 5/5 |
| Very Large | PM (aligned) | 3 | 104678 | 17873 | 15855 | 2018 | 15855 | 15855.0 (15855–15855) | Yes | 5/5 |
| Very Large | WARMR (native) | 4 | 221 | 221 | 221 | 0 | 81 | 221.0 (221–221) | Yes | 5/5 |
| Very Large | PM (baseline) | 4 | — | — | — | — | — | — | — | 0/5 (Timeout) |
| Very Large | PM (aligned) | 4 | — | — | — | — | — | — | — | 0/5 (Timeout) |
| Very Large | WARMR (native) | 5 | 464 | 464 | 464 | 0 | 243 | 464.0 (464–464) | Yes | 5/5 |
| Very Large | PM (baseline) | 5 | — | — | — | — | — | — | — | 0/5 (Timeout) |
| Very Large | PM (aligned) | 5 | — | — | — | — | — | — | — | 0/5 (Timeout) |

## 13. Exact-Depth versus Cumulative Results

On **Parent (`d=2, s=1`)**: WARMR inspects `2` candidates (`1` at L1 + `1` at L2) and emits `1` exact depth-2 pattern and `2` cumulative patterns (`1..2`). Pattern-miner-mm2 (`d=2`) evaluates `7` candidates in `support-cache` and emits `4` raw (`3` unique, `1` duplicate) exact depth-2 patterns; unioning PM `d=1` and `d=2` yields `4` unique cumulative patterns.

## 14. Pattern Overlap and Jaccard

![Jaccard vs Depth](../results/final_benchmark/plots/11_jaccard_vs_depth.png)

![Shared vs Specific Patterns](../results/final_benchmark/plots/12_shared_vs_specific_patterns.png)

| Dataset | Mode | Depth | View | WARMR Uniq | PM Raw / Uniq (Dups) | Shared | W-only | PM-only | Union | Jaccard | Classification |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| Parent | baseline | 1 | exact_depth | 1 | 1 / 1 (0) | 1 | 0 | 0 | 1 | 1.000 | SAME |
| Parent | baseline | 1 | cumulative | 1 | 1 / 1 (0) | 1 | 0 | 0 | 1 | 1.000 | SAME |
| Parent | baseline | 2 | exact_depth | 1 | 4 / 3 (1) | 1 | 0 | 2 | 3 | 0.333 | PARTIALLY SAME |
| Parent | baseline | 2 | cumulative | 2 | 5 / 4 (1) | 2 | 0 | 2 | 4 | 0.500 | PARTIALLY SAME |
| Ugly-sodaDrinker | baseline | 1 | exact_depth | 5 | 5 / 5 (0) | 5 | 0 | 0 | 5 | 1.000 | SAME |
| Ugly-sodaDrinker | baseline | 1 | cumulative | 5 | 5 / 5 (0) | 5 | 0 | 0 | 5 | 1.000 | SAME |
| Ugly-sodaDrinker | baseline | 2 | exact_depth | 9 | 9 / 9 (0) | 9 | 0 | 0 | 9 | 1.000 | SAME |
| Ugly-sodaDrinker | baseline | 2 | cumulative | 14 | 14 / 14 (0) | 14 | 0 | 0 | 14 | 1.000 | SAME |
| Ugly-sodaDrinker | baseline | 3 | exact_depth | 6 | 6 / 6 (0) | 6 | 0 | 0 | 6 | 1.000 | SAME |
| Ugly-sodaDrinker | baseline | 3 | cumulative | 20 | 20 / 20 (0) | 20 | 0 | 0 | 20 | 1.000 | SAME |
| Small | baseline | 1 | exact_depth | 13 | 0 / 0 (0) | 0 | 13 | 0 | 13 | 0.000 | WARMR ONLY |
| Small | baseline | 1 | cumulative | 13 | 0 / 0 (0) | 0 | 13 | 0 | 13 | 0.000 | WARMR ONLY |
| Small | baseline | 2 | exact_depth | 0 | 0 / 0 (0) | 0 | 0 | 0 | 0 | undefined | BOTH EMPTY |
| Small | baseline | 2 | cumulative | 13 | 0 / 0 (0) | 0 | 13 | 0 | 13 | 0.000 | WARMR ONLY |
| Small | baseline | 3 | exact_depth | 0 | 0 / 0 (0) | 0 | 0 | 0 | 0 | undefined | BOTH EMPTY |
| Small | baseline | 3 | cumulative | 13 | 0 / 0 (0) | 0 | 13 | 0 | 13 | 0.000 | WARMR ONLY |
| Small | aligned | 1 | exact_depth | 13 | 13 / 13 (0) | 13 | 0 | 0 | 13 | 1.000 | SAME |
| Small | aligned | 1 | cumulative | 13 | 13 / 13 (0) | 13 | 0 | 0 | 13 | 1.000 | SAME |
| Small | aligned | 2 | exact_depth | 0 | 37 / 37 (0) | 0 | 0 | 37 | 37 | 0.000 | PATTERN-MINER-MM2 ONLY |
| Small | aligned | 2 | cumulative | 13 | 50 / 50 (0) | 13 | 0 | 37 | 50 | 0.260 | PARTIALLY SAME |
| Small | aligned | 3 | exact_depth | 0 | 18 / 18 (0) | 0 | 0 | 18 | 18 | 0.000 | PATTERN-MINER-MM2 ONLY |
| Small | aligned | 3 | cumulative | 13 | 68 / 68 (0) | 13 | 0 | 55 | 68 | 0.191 | PARTIALLY SAME |
| Medium | baseline | 1 | exact_depth | 28 | 3 / 3 (0) | 3 | 25 | 0 | 28 | 0.107 | PARTIALLY SAME |
| Medium | baseline | 1 | cumulative | 28 | 3 / 3 (0) | 3 | 25 | 0 | 28 | 0.107 | PARTIALLY SAME |
| Medium | baseline | 2 | exact_depth | 9 | 26 / 23 (3) | 9 | 0 | 14 | 23 | 0.391 | PARTIALLY SAME |
| Medium | baseline | 2 | cumulative | 37 | 29 / 26 (3) | 12 | 25 | 14 | 51 | 0.235 | PARTIALLY SAME |
| Medium | baseline | 3 | exact_depth | 27 | 313 / 184 (129) | 27 | 0 | 157 | 184 | 0.147 | PARTIALLY SAME |
| Medium | baseline | 3 | cumulative | 64 | 342 / 210 (132) | 39 | 25 | 171 | 235 | 0.166 | PARTIALLY SAME |
| Medium | baseline | 4 | exact_depth | 81 | 4438 / 1919 (2519) | 81 | 0 | 1838 | 1919 | 0.042 | PARTIALLY SAME |
| Medium | baseline | 4 | cumulative | 145 | 4780 / 2129 (2651) | 120 | 25 | 2009 | 2154 | 0.056 | PARTIALLY SAME |
| Medium | aligned | 1 | exact_depth | 28 | 28 / 28 (0) | 28 | 0 | 0 | 28 | 1.000 | SAME |
| Medium | aligned | 1 | cumulative | 28 | 28 / 28 (0) | 28 | 0 | 0 | 28 | 1.000 | SAME |
| Medium | aligned | 2 | exact_depth | 9 | 250 / 247 (3) | 9 | 0 | 238 | 247 | 0.036 | PARTIALLY SAME |
| Medium | aligned | 2 | cumulative | 37 | 278 / 275 (3) | 37 | 0 | 238 | 275 | 0.135 | PARTIALLY SAME |
| Medium | aligned | 3 | exact_depth | 27 | 3016 / 2445 (571) | 27 | 0 | 2418 | 2445 | 0.011 | PARTIALLY SAME |
| Medium | aligned | 3 | cumulative | 64 | 3294 / 2720 (574) | 64 | 0 | 2656 | 2720 | 0.024 | PARTIALLY SAME |
| Medium | aligned | 4 | exact_depth | 81 | 50610 / 30247 (20363) | 81 | 0 | 30166 | 30247 | 0.003 | PARTIALLY SAME |
| Medium | aligned | 4 | cumulative | 145 | 53904 / 32967 (20937) | 145 | 0 | 32822 | 32967 | 0.004 | PARTIALLY SAME |
| Large | baseline | 1 | exact_depth | 57 | 3 / 3 (0) | 3 | 54 | 0 | 57 | 0.053 | PARTIALLY SAME |
| Large | baseline | 1 | cumulative | 57 | 3 / 3 (0) | 3 | 54 | 0 | 57 | 0.053 | PARTIALLY SAME |
| Large | baseline | 2 | exact_depth | 9 | 35 / 32 (3) | 9 | 0 | 23 | 32 | 0.281 | PARTIALLY SAME |
| Large | baseline | 2 | cumulative | 66 | 38 / 35 (3) | 12 | 54 | 23 | 89 | 0.135 | PARTIALLY SAME |
| Large | baseline | 3 | exact_depth | 27 | 543 / 328 (215) | 27 | 0 | 301 | 328 | 0.082 | PARTIALLY SAME |
| Large | baseline | 3 | cumulative | 93 | 581 / 363 (218) | 39 | 54 | 324 | 417 | 0.094 | PARTIALLY SAME |
| Large | baseline | 4 | exact_depth | — | — | — | — | — | — | — | NOT COMPARABLE (Completed / Interrupted) |
| Large | baseline | 4 | cumulative | — | — | — | — | — | — | — | NOT COMPARABLE (Completed / Incomplete) |
| Large | aligned | 1 | exact_depth | 57 | 57 / 57 (0) | 57 | 0 | 0 | 57 | 1.000 | SAME |
| Large | aligned | 1 | cumulative | 57 | 57 / 57 (0) | 57 | 0 | 0 | 57 | 1.000 | SAME |
| Large | aligned | 2 | exact_depth | 9 | 552 / 549 (3) | 9 | 0 | 540 | 549 | 0.016 | PARTIALLY SAME |
| Large | aligned | 2 | cumulative | 66 | 609 / 606 (3) | 66 | 0 | 540 | 606 | 0.109 | PARTIALLY SAME |
| Large | aligned | 3 | exact_depth | 27 | 10450 / 9171 (1279) | 27 | 0 | 9144 | 9171 | 0.003 | PARTIALLY SAME |
| Large | aligned | 3 | cumulative | 93 | 11059 / 9777 (1282) | 93 | 0 | 9684 | 9777 | 0.010 | PARTIALLY SAME |
| Large | aligned | 4 | exact_depth | — | — | — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Large | aligned | 4 | cumulative | — | — | — | — | — | — | — | NOT COMPARABLE (Completed / Incomplete) |
| Very Large | baseline | 1 | exact_depth | 104 | 3 / 3 (0) | 3 | 101 | 0 | 104 | 0.029 | PARTIALLY SAME |
| Very Large | baseline | 1 | cumulative | 104 | 3 / 3 (0) | 3 | 101 | 0 | 104 | 0.029 | PARTIALLY SAME |
| Very Large | baseline | 2 | exact_depth | 9 | 30 / 27 (3) | 9 | 0 | 18 | 27 | 0.333 | PARTIALLY SAME |
| Very Large | baseline | 2 | cumulative | 113 | 33 / 30 (3) | 12 | 101 | 18 | 131 | 0.092 | PARTIALLY SAME |
| Very Large | baseline | 3 | exact_depth | 27 | 475 / 282 (193) | 27 | 0 | 255 | 282 | 0.096 | PARTIALLY SAME |
| Very Large | baseline | 3 | cumulative | 140 | 508 / 312 (196) | 39 | 101 | 273 | 413 | 0.094 | PARTIALLY SAME |
| Very Large | baseline | 4 | exact_depth | — | — | — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Very Large | baseline | 4 | cumulative | — | — | — | — | — | — | — | NOT COMPARABLE (Completed / Incomplete) |
| Very Large | baseline | 5 | exact_depth | — | — | — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Very Large | baseline | 5 | cumulative | — | — | — | — | — | — | — | NOT COMPARABLE (Completed / Incomplete) |
| Very Large | aligned | 1 | exact_depth | 104 | 104 / 104 (0) | 104 | 0 | 0 | 104 | 1.000 | SAME |
| Very Large | aligned | 1 | cumulative | 104 | 104 / 104 (0) | 104 | 0 | 0 | 104 | 1.000 | SAME |
| Very Large | aligned | 2 | exact_depth | 9 | 976 / 973 (3) | 9 | 0 | 964 | 973 | 0.009 | PARTIALLY SAME |
| Very Large | aligned | 2 | cumulative | 113 | 1080 / 1077 (3) | 113 | 0 | 964 | 1077 | 0.105 | PARTIALLY SAME |
| Very Large | aligned | 3 | exact_depth | 27 | 17873 / 15855 (2018) | 27 | 0 | 15828 | 15855 | 0.002 | PARTIALLY SAME |
| Very Large | aligned | 3 | cumulative | 140 | 18953 / 16932 (2021) | 140 | 0 | 16792 | 16932 | 0.008 | PARTIALLY SAME |
| Very Large | aligned | 4 | exact_depth | — | — | — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Very Large | aligned | 4 | cumulative | — | — | — | — | — | — | — | NOT COMPARABLE (Completed / Incomplete) |
| Very Large | aligned | 5 | exact_depth | — | — | — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Very Large | aligned | 5 | cumulative | — | — | — | — | — | — | — | NOT COMPARABLE (Completed / Incomplete) |

## 15. Discovery-Gap Explanation

1. **Seed vs. Bias Asymmetry (`Baseline` mode, `Small`–`Very Large`):** Baseline PM runs with 3 relational seeds (`Parent`, `Friend`, `WorksWith`), whereas WARMR's `*_bias.metta` also declares `MemberOf`, `LivesIn`, and `HasSkill` constants.
2. **Hardcoded `(# attribute)` in Tested WARMR (`search-loop.metta`):** Rules `ref_l1_to_l2_ordered`..`ref_l4_to_l5_ordered` hardcode `(# attribute)`, expanding multi-constant combinations on `Ugly-sodaDrinker` but `0` Level-2+ constant combinations on `org`/`location`/`skill` biases.
3. **Directed Chain Refinement vs. Connected Triplet Expansion:** WARMR refines binary relations via directed linear chains (`ref_l1_to_l2_chain`..`ref_l7_to_l8_chain`), whereas `conjunction-expansion-triplet.metta` pairs frequent conjuncts across connected existing/fresh/constant slots.
4. **Pre-Alpha Sorting Duplicates (`utils.metta`):** Sorting literals before alpha-renaming leaves isomorphic variable renumberings distinct in PM's raw output.
5. **Support Semantics Divergence:** Key-projected witness counts (WARMR) vs. full homomorphic valuations (PM `count-fast`).

| Pair (`dataset / mode / depth`) | Exact-Depth (W / PM / Shared / J) | Cumulative (W / PM / Shared / J) | Primary Cause | Verified Explanation |
|---|---|---|---|---|
| `parent__baseline__d2_s1` | 1 / 3 / 1 / 0.333 | 2 / 4 / 2 / 0.500 | `warmr_chain_only_vs_pm_branching` | Tested WARMR (+ person)(- person) refinement generates directed chains only; PM expands connected slot pairings (observed fan-out, in-branch, reverse, and isomorphic duplicates). |
| `small__baseline__d1_s2` | 13 / 0 / 0 / 0.000 | 13 / 0 / 0 / 0.000 | `seed_vs_bias_asymmetry` | Baseline PM uses (Parent, Friend, WorksWith) seeds which have 0 facts in small.metta; WARMR bias searches HasSkill/LivesIn/MemberOf (13 patterns). |
| `small__baseline__d2_s2` | 0 / 0 / 0 / undefined | 13 / 0 / 0 / 0.000 | `seed_vs_bias_asymmetry` | Baseline PM uses (Parent, Friend, WorksWith) seeds which have 0 facts in small.metta; WARMR bias searches HasSkill/LivesIn/MemberOf (13 patterns). |
| `small__baseline__d3_s2` | 0 / 0 / 0 / undefined | 13 / 0 / 0 / 0.000 | `seed_vs_bias_asymmetry` | Baseline PM uses (Parent, Friend, WorksWith) seeds which have 0 facts in small.metta; WARMR bias searches HasSkill/LivesIn/MemberOf (13 patterns). |
| `small__aligned__d2_s2` | 0 / 37 / 0 / 0.000 | 13 / 50 / 13 / 0.260 | `warmr_hardcoded_attribute_type` | WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered/l2_to_l3_ordered, so WARMR expands 0 Level-2+ constant patterns on org/location/skill biases, while PM expands multi-attribute conjunctions. |
| `small__aligned__d3_s2` | 0 / 18 / 0 / 0.000 | 13 / 68 / 13 / 0.191 | `warmr_hardcoded_attribute_type` | WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered/l2_to_l3_ordered, so WARMR expands 0 Level-2+ constant patterns on org/location/skill biases, while PM expands multi-attribute conjunctions. |
| `medium__baseline__d1_s5` | 28 / 3 / 3 / 0.107 | 28 / 3 / 3 / 0.107 | `seed_vs_bias_asymmetry` | Baseline PM uses only 3 relational seeds while WARMR searches all 6 predicates + constants (25 constant patterns omitted by baseline PM). |
| `medium__baseline__d2_s5` | 9 / 23 / 9 / 0.391 | 37 / 26 / 12 / 0.235 | `warmr_chain_only_vs_pm_branching; seed_vs_bias_asymmetry; pm_sort_before_alpha_duplicate` | Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. Baseline PM also omits 25 level-1 constant patterns declared in WARMR bias. PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `medium__baseline__d3_s5` | 27 / 184 / 27 / 0.147 | 64 / 210 / 39 / 0.166 | `warmr_chain_only_vs_pm_branching; seed_vs_bias_asymmetry; pm_sort_before_alpha_duplicate` | Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. Baseline PM also omits 25 level-1 constant patterns declared in WARMR bias. PM emitted 132 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `medium__baseline__d4_s5` | 81 / 1919 / 81 / 0.042 | 145 / 2129 / 120 / 0.056 | `warmr_chain_only_vs_pm_branching; seed_vs_bias_asymmetry; pm_sort_before_alpha_duplicate` | Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. Baseline PM also omits 25 level-1 constant patterns declared in WARMR bias. PM emitted 2651 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `medium__aligned__d2_s5` | 9 / 247 / 9 / 0.036 | 37 / 275 / 37 / 0.135 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered..l4_to_l5_ordered, so it expands 0 org/location/skill constant pairs at depth>=2, whereas aligned PM expands both relational and constant conjunctions. Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `medium__aligned__d3_s5` | 27 / 2445 / 27 / 0.011 | 64 / 2720 / 64 / 0.024 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered..l4_to_l5_ordered, so it expands 0 org/location/skill constant pairs at depth>=2, whereas aligned PM expands both relational and constant conjunctions. Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. PM emitted 574 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `medium__aligned__d4_s5` | 81 / 30247 / 81 / 0.003 | 145 / 32967 / 145 / 0.004 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered..l4_to_l5_ordered, so it expands 0 org/location/skill constant pairs at depth>=2, whereas aligned PM expands both relational and constant conjunctions. Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. PM emitted 20937 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `large__baseline__d1_s5` | 57 / 3 / 3 / 0.053 | 57 / 3 / 3 / 0.053 | `seed_vs_bias_asymmetry` | Baseline PM uses only 3 relational seeds while WARMR searches all 6 predicates + constants (54 constant patterns omitted by baseline PM). |
| `large__baseline__d2_s5` | 9 / 32 / 9 / 0.281 | 66 / 35 / 12 / 0.135 | `warmr_chain_only_vs_pm_branching; seed_vs_bias_asymmetry; pm_sort_before_alpha_duplicate` | Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. Also includes 5 self-loop pairs triggered by synthetic (Friend person_0000 person_0000) in large.metta. Baseline PM also omits 54 level-1 constant patterns declared in WARMR bias. PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `large__baseline__d3_s5` | 27 / 328 / 27 / 0.082 | 93 / 363 / 39 / 0.094 | `warmr_chain_only_vs_pm_branching; seed_vs_bias_asymmetry; pm_sort_before_alpha_duplicate` | Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. Also includes 5 self-loop pairs triggered by synthetic (Friend person_0000 person_0000) in large.metta. Baseline PM also omits 54 level-1 constant patterns declared in WARMR bias. PM emitted 218 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `large__baseline__d4_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Interrupted. |
| `large__aligned__d2_s5` | 9 / 549 / 9 / 0.016 | 66 / 606 / 66 / 0.109 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered..l4_to_l5_ordered, so it expands 0 org/location/skill constant pairs at depth>=2, whereas aligned PM expands both relational and constant conjunctions. Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. Also includes 5 self-loop pairs triggered by synthetic (Friend person_0000 person_0000) in large.metta. PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `large__aligned__d3_s5` | 27 / 9171 / 27 / 0.003 | 93 / 9777 / 93 / 0.010 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered..l4_to_l5_ordered, so it expands 0 org/location/skill constant pairs at depth>=2, whereas aligned PM expands both relational and constant conjunctions. Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. Also includes 5 self-loop pairs triggered by synthetic (Friend person_0000 person_0000) in large.metta. PM emitted 1282 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `large__aligned__d4_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `very_large__baseline__d1_s5` | 104 / 3 / 3 / 0.029 | 104 / 3 / 3 / 0.029 | `seed_vs_bias_asymmetry` | Baseline PM uses only 3 relational seeds while WARMR searches all 6 predicates + constants (101 constant patterns omitted by baseline PM). |
| `very_large__baseline__d2_s5` | 9 / 27 / 9 / 0.333 | 113 / 30 / 12 / 0.092 | `warmr_chain_only_vs_pm_branching; seed_vs_bias_asymmetry; pm_sort_before_alpha_duplicate` | Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. Baseline PM also omits 101 level-1 constant patterns declared in WARMR bias. PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `very_large__baseline__d3_s5` | 27 / 282 / 27 / 0.096 | 140 / 312 / 39 / 0.094 | `warmr_chain_only_vs_pm_branching; seed_vs_bias_asymmetry; pm_sort_before_alpha_duplicate` | Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. Baseline PM also omits 101 level-1 constant patterns declared in WARMR bias. PM emitted 196 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `very_large__baseline__d4_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `very_large__baseline__d5_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `very_large__aligned__d2_s5` | 9 / 973 / 9 / 0.009 | 113 / 1077 / 113 / 0.105 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered..l4_to_l5_ordered, so it expands 0 org/location/skill constant pairs at depth>=2, whereas aligned PM expands both relational and constant conjunctions. Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `very_large__aligned__d3_s5` | 27 / 15855 / 27 / 0.002 | 140 / 16932 / 140 / 0.008 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered..l4_to_l5_ordered, so it expands 0 org/location/skill constant pairs at depth>=2, whereas aligned PM expands both relational and constant conjunctions. Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. PM emitted 2021 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `very_large__aligned__d4_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `very_large__aligned__d5_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |

### Controlled Oracle & Expressiveness Checks
- **Independent Support Validation:** `91665` pattern instances validated across `52` configurations (`0` mismatches, `0` invalid).
- **SWI-Prolog Oracle (`Parent`):** Confirms `3` complete substitutions matching `2` distinct keys (`[abel, bereket]`).

## 16. Representative Exact Outputs

### Parent (5 facts), Depth 2 — Shared chain: WARMR=2 keys vs PM=3 valuations

- **WARMR (`native`):** Raw: `(warmr_pattern (id (cand_l2_chain parent parent)) (length 2) (body ((parent (var 0) (var 1)) (parent (var 1) (var 2)))) (absolute_support 2) (relative_support 2 7) (classification frequent) (dataset parent__warmr__native__d2_s1) (min_support 1))` | Canonical: `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` | Support: `2` keys (rel `[2, 7]`)
- **Pattern-miner-mm2 (`baseline`):** Raw: `(expanded-conjunct 2 ((parent (var 0) (var 1)) (parent (var 1) (var 2))) 3)` | Canonical: `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` | Support: `3` valuations

### Parent (5 facts), Depth 2 — PM-only fan-out: 7 homomorphic valuations

- **WARMR (`native`):** Not emitted.
- **Pattern-miner-mm2 (`baseline`):** Raw: `(expanded-conjunct 2 ((parent (var 0) (var 1)) (parent (var 0) (var 2))) 7)` | Canonical: `((parent (var 0) (var 1)) (parent (var 0) (var 2)))` | Support: `7` valuations

### Ugly-sodaDrinker (60 facts), Depth 3 — Shared size-3 attribute pattern (J=1.000)

- **WARMR (`native`):** Raw: `(warmr_pattern (id (cand_l3 human man ugly)) (length 3) (body ((Inheritance (var 0) (const human)) (Inheritance (var 0) (const man)) (Inheritance (var 0) (const ugly)))) (absolute_support 5) (relative_support 5 20) (classification frequent) (dataset ugly_soda_drinker__warmr__native__d3_s2) (min_support 2))` | Canonical: `((Inheritance (var 0) human) (Inheritance (var 0) man) (Inheritance (var 0) ugly))` | Support: `5` keys (rel `[5, 20]`)
- **Pattern-miner-mm2 (`baseline`):** Raw: `(expanded-conjunct 3 ((Inheritance (var 0) man) (Inheritance (var 0) ugly) (Inheritance (var 0) human)) 5)` | Canonical: `((Inheritance (var 0) human) (Inheritance (var 0) man) (Inheritance (var 0) ugly))` | Support: `5` valuations

### Very Large (10,000 facts), Depth 1 — Shared depth-1 binary relation: WARMR distinct keys vs PM total edges

- **WARMR (`native`):** Raw: `(warmr_pattern (id (cand_l1 Friend var1)) (length 1) (body ((Friend (var 0) (var 1)))) (absolute_support 779) (relative_support 779 800) (classification frequent) (dataset very_large__warmr__native__d1_s5) (min_support 5))` | Canonical: `((Friend (var 0) (var 1)))` | Support: `779` keys (rel `[779, 800]`)
- **Pattern-miner-mm2 (`aligned`):** Raw: `(expanded-conjunct 1 ((Friend (var 0) (var 1))) 3148)` | Canonical: `((Friend (var 0) (var 1)))` | Support: `3148` valuations

### Very Large (10,000 facts), Depth 2 — PM-only hub star pattern

- **WARMR (`native`):** Not emitted.
- **Pattern-miner-mm2 (`baseline`):** Raw: `(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Friend (var 0) (var 2))) 158924)` | Canonical: `((Friend (var 0) (var 1)) (Friend (var 0) (var 2)))` | Support: `158924` valuations

## 17. Scalability Analysis

![Runtime Scalability](../results/final_benchmark/plots/07_runtime_scalability.png)

![Memory Scalability](../results/final_benchmark/plots/08_memory_scalability.png)

- **Dataset Size Scaling:** At depth 1, both miners scale smoothly sub-second. At depth 2+, WARMR maintains flat peak RSS via key-witness cleanup, whereas Pattern-miner-mm2 aligned mode materializes thousands of `support-cache` entries and scales steeply with candidate count.
- **Depth Scaling:** Under unlimited timeout, WARMR scales up to the deepest chain levels with minimal memory growth, while Pattern-miner-mm2's connected-triplet branching drives steep runtime and AtomSpace memory growth at depths 3–5.

## 18. Statistical Limitations

1. **Sample Size (`n=5`):** Five sequential repetitions capture typical run-to-run variance on this host (`6.2 GiB` RAM) rather than asymptotic tail distributions.
2. **Timer Quantization:** `/usr/bin/time -v` quantizes CPU time to `0.01 s`, so sub-10 ms runs read `<0.01 s` (`0.0`). Wall-clock `perf_counter()` is the primary timing metric.
3. **Asymmetric Search Spaces (`d >= 2`):** At `d >= 2`, runtime/RSS reflect different candidate generators and different support definitions.
4. **Resource-Bounded Failures:** Configurations hitting host RAM+Swap limits are excluded from completed averages and documented separately.

## 19. Conclusions

Conclusions apply to the tested hardware (`AMD A12-9720P RADEON R7, 12 COMPUTE CORES 4C+8G`, `6.2Gi` RAM), MORK binary fingerprint (`e33e50905266`), these 6 datasets and depth settings, and the recorded execution policy. Different hardware, software revisions, or search settings may produce different results.

## 20. Reproducibility Instructions

```bash
python3 scripts/run_benchmark_suite.py --reps 5 --timeout 0
python3 scripts/analyze_and_report.py
python3 scripts/run_controlled_and_expressiveness.py
MPLCONFIGDIR=/tmp/mpl python3 scripts/generate_benchmark_plots.py
python3 scripts/generate_docs.py
```

## 21. Raw Result Locations

- **Configuration & Environment:** `results/final_benchmark/configuration/`
- **Per-Run Raw Artifacts:** `results/final_benchmark/raw_runs/<dataset>/<algorithm>/[mode/]depth_<d>/run_<1..5>/`
- **Live Execution Logs & Checkpoints:** `results/final_benchmark/execution_logs/`, `results/final_benchmark/checkpoints/`, `results/final_benchmark/partial_runs/`
- **Evaluated Patterns & Validation:** `results/final_benchmark/evaluated_patterns/`
- **Aggregated Summaries:** `results/final_benchmark/summary/`
- **Figures & Failure Reports:** `results/final_benchmark/plots/`, `results/final_benchmark/reports/`
- **Historical Archive (Superseded):** `results/archive/`

## 22. Failed, Interrupted, and Unfinished Configurations

Total non-completed configurations: **`6`** (all excluded from completed-run means/medians):

| Dataset | Algorithm / Mode | Depth | Status | Completed / Executed / Planned | Elapsed at Stop | Peak RSS | Recorded outcome |
|---|---|---:|---|---|---:|---:|---|
| Large | Pattern-miner-mm2 (baseline) | 4 | Interrupted | 0 / 1 / 5 | 133.02 min (7981.4 s) | 57.30 MiB | One run was manually stopped; it did not complete. |
| Large | Pattern-miner-mm2 (aligned) | 4 | Timeout | 0 / 1 / 5 | 3.00 min (180.2 s) | — | Prior 180-second timeout; unlimited rerun was not performed. |
| Very Large | Pattern-miner-mm2 (baseline) | 4 | Timeout | 0 / 1 / 5 | 3.00 min (180.1 s) | — | Prior 180-second timeout; unlimited rerun was not performed. |
| Very Large | Pattern-miner-mm2 (aligned) | 4 | Timeout | 0 / 1 / 5 | 3.01 min (180.4 s) | — | Prior 180-second timeout; unlimited rerun was not performed. |
| Very Large | Pattern-miner-mm2 (baseline) | 5 | Timeout | 0 / 1 / 5 | 3.00 min (180.1 s) | — | Prior 180-second timeout; unlimited rerun was not performed. |
| Very Large | Pattern-miner-mm2 (aligned) | 5 | Timeout | 0 / 1 / 5 | 3.01 min (180.4 s) | — | Prior 180-second timeout; unlimited rerun was not performed. |

# WARMR vs Pattern-miner-mm2: Unified Benchmark & Discovery-Gap Report

**Generated from verified run records:** `2026-12-07T11:00:13.560540+00:00`  
**Host:** `Linux hope-laptop 7.0.0-44-generic #44-Ubuntu SMP PREEMPT_DYNAMIC Fri Nov  6 02:38:04 UTC 2026 x86_64 GNU/Linux` | CPU: `AMD A12-9720P RADEON R7, 12 COMPUTE CORES 4C+8G` | RAM: `6.2Gi`  
**MORK binary:** `/home/hope/Projects/MORK/target/release/mork` (SHA-256 `e33e50905266...`)  
**Source commits:** `warmr-experiment` `2a59963`, `Pattern-miner-mm2` `153afda`, `MORK` `5464713`  
**Validation summary:** `52` completed 8-rep experiments (`6538` pattern instances independently validated, `0` support mismatches, `0` invalid patterns), `12` timeouts (>60 s), `8` redundant aligned configs marked `Not applicable`.

## 1. Executive Summary

This benchmark compares **WARMR** (an Inductive Logic Programming / Datalog-style level-wise relational pattern miner implemented in MeTTa/MM2 on MORK) and **Pattern-miner-mm2** (Hyperon's MORK/MM2 conjunction-expansion triplet miner, evaluated primarily in its standalone `conjunction-expansion-triplet.metta` mode, with integrated `frequent-pattern-miner.metta` behavior analyzed in controlled tests).

- **Datasets & Matrix:** All **6 valid datasets** (`Base Parent` 5 facts, `ugly-sodaDrinker` 60 facts, `Small` 100 facts, `Medium` 1,000 facts, `Large` 5,000 facts, and `Very Large` 10,000 facts) are evaluated across **depths 1, 2, 3, and 4** under both **Baseline** (native seeds) and **Aligned** (bias-matched seeds) modes, using **8 independent repetitions** per feasible configuration and a uniform **60 s** per-run timeout.
- **Discovery Parity vs. Real Algorithmic Divergence:** When inputs and candidate seeds are aligned at `d=1`, both systems discover the **exact same patterns** (`J = 1.000`) on `Small` (13/13), `Medium` (28/28), `Large` (57/57), and `Very Large` (104/104). On `ugly-sodaDrinker`, cumulative pattern sets match **100% across all four depths `d=1..4`** (`5`, `14`, `20`, `21` patterns; `J = 1.000`). At `d >= 2` on relational graphs, however, the algorithms diverge sharply: WARMR explores only linear chains (plus `attribute`-typed constants), while Pattern-miner-mm2 explores all connected graph motifs (fan-out stars, in-branches, reverse cycles, parallel edges, and constant-relational combinations) — discovering e.g. `2,445` unique size-3 patterns on `Medium` aligned vs `27` WARMR level-3 chains (`J = 0.011`).
- **Performance & Memory Crossover:** Pattern-miner-mm2 is faster at `d=1` across every dataset (e.g., `181.9 ms` vs `759.3 ms` on `Very Large` aligned). On relational graphs at `d >= 2`, WARMR's key-projected existential search stays fast and flat in memory (`7.9–10.4 MiB` RSS across all completed runs), whereas Pattern-miner-mm2's exhaustive homomorphic valuation counting causes a sharp runtime and memory crossover: on `Very Large d=2` aligned, Pattern Miner takes `31.13 s` and `145.36 MiB` RSS vs WARMR's `1.47 s` and `9.92 MiB`, and times out (>60 s) at `d=3` and `d=4` on `Large` and `Very Large`.
- **Key Limitations:** `12` heavy depth-3/4 cells timed out at the 60 s ceiling; `/usr/bin/time -v` measures CPU at `0.01 s` resolution (making sub-10 ms runs appear as `<0.01 s`); and WARMR's `search-loop.metta` has a verified hardcoded `(# attribute)` type constraint that blocks Level-2+ constant combinations on `org`/`location`/`skill` biases.

## 2. Algorithms and Discovery Process

![Conceptual Architecture & Discovery Pipeline](../results/plots/07_architecture_and_discovery_pipeline.png)

### WARMR (`warmr-experiment/src/`)
1. **Language Bias Compilation (`language-bias.metta`):** Reads `modeh` (`positive_example (+ person)`), `modeb` slot modes (`+` input, `-` output, `#` constant), `determination`, and `type_constant` declarations.
2. **Level-Wise BFS Refinement (`warmr.metta`, `search-loop.metta`):** Starts from root `(var 0)`. Level 1 instantiates `modeb` predicates (`ref_root_const_bfs`, `ref_root_var_bfs`, `ref_root_unary_bfs`, `ref_root_ternary_var_const_bfs`, `ref_root_4ary_const3_bfs`). Levels 2–8 expand frequent candidates strictly via linear output-variable chaining (`ref_l1_to_l2_chain`..`ref_l7_to_l8_chain`) or ordered `attribute` constant branching (`ref_l1_to_l2_ordered`..`ref_l4_to_l5_ordered`).
3. **Key-Projected Support & Anti-Monotonic Pruning (`support-calc.metta`, `pruning.metta`):** For each candidate, emits `(key_witness $qid $key)` into MORK's AtomSpace (deduplicating multiple proofs per key) and counts distinct keys. Candidates below `MIN_SUPPORT` are marked `prune_branch` and never expanded.
4. **Cumulative Output (`output.metta`):** Emits `(warmr_pattern ...)` for **every frequent level `1..MAX_LENGTH`** in a single run.

### Pattern-miner-mm2 (`Pattern-miner-mm2/src/freq/`)
1. **Seed Normalization (`conjunction-expansion-triplet.metta`):** Reads `(pattern 0 <triplet>)` seeds (baseline: 3 generic relational seeds; aligned: all relational + constant-grounded seeds from bias), normalizes variables via `vars_to_indices`, and queues size-1 evaluation.
2. **Connected Triplet Expansion (`ce-build-fn`):** Pairs each frequent conjunction of size `k < MAX-SIZE` with every normalized base triplet, mapping slots to existing variables (`existing`), `max+1` (`fresh`), or constants while enforcing connectedness.
3. **Sort-Before-Alpha Canonicalization (`utils.metta`):** Runs `sort-atom` on the candidate list *before* `indices_to_vars` -> `vars_to_indices`. Because `sort-atom` uses pre-renaming `(var i)` numbers, isomorphic graphs with different variable numberings can remain distinct (e.g., `((parent 0 1) (parent 1 2))` and `((parent 0 1) (parent 2 0))`).
4. **Valuation Counting (`count-fast` + `support-cache`):** Counts **all homomorphic variable assignments** satisfying the conjunction via MORK's `count-fast` sink and caches results in `(support-cache <cand> <supp>)`.
5. **Single-Depth Output (`ce-save-pass-fn`):** Publishes `(expanded-conjunct $size $cand $support)` **only when `$size == MAX-SIZE`**.

## 3. Benchmark Methodology

| Dataset ID | Label | Facts | Keys (`positive_example`) | Min Support | Predicates | SHA-256 (Facts prefix) |
|---|---|---:|---:|---:|---|---|
| `base_parent` | **Base Parent** | 5 | 7 | 1 | parent | `69a69f05cbaa` |
| `ugly_sodaDrinker` | **ugly-sodaDrinker** | 60 | 20 | 2 | Inheritance | `3b8b32224004` |
| `small` | **Small** | 100 | 30 | 2 | HasSkill, LivesIn, MemberOf | `4e18d34b43c6` |
| `medium` | **Medium** | 1,000 | 150 | 5 | Parent, Friend, WorksWith, MemberOf, LivesIn, HasSkill | `36c7e3e3c80c` |
| `large` | **Large** | 5,000 | 400 | 5 | Parent, Friend, WorksWith, MemberOf, LivesIn, HasSkill | `ddda263d3f97` |
| `very_large` | **Very Large** | 10,000 | 800 | 5 | Parent, Friend, WorksWith, MemberOf, LivesIn, HasSkill | `cdac37a0050e` |

- **Input Equivalence:** Both miners read the exact same `.metta` fact file in `datasets/`. Notice that `ugly-sodaDrinker` uses the shared 60-fact file (unlike Pattern-miner-mm2's local 59-fact test fixture missing `(Inheritance Allen human)`), and `small.metta` contains only `HasSkill`, `LivesIn`, and `MemberOf` (100 facts; `Parent`/`Friend`/`WorksWith` were truncated during deterministic generation).
- **Depth Definition:** Depth `d` means maximum number of body literals (`--max-length d` in WARMR, `INPUT MAX-SIZE d` in Pattern-miner-mm2). Because WARMR outputs all levels `1..d` while Pattern Miner outputs only `size == d`, every comparison reports **both** an **Exact-Depth View** (`WARMR size == d` vs `PM size == d`) and a **Cumulative View** (`WARMR 1..d` vs union of `PM 1..d`).
- **Baseline vs. Aligned Modes:** Baseline runs use each algorithm's original seed configuration (`Parent`, `Friend`, `WorksWith` for synthetic datasets). Aligned runs supply Pattern-miner-mm2 with all relational and `type_constant` seeds from WARMR's `*_bias.metta`. For `base_parent` and `ugly_sodaDrinker`, baseline seeds already match WARMR's full bias, so redundant aligned runs are marked `Not applicable`.
- **Repetitions, Timing, Memory & Timeout:** Every feasible cell runs **8 independent repetitions** sequentially with a **60 s** timeout. Wall-clock time uses Python `time.perf_counter()`. CPU time (`user + sys`) and peak RSS (`KiB`, converted to `MiB = KiB / 1024`) come from `/usr/bin/time -v`. If rep 1 hits `Timeout` (>60 s), the cell is recorded as `Timeout` without fabricating reps 2–8.
- **Canonicalization, Jaccard & Validation:** `scripts/validate_patterns.py` strips `(const ...)` wrappers, checks all `k!` atom permutations (`k <= 7`) with left-to-right alpha-renaming, deduplicates isomorphic variants, computes Jaccard `|W ∩ PM| / |W ∪ PM|` (`undefined` when both sets are empty), and independently verifies every pattern's exact key support (WARMR) and homomorphic valuation count (PM) via Tree-DP and MRV-indexed backtracking.

## 4. Complete Experimental Matrix

![Experimental Matrix Coverage](../results/plots/01_experimental_matrix_status.png)

| Dataset | Algorithm / Mode | Depth 1 | Depth 2 | Depth 3 | Depth 4 |
|---|---|---|---|---|---|
| **Base Parent** | WARMR (baseline/full bias) | Completed (8/8, 116.7 ms, 1 uniq) | Completed (8/8, 119.5 ms, 2 uniq) | Completed (8/8, 117.3 ms, 2 uniq) | Completed (8/8, 117.5 ms, 2 uniq) |
| **Base Parent** | PM Baseline | Completed (8/8, 11.7 ms, 1 uniq) | Completed (8/8, 35.5 ms, 3 uniq) | Completed (8/8, 146.3 ms, 6 uniq) | Completed (8/8, 737.5 ms, 19 uniq) |
| **Base Parent** | PM Aligned | Not applicable (equiv. to Baseline) | Not applicable (equiv. to Baseline) | Not applicable (equiv. to Baseline) | Not applicable (equiv. to Baseline) |
| **ugly-sodaDrinker** | WARMR (baseline/full bias) | Completed (8/8, 125.5 ms, 5 uniq) | Completed (8/8, 132.2 ms, 14 uniq) | Completed (8/8, 133.7 ms, 20 uniq) | Completed (8/8, 135.8 ms, 21 uniq) |
| **ugly-sodaDrinker** | PM Baseline | Completed (8/8, 17.3 ms, 5 uniq) | Completed (8/8, 69.2 ms, 9 uniq) | Completed (8/8, 154.9 ms, 6 uniq) | Completed (8/8, 216.3 ms, 1 uniq) |
| **ugly-sodaDrinker** | PM Aligned | Not applicable (equiv. to Baseline) | Not applicable (equiv. to Baseline) | Not applicable (equiv. to Baseline) | Not applicable (equiv. to Baseline) |
| **Small** | WARMR (baseline/full bias) | Completed (8/8, 135.0 ms, 13 uniq) | Completed (8/8, 126.4 ms, 13 uniq) | Completed (8/8, 129.2 ms, 13 uniq) | Completed (8/8, 128.0 ms, 13 uniq) |
| **Small** | PM Baseline | Completed (8/8, 12.2 ms, 0 uniq) | Completed (8/8, 13.8 ms, 0 uniq) | Completed (8/8, 13.6 ms, 0 uniq) | Completed (8/8, 12.3 ms, 0 uniq) |
| **Small** | PM Aligned | Completed (8/8, 30.6 ms, 13 uniq) | Completed (8/8, 530.4 ms, 37 uniq) | Completed (8/8, 2.13 s, 18 uniq) | Completed (8/8, 3.32 s, 3 uniq) |
| **Medium** | WARMR (baseline/full bias) | Completed (8/8, 168.0 ms, 28 uniq) | Completed (8/8, 191.6 ms, 37 uniq) | Completed (8/8, 315.8 ms, 64 uniq) | Completed (8/8, 763.0 ms, 145 uniq) |
| **Medium** | PM Baseline | Completed (8/8, 15.6 ms, 3 uniq) | Completed (8/8, 212.4 ms, 23 uniq) | Completed (8/8, 6.98 s, 184 uniq) | Timeout (>60 s) |
| **Medium** | PM Aligned | Completed (8/8, 47.5 ms, 28 uniq) | Completed (8/8, 1.83 s, 247 uniq) | Completed (8/8, 44.76 s, 2445 uniq) | Timeout (>60 s) |
| **Large** | WARMR (baseline/full bias) | Completed (8/8, 376.7 ms, 57 uniq) | Completed (8/8, 712.4 ms, 66 uniq) | Completed (8/8, 5.31 s, 93 uniq) | Timeout (>60 s) |
| **Large** | PM Baseline | Completed (8/8, 28.6 ms, 3 uniq) | Completed (8/8, 2.48 s, 32 uniq) | Timeout (>60 s) | Timeout (>60 s) |
| **Large** | PM Aligned | Completed (8/8, 103.0 ms, 57 uniq) | Completed (8/8, 9.64 s, 549 uniq) | Timeout (>60 s) | Timeout (>60 s) |
| **Very Large** | WARMR (baseline/full bias) | Completed (8/8, 759.3 ms, 104 uniq) | Completed (8/8, 1.47 s, 113 uniq) | Completed (8/8, 10.29 s, 140 uniq) | Timeout (>60 s) |
| **Very Large** | PM Baseline | Completed (8/8, 46.6 ms, 3 uniq) | Completed (8/8, 8.30 s, 27 uniq) | Timeout (>60 s) | Timeout (>60 s) |
| **Very Large** | PM Aligned | Completed (8/8, 181.9 ms, 104 uniq) | Completed (8/8, 31.13 s, 973 uniq) | Timeout (>60 s) | Timeout (>60 s) |

## 5. Performance Results

![Full Performance Coverage](../results/plots/06_full_performance_coverage.png)

![Runtime and Memory vs Dataset Size](../results/plots/02_runtime_memory_vs_dataset_size.png)

![Runtime and Memory vs Search Depth](../results/plots/03_runtime_memory_vs_depth.png)

| Dataset | Alg / Mode | Depth | Status (Reps) | Wall Median (Mean; Min–Max) | CPU Median (Range) | Peak RSS Median MiB (Mean; Min–Max) |
|---|---|---:|---|---:|---:|---:|
| Base Parent | WARMR | 1 | Completed (8/8) | 116.7 ms (118.5 ms; 112.4 ms–134.2 ms) | 0.10 s (0.01 s) | 7.96 MiB (7.96 MiB; 7.86–8.05) |
| Base Parent | PM (baseline) | 1 | Completed (8/8) | 11.7 ms (12.6 ms; 10.6 ms–15.6 ms) | <0.01 s (0.00) (0.00 s) | 6.78 MiB (6.77 MiB; 6.57–6.87) |
| Base Parent | WARMR | 2 | Completed (8/8) | 119.5 ms (119.7 ms; 116.9 ms–123.5 ms) | 0.11 s (0.01 s) | 7.94 MiB (7.96 MiB; 7.86–8.08) |
| Base Parent | PM (baseline) | 2 | Completed (8/8) | 35.5 ms (35.5 ms; 32.9 ms–37.4 ms) | 0.02 s (0.01 s) | 7.07 MiB (7.09 MiB; 6.97–7.30) |
| Base Parent | WARMR | 3 | Completed (8/8) | 117.3 ms (117.3 ms; 113.2 ms–121.8 ms) | 0.11 s (0.02 s) | 7.91 MiB (7.93 MiB; 7.87–8.05) |
| Base Parent | PM (baseline) | 3 | Completed (8/8) | 146.3 ms (148.1 ms; 142.2 ms–159.4 ms) | 0.13 s (0.03 s) | 7.21 MiB (7.22 MiB; 7.14–7.29) |
| Base Parent | WARMR | 4 | Completed (8/8) | 117.5 ms (120.4 ms; 113.8 ms–140.0 ms) | 0.11 s (0.02 s) | 7.94 MiB (7.93 MiB; 7.85–7.99) |
| Base Parent | PM (baseline) | 4 | Completed (8/8) | 737.5 ms (737.8 ms; 693.3 ms–786.4 ms) | 0.72 s (0.09 s) | 7.71 MiB (7.67 MiB; 7.47–7.77) |
| ugly-sodaDrinker | WARMR | 1 | Completed (8/8) | 125.5 ms (124.7 ms; 115.8 ms–131.8 ms) | 0.12 s (0.02 s) | 7.94 MiB (7.93 MiB; 7.85–7.99) |
| ugly-sodaDrinker | PM (baseline) | 1 | Completed (8/8) | 17.3 ms (17.8 ms; 16.3 ms–22.8 ms) | <0.01 s (0.00) (0.01 s) | 6.85 MiB (6.86 MiB; 6.80–6.91) |
| ugly-sodaDrinker | WARMR | 2 | Completed (8/8) | 132.2 ms (132.8 ms; 126.7 ms–141.1 ms) | 0.13 s (0.01 s) | 8.00 MiB (8.00 MiB; 7.88–8.10) |
| ugly-sodaDrinker | PM (baseline) | 2 | Completed (8/8) | 69.2 ms (68.8 ms; 63.6 ms–72.6 ms) | 0.06 s (0.01 s) | 7.55 MiB (7.52 MiB; 7.39–7.60) |
| ugly-sodaDrinker | WARMR | 3 | Completed (8/8) | 133.7 ms (137.4 ms; 124.2 ms–174.1 ms) | 0.12 s (0.02 s) | 7.94 MiB (7.96 MiB; 7.86–8.09) |
| ugly-sodaDrinker | PM (baseline) | 3 | Completed (8/8) | 154.9 ms (157.6 ms; 146.2 ms–179.2 ms) | 0.14 s (0.03 s) | 7.92 MiB (7.93 MiB; 7.85–8.02) |
| ugly-sodaDrinker | WARMR | 4 | Completed (8/8) | 135.8 ms (148.0 ms; 129.1 ms–197.3 ms) | 0.13 s (0.06 s) | 7.99 MiB (7.97 MiB; 7.86–8.02) |
| ugly-sodaDrinker | PM (baseline) | 4 | Completed (8/8) | 216.3 ms (222.8 ms; 205.6 ms–271.1 ms) | 0.20 s (0.06 s) | 8.29 MiB (8.26 MiB; 8.07–8.39) |
| Small | WARMR | 1 | Completed (8/8) | 135.0 ms (137.3 ms; 129.2 ms–152.8 ms) | 0.13 s (0.01 s) | 7.95 MiB (7.94 MiB; 7.82–8.02) |
| Small | PM (baseline) | 1 | Completed (8/8) | 12.2 ms (12.8 ms; 11.9 ms–14.3 ms) | <0.01 s (0.00) (0.00 s) | 6.78 MiB (6.79 MiB; 6.64–7.04) |
| Small | PM (aligned) | 1 | Completed (8/8) | 30.6 ms (31.9 ms; 28.5 ms–41.5 ms) | 0.02 s (0.01 s) | 6.97 MiB (6.98 MiB; 6.90–7.06) |
| Small | WARMR | 2 | Completed (8/8) | 126.4 ms (127.8 ms; 123.6 ms–134.1 ms) | 0.13 s (0.01 s) | 7.91 MiB (7.92 MiB; 7.85–7.99) |
| Small | PM (baseline) | 2 | Completed (8/8) | 13.8 ms (13.7 ms; 12.3 ms–15.2 ms) | <0.01 s (0.00) (0.00 s) | 6.80 MiB (6.83 MiB; 6.67–7.03) |
| Small | PM (aligned) | 2 | Completed (8/8) | 530.4 ms (535.2 ms; 509.1 ms–574.5 ms) | 0.52 s (0.05 s) | 9.98 MiB (10.00 MiB; 9.92–10.11) |
| Small | WARMR | 3 | Completed (8/8) | 129.2 ms (132.1 ms; 125.5 ms–151.3 ms) | 0.13 s (0.02 s) | 7.93 MiB (7.93 MiB; 7.85–7.99) |
| Small | PM (baseline) | 3 | Completed (8/8) | 13.6 ms (13.1 ms; 12.1 ms–13.9 ms) | <0.01 s (0.00) (0.00 s) | 6.83 MiB (6.85 MiB; 6.72–6.97) |
| Small | PM (aligned) | 3 | Completed (8/8) | 2.13 s (2.16 s; 2.04 s–2.45 s) | 2.11 s (0.24 s) | 18.10 MiB (18.11 MiB; 18.02–18.29) |
| Small | WARMR | 4 | Completed (8/8) | 128.0 ms (127.5 ms; 120.9 ms–132.9 ms) | 0.12 s (0.01 s) | 7.97 MiB (7.98 MiB; 7.87–8.10) |
| Small | PM (baseline) | 4 | Completed (8/8) | 12.3 ms (13.0 ms; 11.7 ms–16.6 ms) | <0.01 s (0.00) (0.00 s) | 6.86 MiB (6.84 MiB; 6.73–6.94) |
| Small | PM (aligned) | 4 | Completed (8/8) | 3.32 s (3.44 s; 2.96 s–4.38 s) | 3.19 s (0.70 s) | 21.79 MiB (21.76 MiB; 21.62–21.85) |
| Medium | WARMR | 1 | Completed (8/8) | 168.0 ms (174.2 ms; 159.0 ms–209.9 ms) | 0.17 s (0.02 s) | 7.99 MiB (7.97 MiB; 7.86–8.08) |
| Medium | PM (baseline) | 1 | Completed (8/8) | 15.6 ms (15.8 ms; 14.6 ms–16.8 ms) | <0.01 s (0.00) (0.01 s) | 7.01 MiB (7.01 MiB; 6.89–7.11) |
| Medium | PM (aligned) | 1 | Completed (8/8) | 47.5 ms (49.6 ms; 45.7 ms–59.2 ms) | 0.04 s (0.01 s) | 7.16 MiB (7.11 MiB; 6.98–7.20) |
| Medium | WARMR | 2 | Completed (8/8) | 191.6 ms (191.6 ms; 186.9 ms–197.1 ms) | 0.19 s (0.01 s) | 7.95 MiB (7.95 MiB; 7.85–8.10) |
| Medium | PM (baseline) | 2 | Completed (8/8) | 212.4 ms (213.2 ms; 210.2 ms–218.7 ms) | 0.20 s (0.01 s) | 7.36 MiB (7.37 MiB; 7.29–7.45) |
| Medium | PM (aligned) | 2 | Completed (8/8) | 1.83 s (1.86 s; 1.75 s–2.09 s) | 1.82 s (0.34 s) | 17.37 MiB (17.38 MiB; 17.26–17.53) |
| Medium | WARMR | 3 | Completed (8/8) | 315.8 ms (315.1 ms; 284.2 ms–359.2 ms) | 0.30 s (0.06 s) | 8.00 MiB (7.99 MiB; 7.88–8.12) |
| Medium | PM (baseline) | 3 | Completed (8/8) | 6.98 s (7.00 s; 6.65 s–7.33 s) | 6.95 s (0.71 s) | 9.26 MiB (9.28 MiB; 9.03–9.52) |
| Medium | PM (aligned) | 3 | Completed (8/8) | 44.76 s (44.85 s; 44.38 s–45.73 s) | 44.56 s (1.18 s) | 114.03 MiB (114.06 MiB; 113.72–114.34) |
| Medium | WARMR | 4 | Completed (8/8) | 763.0 ms (784.1 ms; 730.5 ms–900.4 ms) | 0.77 s (0.11 s) | 7.93 MiB (7.95 MiB; 7.86–8.09) |
| Medium | PM (baseline) | 4 | Timeout (0/8) | >60 s (60.06 s) | — | — |
| Medium | PM (aligned) | 4 | Timeout (0/8) | >60 s (60.07 s) | — | — |
| Large | WARMR | 1 | Completed (8/8) | 376.7 ms (405.5 ms; 354.9 ms–528.6 ms) | 0.37 s (0.04 s) | 7.94 MiB (7.95 MiB; 7.83–8.10) |
| Large | PM (baseline) | 1 | Completed (8/8) | 28.6 ms (28.5 ms; 26.1 ms–30.4 ms) | 0.01 s (0.01 s) | 7.43 MiB (7.46 MiB; 7.35–7.66) |
| Large | PM (aligned) | 1 | Completed (8/8) | 103.0 ms (102.7 ms; 90.3 ms–115.4 ms) | 0.08 s (0.03 s) | 7.61 MiB (7.59 MiB; 7.45–7.78) |
| Large | WARMR | 2 | Completed (8/8) | 712.4 ms (754.0 ms; 696.8 ms–943.7 ms) | 0.71 s (0.09 s) | 8.00 MiB (7.97 MiB; 7.80–8.09) |
| Large | PM (baseline) | 2 | Completed (8/8) | 2.48 s (2.46 s; 2.30 s–2.55 s) | 2.44 s (0.26 s) | 7.79 MiB (7.80 MiB; 7.72–7.91) |
| Large | PM (aligned) | 2 | Completed (8/8) | 9.64 s (9.80 s; 9.03 s–11.07 s) | 9.57 s (1.42 s) | 48.94 MiB (48.96 MiB; 48.88–49.15) |
| Large | WARMR | 3 | Completed (8/8) | 5.31 s (5.27 s; 5.01 s–5.54 s) | 5.29 s (0.45 s) | 8.13 MiB (8.14 MiB; 8.05–8.32) |
| Large | PM (baseline) | 3 | Timeout (0/8) | >60 s (60.06 s) | — | — |
| Large | PM (aligned) | 3 | Timeout (0/8) | >60 s (60.06 s) | — | — |
| Large | WARMR | 4 | Timeout (0/8) | >60 s (60.06 s) | — | — |
| Large | PM (baseline) | 4 | Timeout (0/8) | >60 s (60.06 s) | — | — |
| Large | PM (aligned) | 4 | Timeout (0/8) | >60 s (60.07 s) | — | — |
| Very Large | WARMR | 1 | Completed (8/8) | 759.3 ms (778.1 ms; 723.7 ms–882.9 ms) | 0.77 s (0.06 s) | 9.83 MiB (9.82 MiB; 9.67–9.97) |
| Very Large | PM (baseline) | 1 | Completed (8/8) | 46.6 ms (48.0 ms; 43.2 ms–56.5 ms) | 0.03 s (0.01 s) | 8.17 MiB (8.16 MiB; 7.97–8.28) |
| Very Large | PM (aligned) | 1 | Completed (8/8) | 181.9 ms (192.0 ms; 178.4 ms–234.1 ms) | 0.17 s (0.04 s) | 8.16 MiB (8.17 MiB; 8.05–8.36) |
| Very Large | WARMR | 2 | Completed (8/8) | 1.47 s (1.46 s; 1.39 s–1.51 s) | 1.48 s (0.10 s) | 9.92 MiB (9.81 MiB; 9.32–10.11) |
| Very Large | PM (baseline) | 2 | Completed (8/8) | 8.30 s (8.33 s; 8.04 s–8.72 s) | 8.28 s (0.53 s) | 8.29 MiB (8.31 MiB; 8.19–8.52) |
| Very Large | PM (aligned) | 2 | Completed (8/8) | 31.13 s (30.91 s; 29.83 s–31.97 s) | 31.05 s (2.01 s) | 145.36 MiB (145.39 MiB; 145.27–145.55) |
| Very Large | WARMR | 3 | Completed (8/8) | 10.29 s (10.50 s; 10.07 s–11.86 s) | 10.28 s (1.19 s) | 10.36 MiB (10.32 MiB; 10.00–10.48) |
| Very Large | PM (baseline) | 3 | Timeout (0/8) | >60 s (60.06 s) | — | — |
| Very Large | PM (aligned) | 3 | Timeout (0/8) | >60 s (60.06 s) | — | — |
| Very Large | WARMR | 4 | Timeout (0/8) | >60 s (60.06 s) | — | — |
| Very Large | PM (baseline) | 4 | Timeout (0/8) | >60 s (60.06 s) | — | — |
| Very Large | PM (aligned) | 4 | Timeout (0/8) | >60 s (60.06 s) | — | — |

## 6. Pattern Discovery Results

![Pattern Counts vs Depth](../results/plots/04_pattern_counts_vs_depth.png)

![Pattern Counts vs Dataset Size](../results/plots/04b_pattern_counts_vs_dataset_size.png)

![Jaccard vs Depth](../results/plots/05_jaccard_vs_depth.png)

![Shared vs Algorithm-Specific Patterns](../results/plots/05b_shared_vs_specific_patterns.png)

### Candidate Counts, Deduplication & Set Overlap (Exact-Depth and Cumulative Views)

| Dataset | Mode | Depth | View | WARMR Cands / Uniq | PM Cands / Raw / Uniq (Dups) | Shared | W-only | PM-only | Jaccard | Classification |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| Base Parent | baseline | 1 | exact_depth | 1 / 1 | 1 / 1 / 1 (0) | 1 | 0 | 0 | 1.000 | SAME |
| Base Parent | baseline | 1 | cumulative | 1 / 1 | 1 / 1 / 1 (0) | 1 | 0 | 0 | 1.000 | SAME |
| Base Parent | baseline | 2 | exact_depth | 2 / 1 | 7 / 4 / 3 (1) | 1 | 0 | 2 | 0.333 | PARTIALLY SAME |
| Base Parent | baseline | 2 | cumulative | 2 / 2 | 7 / 5 / 4 (1) | 2 | 0 | 2 | 0.500 | PARTIALLY SAME |
| Base Parent | baseline | 3 | exact_depth | 3 / 0 | 22 / 13 / 6 (7) | 0 | 0 | 6 | 0.000 | PATTERN-MINER-MM2 ONLY |
| Base Parent | baseline | 3 | cumulative | 3 / 2 | 22 / 18 / 10 (8) | 2 | 0 | 8 | 0.200 | PARTIALLY SAME |
| Base Parent | baseline | 4 | exact_depth | 3 / 0 | 83 / 66 / 19 (47) | 0 | 0 | 19 | 0.000 | PATTERN-MINER-MM2 ONLY |
| Base Parent | baseline | 4 | cumulative | 3 / 2 | 83 / 84 / 29 (55) | 2 | 0 | 27 | 0.069 | PARTIALLY SAME |
| ugly-sodaDrinker | baseline | 1 | exact_depth | 5 / 5 | 5 / 5 / 5 (0) | 5 | 0 | 0 | 1.000 | SAME |
| ugly-sodaDrinker | baseline | 1 | cumulative | 5 / 5 | 5 / 5 / 5 (0) | 5 | 0 | 0 | 1.000 | SAME |
| ugly-sodaDrinker | baseline | 2 | exact_depth | 15 / 9 | 15 / 9 / 9 (0) | 9 | 0 | 0 | 1.000 | SAME |
| ugly-sodaDrinker | baseline | 2 | cumulative | 15 / 14 | 15 / 14 / 14 (0) | 14 | 0 | 0 | 1.000 | SAME |
| ugly-sodaDrinker | baseline | 3 | exact_depth | 23 / 6 | 25 / 6 / 6 (0) | 6 | 0 | 0 | 1.000 | SAME |
| ugly-sodaDrinker | baseline | 3 | cumulative | 23 / 20 | 25 / 20 / 20 (0) | 20 | 0 | 0 | 1.000 | SAME |
| ugly-sodaDrinker | baseline | 4 | exact_depth | 25 / 1 | 30 / 1 / 1 (0) | 1 | 0 | 0 | 1.000 | SAME |
| ugly-sodaDrinker | baseline | 4 | cumulative | 25 / 21 | 30 / 21 / 21 (0) | 21 | 0 | 0 | 1.000 | SAME |
| Small | baseline | 1 | exact_depth | 17 / 13 | 3 / 0 / 0 (0) | 0 | 13 | 0 | 0.000 | WARMR ONLY |
| Small | baseline | 1 | cumulative | 17 / 13 | 3 / 0 / 0 (0) | 0 | 13 | 0 | 0.000 | WARMR ONLY |
| Small | baseline | 2 | exact_depth | 17 / 0 | 3 / 0 / 0 (0) | 0 | 0 | 0 | undefined | BOTH EMPTY |
| Small | baseline | 2 | cumulative | 17 / 13 | 3 / 0 / 0 (0) | 0 | 13 | 0 | 0.000 | WARMR ONLY |
| Small | baseline | 3 | exact_depth | 17 / 0 | 3 / 0 / 0 (0) | 0 | 0 | 0 | undefined | BOTH EMPTY |
| Small | baseline | 3 | cumulative | 17 / 13 | 3 / 0 / 0 (0) | 0 | 13 | 0 | 0.000 | WARMR ONLY |
| Small | baseline | 4 | exact_depth | 17 / 0 | 3 / 0 / 0 (0) | 0 | 0 | 0 | undefined | BOTH EMPTY |
| Small | baseline | 4 | cumulative | 17 / 13 | 3 / 0 / 0 (0) | 0 | 13 | 0 | 0.000 | WARMR ONLY |
| Small | aligned | 1 | exact_depth | 17 / 13 | 17 / 13 / 13 (0) | 13 | 0 | 0 | 1.000 | SAME |
| Small | aligned | 1 | cumulative | 17 / 13 | 17 / 13 / 13 (0) | 13 | 0 | 0 | 1.000 | SAME |
| Small | aligned | 2 | exact_depth | 17 / 0 | 225 / 37 / 37 (0) | 0 | 0 | 37 | 0.000 | PATTERN-MINER-MM2 ONLY |
| Small | aligned | 2 | cumulative | 17 / 13 | 225 / 50 / 50 (0) | 13 | 0 | 37 | 0.260 | PARTIALLY SAME |
| Small | aligned | 3 | exact_depth | 17 / 0 | 834 / 18 / 18 (0) | 0 | 0 | 18 | 0.000 | PATTERN-MINER-MM2 ONLY |
| Small | aligned | 3 | cumulative | 17 / 13 | 834 / 68 / 68 (0) | 13 | 0 | 55 | 0.191 | PARTIALLY SAME |
| Small | aligned | 4 | exact_depth | 17 / 0 | 1170 / 3 / 3 (0) | 0 | 0 | 3 | 0.000 | PATTERN-MINER-MM2 ONLY |
| Small | aligned | 4 | cumulative | 17 / 13 | 1170 / 71 / 71 (0) | 13 | 0 | 58 | 0.183 | PARTIALLY SAME |
| Medium | baseline | 1 | exact_depth | 28 / 28 | 3 / 3 / 3 (0) | 3 | 25 | 0 | 0.107 | PARTIALLY SAME |
| Medium | baseline | 1 | cumulative | 28 / 28 | 3 / 3 / 3 (0) | 3 | 25 | 0 | 0.107 | PARTIALLY SAME |
| Medium | baseline | 2 | exact_depth | 37 / 9 | 51 / 26 / 23 (3) | 9 | 0 | 14 | 0.391 | PARTIALLY SAME |
| Medium | baseline | 2 | cumulative | 37 / 37 | 51 / 29 / 26 (3) | 12 | 25 | 14 | 0.235 | PARTIALLY SAME |
| Medium | baseline | 3 | exact_depth | 64 / 27 | 512 / 313 / 184 (129) | 27 | 0 | 157 | 0.147 | PARTIALLY SAME |
| Medium | baseline | 3 | cumulative | 64 / 64 | 512 / 342 / 210 (132) | 39 | 25 | 171 | 0.166 | PARTIALLY SAME |
| Medium | baseline | 4 | exact_depth | 145 / 145 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Medium | baseline | 4 | cumulative | 145 / 145 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Medium | aligned | 1 | exact_depth | 28 / 28 | 28 / 28 / 28 (0) | 28 | 0 | 0 | 1.000 | SAME |
| Medium | aligned | 1 | cumulative | 28 / 28 | 28 / 28 / 28 (0) | 28 | 0 | 0 | 1.000 | SAME |
| Medium | aligned | 2 | exact_depth | 37 / 9 | 601 / 250 / 247 (3) | 9 | 0 | 238 | 0.036 | PARTIALLY SAME |
| Medium | aligned | 2 | cumulative | 37 / 37 | 601 / 278 / 275 (3) | 37 | 0 | 238 | 0.135 | PARTIALLY SAME |
| Medium | aligned | 3 | exact_depth | 64 / 27 | 8865 / 3016 / 2445 (571) | 27 | 0 | 2418 | 0.011 | PARTIALLY SAME |
| Medium | aligned | 3 | cumulative | 64 / 64 | 8865 / 3294 / 2720 (574) | 64 | 0 | 2656 | 0.024 | PARTIALLY SAME |
| Medium | aligned | 4 | exact_depth | 145 / 145 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Medium | aligned | 4 | cumulative | 145 / 145 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Large | baseline | 1 | exact_depth | 57 / 57 | 3 / 3 / 3 (0) | 3 | 54 | 0 | 0.053 | PARTIALLY SAME |
| Large | baseline | 1 | cumulative | 57 / 57 | 3 / 3 / 3 (0) | 3 | 54 | 0 | 0.053 | PARTIALLY SAME |
| Large | baseline | 2 | exact_depth | 66 / 9 | 51 / 35 / 32 (3) | 9 | 0 | 23 | 0.281 | PARTIALLY SAME |
| Large | baseline | 2 | cumulative | 66 / 66 | 51 / 38 / 35 (3) | 12 | 54 | 23 | 0.135 | PARTIALLY SAME |
| Large | baseline | 3 | exact_depth | 93 / 93 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Large | baseline | 3 | cumulative | 93 / 93 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Large | baseline | 4 | exact_depth | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |
| Large | baseline | 4 | cumulative | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |
| Large | aligned | 1 | exact_depth | 57 / 57 | 57 / 57 / 57 (0) | 57 | 0 | 0 | 1.000 | SAME |
| Large | aligned | 1 | cumulative | 57 / 57 | 57 / 57 / 57 (0) | 57 | 0 | 0 | 1.000 | SAME |
| Large | aligned | 2 | exact_depth | 66 / 9 | 2022 / 552 / 549 (3) | 9 | 0 | 540 | 0.016 | PARTIALLY SAME |
| Large | aligned | 2 | cumulative | 66 / 66 | 2022 / 609 / 606 (3) | 66 | 0 | 540 | 0.109 | PARTIALLY SAME |
| Large | aligned | 3 | exact_depth | 93 / 93 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Large | aligned | 3 | cumulative | 93 / 93 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Large | aligned | 4 | exact_depth | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |
| Large | aligned | 4 | cumulative | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |
| Very Large | baseline | 1 | exact_depth | 104 / 104 | 3 / 3 / 3 (0) | 3 | 101 | 0 | 0.029 | PARTIALLY SAME |
| Very Large | baseline | 1 | cumulative | 104 / 104 | 3 / 3 / 3 (0) | 3 | 101 | 0 | 0.029 | PARTIALLY SAME |
| Very Large | baseline | 2 | exact_depth | 113 / 9 | 51 / 30 / 27 (3) | 9 | 0 | 18 | 0.333 | PARTIALLY SAME |
| Very Large | baseline | 2 | cumulative | 113 / 113 | 51 / 33 / 30 (3) | 12 | 101 | 18 | 0.092 | PARTIALLY SAME |
| Very Large | baseline | 3 | exact_depth | 140 / 140 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Very Large | baseline | 3 | cumulative | 140 / 140 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Very Large | baseline | 4 | exact_depth | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |
| Very Large | baseline | 4 | cumulative | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |
| Very Large | aligned | 1 | exact_depth | 104 / 104 | 104 / 104 / 104 (0) | 104 | 0 | 0 | 1.000 | SAME |
| Very Large | aligned | 1 | cumulative | 104 / 104 | 104 / 104 / 104 (0) | 104 | 0 | 0 | 1.000 | SAME |
| Very Large | aligned | 2 | exact_depth | 113 / 9 | 6111 / 976 / 973 (3) | 9 | 0 | 964 | 0.009 | PARTIALLY SAME |
| Very Large | aligned | 2 | cumulative | 113 / 113 | 6111 / 1080 / 1077 (3) | 113 | 0 | 964 | 0.105 | PARTIALLY SAME |
| Very Large | aligned | 3 | exact_depth | 140 / 140 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Very Large | aligned | 3 | cumulative | 140 / 140 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Very Large | aligned | 4 | exact_depth | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |
| Very Large | aligned | 4 | cumulative | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |

## 7. Pattern Discovery Gap and Explanation

Every non-identical comparison was traced directly to verified code and input conditions:

| Comparison (`dataset / mode / depth`) | Exact-Depth (W / PM / Shared / J) | Cumulative (W / PM / Shared / J) | Likely Cause | Verified Code & Data Explanation |
|---|---|---|---|---|
| `base_parent__baseline__d2_s1` | 1 / 3 / 1 / 0.333 | 2 / 4 / 2 / 0.500 | `warmr_chain_only_vs_pm_branching` | WARMR (+ person)(- person) mode generates only directed chains; PM expands all connected slot pairings (fan-out, in-branch, reverse, and emits isomorphic duplicates). |
| `base_parent__baseline__d3_s1` | 0 / 6 / 0 / 0.000 | 2 / 10 / 2 / 0.200 | `warmr_chain_only_vs_pm_branching` | WARMR (+ person)(- person) mode generates only directed chains; PM expands all connected slot pairings (fan-out, in-branch, reverse, and emits isomorphic duplicates). |
| `base_parent__baseline__d4_s1` | 0 / 19 / 0 / 0.000 | 2 / 29 / 2 / 0.069 | `warmr_chain_only_vs_pm_branching` | WARMR (+ person)(- person) mode generates only directed chains; PM expands all connected slot pairings (fan-out, in-branch, reverse, and emits isomorphic duplicates). |
| `small__baseline__d1_s2` | 13 / 0 / 0 / 0.000 | 13 / 0 / 0 / 0.000 | `seed_vs_bias_asymmetry` | Baseline PM uses (Parent, Friend, WorksWith) seeds which have 0 facts in small.metta; WARMR bias searches HasSkill/LivesIn/MemberOf (13 patterns). |
| `small__baseline__d2_s2` | 0 / 0 / 0 / undefined | 13 / 0 / 0 / 0.000 | `seed_vs_bias_asymmetry` | Baseline PM uses (Parent, Friend, WorksWith) seeds which have 0 facts in small.metta; WARMR bias searches HasSkill/LivesIn/MemberOf (13 patterns). |
| `small__baseline__d3_s2` | 0 / 0 / 0 / undefined | 13 / 0 / 0 / 0.000 | `seed_vs_bias_asymmetry` | Baseline PM uses (Parent, Friend, WorksWith) seeds which have 0 facts in small.metta; WARMR bias searches HasSkill/LivesIn/MemberOf (13 patterns). |
| `small__baseline__d4_s2` | 0 / 0 / 0 / undefined | 13 / 0 / 0 / 0.000 | `seed_vs_bias_asymmetry` | Baseline PM uses (Parent, Friend, WorksWith) seeds which have 0 facts in small.metta; WARMR bias searches HasSkill/LivesIn/MemberOf (13 patterns). |
| `small__aligned__d2_s2` | 0 / 37 / 0 / 0.000 | 13 / 50 / 13 / 0.260 | `warmr_hardcoded_attribute_type` | WARMR search-loop.metta hardcodes `(# attribute)` in ref_l1_to_l2_ordered/l2_to_l3/l3_to_l4, so WARMR expands 0 Level-2+ constant patterns on org/location/skill biases, while PM expands multi-attribute conjunctions. |
| `small__aligned__d3_s2` | 0 / 18 / 0 / 0.000 | 13 / 68 / 13 / 0.191 | `warmr_hardcoded_attribute_type` | WARMR search-loop.metta hardcodes `(# attribute)` in ref_l1_to_l2_ordered/l2_to_l3/l3_to_l4, so WARMR expands 0 Level-2+ constant patterns on org/location/skill biases, while PM expands multi-attribute conjunctions. |
| `small__aligned__d4_s2` | 0 / 3 / 0 / 0.000 | 13 / 71 / 13 / 0.183 | `warmr_hardcoded_attribute_type` | WARMR search-loop.metta hardcodes `(# attribute)` in ref_l1_to_l2_ordered/l2_to_l3/l3_to_l4, so WARMR expands 0 Level-2+ constant patterns on org/location/skill biases, while PM expands multi-attribute conjunctions. |
| `medium__baseline__d1_s5` | 28 / 3 / 3 / 0.107 | 28 / 3 / 3 / 0.107 | `seed_vs_bias_asymmetry` | Baseline PM uses only 3 relational seeds while WARMR searches all 6 predicates + constants (25 constant patterns omitted by baseline PM). |
| `medium__baseline__d2_s5` | 9 / 23 / 9 / 0.391 | 37 / 26 / 12 / 0.235 | `warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR refines binary relations strictly via linear chains; PM generates fan-out, in-branch, reverse cycles, and parallel edges (plus self-loop pairs on Large due to synthetic `(Friend person_0000 person_0000)`). PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `medium__baseline__d3_s5` | 27 / 184 / 27 / 0.147 | 64 / 210 / 39 / 0.166 | `warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR refines binary relations strictly via linear chains; PM generates fan-out, in-branch, reverse cycles, and parallel edges (plus self-loop pairs on Large due to synthetic `(Friend person_0000 person_0000)`). PM emitted 132 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `medium__baseline__d4_s5` | NOT COMPARABLE | NOT COMPARABLE | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `medium__aligned__d2_s5` | 9 / 247 / 9 / 0.036 | 37 / 275 / 37 / 0.135 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR fails to expand org/location/skill constants at depth>=2 due to hardcoded `(# attribute)` in search-loop.metta, whereas aligned PM expands both relational and constant conjunctions. WARMR refines binary relations strictly via linear chains; PM generates fan-out, in-branch, reverse cycles, and parallel edges (plus self-loop pairs on Large due to synthetic `(Friend person_0000 person_0000)`). PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `medium__aligned__d3_s5` | 27 / 2445 / 27 / 0.011 | 64 / 2720 / 64 / 0.024 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR fails to expand org/location/skill constants at depth>=2 due to hardcoded `(# attribute)` in search-loop.metta, whereas aligned PM expands both relational and constant conjunctions. WARMR refines binary relations strictly via linear chains; PM generates fan-out, in-branch, reverse cycles, and parallel edges (plus self-loop pairs on Large due to synthetic `(Friend person_0000 person_0000)`). PM emitted 574 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `medium__aligned__d4_s5` | NOT COMPARABLE | NOT COMPARABLE | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `large__baseline__d1_s5` | 57 / 3 / 3 / 0.053 | 57 / 3 / 3 / 0.053 | `seed_vs_bias_asymmetry` | Baseline PM uses only 3 relational seeds while WARMR searches all 6 predicates + constants (54 constant patterns omitted by baseline PM). |
| `large__baseline__d2_s5` | 9 / 32 / 9 / 0.281 | 66 / 35 / 12 / 0.135 | `warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR refines binary relations strictly via linear chains; PM generates fan-out, in-branch, reverse cycles, and parallel edges (plus self-loop pairs on Large due to synthetic `(Friend person_0000 person_0000)`). PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `large__baseline__d3_s5` | NOT COMPARABLE | NOT COMPARABLE | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `large__baseline__d4_s5` | NOT COMPARABLE | NOT COMPARABLE | `execution_limit_or_timeout` | Incomplete pair: WARMR=Timeout, PM=Timeout. |
| `large__aligned__d2_s5` | 9 / 549 / 9 / 0.016 | 66 / 606 / 66 / 0.109 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR fails to expand org/location/skill constants at depth>=2 due to hardcoded `(# attribute)` in search-loop.metta, whereas aligned PM expands both relational and constant conjunctions. WARMR refines binary relations strictly via linear chains; PM generates fan-out, in-branch, reverse cycles, and parallel edges (plus self-loop pairs on Large due to synthetic `(Friend person_0000 person_0000)`). PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `large__aligned__d3_s5` | NOT COMPARABLE | NOT COMPARABLE | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `large__aligned__d4_s5` | NOT COMPARABLE | NOT COMPARABLE | `execution_limit_or_timeout` | Incomplete pair: WARMR=Timeout, PM=Timeout. |
| `very_large__baseline__d1_s5` | 104 / 3 / 3 / 0.029 | 104 / 3 / 3 / 0.029 | `seed_vs_bias_asymmetry` | Baseline PM uses only 3 relational seeds while WARMR searches all 6 predicates + constants (101 constant patterns omitted by baseline PM). |
| `very_large__baseline__d2_s5` | 9 / 27 / 9 / 0.333 | 113 / 30 / 12 / 0.092 | `warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR refines binary relations strictly via linear chains; PM generates fan-out, in-branch, reverse cycles, and parallel edges (plus self-loop pairs on Large due to synthetic `(Friend person_0000 person_0000)`). PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `very_large__baseline__d3_s5` | NOT COMPARABLE | NOT COMPARABLE | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `very_large__baseline__d4_s5` | NOT COMPARABLE | NOT COMPARABLE | `execution_limit_or_timeout` | Incomplete pair: WARMR=Timeout, PM=Timeout. |
| `very_large__aligned__d2_s5` | 9 / 973 / 9 / 0.009 | 113 / 1077 / 113 / 0.105 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR fails to expand org/location/skill constants at depth>=2 due to hardcoded `(# attribute)` in search-loop.metta, whereas aligned PM expands both relational and constant conjunctions. WARMR refines binary relations strictly via linear chains; PM generates fan-out, in-branch, reverse cycles, and parallel edges (plus self-loop pairs on Large due to synthetic `(Friend person_0000 person_0000)`). PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `very_large__aligned__d3_s5` | NOT COMPARABLE | NOT COMPARABLE | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `very_large__aligned__d4_s5` | NOT COMPARABLE | NOT COMPARABLE | `execution_limit_or_timeout` | Incomplete pair: WARMR=Timeout, PM=Timeout. |

### Controlled Expressiveness & Integrated-Mode Diagnostics

To verify capabilities beyond the 6 main benchmark biases, we executed the 8-category controlled expressiveness suite (`scripts/run_controlled_and_expressiveness.py`, results in `results/unified-benchmark/expressiveness_and_oracles/`):

- **Support Oracle Check (`base_parent`):** SWI-Prolog (`warmr_family_experiment.pl`) confirms `3` complete substitutions `[[abel,hana,sami], [abel,hana,lidiya], [bereket,sara,noah]]` (PM support = `3`) projecting to `2` distinct keys `[abel, bereket]` (WARMR support = `2/7`).
- **Integrated Mode (`frequent-pattern-miner.metta`):** On `Small d=1`, integrated mode discovers `36` patterns (`13` matching WARMR + `3` generic predicate patterns + `20` person-constant patterns, `J = 0.361`). On `Medium d=1`, it discovers `40` patterns (`28` matching WARMR + `12` extra patterns, `J = 0.700`).
- **Expressiveness Boundaries:** WARMR supports unary, binary, 3-ary (`transfer`), and 4-ary (`audit_log`) predicates, whereas `conjunction-expansion-triplet.metta` only expands binary triplets. Conversely, WARMR's `search-loop.metta` lacks rules for slot-1 constants (`parent(abel, Y)`), repeated variables (`parent(X, X)`), reverse cycles (`parent(X,Y), parent(Y,X)`), and variable fan-out (`parent(X,Y), parent(X,Z)`), all of which Pattern-miner-mm2 supports.

## 8. Baseline Versus Aligned Results

- **Baseline Mode** reflects each miner's original benchmark setup: WARMR uses its full declarative `*_bias.metta`, while Pattern-miner-mm2 uses only 3 generic relational seeds (`Parent`, `Friend`, `WorksWith`) on synthetic datasets. At `d=1`, this produces artificial gaps (`J = 0.000` on `Small`, `0.107` on `Medium`, `0.053` on `Large`, `0.029` on `Very Large`).
- **Aligned Mode** supplies Pattern-miner-mm2 with all `type_constant` + relational seeds from `*_bias.metta` (`17` on `Small`, `28` on `Medium`, `57` on `Large`, `104` on `Very Large`). At `d=1`, aligned mode recovers **exact pattern parity (`J = 1.000`)** across all four synthetic datasets. At `d >= 2`, aligned mode reveals the true algorithmic divergence: PM expands constant-attribute and relational combinations (`549` on `Large d=2`, `2,445` on `Medium d=3`, `973` on `Very Large d=2`), whereas WARMR's hardcoded `(# attribute)` bug restricts WARMR to `9` (`d=2`) and `27` (`d=3`) relational chains.
- **Redundant Aligned Configurations:** On `Base Parent` and `ugly-sodaDrinker`, baseline seeds already match WARMR's complete bias (`1` predicate and `5` attributes respectively), so separate aligned runs are explicitly recorded as `Not applicable`.

## 9. Exact Output Examples

### Base Parent (5 facts), Depth 2 — Shared chain; WARMR=2 keys vs PM=3 valuations (PM also emits isomorphic duplicate ((parent (var 0) (var 1)) (parent (var 2) (var 0))))

- **WARMR (`base_parent__warmr__baseline__d2_s1`):**
  - Raw: `(warmr_pattern (id (cand_l2_chain parent parent)) (length 2) (body ((parent (var 0) (var 1)) (parent (var 1) (var 2)))) (absolute_support 2) (relative_support 2 7) (classification frequent) (dataset base_parent__warmr__baseline__d2_s1) (min_support 1))`
  - Normalized: `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` | Support: `2` keys (rel `[2, 7]`) | Independent check valid: `True`
- **Pattern-miner-mm2 (`base_parent__pm__baseline__d2_s1`):**
  - Raw: `(expanded-conjunct 2 ((parent (var 0) (var 1)) (parent (var 1) (var 2))) 3)`
  - Normalized: `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` | Support: `3` valuations | Independent check valid: `True`

### Base Parent (5 facts), Depth 2 — PM-only fan-out (homomorphic valuations: hana has 2 children -> 2^2=4, plus abel 1 + bereket 1 + sara 1 = 7)

- **WARMR (`base_parent__warmr__baseline__d2_s1`):** Not emitted (`WARMR-absent`: omitted by chain-only refinement).
- **Pattern-miner-mm2 (`base_parent__pm__baseline__d2_s1`):**
  - Raw: `(expanded-conjunct 2 ((parent (var 0) (var 1)) (parent (var 0) (var 2))) 7)`
  - Normalized: `((parent (var 0) (var 1)) (parent (var 0) (var 2)))` | Support: `7` valuations | Independent check valid: `True`

### ugly-sodaDrinker (60 facts), Depth 4 — Shared size-4 pattern (5 keys = 5 valuations; exact match J=1.000 across d=1..4)

- **WARMR (`ugly_sodaDrinker__warmr__baseline__d4_s2`):** Not emitted (`WARMR-absent`: omitted by chain-only refinement).
- **Pattern-miner-mm2 (`ugly_sodaDrinker__pm__baseline__d4_s2`):**
  - Raw: `(expanded-conjunct 4 ((Inheritance (var 0) man) (Inheritance (var 0) ugly) (Inheritance (var 0) human) (Inheritance (var 0) sodaDrinker)) 5)`
  - Normalized: `((Inheritance (var 0) human) (Inheritance (var 0) man) (Inheritance (var 0) sodaDrinker) (Inheritance (var 0) ugly))` | Support: `5` valuations | Independent check valid: `True`

### Very Large (10,000 facts), Depth 1 — Shared d=1 pattern; WARMR=779 distinct keys vs PM=3,148 Friend edges

- **WARMR (`very_large__warmr__baseline__d1_s5`):**
  - Raw: `(warmr_pattern (id (cand_l1 Friend var1)) (length 1) (body ((Friend (var 0) (var 1)))) (absolute_support 779) (relative_support 779 800) (classification frequent) (dataset very_large__warmr__baseline__d1_s5) (min_support 5))`
  - Normalized: `((Friend (var 0) (var 1)))` | Support: `779` keys (rel `[779, 800]`) | Independent check valid: `True`
- **Pattern-miner-mm2 (`very_large__pm__aligned__d1_s5`):**
  - Raw: `(expanded-conjunct 1 ((Friend (var 0) (var 1))) 3148)`
  - Normalized: `((Friend (var 0) (var 1)))` | Support: `3148` valuations | Independent check valid: `True`

### Very Large (10,000 facts), Depth 2 — PM-only high-degree hub star (158,924 valuations, driving PM d=2 runtime/memory blowup)

- **WARMR (`very_large__warmr__baseline__d2_s5`):** Not emitted (`WARMR-absent`: omitted by chain-only refinement).
- **Pattern-miner-mm2 (`very_large__pm__baseline__d2_s5`):**
  - Raw: `(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Friend (var 0) (var 2))) 158924)`
  - Normalized: `((Friend (var 0) (var 1)) (Friend (var 0) (var 2)))` | Support: `158924` valuations | Independent check valid: `True`

## 10. Conclusions

1. **Speed & Scalability:** Pattern-miner-mm2 is faster at `d=1` (`11.7–181.9 ms` vs WARMR's `116.7–759.3 ms`) because it skips WARMR's bias compilation and key-projection overhead. However, on dense relational graphs at `d >= 2`, **WARMR scales far better**: WARMR completes `Medium d=4` (`763.0 ms`, `7.93 MiB`), `Large d=3` (`5.31 s`, `8.13 MiB`), and `Very Large d=3` (`10.29 s`, `10.36 MiB`), while Pattern-miner-mm2 crosses over at `d=2` (`31.13 s` and `145.36 MiB` RSS on `Very Large` aligned) and times out (>60 s) at `d=3` on `Large` and `Very Large` and `d=4` on `Medium`–`Very Large`.
2. **Memory Footprint:** WARMR maintains an almost constant peak RSS (`7.91–10.36 MiB`) across all depths and dataset sizes thanks to atomic witness cleanup (`cleanup_*_bfs`). Pattern-miner-mm2's memory grows sharply with candidate/cache size in `support-cache` (`114.03 MiB` on `Medium d=3` aligned, `145.36 MiB` on `Very Large d=2` aligned).
3. **Pattern Overlap & Discovery Gap:** When candidate spaces are aligned at `d=1` (or on pure constant-attribute benchmarks like `ugly-sodaDrinker` `d=1..4`), both miners achieve `J = 1.000` with 100% independent validation accuracy (`0` mismatches across `6,538` checked pattern instances). Beyond `d=1` on relational graphs, Jaccard drops sharply because WARMR restricts search to key-rooted linear chains while Pattern-miner-mm2 enumerates all connected graph motifs (and duplicates some via `sort-atom`-before-alpha).
4. **Support Semantics Are Non-Interchangeable:** WARMR's distinct-key frequency and Pattern-miner-mm2's homomorphic valuation count measure fundamentally different quantities (e.g., `779` keys vs `3,148` edges on `Very Large Friend`, and `2` keys vs `3` tuples on `Base Parent`), directly affecting pruning on multi-relational graphs.

## 11. Reproducibility

- **Configuration & Datasets:** `scripts/benchmark_config.py`, `datasets/manifest.json`, and `datasets/` (all 6 datasets self-contained).
- **Run Full 8-Repetition Unified Matrix (or by dataset batch):**
  ```bash
  python3 scripts/run_benchmark_suite.py --reps 8 --timeout 60
  # Or in dataset batches:
  python3 scripts/run_benchmark_suite.py --datasets base_parent ugly_sodaDrinker small medium --reps 8 --timeout 60
  python3 scripts/run_benchmark_suite.py --datasets large --reps 8 --timeout 60
  python3 scripts/run_benchmark_suite.py --datasets very_large --reps 8 --timeout 60
  ```
- **Run Post-Hoc Independent Validation & Summaries:**
  ```bash
  python3 scripts/analyze_and_report.py
  ```
- **Run Controlled Oracle & 8-Category Expressiveness Suite:**
  ```bash
  python3 scripts/run_controlled_and_expressiveness.py
  ```
- **Regenerate Plots & Documentation:**
  ```bash
  MPLCONFIGDIR=/tmp/mpl python3 scripts/generate_benchmark_plots.py
  python3 scripts/generate_docs.py
  ```
- **Output Locations:** Raw per-run logs/JSONs in `results/unified-benchmark/raw_runs/`, aggregated tables in `results/unified-benchmark/summary.csv` & `summary.json`, pattern comparisons in `results/unified-benchmark/comparison_summary.csv` & `pattern_comparisons/`, validation report in `results/unified-benchmark/validation_report.json`, discovery-gap table in `results/unified-benchmark/discovery_gap_explanations.json`, charts in `results/plots/`, and this report in `docs/BENCHMARK_REPORT.md`.

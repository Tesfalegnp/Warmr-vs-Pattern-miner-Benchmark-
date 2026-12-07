# WARMR vs Pattern-miner-mm2: Unified Benchmark & Discovery-Gap Report

**Generated from verified run records:** `2026-12-07T11:00:13.560540+00:00`  
**Host:** `Linux hope-laptop 7.0.0-44-generic #44-Ubuntu SMP PREEMPT_DYNAMIC Fri Nov  6 02:38:04 UTC 2026 x86_64 GNU/Linux` | CPU: `AMD A12-9720P RADEON R7, 12 COMPUTE CORES 4C+8G` | RAM: `6.2Gi`  
**MORK binary:** `/home/hope/Projects/MORK/target/release/mork` (SHA-256 `e33e50905266...`)  
**Source commits:** `warmr-experiment` `2a59963`, `Pattern-miner-mm2` `153afda`, `MORK` `5464713`  
**Matrix totals (`72` planned slots):** `52` Completed (`8/8` reps each = `416` runs), `12` Timeout (`0/8` completed at `60 s` limit), `8` Not applicable (aligned mode redundant with baseline).  
**Independent validation:** `6538` emitted pattern instances checked across the `52` completed configurations (`0` support mismatches, `0` invalid patterns under each miner's own support semantics).

## 1. Executive Summary

This technical report compares **WARMR** (`warmr-experiment`, an ILP/Datalog-style level-wise relational pattern miner in MeTTa/MM2 on MORK) and **Pattern-miner-mm2** (`conjunction-expansion-triplet.metta` standalone mode, plus controlled diagnostics on `frequent-pattern-miner.metta` integrated mode).

- **Experimental Design:** All **6 datasets** (`Base Parent` 5 facts, `ugly-sodaDrinker` 60 facts, `Small` 100 facts, `Medium` 1,000 facts, `Large` 5,000 facts, `Very Large` 10,000 facts) are represented across **depths 1–4**. WARMR runs once per `(dataset, depth)` under its native declarative `*_bias.metta` (the reference bias). Pattern-miner-mm2 runs in **Baseline** mode (native/minimal seeds) on all 6 datasets and in **Aligned** mode (seeds derived from WARMR's `*_bias.metta`) on the 4 synthetic datasets (`Small` through `Very Large`). Aligned runs on `Base Parent` and `ugly-sodaDrinker` are marked `Not applicable` because their baseline seeds already cover WARMR's complete bias.
- **Discovery Parity vs. Algorithmic Divergence:** Under aligned depth-1 conditions, both miners discover identical canonical pattern sets (`J = 1.000`) on `Small` (`13/13`), `Medium` (`28/28`), `Large` (`57/57`), and `Very Large` (`104/104`). On `ugly-sodaDrinker`, cumulative pattern sets match identically across all four depths `1..4` (`5`, `14`, `20`, `21` patterns; `J = 1.000`). At `d >= 2` on relational datasets, the tested WARMR configuration expands only directed linear chains (and `attribute`-typed constants due to a hardcoded type constraint in `search-loop.metta`), whereas Pattern-miner-mm2 expands a broader range of connected binary-triplet structures from its supplied seeds (including observed fan-out, in-branch, reverse-edge, parallel-edge, and constant-relational conjunctions), while also emitting isomorphic chain duplicates.
- **Observed Performance & Timeout Boundaries:** Under the tested hardware, MORK build, and 60 s timeout, Pattern-miner-mm2 completed depth-1 runs faster than WARMR across all 6 datasets (`11.7–46.6 ms` baseline and `30.6–181.9 ms` aligned vs WARMR's `116.7–759.3 ms`). On `Medium`, `Large`, and `Very Large` at `d >= 2`, WARMR completed several deeper configurations (`Medium d=4` in `763.0 ms`, `Large d=3` in `5.31 s`, `Very Large d=3` in `10.29 s`) with steady peak RSS (`7.91–10.36 MiB`), whereas Pattern-miner-mm2 timed out (`>60 s`) at `Medium d=4`, `Large d=3..4`, and `Very Large d=3..4` (after reaching `145.36 MiB` peak RSS and `31.13 s` median wall time at `Very Large d=2` aligned). WARMR also timed out (`>60 s`) at `Large d=4` and `Very Large d=4`. Because the two miners explore different candidate spaces at `d >= 2` and count support differently, these measurements describe tested workloads rather than universal algorithmic rankings.

## 2. Algorithms and Discovery Process

![Conceptual Architecture & End-to-End Pipeline](../results/plots/07_architecture_and_discovery_pipeline.png)

### WARMR (`warmr-experiment/src/`)
1. **Language Bias Compilation (`language-bias.metta`):** Reads `modeh` (`positive_example (+ person)`), `modeb` slot modes (`+` input, `-` output, `#` constant), `determination`, and `type_constant` declarations.
2. **Level-Wise BFS Refinement (`warmr.metta`, `search-loop.metta`):** Starts from root `(var 0)`. Level 1 instantiates `modeb` predicates (`ref_root_const_bfs`, `ref_root_var_bfs`, `ref_root_unary_bfs`, `ref_root_ternary_var_const_bfs`, `ref_root_4ary_const3_bfs`). In the tested implementation, Levels 2–8 expand frequent candidates via directed output-variable chaining (`ref_l1_to_l2_chain`..`ref_l7_to_l8_chain`) or ordered `attribute` constant branching (`ref_l1_to_l2_ordered`..`ref_l4_to_l5_ordered`).
3. **Key-Projected Support Calculation (`support-calc.metta`):** Evaluates each candidate joined with `(positive_example $key)` and emits `(key_witness $qid $key)`. AtomSpace set deduplication collapses multiple matching proofs for the same key into `1` witness, so support equals the number of distinct matching `positive_example` keys.
4. **Anti-Monotonic Pruning & Cumulative Output (`pruning.metta`, `output.metta`):** Candidates below `MIN_SUPPORT` are marked `prune_branch` and not expanded. `emit_warmr_pattern` emits `(warmr_pattern ...)` for **all frequent levels `1..MAX_LENGTH`** in one run.

### Pattern-miner-mm2 (`Pattern-miner-mm2/src/freq/`)
1. **Seed Normalization (`conjunction-expansion-triplet.metta`):** Accepts `(pattern 0 ($pred $left $right))` seeds (Baseline: minimal/relational seeds; Aligned: all relational + `type_constant` seeds from WARMR bias), normalizes variables with `vars_to_indices`, and queues size-1 counting.
2. **Connected Triplet Expansion (`ce-build-fn`):** Pairs each frequent conjunction below `MAX-SIZE` with every normalized base triplet, binding slots to existing variables (`existing`), `max+1` (`fresh`), or constants while preserving connectedness. Operates on 3-element binary triplets only (does not expand 3-ary/4-ary seeds at `d >= 2`) and applies size-3 `ce-drop-abstract-*` checks.
3. **Sort-Before-Alpha Canonicalization (`utils.metta`):** Runs `sort-atom` on the literal list *before* `indices_to_vars` -> `vars_to_indices`. Because `sort-atom` compares pre-renaming `(var i)` indices, isomorphic patterns with different variable numbering (such as `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` and `((parent (var 0) (var 1)) (parent (var 2) (var 0)))`) can survive as separate outputs.
4. **Valuation Support Counting (`count-fast` + `support-cache`):** Counts **all complete homomorphic variable assignments** satisfying the conjunction via MORK's `count-fast` sink and retains evaluated entries in `(support-cache <cand> <support>)`.
5. **Threshold Filter & Exact-Size Output (`ce-save-pass-fn`):** Expands frequent candidates below `MAX-SIZE` and publishes `(expanded-conjunct $size $cand $support)` **only when `$size == MAX-SIZE`**.

## 3. Benchmark Methodology

### Datasets

| Dataset ID | Label | Facts | Keys (`positive_example`) | Min Support | Predicates | SHA-256 (Facts prefix) |
|---|---|---:|---:|---:|---|---|
| `base_parent` | **Base Parent** | 5 | 7 | 1 | parent | `69a69f05cbaa` |
| `ugly_sodaDrinker` | **ugly-sodaDrinker** | 60 | 20 | 2 | Inheritance | `3b8b32224004` |
| `small` | **Small** | 100 | 30 | 2 | HasSkill, LivesIn, MemberOf | `4e18d34b43c6` |
| `medium` | **Medium** | 1,000 | 150 | 5 | Parent, Friend, WorksWith, MemberOf, LivesIn, HasSkill | `36c7e3e3c80c` |
| `large` | **Large** | 5,000 | 400 | 5 | Parent, Friend, WorksWith, MemberOf, LivesIn, HasSkill | `ddda263d3f97` |
| `very_large` | **Very Large** | 10,000 | 800 | 5 | Parent, Friend, WorksWith, MemberOf, LivesIn, HasSkill | `cdac37a0050e` |

- **Input Equivalence:** Both miners read the exact same `.metta` fact file under `datasets/`. `ugly-sodaDrinker` uses the shared 60-fact KB (unlike Pattern-miner-mm2's local 59-fact test fixture missing `(Inheritance Allen human)`). `small.metta` contains `100` facts across `HasSkill`, `LivesIn`, and `MemberOf` (`Parent`/`Friend`/`WorksWith` were truncated during deterministic generation in `generate_datasets.py`).
- **Exact-Depth vs. Cumulative Comparison:** Because WARMR outputs frequent patterns across levels `1..d` while Pattern-miner-mm2 standalone outputs only `size == d`, every comparison reports two views:
  - **Exact-depth view:** WARMR patterns with `length == d` vs Pattern-miner-mm2 patterns with `size == d`.
  - **Cumulative view:** WARMR patterns with `length <= d` vs the union of Pattern-miner-mm2 runs at `MAX-SIZE = 1..d` (marked `Not comparable` if any depth in `1..d` timed out).
- **Candidate Counts vs. Frequent Patterns:** *Candidates* are all distinct candidate patterns evaluated (`WARMR` `(candidate ...)` with `length > 0` across `1..d`; `PM` unique entries in `(support-cache ...)` across `1..d`). *Raw outputs* are emitted frequent pattern lines before deduplication; *Unique patterns* are distinct canonical forms after `validate_patterns.py` deduplication.
- **Repetitions, Timing, Memory & Timeout Policy:** Every feasible configuration runs **8 independent sequential repetitions** (`Completed (8/8)`) with a **60 s** per-run timeout. Wall-clock time uses Python `time.perf_counter()` around the full subprocess (`run-warmr.sh` for WARMR, `mork run` for PM). CPU time (`user + sys`) and per-run peak resident set size (`max_rss_kb`, converted via `1 MiB = 1,024 KiB`) come from `/usr/bin/time -v`. Because `/usr/bin/time -v` quantizes CPU time to `0.01 s`, sub-10 ms runs appear as `<0.01 s` (stored as `0.0` in raw records) — this reflects timer resolution, not zero CPU work, so wall-clock time is the primary timing metric. Peak RSS is the maximum resident memory reached by an individual process run (not average memory over execution). When repetition 1 hits the 60 s timeout, the cell is labeled `Timeout (0/8)` without fabricating repetitions 2–8 or reporting timeout elapsed seconds as a completed benchmark runtime.
- **Jaccard Similarity & Validation:** Pattern equivalence strips `(const ...)` wrappers and canonicalizes atom order (`k <= 7` permutations) with left-to-right alpha-renaming. Jaccard similarity is `J = |W ∩ PM| / |W ∪ PM|` (`J = 1.000` for identical canonical sets, `J = 0.000` for disjoint non-empty sets, `undefined` when both sets are empty). Jaccard measures set overlap, not precision/recall or accuracy against an external ground truth. Independent validation checks each miner's emitted support against its own semantics (`WARMR` distinct keys; `PM` complete homomorphic valuations) via Tree-DP and MRV-indexed backtracking.

### Concrete Example Distinguishing Candidates, Exact-Depth, and Cumulative Counts (`Base Parent`, `d=3`)

- **WARMR (`d=3, s=1`):** Examines `3` cumulative candidates across levels `1..3` (`1` at L1: `parent(0,1)`, `1` at L2: `parent(0,1), parent(1,2)`, and `1` at L3: `parent(0,1), parent(1,2), parent(2,3)` which has support `0 < 1` and is pruned). Consequently, WARMR returns **`0`** frequent pattern at **exact depth 3**, and **`2`** frequent patterns **cumulatively** across levels `1..3`.
- **Pattern-miner-mm2 (`d=3, s=1`):** Evaluates `22` cumulative candidates across sizes `1..3` in `support-cache`, and emits **`13`** raw (`6` unique after removing `7` isomorphic duplicates) frequent patterns at **exact depth 3**. Unioning PM runs from `d=1..3` yields **`18`** raw (`10` unique) cumulative patterns.

## 4. Complete Experimental Matrix

Legend: `Completed (8/8)` = all 8 repetitions finished cleanly; `Timeout (0/8)` = rep 1 exceeded 60 s limit; `Not applicable` = PM aligned seeds identical to PM baseline. Note that in this matrix table, WARMR's unique pattern count covers cumulative levels `1..d`, whereas Pattern-miner-mm2's count covers exact `size == d` (see Section 6 for both exact-depth and cumulative side-by-side).

![Experimental Matrix Coverage](../results/plots/01_experimental_matrix_status.png)

| Dataset | Algorithm / Mode | Depth 1 | Depth 2 | Depth 3 | Depth 4 |
|---|---|---|---|---|---|
| **Base Parent** | WARMR (native bias) | Completed (8/8; 116.7 ms; 1 cum) | Completed (8/8; 119.5 ms; 2 cum) | Completed (8/8; 117.3 ms; 2 cum) | Completed (8/8; 117.5 ms; 2 cum) |
| **Base Parent** | PM Baseline | Completed (8/8; 11.7 ms; 1 d=1) | Completed (8/8; 35.5 ms; 3 d=2) | Completed (8/8; 146.3 ms; 6 d=3) | Completed (8/8; 737.5 ms; 19 d=4) |
| **Base Parent** | PM Aligned | Not applicable (equiv. Baseline) | Not applicable (equiv. Baseline) | Not applicable (equiv. Baseline) | Not applicable (equiv. Baseline) |
| **ugly-sodaDrinker** | WARMR (native bias) | Completed (8/8; 125.5 ms; 5 cum) | Completed (8/8; 132.2 ms; 14 cum) | Completed (8/8; 133.7 ms; 20 cum) | Completed (8/8; 135.8 ms; 21 cum) |
| **ugly-sodaDrinker** | PM Baseline | Completed (8/8; 17.3 ms; 5 d=1) | Completed (8/8; 69.2 ms; 9 d=2) | Completed (8/8; 154.9 ms; 6 d=3) | Completed (8/8; 216.3 ms; 1 d=4) |
| **ugly-sodaDrinker** | PM Aligned | Not applicable (equiv. Baseline) | Not applicable (equiv. Baseline) | Not applicable (equiv. Baseline) | Not applicable (equiv. Baseline) |
| **Small** | WARMR (native bias) | Completed (8/8; 135.0 ms; 13 cum) | Completed (8/8; 126.4 ms; 13 cum) | Completed (8/8; 129.2 ms; 13 cum) | Completed (8/8; 128.0 ms; 13 cum) |
| **Small** | PM Baseline | Completed (8/8; 12.2 ms; 0 d=1) | Completed (8/8; 13.8 ms; 0 d=2) | Completed (8/8; 13.6 ms; 0 d=3) | Completed (8/8; 12.3 ms; 0 d=4) |
| **Small** | PM Aligned | Completed (8/8; 30.6 ms; 13 d=1) | Completed (8/8; 530.4 ms; 37 d=2) | Completed (8/8; 2.13 s; 18 d=3) | Completed (8/8; 3.32 s; 3 d=4) |
| **Medium** | WARMR (native bias) | Completed (8/8; 168.0 ms; 28 cum) | Completed (8/8; 191.6 ms; 37 cum) | Completed (8/8; 315.8 ms; 64 cum) | Completed (8/8; 763.0 ms; 145 cum) |
| **Medium** | PM Baseline | Completed (8/8; 15.6 ms; 3 d=1) | Completed (8/8; 212.4 ms; 23 d=2) | Completed (8/8; 6.98 s; 184 d=3) | Timeout (0/8; >60 s) |
| **Medium** | PM Aligned | Completed (8/8; 47.5 ms; 28 d=1) | Completed (8/8; 1.83 s; 247 d=2) | Completed (8/8; 44.76 s; 2445 d=3) | Timeout (0/8; >60 s) |
| **Large** | WARMR (native bias) | Completed (8/8; 376.7 ms; 57 cum) | Completed (8/8; 712.4 ms; 66 cum) | Completed (8/8; 5.31 s; 93 cum) | Timeout (0/8; >60 s) |
| **Large** | PM Baseline | Completed (8/8; 28.6 ms; 3 d=1) | Completed (8/8; 2.48 s; 32 d=2) | Timeout (0/8; >60 s) | Timeout (0/8; >60 s) |
| **Large** | PM Aligned | Completed (8/8; 103.0 ms; 57 d=1) | Completed (8/8; 9.64 s; 549 d=2) | Timeout (0/8; >60 s) | Timeout (0/8; >60 s) |
| **Very Large** | WARMR (native bias) | Completed (8/8; 759.3 ms; 104 cum) | Completed (8/8; 1.47 s; 113 cum) | Completed (8/8; 10.29 s; 140 cum) | Timeout (0/8; >60 s) |
| **Very Large** | PM Baseline | Completed (8/8; 46.6 ms; 3 d=1) | Completed (8/8; 8.30 s; 27 d=2) | Timeout (0/8; >60 s) | Timeout (0/8; >60 s) |
| **Very Large** | PM Aligned | Completed (8/8; 181.9 ms; 104 d=1) | Completed (8/8; 31.13 s; 973 d=2) | Timeout (0/8; >60 s) | Timeout (0/8; >60 s) |

## 5. Performance Results

All completed metrics summarize **8 independent runs** (`Median`, `Mean`, `Min–Max`). Memory values are **peak RSS per run** in MiB (`1 MiB = 1,024 KiB`), not average memory over execution. Timed-out cells (`Timeout (0/8)`) have `—` for completed runtime, CPU, and RSS.

![Full Performance Coverage](../results/plots/06_full_performance_coverage.png)

![Runtime and Memory vs Dataset Size](../results/plots/02_runtime_memory_vs_dataset_size.png)

![Runtime and Memory vs Search Depth](../results/plots/03_runtime_memory_vs_depth.png)

| Dataset | Alg / Mode | Depth | Status (Reps) | Wall Median (Mean; Min–Max) | CPU Median (Range) | Peak RSS MiB Median (Mean; Min–Max) |
|---|---|---:|---|---:|---:|---:|
| Base Parent | WARMR (native) | 1 | Completed (8/8) | 116.7 ms (118.5 ms; 112.4 ms–134.2 ms) | 0.10 s (0.01 s) | 7.96 (7.96; 7.86–8.05) |
| Base Parent | PM (baseline) | 1 | Completed (8/8) | 11.7 ms (12.6 ms; 10.6 ms–15.6 ms) | <0.01 s (0.00 s) | 6.78 (6.77; 6.57–6.87) |
| Base Parent | WARMR (native) | 2 | Completed (8/8) | 119.5 ms (119.7 ms; 116.9 ms–123.5 ms) | 0.11 s (0.01 s) | 7.94 (7.96; 7.86–8.08) |
| Base Parent | PM (baseline) | 2 | Completed (8/8) | 35.5 ms (35.5 ms; 32.9 ms–37.4 ms) | 0.02 s (0.01 s) | 7.07 (7.09; 6.97–7.30) |
| Base Parent | WARMR (native) | 3 | Completed (8/8) | 117.3 ms (117.3 ms; 113.2 ms–121.8 ms) | 0.11 s (0.02 s) | 7.91 (7.93; 7.87–8.05) |
| Base Parent | PM (baseline) | 3 | Completed (8/8) | 146.3 ms (148.1 ms; 142.2 ms–159.4 ms) | 0.13 s (0.03 s) | 7.21 (7.22; 7.14–7.29) |
| Base Parent | WARMR (native) | 4 | Completed (8/8) | 117.5 ms (120.4 ms; 113.8 ms–140.0 ms) | 0.11 s (0.02 s) | 7.94 (7.93; 7.85–7.99) |
| Base Parent | PM (baseline) | 4 | Completed (8/8) | 737.5 ms (737.8 ms; 693.3 ms–786.4 ms) | 0.72 s (0.09 s) | 7.71 (7.67; 7.47–7.77) |
| ugly-sodaDrinker | WARMR (native) | 1 | Completed (8/8) | 125.5 ms (124.7 ms; 115.8 ms–131.8 ms) | 0.12 s (0.02 s) | 7.94 (7.93; 7.85–7.99) |
| ugly-sodaDrinker | PM (baseline) | 1 | Completed (8/8) | 17.3 ms (17.8 ms; 16.3 ms–22.8 ms) | <0.01 s (0.01 s) | 6.85 (6.86; 6.80–6.91) |
| ugly-sodaDrinker | WARMR (native) | 2 | Completed (8/8) | 132.2 ms (132.8 ms; 126.7 ms–141.1 ms) | 0.13 s (0.01 s) | 8.00 (8.00; 7.88–8.10) |
| ugly-sodaDrinker | PM (baseline) | 2 | Completed (8/8) | 69.2 ms (68.8 ms; 63.6 ms–72.6 ms) | 0.06 s (0.01 s) | 7.55 (7.52; 7.39–7.60) |
| ugly-sodaDrinker | WARMR (native) | 3 | Completed (8/8) | 133.7 ms (137.4 ms; 124.2 ms–174.1 ms) | 0.12 s (0.02 s) | 7.94 (7.96; 7.86–8.09) |
| ugly-sodaDrinker | PM (baseline) | 3 | Completed (8/8) | 154.9 ms (157.6 ms; 146.2 ms–179.2 ms) | 0.14 s (0.03 s) | 7.92 (7.93; 7.85–8.02) |
| ugly-sodaDrinker | WARMR (native) | 4 | Completed (8/8) | 135.8 ms (148.0 ms; 129.1 ms–197.3 ms) | 0.13 s (0.06 s) | 7.99 (7.97; 7.86–8.02) |
| ugly-sodaDrinker | PM (baseline) | 4 | Completed (8/8) | 216.3 ms (222.8 ms; 205.6 ms–271.1 ms) | 0.20 s (0.06 s) | 8.29 (8.26; 8.07–8.39) |
| Small | WARMR (native) | 1 | Completed (8/8) | 135.0 ms (137.3 ms; 129.2 ms–152.8 ms) | 0.13 s (0.01 s) | 7.95 (7.94; 7.82–8.02) |
| Small | PM (baseline) | 1 | Completed (8/8) | 12.2 ms (12.8 ms; 11.9 ms–14.3 ms) | <0.01 s (0.00 s) | 6.78 (6.79; 6.64–7.04) |
| Small | PM (aligned) | 1 | Completed (8/8) | 30.6 ms (31.9 ms; 28.5 ms–41.5 ms) | 0.02 s (0.01 s) | 6.97 (6.98; 6.90–7.06) |
| Small | WARMR (native) | 2 | Completed (8/8) | 126.4 ms (127.8 ms; 123.6 ms–134.1 ms) | 0.13 s (0.01 s) | 7.91 (7.92; 7.85–7.99) |
| Small | PM (baseline) | 2 | Completed (8/8) | 13.8 ms (13.7 ms; 12.3 ms–15.2 ms) | <0.01 s (0.00 s) | 6.80 (6.83; 6.67–7.03) |
| Small | PM (aligned) | 2 | Completed (8/8) | 530.4 ms (535.2 ms; 509.1 ms–574.5 ms) | 0.52 s (0.05 s) | 9.98 (10.00; 9.92–10.11) |
| Small | WARMR (native) | 3 | Completed (8/8) | 129.2 ms (132.1 ms; 125.5 ms–151.3 ms) | 0.13 s (0.02 s) | 7.93 (7.93; 7.85–7.99) |
| Small | PM (baseline) | 3 | Completed (8/8) | 13.6 ms (13.1 ms; 12.1 ms–13.9 ms) | <0.01 s (0.00 s) | 6.83 (6.85; 6.72–6.97) |
| Small | PM (aligned) | 3 | Completed (8/8) | 2.13 s (2.16 s; 2.04 s–2.45 s) | 2.11 s (0.24 s) | 18.10 (18.11; 18.02–18.29) |
| Small | WARMR (native) | 4 | Completed (8/8) | 128.0 ms (127.5 ms; 120.9 ms–132.9 ms) | 0.12 s (0.01 s) | 7.97 (7.98; 7.87–8.10) |
| Small | PM (baseline) | 4 | Completed (8/8) | 12.3 ms (13.0 ms; 11.7 ms–16.6 ms) | <0.01 s (0.00 s) | 6.86 (6.84; 6.73–6.94) |
| Small | PM (aligned) | 4 | Completed (8/8) | 3.32 s (3.44 s; 2.96 s–4.38 s) | 3.19 s (0.70 s) | 21.79 (21.76; 21.62–21.85) |
| Medium | WARMR (native) | 1 | Completed (8/8) | 168.0 ms (174.2 ms; 159.0 ms–209.9 ms) | 0.17 s (0.02 s) | 7.99 (7.97; 7.86–8.08) |
| Medium | PM (baseline) | 1 | Completed (8/8) | 15.6 ms (15.8 ms; 14.6 ms–16.8 ms) | <0.01 s (0.01 s) | 7.01 (7.01; 6.89–7.11) |
| Medium | PM (aligned) | 1 | Completed (8/8) | 47.5 ms (49.6 ms; 45.7 ms–59.2 ms) | 0.04 s (0.01 s) | 7.16 (7.11; 6.98–7.20) |
| Medium | WARMR (native) | 2 | Completed (8/8) | 191.6 ms (191.6 ms; 186.9 ms–197.1 ms) | 0.19 s (0.01 s) | 7.95 (7.95; 7.85–8.10) |
| Medium | PM (baseline) | 2 | Completed (8/8) | 212.4 ms (213.2 ms; 210.2 ms–218.7 ms) | 0.20 s (0.01 s) | 7.36 (7.37; 7.29–7.45) |
| Medium | PM (aligned) | 2 | Completed (8/8) | 1.83 s (1.86 s; 1.75 s–2.09 s) | 1.82 s (0.34 s) | 17.37 (17.38; 17.26–17.53) |
| Medium | WARMR (native) | 3 | Completed (8/8) | 315.8 ms (315.1 ms; 284.2 ms–359.2 ms) | 0.30 s (0.06 s) | 8.00 (7.99; 7.88–8.12) |
| Medium | PM (baseline) | 3 | Completed (8/8) | 6.98 s (7.00 s; 6.65 s–7.33 s) | 6.95 s (0.71 s) | 9.26 (9.28; 9.03–9.52) |
| Medium | PM (aligned) | 3 | Completed (8/8) | 44.76 s (44.85 s; 44.38 s–45.73 s) | 44.56 s (1.18 s) | 114.03 (114.06; 113.72–114.34) |
| Medium | WARMR (native) | 4 | Completed (8/8) | 763.0 ms (784.1 ms; 730.5 ms–900.4 ms) | 0.77 s (0.11 s) | 7.93 (7.95; 7.86–8.09) |
| Medium | PM (baseline) | 4 | Timeout (0/8) | Timeout (>60 s limit) | — | — |
| Medium | PM (aligned) | 4 | Timeout (0/8) | Timeout (>60 s limit) | — | — |
| Large | WARMR (native) | 1 | Completed (8/8) | 376.7 ms (405.5 ms; 354.9 ms–528.6 ms) | 0.37 s (0.04 s) | 7.94 (7.95; 7.83–8.10) |
| Large | PM (baseline) | 1 | Completed (8/8) | 28.6 ms (28.5 ms; 26.1 ms–30.4 ms) | 0.01 s (0.01 s) | 7.43 (7.46; 7.35–7.66) |
| Large | PM (aligned) | 1 | Completed (8/8) | 103.0 ms (102.7 ms; 90.3 ms–115.4 ms) | 0.08 s (0.03 s) | 7.61 (7.59; 7.45–7.78) |
| Large | WARMR (native) | 2 | Completed (8/8) | 712.4 ms (754.0 ms; 696.8 ms–943.7 ms) | 0.71 s (0.09 s) | 8.00 (7.97; 7.80–8.09) |
| Large | PM (baseline) | 2 | Completed (8/8) | 2.48 s (2.46 s; 2.30 s–2.55 s) | 2.44 s (0.26 s) | 7.79 (7.80; 7.72–7.91) |
| Large | PM (aligned) | 2 | Completed (8/8) | 9.64 s (9.80 s; 9.03 s–11.07 s) | 9.57 s (1.42 s) | 48.94 (48.96; 48.88–49.15) |
| Large | WARMR (native) | 3 | Completed (8/8) | 5.31 s (5.27 s; 5.01 s–5.54 s) | 5.29 s (0.45 s) | 8.13 (8.14; 8.05–8.32) |
| Large | PM (baseline) | 3 | Timeout (0/8) | Timeout (>60 s limit) | — | — |
| Large | PM (aligned) | 3 | Timeout (0/8) | Timeout (>60 s limit) | — | — |
| Large | WARMR (native) | 4 | Timeout (0/8) | Timeout (>60 s limit) | — | — |
| Large | PM (baseline) | 4 | Timeout (0/8) | Timeout (>60 s limit) | — | — |
| Large | PM (aligned) | 4 | Timeout (0/8) | Timeout (>60 s limit) | — | — |
| Very Large | WARMR (native) | 1 | Completed (8/8) | 759.3 ms (778.1 ms; 723.7 ms–882.9 ms) | 0.77 s (0.06 s) | 9.83 (9.82; 9.67–9.97) |
| Very Large | PM (baseline) | 1 | Completed (8/8) | 46.6 ms (48.0 ms; 43.2 ms–56.5 ms) | 0.03 s (0.01 s) | 8.17 (8.16; 7.97–8.28) |
| Very Large | PM (aligned) | 1 | Completed (8/8) | 181.9 ms (192.0 ms; 178.4 ms–234.1 ms) | 0.17 s (0.04 s) | 8.16 (8.17; 8.05–8.36) |
| Very Large | WARMR (native) | 2 | Completed (8/8) | 1.47 s (1.46 s; 1.39 s–1.51 s) | 1.48 s (0.10 s) | 9.92 (9.81; 9.32–10.11) |
| Very Large | PM (baseline) | 2 | Completed (8/8) | 8.30 s (8.33 s; 8.04 s–8.72 s) | 8.28 s (0.53 s) | 8.29 (8.31; 8.19–8.52) |
| Very Large | PM (aligned) | 2 | Completed (8/8) | 31.13 s (30.91 s; 29.83 s–31.97 s) | 31.05 s (2.01 s) | 145.36 (145.39; 145.27–145.55) |
| Very Large | WARMR (native) | 3 | Completed (8/8) | 10.29 s (10.50 s; 10.07 s–11.86 s) | 10.28 s (1.19 s) | 10.36 (10.32; 10.00–10.48) |
| Very Large | PM (baseline) | 3 | Timeout (0/8) | Timeout (>60 s limit) | — | — |
| Very Large | PM (aligned) | 3 | Timeout (0/8) | Timeout (>60 s limit) | — | — |
| Very Large | WARMR (native) | 4 | Timeout (0/8) | Timeout (>60 s limit) | — | — |
| Very Large | PM (baseline) | 4 | Timeout (0/8) | Timeout (>60 s limit) | — | — |
| Very Large | PM (aligned) | 4 | Timeout (0/8) | Timeout (>60 s limit) | — | — |

## 6. Pattern Discovery Results

![Pattern Counts vs Depth](../results/plots/04_pattern_counts_vs_depth.png)

![Pattern Counts vs Dataset Size](../results/plots/04b_pattern_counts_vs_dataset_size.png)

![Jaccard vs Depth](../results/plots/05_jaccard_vs_depth.png)

![Shared vs Algorithm-Specific Patterns](../results/plots/05b_shared_vs_specific_patterns.png)

### Candidate Counts, Deduplication & Set Overlap (Exact-Depth and Cumulative Views)

Note: `WARMR Cands` and `PM Cands` report cumulative evaluated candidates across `1..d` for the corresponding run; `Uniq` reports unique canonical frequent patterns for that row's `View` (`exact_depth` = `size == d`; `cumulative` = `size <= d`). `Dups` = isomorphic duplicates removed from PM's raw output.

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
| Medium | baseline | 4 | exact_depth | 145 / 81 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Medium | baseline | 4 | cumulative | 145 / 145 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Medium | aligned | 1 | exact_depth | 28 / 28 | 28 / 28 / 28 (0) | 28 | 0 | 0 | 1.000 | SAME |
| Medium | aligned | 1 | cumulative | 28 / 28 | 28 / 28 / 28 (0) | 28 | 0 | 0 | 1.000 | SAME |
| Medium | aligned | 2 | exact_depth | 37 / 9 | 601 / 250 / 247 (3) | 9 | 0 | 238 | 0.036 | PARTIALLY SAME |
| Medium | aligned | 2 | cumulative | 37 / 37 | 601 / 278 / 275 (3) | 37 | 0 | 238 | 0.135 | PARTIALLY SAME |
| Medium | aligned | 3 | exact_depth | 64 / 27 | 8865 / 3016 / 2445 (571) | 27 | 0 | 2418 | 0.011 | PARTIALLY SAME |
| Medium | aligned | 3 | cumulative | 64 / 64 | 8865 / 3294 / 2720 (574) | 64 | 0 | 2656 | 0.024 | PARTIALLY SAME |
| Medium | aligned | 4 | exact_depth | 145 / 81 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Medium | aligned | 4 | cumulative | 145 / 145 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Large | baseline | 1 | exact_depth | 57 / 57 | 3 / 3 / 3 (0) | 3 | 54 | 0 | 0.053 | PARTIALLY SAME |
| Large | baseline | 1 | cumulative | 57 / 57 | 3 / 3 / 3 (0) | 3 | 54 | 0 | 0.053 | PARTIALLY SAME |
| Large | baseline | 2 | exact_depth | 66 / 9 | 51 / 35 / 32 (3) | 9 | 0 | 23 | 0.281 | PARTIALLY SAME |
| Large | baseline | 2 | cumulative | 66 / 66 | 51 / 38 / 35 (3) | 12 | 54 | 23 | 0.135 | PARTIALLY SAME |
| Large | baseline | 3 | exact_depth | 93 / 27 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Large | baseline | 3 | cumulative | 93 / 93 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Large | baseline | 4 | exact_depth | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |
| Large | baseline | 4 | cumulative | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |
| Large | aligned | 1 | exact_depth | 57 / 57 | 57 / 57 / 57 (0) | 57 | 0 | 0 | 1.000 | SAME |
| Large | aligned | 1 | cumulative | 57 / 57 | 57 / 57 / 57 (0) | 57 | 0 | 0 | 1.000 | SAME |
| Large | aligned | 2 | exact_depth | 66 / 9 | 2022 / 552 / 549 (3) | 9 | 0 | 540 | 0.016 | PARTIALLY SAME |
| Large | aligned | 2 | cumulative | 66 / 66 | 2022 / 609 / 606 (3) | 66 | 0 | 540 | 0.109 | PARTIALLY SAME |
| Large | aligned | 3 | exact_depth | 93 / 27 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Large | aligned | 3 | cumulative | 93 / 93 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Large | aligned | 4 | exact_depth | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |
| Large | aligned | 4 | cumulative | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |
| Very Large | baseline | 1 | exact_depth | 104 / 104 | 3 / 3 / 3 (0) | 3 | 101 | 0 | 0.029 | PARTIALLY SAME |
| Very Large | baseline | 1 | cumulative | 104 / 104 | 3 / 3 / 3 (0) | 3 | 101 | 0 | 0.029 | PARTIALLY SAME |
| Very Large | baseline | 2 | exact_depth | 113 / 9 | 51 / 30 / 27 (3) | 9 | 0 | 18 | 0.333 | PARTIALLY SAME |
| Very Large | baseline | 2 | cumulative | 113 / 113 | 51 / 33 / 30 (3) | 12 | 101 | 18 | 0.092 | PARTIALLY SAME |
| Very Large | baseline | 3 | exact_depth | 140 / 27 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Very Large | baseline | 3 | cumulative | 140 / 140 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Very Large | baseline | 4 | exact_depth | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |
| Very Large | baseline | 4 | cumulative | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |
| Very Large | aligned | 1 | exact_depth | 104 / 104 | 104 / 104 / 104 (0) | 104 | 0 | 0 | 1.000 | SAME |
| Very Large | aligned | 1 | cumulative | 104 / 104 | 104 / 104 / 104 (0) | 104 | 0 | 0 | 1.000 | SAME |
| Very Large | aligned | 2 | exact_depth | 113 / 9 | 6111 / 976 / 973 (3) | 9 | 0 | 964 | 0.009 | PARTIALLY SAME |
| Very Large | aligned | 2 | cumulative | 113 / 113 | 6111 / 1080 / 1077 (3) | 113 | 0 | 964 | 0.105 | PARTIALLY SAME |
| Very Large | aligned | 3 | exact_depth | 140 / 27 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Very Large | aligned | 3 | cumulative | 140 / 140 | — / — | — | — | — | — | NOT COMPARABLE (Completed / Timeout) |
| Very Large | aligned | 4 | exact_depth | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |
| Very Large | aligned | 4 | cumulative | — / — | — / — | — | — | — | — | NOT COMPARABLE (Timeout / Timeout) |

## 7. Pattern Discovery Gap and Explanation

### Verified Code & Data Causes

1. **Seed vs. Bias Asymmetry (`Baseline` mode, `Small`–`Very Large`):** In `Small`–`Very Large`, baseline Pattern Miner is seeded with 3 relational predicates (`Parent`, `Friend`, `WorksWith`), while WARMR's `*_bias.metta` also declares `MemberOf`, `LivesIn`, and `HasSkill` constants. In `small.metta`, only those 3 constant predicates exist (`Parent`/`Friend`/`WorksWith` were truncated), so baseline PM finds `0` patterns while WARMR finds `13` (`J = 0.000`).
2. **Hardcoded `(# attribute)` in Tested WARMR (`warmr-experiment/src/search-loop.metta`):** Rules `ref_l1_to_l2_ordered`, `ref_l2_to_l3_ordered`, `ref_l3_to_l4_ordered`, and `ref_l4_to_l5_ordered` hardcode `(allowed_body_predicate positive_example $p2 ((+ $ptype) (# attribute)))` and `(valid_constant attribute $c2)`. Thus WARMR expands constant combinations through `d=4` on `ugly-sodaDrinker` (which uses type `attribute`), but expands `0` Level-2+ constant combinations on `Small`–`Very Large` (which use `org`, `location`, and `skill`).
3. **Chain-Only Refinement in Tested WARMR vs. Connected Triplet Expansion in PM:** `search-loop.metta` refines binary `(-)` relations solely via `ref_l1_to_l2_chain`..`ref_l7_to_l8_chain` (linking `(var k)` to `(var k+1)`), whereas `conjunction-expansion-triplet.metta` pairs frequent conjuncts with base triplets across all connected slot combinations (`existing`, `fresh`, constants), yielding observed fan-out, in-branch, reverse-edge, parallel-edge, and constant-relational patterns (and 5 self-loop pairs on `Large` triggered by synthetic `(Friend person_0000 person_0000)`).
4. **PM `sort-atom`-Before-Alpha Canonicalization (`Pattern-miner-mm2/src/common-utils/utils.metta`):** Sorting literals before variable re-indexing leaves isomorphic variable orderings distinct (e.g., `47` duplicates on `Base Parent d=4`, `571` on `Medium d=3` aligned).
5. **Support Definition Difference:** WARMR counts distinct `positive_example` keys; Pattern-miner-mm2 counts complete homomorphic valuations (`count-fast`). Under `min_support > 1`, multi-edge entities can exceed `min_support` in PM valuations while remaining below `min_support` in WARMR keys (though in our tested `d=2/3` shared chains all 9/27 chains exceeded `s=5` in both).

| Comparison (`dataset / mode / depth`) | Exact-Depth (W / PM / Shared / J) | Cumulative (W / PM / Shared / J) | Likely Cause | Verified Code & Data Explanation |
|---|---|---|---|---|
| `base_parent__baseline__d2_s1` | 1 / 3 / 1 / 0.333 | 2 / 4 / 2 / 0.500 | `warmr_chain_only_vs_pm_branching` | Tested WARMR (+ person)(- person) refinement generates directed chains only; PM expands connected slot pairings (observed fan-out, in-branch, reverse, and isomorphic duplicates). |
| `base_parent__baseline__d3_s1` | 0 / 6 / 0 / 0.000 | 2 / 10 / 2 / 0.200 | `warmr_chain_only_vs_pm_branching` | Tested WARMR (+ person)(- person) refinement generates directed chains only; PM expands connected slot pairings (observed fan-out, in-branch, reverse, and isomorphic duplicates). |
| `base_parent__baseline__d4_s1` | 0 / 19 / 0 / 0.000 | 2 / 29 / 2 / 0.069 | `warmr_chain_only_vs_pm_branching` | Tested WARMR (+ person)(- person) refinement generates directed chains only; PM expands connected slot pairings (observed fan-out, in-branch, reverse, and isomorphic duplicates). |
| `small__baseline__d1_s2` | 13 / 0 / 0 / 0.000 | 13 / 0 / 0 / 0.000 | `seed_vs_bias_asymmetry` | Baseline PM uses (Parent, Friend, WorksWith) seeds which have 0 facts in small.metta; WARMR bias searches HasSkill/LivesIn/MemberOf (13 patterns). |
| `small__baseline__d2_s2` | 0 / 0 / 0 / undefined | 13 / 0 / 0 / 0.000 | `seed_vs_bias_asymmetry` | Baseline PM uses (Parent, Friend, WorksWith) seeds which have 0 facts in small.metta; WARMR bias searches HasSkill/LivesIn/MemberOf (13 patterns). |
| `small__baseline__d3_s2` | 0 / 0 / 0 / undefined | 13 / 0 / 0 / 0.000 | `seed_vs_bias_asymmetry` | Baseline PM uses (Parent, Friend, WorksWith) seeds which have 0 facts in small.metta; WARMR bias searches HasSkill/LivesIn/MemberOf (13 patterns). |
| `small__baseline__d4_s2` | 0 / 0 / 0 / undefined | 13 / 0 / 0 / 0.000 | `seed_vs_bias_asymmetry` | Baseline PM uses (Parent, Friend, WorksWith) seeds which have 0 facts in small.metta; WARMR bias searches HasSkill/LivesIn/MemberOf (13 patterns). |
| `small__aligned__d2_s2` | 0 / 37 / 0 / 0.000 | 13 / 50 / 13 / 0.260 | `warmr_hardcoded_attribute_type` | WARMR search-loop.metta hardcodes `(# attribute)` in ref_l1_to_l2_ordered/l2_to_l3/l3_to_l4, so WARMR expands 0 Level-2+ constant patterns on org/location/skill biases, while PM expands multi-attribute conjunctions. |
| `small__aligned__d3_s2` | 0 / 18 / 0 / 0.000 | 13 / 68 / 13 / 0.191 | `warmr_hardcoded_attribute_type` | WARMR search-loop.metta hardcodes `(# attribute)` in ref_l1_to_l2_ordered/l2_to_l3/l3_to_l4, so WARMR expands 0 Level-2+ constant patterns on org/location/skill biases, while PM expands multi-attribute conjunctions. |
| `small__aligned__d4_s2` | 0 / 3 / 0 / 0.000 | 13 / 71 / 13 / 0.183 | `warmr_hardcoded_attribute_type` | WARMR search-loop.metta hardcodes `(# attribute)` in ref_l1_to_l2_ordered/l2_to_l3/l3_to_l4, so WARMR expands 0 Level-2+ constant patterns on org/location/skill biases, while PM expands multi-attribute conjunctions. |
| `medium__baseline__d1_s5` | 28 / 3 / 3 / 0.107 | 28 / 3 / 3 / 0.107 | `seed_vs_bias_asymmetry` | Baseline PM uses only 3 relational seeds while WARMR searches all 6 predicates + constants (25 constant patterns omitted by baseline PM). |
| `medium__baseline__d2_s5` | 9 / 23 / 9 / 0.391 | 37 / 26 / 12 / 0.235 | `warmr_chain_only_vs_pm_branching; seed_vs_bias_asymmetry; pm_sort_before_alpha_duplicate` | Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. Baseline PM also omits 25 level-1 constant patterns declared in WARMR bias. PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `medium__baseline__d3_s5` | 27 / 184 / 27 / 0.147 | 64 / 210 / 39 / 0.166 | `warmr_chain_only_vs_pm_branching; seed_vs_bias_asymmetry; pm_sort_before_alpha_duplicate` | Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. Baseline PM also omits 25 level-1 constant patterns declared in WARMR bias. PM emitted 132 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `medium__baseline__d4_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `medium__aligned__d2_s5` | 9 / 247 / 9 / 0.036 | 37 / 275 / 37 / 0.135 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered/l2_to_l3_ordered, so it expands 0 org/location/skill constant pairs at depth>=2, whereas aligned PM expands both relational and constant conjunctions. Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `medium__aligned__d3_s5` | 27 / 2445 / 27 / 0.011 | 64 / 2720 / 64 / 0.024 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered/l2_to_l3_ordered, so it expands 0 org/location/skill constant pairs at depth>=2, whereas aligned PM expands both relational and constant conjunctions. Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. PM emitted 574 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `medium__aligned__d4_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `large__baseline__d1_s5` | 57 / 3 / 3 / 0.053 | 57 / 3 / 3 / 0.053 | `seed_vs_bias_asymmetry` | Baseline PM uses only 3 relational seeds while WARMR searches all 6 predicates + constants (54 constant patterns omitted by baseline PM). |
| `large__baseline__d2_s5` | 9 / 32 / 9 / 0.281 | 66 / 35 / 12 / 0.135 | `warmr_chain_only_vs_pm_branching; seed_vs_bias_asymmetry; pm_sort_before_alpha_duplicate` | Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. Also includes 5 self-loop pairs triggered by synthetic (Friend person_0000 person_0000) in large.metta. Baseline PM also omits 54 level-1 constant patterns declared in WARMR bias. PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `large__baseline__d3_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `large__baseline__d4_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Timeout, PM=Timeout. |
| `large__aligned__d2_s5` | 9 / 549 / 9 / 0.016 | 66 / 606 / 66 / 0.109 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered/l2_to_l3_ordered, so it expands 0 org/location/skill constant pairs at depth>=2, whereas aligned PM expands both relational and constant conjunctions. Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. Also includes 5 self-loop pairs triggered by synthetic (Friend person_0000 person_0000) in large.metta. PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `large__aligned__d3_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `large__aligned__d4_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Timeout, PM=Timeout. |
| `very_large__baseline__d1_s5` | 104 / 3 / 3 / 0.029 | 104 / 3 / 3 / 0.029 | `seed_vs_bias_asymmetry` | Baseline PM uses only 3 relational seeds while WARMR searches all 6 predicates + constants (101 constant patterns omitted by baseline PM). |
| `very_large__baseline__d2_s5` | 9 / 27 / 9 / 0.333 | 113 / 30 / 12 / 0.092 | `warmr_chain_only_vs_pm_branching; seed_vs_bias_asymmetry; pm_sort_before_alpha_duplicate` | Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. Baseline PM also omits 101 level-1 constant patterns declared in WARMR bias. PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `very_large__baseline__d3_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `very_large__baseline__d4_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Timeout, PM=Timeout. |
| `very_large__aligned__d2_s5` | 9 / 973 / 9 / 0.009 | 113 / 1077 / 113 / 0.105 | `warmr_hardcoded_attribute_type; warmr_chain_only_vs_pm_branching; pm_sort_before_alpha_duplicate` | WARMR search-loop.metta hardcodes (# attribute) in ref_l1_to_l2_ordered/l2_to_l3_ordered, so it expands 0 org/location/skill constant pairs at depth>=2, whereas aligned PM expands both relational and constant conjunctions. Tested WARMR binary-relation refinement emits directed chains only; PM expands connected slot pairings including observed fan-out, in-branch, reverse-edge, and parallel-edge structures. PM emitted 3 isomorphic duplicate(s) due to sorting before alpha-normalization. |
| `very_large__aligned__d3_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Completed, PM=Timeout. |
| `very_large__aligned__d4_s5` | Not comparable | Not comparable | `execution_limit_or_timeout` | Incomplete pair: WARMR=Timeout, PM=Timeout. |

### Independent Support Validation & Controlled Expressiveness Scope

- **Independent Support Validation Scope:** Across the `52` completed configurations, `validate_patterns.py` checked all `6538` emitted pattern instances (`0` invalid patterns, `0` support mismatches). Each miner's reported support was validated strictly against **its own semantics** (`WARMR` distinct keys on `stripped_raw_body`; `PM` complete homomorphic valuations on `canonical_body`). Passing validation confirms internal accuracy under each miner's definition, not equivalence between key counts and valuation counts.
- **SWI-Prolog Oracle (`Base Parent`):** `warmr_family_experiment.pl` independently confirms `3` complete substitutions `[[abel,hana,sami], [abel,hana,lidiya], [bereket,sara,noah]]` (PM support = `3`) projecting to `2` distinct keys `[abel, bereket]` (WARMR support = `2/7`).
- **Integrated Mode (`frequent-pattern-miner.metta`):** In controlled depth-1 tests, integrated mode discovers `36` patterns on `Small` (`13` matching WARMR + `3` generic predicates + `20` person-constant patterns, `J = 0.361`) and `40` patterns on `Medium` (`28` matching WARMR + `12` extra, `J = 0.700`).
- **8-Category Expressiveness Boundaries (`results/unified-benchmark/expressiveness_and_oracles/`):** WARMR supports unary, binary, 3-ary (`transfer`), and 4-ary (`audit_log`) predicates, whereas `conjunction-expansion-triplet.metta` expands only binary triplets (`0` patterns at `d=2` for 3/4-ary). Conversely, WARMR's tested CLI lacks rules for slot-1 constants (`parent(abel, Y)`), repeated variables (`parent(X, X)`), reverse cycles (`parent(X,Y), parent(Y,X)`), and variable fan-out (`parent(X,Y), parent(X,Z)`).

## 8. Baseline Versus Aligned Results

- **Baseline Mode:** WARMR runs under its full `*_bias.metta`; Pattern-miner-mm2 runs with native/minimal seeds (3 relational seeds on `Small`–`Very Large`). At `d=1`, this causes seed-mismatch gaps (`J = 0.000` on `Small`, `0.107` on `Medium`, `0.053` on `Large`, `0.029` on `Very Large`).
- **Aligned Mode:** Pattern-miner-mm2 receives all relational + `type_constant` seeds from WARMR's `*_bias.metta` (`17` on `Small`, `28` on `Medium`, `57` on `Large`, `104` on `Very Large`). At `d=1`, aligned mode achieves exact canonical parity (`J = 1.000`) on all four synthetic datasets. At `d >= 2`, aligned mode isolates true algorithmic differences: PM expands constant-constant and constant-relational combinations (`37` on `Small d=2`, `247` on `Medium d=2`, `2,445` on `Medium d=3`, `549` on `Large d=2`, `973` on `Very Large d=2`), whereas WARMR expands `0` constant pairs on `org`/`location`/`skill` biases due to the hardcoded `(# attribute)` rule in `search-loop.metta`.
- **Redundant Aligned Configurations:** On `Base Parent` and `ugly-sodaDrinker`, PM baseline seeds already equal WARMR's full bias, so aligned runs are marked `Not applicable`.

## 9. Exact Output Examples

### Base Parent (5 facts), Depth 2 — Shared chain; WARMR=2 keys vs PM=3 valuations (PM also emits 1 isomorphic duplicate)

- **WARMR (`base_parent__warmr__baseline__d2_s1`):**
  - Raw: `(warmr_pattern (id (cand_l2_chain parent parent)) (length 2) (body ((parent (var 0) (var 1)) (parent (var 1) (var 2)))) (absolute_support 2) (relative_support 2 7) (classification frequent) (dataset base_parent__warmr__baseline__d2_s1) (min_support 1))`
  - Normalized: `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` | Support: `2` keys (rel `[2, 7]`) | Independent check valid: `True`
- **Pattern-miner-mm2 (`base_parent__pm__baseline__d2_s1`):**
  - Raw: `(expanded-conjunct 2 ((parent (var 0) (var 1)) (parent (var 1) (var 2))) 3)`
  - Normalized: `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` | Support: `3` valuations | Independent check valid: `True`

### Base Parent (5 facts), Depth 2 — PM-only fan-out (7 homomorphic valuations: hana 2^2=4 + abel 1 + bereket 1 + sara 1)

- **WARMR (`base_parent__warmr__baseline__d2_s1`):** Not emitted (not generated by tested chain-oriented refinement).
- **Pattern-miner-mm2 (`base_parent__pm__baseline__d2_s1`):**
  - Raw: `(expanded-conjunct 2 ((parent (var 0) (var 1)) (parent (var 0) (var 2))) 7)`
  - Normalized: `((parent (var 0) (var 1)) (parent (var 0) (var 2)))` | Support: `7` valuations | Independent check valid: `True`

### ugly-sodaDrinker (60 facts), Depth 4 — Shared size-4 pattern (5 keys = 5 valuations; exact match J=1.000 across d=1..4)

- **WARMR (`ugly_sodaDrinker__warmr__baseline__d4_s2`):**
  - Raw: `(warmr_pattern (id (cand_l4 human man ugly sodaDrinker)) (length 4) (body ((Inheritance (var 0) (const human)) (Inheritance (var 0) (const man)) (Inheritance (var 0) (const ugly)) (Inheritance (var 0) (const sodaDrinker)))) (absolute_support 5) (relative_support 5 20) (classification frequent) (dataset ugly_sodaDrinker__warmr__baseline__d4_s2) (min_support 2))`
  - Normalized: `((Inheritance (var 0) human) (Inheritance (var 0) man) (Inheritance (var 0) sodaDrinker) (Inheritance (var 0) ugly))` | Support: `5` keys (rel `[5, 20]`) | Independent check valid: `True`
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

### Very Large (10,000 facts), Depth 2 — PM-only high-degree hub star (158,924 valuations)

- **WARMR (`very_large__warmr__baseline__d2_s5`):** Not emitted (not generated by tested chain-oriented refinement).
- **Pattern-miner-mm2 (`very_large__pm__baseline__d2_s5`):**
  - Raw: `(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Friend (var 0) (var 2))) 158924)`
  - Normalized: `((Friend (var 0) (var 1)) (Friend (var 0) (var 2)))` | Support: `158924` valuations | Independent check valid: `True`

## 10. Conclusions

All conclusions below are specific to the tested hardware (`AMD A12-9720P`, `6.2 GiB RAM`), MORK binary (`e33e50905266...`), repository commits (`warmr-experiment` `2a59963`, `Pattern-miner-mm2` `153afda`), datasets, support thresholds, depths `1–4`, and `60 s` per-run timeout:

1. **Performance & Timeout Boundaries:** Under these tested conditions, Pattern-miner-mm2 completed `d=1` faster than WARMR on all 6 datasets (`11.7–181.9 ms` vs `116.7–759.3 ms`). At `d >= 2` on `ugly-sodaDrinker`, PM was faster at `d=2` (`69.2 ms` vs `132.2 ms`) while WARMR was faster at `d=3..4` (`133.7–135.8 ms` vs `154.9–216.3 ms`). On dense synthetic graphs (`Medium`–`Very Large`), WARMR completed several deeper configurations that Pattern-miner-mm2 did not complete within the 60-second limit (`Medium d=4` in `763.0 ms`, `Large d=3` in `5.31 s`, `Very Large d=3` in `10.29 s`), while both timed out (>60 s) at `Large d=4` and `Very Large d=4`. A timeout reflects the 60 s budget on that tested workload, not impossibility under longer limits or altered pruning/indexing.
2. **Peak Memory:** WARMR maintained low, near-flat per-run peak RSS (`7.91–10.36 MiB` median) across all 22 of its completed configurations due to key-witness cleanup. Pattern-miner-mm2's per-run peak RSS grew with `support-cache` and candidate pool size on aligned deeper runs (`114.03 MiB` median on `Medium d=3` aligned; `145.36 MiB` median on `Very Large d=2` aligned).
3. **Pattern Overlap & Discovery Behavior:** Under aligned depth-1 conditions (`Small`–`Very Large`) and across all 4 depths on `ugly-sodaDrinker`, both miners produced exact canonical pattern agreement (`J = 1.000`). On relational graphs at `d >= 2`, Jaccard similarity drops (`0.009–0.391` exact-depth) because WARMR's tested refinement rules generate only directed linear chains (and fail to expand `org`/`location`/`skill` constant pairs), whereas Pattern-miner-mm2 expands connected binary-triplet structures (fan-out, in-branch, reverse, parallel, and constant-relational combinations) and emits isomorphic duplicates from pre-alpha sorting.
4. **Support Semantics:** Key-projected support (WARMR) and homomorphic valuation support (Pattern-miner-mm2) measure distinct mathematical quantities and must never be compared numerically without accounting for multiplicity.

## 11. Reproducibility

- **Configuration & Datasets:** [`scripts/benchmark_config.py`](../scripts/benchmark_config.py), [`datasets/manifest.json`](../datasets/manifest.json), and `datasets/`.
- **Commands:**
  ```bash
  # 1. Run unified 8-repetition suite (or pass --datasets ... for batches)
  python3 scripts/run_benchmark_suite.py --reps 8 --timeout 60
  # 2. Run independent validation, comparisons & discovery-gap analysis
  python3 scripts/analyze_and_report.py
  # 3. Run controlled oracle & 8-category expressiveness checks
  python3 scripts/run_controlled_and_expressiveness.py
  # 4. Regenerate all 9 charts & diagram and all documentation
  MPLCONFIGDIR=/tmp/mpl python3 scripts/generate_benchmark_plots.py
  python3 scripts/generate_docs.py
  ```
- **Output Locations:** `results/unified-benchmark/raw_runs/` (per-run JSON/stdout/stderr), `summary.csv` & `summary.json`, `comparison_summary.csv` & `pattern_comparisons/`, `validation_report.json`, `discovery_gap_explanations.json`, `results/plots/`, and `docs/BENCHMARK_REPORT.md`.

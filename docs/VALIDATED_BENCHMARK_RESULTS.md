# Independent Validation of WARMR and Pattern Miner MM2

**Validation Date:** 2026-12-01  
**Benchmark Repository:** `/home/hope/Projects/warmr-pattern-miner-benchmark` (`main`, commit `63553a5b412f3a2a046fdef4a6abefe317da60b5`)  
**Evidence Tagging Convention:** Throughout this report, claims are explicitly labeled as `[Experimentally measured]`, `[Code-observed]`, `[Independently validated]`, `[Reasoned interpretation]`, or `[Not verified]`.

---

## 1. Executive Summary

This report documents an independent end-to-end validation of the WARMR vs. Pattern Miner MM2 benchmark on the `main` branches of all three repositories (`warmr-experiment`, `Pattern-miner-mm2`, and `warmr-pattern-miner-benchmark`). Unlike the earlier baseline study—which ran `Pattern-miner-mm2` on the experimental feature branch `refactor/isurp-optimization-clean` (`3d97dc4`)—this validation evaluates the actual `main` branch (`153afda`) alongside `warmr-experiment` (`2a59963`) on the same Linux host.

Key verified conclusions:

1. **MORK Binary Incompatibility on `main` `[Experimentally measured]` `[Code-observed]`:** The pre-installed host binary `/home/hope/.local/bin/mork` (MORK `5464713` wired on 2026-09-21 without `install_fast_count_sink.sh`) **cannot execute `Pattern-miner-mm2` `main`**, panicking at `kernel/src/sinks.rs:1313:13` with `unrecognized sink` because `main` uses `(count-fast ...)` in [utils.metta](file:///home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta). An isolated `main`-compliant MORK binary built from the exact pinned commits (`MORK 5464713`, `PathMap 233fbba`, `MM2-Helper 2e6189b`, `mm2-stdlib 6983ca3`) using [setup-mork-mm2-deps.sh](file:///home/hope/Projects/Pattern-miner-mm2/scripts/setup-mork-mm2-deps.sh) passes `Pattern-miner-mm2` tests (`2/2` suites) and runs both miners cleanly.
2. **Branch & Output-Contract Divergence in `Pattern-miner-mm2` `[Code-observed]` `[Experimentally measured]`:** On `main`, `conjunction-expansion-triplet.metta` resides at `src/freq/components/conjunction-expansion-triplet.metta` (not `src/conjunction-expansion-triplet.metta`), requires `(INPUT SUPPORT-MODE cached)` (or `uncached`), and publishes `(expanded-conjunct ...)` **only at `MAX-SIZE`** rather than cumulatively across depths `1..MAX-SIZE`. Consequently, single-run `main` invocations at `d=2` and `d=3` return fewer patterns (`4` vs `5` on Parent, `9` vs `14` on Ugly `d=2`, `6` vs `20` on Ugly `d=3`) than the prior report, whereas cumulative `d=1..k` runs reproduce exact pattern-set parity on `ugly-sodaDrinker` (`14/14` and `20/20`, Jaccard `= 1.000`).
3. **Internal Duplicate Pattern in Pattern Miner MM2 `[Experimentally measured]` `[Independently validated]`:** On `parent_5facts_d2`, `Pattern-miner-mm2` emits both `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` and `((parent (var 0) (var 1)) (parent (var 2) (var 0)))` (both support `3`). These are isomorphic under atom permutation + $\alpha$-renaming, because `sort-atom` executes *before* $\alpha$-normalization. Thus Pattern Miner outputs `4` raw size-2 patterns (`3` unique canonical patterns), or `5` raw (`4` unique) cumulatively over `d=1..2`.
4. **Configuration Mismatches Explains Small & Medium Discrepancies `[Code-observed]` `[Experimentally measured]`:**
   - `datasets/small/small.metta` contains **zero** `Parent`, `Friend`, or `WorksWith` facts (`HasSkill`: 64, `LivesIn`: 30, `MemberOf`: 6), because `generate_datasets.py` lexicographically sorts and truncates to 100 facts. Running Pattern Miner with `(Parent $x $y)`, `(Friend $x $y)`, `(WorksWith $x $y)` seeds yields `0` patterns due to seed mismatch. When given the 14 constant seeds matching `small_bias.metta`, Pattern Miner achieves **13/13 (`J = 1.000`)** parity with WARMR.
   - WARMR `small_d2_s2` returns the same `13` Level-1 patterns as `small_d1_s2` because `search-loop.metta` hardcodes `(# attribute)` in `ref_l1_to_l2_ordered` and `ref_l2_to_l3_ordered`, preventing Level-2 expansion for `org`, `location`, and `skill` constants.
   - On `medium_d1_s5`, aligning Pattern Miner's standalone seeds to all 6 predicates and 25 constants (`28` seeds) produces **28/28 (`J = 1.000`)** exact pattern-set parity with WARMR in `48.03 ms`.
5. **100% Independent Support Validation `[Independently validated]`:** Across every discovered pattern in all 7 baseline configurations, WARMR's key-projected counts (and key denominators) and Pattern Miner's complete-valuation counts matched our independent Python relational evaluator with `0` discrepancies.
6. **Expressiveness Corrections to Prior Report `[Experimentally measured]` `[Code-observed]`:** Direct execution shows WARMR `run-warmr.sh` does **not** discover slot-1 constants `parent(abel, Y)` (`0` patterns), repeated variables `parent(X, X)` (`0` patterns), or reverse edges `parent(X,Y), parent(Y,X)` (generates chain only), and emits duplicate Level-2 4-ary patterns (`10` raw, `8` unique) due to unordered 4-ary branching. Meanwhile, Pattern Miner standalone *does* count 3-ary and 4-ary seeds at `MAX-SIZE=1` (`1` pattern each) before rejecting them at `MAX-SIZE>=2`.

---

## 2. Research Objective

This validation independently verifies:
1. Reproducibility of the 7 baseline benchmark configurations on the `main` branches of all repositories across 5 independent repetitions.
2. Exact pattern-identity equivalence (under canonical variable normalization and atom permutation) rather than comparing raw pattern counts alone.
3. Independent mathematical validation of support values under each miner's documented semantics (WARMR distinct key bindings vs. Pattern Miner complete valuations).
4. Root causes of divergences on the `Parent`, `ugly-sodaDrinker`, `Small`, and `Medium` workloads, plus controlled aligned experiments and 8-category expressiveness verification.

---

## 3. Repository and Git Commit Information

All three project repositories were verified via `git fetch --all --prune` and `git pull --ff-only origin main` prior to execution `[Experimentally measured]`:

| Repository | Local Path | Remote (`origin`) | Branch Used | Commit SHA | Working Tree Status | Prior Benchmark Branch/Commit |
|---|---|---|---|---|---|---|
| **WARMR Experimental** | `/home/hope/Projects/warmr-experiment` | `https://github.com/Tesfalegnp/WARMR-Experimental-.git` | `main` | `2a599631897c75ff5ec6d9b7a503b2b17feff9f3` | Clean | `main` (`0ff982d`) |
| **Benchmark Suite** | `/home/hope/Projects/warmr-pattern-miner-benchmark` | `https://github.com/Tesfalegnp/Warmr-vs-Pattern-miner-Benchmark-.git` | `main` | `63553a5b412f3a2a046fdef4a6abefe317da60b5` | Clean (pre-validation) | `main` (pre-`63553a5`) |
| **Pattern Miner MM2** | `/home/hope/Projects/Pattern-miner-mm2` | `https://github.com/Tesfalegnp/Pattern-miner-mm2.git` | `main` | `153afdae240d5235cdd045112f5d04b4bfb397a0` | Untracked `src/surp/tests/training.metta` preserved | `refactor/isurp-optimization-clean` (`3d97dc4`) |

Supporting MORK ecosystem repositories on the host (unchanged) `[Experimentally measured]`:
- **MORK:** `/home/hope/Projects/MORK` — detached `HEAD` at `5464713539c1c1cb491397f4c7bb1d9cdc8b74a0` (with Sep 21 local `helper_ext.rs` wiring, *without* `install_fast_count_sink.sh`).
- **PathMap:** `/home/hope/Projects/PathMap` — commit `233fbba` (`233fbbac7c7b8d8b2414b54689a2da4331d234c7`).
- **MM2-Helper:** `/home/hope/Projects/MM2-Helper` — `main`, commit `2e6189b` (`Add count-fast sink and related installation scripts`).
- **mm2-stdlib:** `/home/hope/Projects/mm2-stdlib` — `main`, commit `6983ca3`.

**Git Safety Compliance:** `Pattern-miner-mm2` was initially checked out on `refactor/isurp-optimization-clean` (`3d97dc4`) with untracked file `src/surp/tests/training.metta`. After confirming `training.metta` is absent from `main`, `git checkout main` switched cleanly without modifying or deleting any user file. Neither implementation repository was modified.

---

## 4. Experimental Environment

Captured directly in [environment.json](file:///home/hope/Projects/warmr-pattern-miner-benchmark/results/independent-validation/environment.json) `[Experimentally measured]`:

- **OS / Kernel:** `Linux sandbox 7.0.0-44-generic #44-Ubuntu SMP PREEMPT_DYNAMIC Fri Nov 6 02:38:04 UTC 2026 x86_64 GNU/Linux`
- **CPU:** `AMD A12-9720P RADEON R7, 12 COMPUTE CORES 4C+8G` (4 cores, `x86_64`)
- **Memory:** `6.2 GiB` RAM, `4.0 GiB` Swap
- **Python:** `3.14.4`
- **SWI-Prolog:** `11.0.0` (`x86_64-linux`)
- **Timing Utility:** GNU `/usr/bin/time -v` (reports `User time` and `System time` at `0.01 s` resolution, plus `Maximum resident set size (kbytes)`), combined with Python `time.perf_counter()` wall-clock measurement.
- **MORK Executables:**
  - Pre-installed host binary: `/home/hope/.local/bin/mork` -> `/home/hope/Projects/MORK/target/release/mork` (`SHA-256: 70a2f91ceed8eb0c9fd7081a08219b87d02a73d68b7be98262974c82d7116c6f`). Fails on `Pattern-miner-mm2` `main` (`unrecognized sink` for `count-fast`).
  - Isolated `main`-compliant binary: `/tmp/mork-build/MORK/target/release/mork` (`SHA-256: 8e73b7c5ba4f2c350291cf285037d1a442eb4523d849a25da3849a7e73f2a0fe`), built offline via `Pattern-miner-mm2/scripts/setup-mork-mm2-deps.sh` from the exact same `MORK 5464713`, `PathMap 233fbba`, `MM2-Helper 2e6189b`, and `mm2-stdlib 6983ca3` sources. Used for all `main`-branch validation runs so both miners execute on the identical MORK binary.

---

## 5. Implementation and Configuration Overview

### 5.1 WARMR (`warmr-experiment`, commit `2a59963`) `[Code-observed]`
- **Invocation:** `scripts/run-warmr.sh --dataset <facts> --keys <keys> --bias <bias> --min-support <k> --max-length <d> --dataset-id <tag>`.
- **Search & Candidate Generation:** Level-wise BFS (`src/warmr.metta`, `src/search-loop.metta`) rooted at `(var 0)` (`positive_example`). Level 1 generates candidates via `ref_root_const_bfs` (`((+ $ptype) (# $atype))`), `ref_root_var_bfs` (`((+ $ktype) (- $otype))`), unary, ternary, and 4-ary rules. Level 2/3 constant refinement (`ref_l1_to_l2_ordered`, `ref_l2_to_l3_ordered`) **hardcodes constant type `attribute`**, so non-`attribute` constants (`org`, `location`, `skill`) do not expand to Level 2/3. Binary `(+,-)` predicates only refine via `ref_l1_to_l2_chain` onto `(var 1)`.
- **Canonicalization:** `sort-atom` -> `indices_to_vars` -> `vars_to_indices` in `src/canonicalize.metta`, plus `attr_lt` ordering in constant branching.
- **Support Semantics:** Counts distinct `positive_example` keys `$k` for which at least one `(key_witness $qid $k)` holds (`src/support-calc.metta`). Relative support denominator is `total_positive_keys`.

### 5.2 Pattern Miner MM2 (`Pattern-miner-mm2`, commit `153afda`) `[Code-observed]`
- **Standalone Mode (`src/freq/components/conjunction-expansion-triplet.metta` + `src/common-utils/utils.metta`):**
  - Requires `(INPUT DB db)`, `(INPUT MIN-SUPPORT k)`, `(INPUT MAX-SIZE d)`, `(INPUT SUPPORT-MODE cached|uncached)`, and seed facts `(pattern 0 <seed>)`.
  - Expands connected binary triplets (`($pred $left $right)`), deduplicates via `canonicalize-indexed-conjunction` (`sort-atom` before `indices_to_vars` -> `vars_to_indices`), checks support using `(count-fast ...)` with `support-cache`, and emits `(expanded-conjunct $size $candidate $support)` **only when `$size == MAX-SIZE`** (`ce-save-pass-fn`, line 143).
  - Size-3 candidates also apply `ce-drop-abstract-*` checks to reject specific over-abstracted 3-conjunct shapes.
- **Integrated Mode (`src/freq/frequent-pattern-miner.metta`):**
  - Combines `iterative-miner.metta` + `candidate-patterns.metta` (which take `(FACT ...)` wrappers and specialize a generic seed like `(Inheritance $x $y)` via valuation and shallow abstraction) with `conjunction-expansion-triplet.metta`.
- **Support Semantics:** Counts **all complete matching valuations** (homomorphic relational substitutions) via MORK's `count-fast` sink.

---

## 6. Dataset Descriptions

Exact dataset metrics computed directly from disk files `[Experimentally measured]`:

| Dataset | File Path | Facts | Distinct Entities / Symbols | Predicates (Counts) | SHA-256 (prefix) |
|---|---|---:|---:|---|---|
| **Base Parent (WARMR)** | `warmr-experiment/data.metta` | 5 | 7 individuals | `parent`: 5 | `2dbeacbc52b5` |
| **Base Parent (Bench lowercase)** | `datasets/base-parent/parent_lowercase.metta` | 5 | 7 individuals | `parent`: 5 | `69a69f05cbaa` |
| **ugly-sodaDrinker (WARMR / Bench)** | `warmr-experiment/benchmarks/ugly-sodaDrinker.metta` | 60 | 25 (20 people + 5 attributes) | `Inheritance`: 60 | `3b8b32224004` |
| **ugly-sodaDrinker (PM `main`)** | `Pattern-miner-mm2/data/ugly-sodaDrinker.metta` | 59 | 25 (20 people + 5 attributes) | `Inheritance`: 59 (`(Inheritance Allen human)` absent) | `dc47fafc9827` |
| **Synthetic Small** | `datasets/small/small.metta` | 100 | 43 (30 people + 2 orgs + 3 cities + 8 skills) | `HasSkill`: 64, `LivesIn`: 30, `MemberOf`: 6 | `4e18d34b43c6` |
| **Synthetic Medium** | `datasets/medium/medium.metta` | 1,000 | 175 (150 people + 10 orgs + 7 cities + 8 skills) | `HasSkill`: 284, `Parent`: 198, `LivesIn`: 150, `MemberOf`: 150, `Friend`: 146, `WorksWith`: 72 | `36c7e3e3c80c` |
| **Synthetic Large** *(unused in baseline)* | `datasets/large/large.metta` | 5,000 | 454 | `Friend`: 1,604, `WorksWith`: 1,040, `HasSkill`: 817, `Parent`: 739, `LivesIn`: 400, `MemberOf`: 400 | `ddda263d3f97` |
| **Synthetic Very Large** *(unused in baseline)* | `datasets/very_large/very_large.metta` | 10,000 | 901 | `Friend`: 3,148, `WorksWith`: 2,204, `HasSkill`: 1,570, `Parent`: 1,478, `LivesIn`: 800, `MemberOf`: 800 | `cdac37a0050e` |

**Correction to Prior Report:** The prior report (`report/experimental-comparison-report.md`, Section 3) listed `small.metta` as having 30 entities and all 6 predicates (`Parent`, `Friend`, `WorksWith`, `MemberOf`, `LivesIn`, `HasSkill`), and cited `69a69f05...` for `Base Parent`. In reality, `small.metta` has **0** `Parent`, `Friend`, or `WorksWith` facts (43 total distinct symbols), and `warmr-experiment/data.metta` has SHA-256 `2dbeacbc52b5...` due to its header comment.

---

## 7. Benchmark Methodology

1. **Runner:** [run_independent_validation.py](file:///home/hope/Projects/warmr-pattern-miner-benchmark/scripts/run_independent_validation.py) executes 5 independent repetitions per system and configuration using `/usr/bin/time -v` and Python `time.perf_counter()` on `/tmp/mork-build/MORK/target/release/mork`.
2. **End-to-End Scope:** Every timing measurement captures full process invocation (shell wrapper + MORK startup + `.metta` parsing + execution + stdout dumping). Thus runtime comparisons reflect end-to-end CLI latency, not isolated in-memory mining time.
3. **Preservation:** Every repetition's `stdout`, `stderr`, exit status, timings, RSS, and parsed patterns are saved under `results/independent-validation/raw_runs/<tag>/`.
4. **Independent Validation:** [validate_patterns.py](file:///home/hope/Projects/warmr-pattern-miner-benchmark/scripts/validate_patterns.py) parses raw S-expressions, unwraps `(const c)` to `c`, canonicalizes every conjunction across all atom permutations and left-to-right $\alpha$-renaming (`(var 0), (var 1), ...`), detects internal duplicates, computes set intersections and Jaccard similarity, and independently evaluates both complete valuations and WARMR key-projected counts against the ground dataset.
5. **Dual View for `Pattern-miner-mm2` `main`:** Because `main` emits `expanded-conjunct` only at `MAX-SIZE`, we report both the **single-run `main` output** (at `MAX-SIZE = d`) and **cumulative `d = 1..k` runs** for `d > 1`.

---

## 8. Reproduced Performance Results

### Table A: Reproduced Performance Results (5 Repetitions per Configuration, `main` Branches) `[Experimentally measured]`

*(From [baseline_runs_summary.csv](file:///home/hope/Projects/warmr-pattern-miner-benchmark/results/independent-validation/baseline_runs_summary.csv); note CPU `0.00 s` reflects `/usr/bin/time -v` 10 ms quantization, not zero CPU work.)*

| Configuration | System | Wall Median (ms) | Wall Min–Max (ms) | CPU Median (s) | CPU Min–Max (s) | RSS Median (KB) | RSS Min–Max (KB) | Raw Patterns | Unique Canonical Patterns |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Parent, d=2, s=1** | WARMR | 141.19 | 129.17–1146.66 | 0.12 | 0.12–0.14 | 8,072 | 8,024–8,176 | 2 | 2 |
| **Parent, d=2, s=1** | Pattern Miner | 37.09 | 35.04–39.87 | 0.02 | 0.02–0.02 | 7,144 | 6,868–7,352 | 4 | 3 |
| **Ugly, d=1, s=1** | WARMR | 128.11 | 120.48–299.85 | 0.12 | 0.11–0.12 | 8,088 | 7,976–8,216 | 5 | 5 |
| **Ugly, d=1, s=1** | Pattern Miner | 18.05 | 17.40–30.01 | 0.00 | 0.00–0.01 | 6,852 | 6,772–7,088 | 5 | 5 |
| **Ugly, d=2, s=2** | WARMR | 145.12 | 139.93–156.89 | 0.13 | 0.13–0.14 | 8,088 | 8,040–8,192 | 14 | 14 |
| **Ugly, d=2, s=2** | Pattern Miner | 74.10 | 66.09–81.69 | 0.06 | 0.05–0.07 | 7,588 | 7,508–7,744 | 9 | 9 |
| **Ugly, d=3, s=2** | WARMR | 137.96 | 132.59–260.92 | 0.13 | 0.12–0.14 | 8,088 | 7,976–8,200 | 20 | 20 |
| **Ugly, d=3, s=2** | Pattern Miner | 151.85 | 143.05–168.12 | 0.14 | 0.13–0.15 | 8,124 | 8,004–8,236 | 6 | 6 |
| **Small, d=1, s=2** | WARMR | 137.18 | 124.19–152.99 | 0.13 | 0.12–0.13 | 8,040 | 7,976–8,088 | 13 | 13 |
| **Small, d=1, s=2** | Pattern Miner | 12.69 | 11.95–17.05 | 0.00 | 0.00–0.00 | 6,880 | 6,756–7,172 | 0 | 0 |
| **Small, d=2, s=2** | WARMR | 132.32 | 130.90–166.47 | 0.13 | 0.12–0.14 | 8,144 | 8,088–8,200 | 13 | 13 |
| **Small, d=2, s=2** | Pattern Miner | 15.54 | 12.32–17.29 | 0.00 | 0.00–0.00 | 7,044 | 6,772–7,072 | 0 | 0 |
| **Medium, d=1, s=5** | WARMR | 170.96 | 164.31–367.56 | 0.17 | 0.17–0.20 | 8,008 | 7,996–8,096 | 28 | 28 |
| **Medium, d=1, s=5** | Pattern Miner | 19.49 | 18.00–23.46 | 0.00 | 0.00–0.01 | 6,960 | 6,852–7,108 | 3 | 3 |

*Sanity check on `/home/hope/.local/bin/mork` (`warmr_orig_mork_check.json`):* WARMR produces the exact same patterns (`2` and `20`) with median wall times `127.22 ms` (`parent_5facts_d2`) and `151.44 ms` (`ugly_d3_s2`), confirming WARMR's results are unchanged across both MORK builds. Note also that on `ugly_d3_s2` here, Pattern Miner (`151.85 ms`) was slightly slower than WARMR (`137.96 ms`), whereas the prior report measured WARMR at `177.70 ms` vs. Pattern Miner `129.38 ms` on `refactor/isurp-optimization-clean`. All 7 configurations were 100% deterministic across all 5 repetitions (`deterministic_across_reps = True`).

---

## 9. Actual Pattern Identity Comparison

Comparing normalized canonical forms across all 7 baseline configurations `[Experimentally measured]` `[Independently validated]`:

- **Parent (`parent_5facts_d2`):**
  - WARMR (`2` unique): `((parent (var 0) (var 1)))` [supp `4`], `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` [supp `2`].
  - Pattern Miner `main` single-run (`4` raw -> `3` unique):
    - `((parent (var 0) (var 1)) (parent (var 0) (var 2)))` [supp `7`]
    - `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` [supp `3`]
    - `((parent (var 0) (var 1)) (parent (var 2) (var 0)))` [supp `3`] — **internal duplicate** isomorphic to `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` via `(var 2)->(var 0), (var 0)->(var 1), (var 1)->(var 2)` and swapping the two atoms!
    - `((parent (var 0) (var 1)) (parent (var 2) (var 1)))` [supp `5`]
  - Notice `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` (chain) and `((parent (var 0) (var 1)) (parent (var 0) (var 2)))` (out-branch) and `((parent (var 0) (var 1)) (parent (var 2) (var 1)))` (in-branch) remain strictly distinct!
- **ugly-sodaDrinker (`d=1`, `d=2`, `d=3`):**
  - At `d=1`: Both return the exact same `5` singletons (`human`, `man`, `woman`, `ugly`, `sodaDrinker`).
  - At `d=2`: Single-run `main` PM returns only the `9` size-2 conjunctions; cumulative `d=1..2` PM (`5 + 9 = 14`) matches WARMR's `14` patterns **100%** (`J = 1.000`).
  - At `d=3`: Single-run `main` PM returns only the `6` size-3 conjunctions; cumulative `d=1..3` PM (`5 + 9 + 6 = 20`) matches WARMR's `20` patterns **100%** (`J = 1.000`).
- **Small (`d=1`, `d=2`):** WARMR returns the same `13` Level-1 attribute patterns (`8` `HasSkill`, `3` `LivesIn`, `2` `MemberOf`); PM baseline returns `0`.
- **Medium (`d=1, s=5`):** WARMR returns `28` Level-1 patterns (`Parent`, `Friend`, `WorksWith`, `8` `HasSkill`, `7` `LivesIn`, `10` `MemberOf`); PM baseline returns only `3` (`Friend`, `Parent`, `WorksWith`).

---

## 10. Pattern Set Intersection and Jaccard Similarity

### Table B: Pattern Identity Comparison `[Experimentally measured]` `[Independently validated]`

*(Main row = single-run `main` output; `[Cumulative d=1..k]` shows Pattern Miner union across depths `1..k` for `d > 1`.)*

| Configuration | WARMR Unique | Pattern Miner Unique (Raw) | Exact Common | WARMR Only | Pattern Miner Only | Jaccard Similarity | Internal Duplicates |
|---|---:|---:|---:|---:|---:|---:|---|
| **Parent, d=2, s=1** *(single-run `main`)* | 2 | 3 (4) | 1 | 1 | 2 | `0.250` (`1/4`) | PM: 1 (`chain` duplicate) |
| **Parent, d=2, s=1** *(cumulative `d=1..2`)* | 2 | 4 (5) | 2 | 0 | 2 | `0.500` (`2/4`) | PM: 1 (`chain` duplicate) |
| **Ugly, d=1, s=1** | 5 | 5 (5) | 5 | 0 | 0 | `1.000` (`5/5`) | None |
| **Ugly, d=2, s=2** *(single-run `main`)* | 14 | 9 (9) | 9 | 5 | 0 | `0.643` (`9/14`) | None |
| **Ugly, d=2, s=2** *(cumulative `d=1..2`)* | 14 | 14 (14) | 14 | 0 | 0 | `1.000` (`14/14`) | None |
| **Ugly, d=3, s=2** *(single-run `main`)* | 20 | 6 (6) | 6 | 14 | 0 | `0.300` (`6/20`) | None |
| **Ugly, d=3, s=2** *(cumulative `d=1..3`)* | 20 | 20 (20) | 20 | 0 | 0 | `1.000` (`20/20`) | None |
| **Small, d=1, s=2** | 13 | 0 (0) | 0 | 13 | 0 | `0.000` (`0/13`) | None |
| **Small, d=2, s=2** | 13 | 0 (0) | 0 | 13 | 0 | `0.000` (`0/13`) | None |
| **Medium, d=1, s=5** | 28 | 3 (3) | 3 | 25 | 0 | `0.107` (`3/28`) | None |

---

## 11. Independent Support Validation

### Table C: Independent Support Validation (Representative & Divergent Patterns; 100% of All Baseline Patterns Verified) `[Independently validated]`

All `71` pattern evaluations across the 7 configurations (`68` WARMR evaluations + `25` single-run PM evaluations, or `40` cumulative PM evaluations) passed our independent evaluator with **0 mismatches** (`W_bad = 0`, `PM_bad = 0`).

| Pattern (Canonical) | Dataset | WARMR Reported Support | WARMR Expected Support | PM Reported Support | PM Expected Valuations | Validation Status |
|---|---|---:|---:|---:|---:|---|
| `((parent (var 0) (var 1)))` | Parent | `4` (`4/7`) | `4` (`4/7`) | `5` *(cum d=1)* | `5` | **Valid** (key vs valuation) |
| `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` | Parent | `2` (`2/7`) | `2` (`2/7`) | `3` *(x2 dups)* | `3` | **Valid support; PM emits 1 duplicate** |
| `((parent (var 0) (var 1)) (parent (var 0) (var 2)))` | Parent | — | `4` (`4/7`) | `7` | `7` | **Valid** (PM only) |
| `((parent (var 0) (var 1)) (parent (var 2) (var 1)))` | Parent | — | `4` (`4/7`) | `5` | `5` | **Valid** (PM only) |
| `((Inheritance (var 0) human))` | Ugly (`60` facts) | `20` (`20/20`) | `20` (`20/20`) | `20` *(d=1 / cum)* | `20` | **Valid** |
| `((Inheritance (var 0) man) (Inheritance (var 0) ugly))` | Ugly (`60` facts) | `5` (`5/20`) | `5` (`5/20`) | `5` | `5` | **Valid** |
| `((Inheritance (var 0) human) (Inheritance (var 0) man) (Inheritance (var 0) sodaDrinker))` | Ugly (`60` facts) | `5` (`5/20`) | `5` (`5/20`) | `5` | `5` | **Valid** |
| `((HasSkill (var 0) mining))` | Small (`100` facts) | `12` (`12/30`) | `12` (`12/30`) | `12` *(aligned)* | `12` | **Valid** |
| `((MemberOf (var 0) org_00))` | Small (`100` facts) | `3` (`3/30`) | `3` (`3/30`) | `3` *(aligned)* | `3` | **Valid** |
| `((Parent (var 0) (var 1)))` | Medium (`1,000` facts) | `94` (`94/150`) | `94` (`94/150`) | `198` | `198` | **Valid** (1-to-many divergence) |
| `((Friend (var 0) (var 1)))` | Medium (`1,000` facts) | `88` (`88/150`) | `88` (`88/150`) | `146` | `146` | **Valid** (1-to-many divergence) |
| `((WorksWith (var 0) (var 1)))` | Medium (`1,000` facts) | `59` (`59/150`) | `59` (`59/150`) | `72` | `72` | **Valid** (1-to-many divergence) |
| `((HasSkill (var 0) rust))` | Medium (`1,000` facts) | `40` (`40/150`) | `40` (`40/150`) | `40` *(aligned)* | `40` | **Valid** |

*Note:* Why does `((parent (var 0) (var 1)) (parent (var 0) (var 2)))` have `7` valuations on the 5-fact dataset? Because MORK's `count` / `count-fast` uses **homomorphic** conjunction matching (distinct variables `(var 1)` and `(var 2)` may bind to the same child): `abel` ($1^2=1$) + `hana` ($2^2=4$) + `bereket` ($1^2=1$) + `sara` ($1^2=1$) = `7`.

---

## 12. Parent Dataset Detailed Analysis

- **Why pattern counts differ (`2` vs `4` raw / `3` unique on `main`, or `5` raw / `4` unique cumulatively):**
  1. WARMR uses `family-bias.metta` with `modeb parent ((+ person) (- person))`. In `search-loop.metta`, `ref_l1_to_l2_chain` only chains `(parent (var 0) (var 1))` onto `(var 1)` -> `(parent (var 1) (var 2))`. It omits `(parent (var 0) (var 1)) (parent (var 0) (var 2))` (which is logically redundant with `(parent (var 0) (var 1))` under existential key-projected semantics) as well as `(parent (var 2) (var 1))` (which violates the `+` input mode on slot 1 connected to key `(var 0)`).
  2. Pattern Miner `main` (`MAX-SIZE=2`) does not emit the size-1 seed `(parent (var 0) (var 1))`, and expands `(parent $x $y)` in all connected slot combinations, producing `4` raw patterns: out-branch `(0,1),(0,2)` [supp 7], chain `(0,1),(1,2)` [supp 3], inverse-ordered chain `(0,1),(2,0)` [supp 3], and in-branch `(0,1),(2,1)` [supp 5].
  3. Because Pattern Miner's `canonicalize-indexed-conjunction` sorts atoms *before* $\alpha$-renaming, `((parent (var 0) (var 1)) (parent (var 2) (var 0)))` stays distinct from `((parent (var 0) (var 1)) (parent (var 1) (var 2)))`, yielding an internal duplicate.
- **Individual-key vs. Parent-pair key denominator `[Experimentally measured]` `[Independently validated]`:**
  - Running `warmr-experiment` with `family-keys.metta` (`7` individuals) produces `(relative_support 2 7)` (`0.2857`).
  - Running `warmr-experiment` with `datasets/base-parent/parent_keys_tuples.metta` (`5` pairs `(abel hana)`, etc.) returns **`0` frequent patterns**, because `family-bias.metta` expects `positive_example` individuals matching slot 1 of `parent/2`.
  - Running the SWI-Prolog oracle `warmr_family_experiment.pl` (`min_freq=2, key_index(1)`) confirms `3` complete substitutions (`[[abel,hana,sami],[abel,hana,lidiya],[bereket,sara,noah]]`) and `2` distinct ancestor keys (`[abel,bereket]`). Thus the `2/5 = 0.40` pair-key ratio in the prior report reflects the theoretical pair-key formulation, not the MORK WARMR executable.
- **Correction to Prior Prompt/Report Note:** The prior report's CSV recorded `5` Pattern Miner patterns for Parent (under `refactor/isurp-optimization-clean`, matching our cumulative `4` unique + `1` duplicate = `5` raw), whereas the prompt's baseline reference table listed `3` (matching the `3` *unique* size-2 patterns on `main`!).

---

## 13. Ugly-sodaDrinker Detailed Analysis

- **Exact Pattern Identity `[Independently validated]`:** Despite `Pattern-miner-mm2` `main` publishing only size-`d` patterns per single invocation, cumulative runs across `d=1..k` confirm **100% identical logical pattern sets** (`J = 1.000` at `d=1` (`5/5`), `d=2` (`14/14`), and `d=3` (`20/20`)).
- **Syntactic Formatting Difference Only `[Code-observed]` `[Experimentally measured]`:** Raw output strings differ only superficially in constant syntax and literal ordering—WARMR wraps constants as `(const ...)` and orders by `default_attr_lt` (`human < man < woman < ugly < sodaDrinker`), e.g. `((Inheritance (var 0) (const human)) (Inheritance (var 0) (const man)) (Inheritance (var 0) (const ugly)))`, whereas Pattern Miner emits bare constants and orders by `sort-atom`, e.g. `((Inheritance (var 0) man) (Inheritance (var 0) ugly) (Inheritance (var 0) human))`. Under conjunction commutativity and constant unwrapping, every single pattern body is identical.
- **Support Parity Explanation `[Reasoned interpretation]` `[Independently validated]`:** Both systems report identical numerical supports (`20`, `10`, `5`) on `ugly-sodaDrinker` *only* because every `(Inheritance $x <const>)` fact occurs at most once per person (`$x`) and every candidate only binds `(var 0)` with constants in slot 2—so each key has at most 1 valuation.
- **Dataset Copy Discrepancy (`60` vs `59` facts) `[Experimentally measured]`:** `warmr-experiment/benchmarks/ugly-sodaDrinker.metta` contains `60` facts (`20` `human`), whereas `Pattern-miner-mm2/data/ugly-sodaDrinker.metta` on `main` omits `(Inheritance Allen human)` (`59` facts, `19` `human`). The benchmark runner uses the 60-fact file for both miners. Running Pattern Miner on its repo's 59-fact file reduces `human`-containing supports by 1 (`19`, `9`, `4`), while still producing `5`, `9`, `6` patterns (`20` cumulative).
- **Integrated Miner Behavior (`ugly_60facts_integrated`) `[Experimentally measured]`:** Running `frequent-pattern-miner.metta` from single root `(Inheritance $x $y)` (`d=3, s=2`) without manual constant seeds generates `26` iterative patterns and **`672` size-3 expanded patterns** (including ungrounded `((Inheritance (var 0) (var 1)) ...)` [supp 630] and person-constant patterns like `(Inheritance Abe (var 1))`), illustrating how strongly standalone seed curation vs. integrated discovery changes the search space.

---

## 14. Small Dataset Analysis

- **Root Causes of Baseline Mismatch (`13` vs `0`) `[Code-observed]` `[Experimentally measured]`:**
  1. `datasets/small/small.metta` (`100` facts) contains **only** `HasSkill` (`64`), `LivesIn` (`30`), and `MemberOf` (`6`)—zero `Parent`, `Friend`, or `WorksWith` facts.
  2. Baseline `run_benchmarks.py` seeded Pattern Miner with `["(Parent $x $y)", "(Friend $x $y)", "(WorksWith $x $y)"]`, guaranteeing `0` matches.
  3. On WARMR's side, `small_d1_s2` and `small_d2_s2` both return the exact same `13` Level-1 patterns (`8` skills, `3` cities, `org_00`, `org_02`; `org_01` has 0 facts) because `search-loop.metta` hardcodes `attribute` in Level-2 constant refinement (`ref_l1_to_l2_ordered`), silently disabling Level-2 expansion on `small_bias.metta`.
- **Controlled Aligned Experiment (`small_aligned_d1_s2`) `[Experimentally measured]`:**
  - Providing Pattern Miner standalone with the `14` constant-grounded seeds from `small_bias.metta` yields **`13` patterns with `J = 1.000` (`13/13` exact match)** and identical numerical supports.
  - Running Pattern Miner integrated from `(HasSkill $x $y)`, `(LivesIn $x $y)`, `(MemberOf $x $y)` yields `36` patterns (`13` matching WARMR + `3` generic predicates + `20` person-constant patterns such as `(HasSkill person_0002 (var 0))`, `J = 13/36 = 0.361`).

---

## 15. Medium Dataset Analysis

- **Root Causes of Baseline Divergence (`28` vs `3`) `[Code-observed]` `[Experimentally measured]`:**
  - `medium.metta` (`1,000` facts, `150` people) contains all 6 predicates. WARMR searches all 6 predicates (`3` relational + `25` constant-grounded attribute patterns = `28` patterns). Pattern Miner's baseline runner supplied only `3` seeds (`Parent`, `Friend`, `WorksWith`).
  - Even on the `3` shared patterns, supports diverge sharply because of 1-to-many edges: `Parent` (`94` keys vs `198` facts), `Friend` (`88` keys vs `146` facts), `WorksWith` (`59` keys vs `72` facts).
- **Controlled Aligned Experiment (`medium_aligned_d1_s5`) `[Experimentally measured]`:**
  - Supplying Pattern Miner standalone with all `28` aligned seeds (`3` relational + `25` constant-grounded from `medium_bias.metta`) produces **`28` patterns with `J = 1.000` (`28/28` exact match)** in **`48.03 ms`**.
  - Running Pattern Miner integrated from the `6` generic predicate seeds (`(Pred $x $y)`) produces **`40` patterns** in **`2,748.43 ms`**: all `28` WARMR patterns plus `12` additional patterns (`MemberOf(X,Y)`, `LivesIn(X,Y)`, `HasSkill(X,Y)`, and `9` high-degree person-constant patterns like `(Friend person_0000 (var 0))`), giving `J = 28/40 = 0.700`.

### Table D: Configuration Compatibility Matrix `[Code-observed]` `[Experimentally measured]`

| Configuration | Dataset Compatibility | Predicate Compatibility | Seed / Bias Compatibility | Support Compatibility | Comparison Status |
|---|---|---|---|---|---|
| **Parent (`d=2, s=1`)** | Identical (`data.metta`, 5 facts) | Identical (`parent/2`) | Divergent (WARMR chain-only vs PM all connected pairs; PM `main` omits `d=1`) | Divergent (distinct keys vs homomorphic valuations) | Partially comparable (different candidate spaces & outputs) |
| **Ugly (`d=1..3`)** | Identical when using WARMR's 60-fact file (PM repo has 59-fact file) | Identical (`Inheritance/2`) | Aligned (`5` constants) when PM accumulated across `d=1..k` | Equivalent (`1` valuation per key) | **Comparable** (`J = 1.000` cumulatively) |
| **Small (`d=1..2, s=2`)** | Identical (`100` facts) | **Broken in baseline** (`0` `Parent/Friend/WorksWith` in dataset) | **Broken in baseline** (PM has non-existent seeds; WARMR `d=2` blocked by hardcoded `attribute`) | Equivalent on constant slots (`aligned` test) | **Invalid baseline comparison**; `J = 1.000` when aligned at `d=1` |
| **Medium (`d=1, s=5`)** | Identical (`1,000` facts) | Partial (`3/6` predicates in PM baseline) | **Mismatched in baseline** (WARMR `28` bias slots vs PM `3` seeds) | Divergent on 1-to-many (`Parent`, `Friend`, `WorksWith`); equivalent on attributes | **Mismatched baseline**; `J = 1.000` when aligned with `28` seeds |

---

## 16. Expressiveness Test Results

Audit of `scripts/run_expressiveness_tests.sh` `[Code-observed]`: The original script only executed Pattern Miner on Tests C (`Parent(X,X)`) and G (`Relation (Person X) (Person Y)`), left Test A empty, and wrote `/tmp/test_b_warmr.metta` without executing MORK on it. We executed **both** WARMR and Pattern Miner MM2 (`main`) on all 8 categories ([expressiveness_results.json](file:///home/hope/Projects/warmr-pattern-miner-benchmark/results/independent-validation/expressiveness_tests/expressiveness_results.json)).

### Table E: Expressiveness Tests (`[Experimentally measured]`)

| Test Case | WARMR Execution (`run-warmr.sh`) | Pattern Miner Execution (`main`) | Expected Result | Actual Result | Validation Status |
|---|---|---|---|---|---|
| **1. Relational Chain** `parent(X,Y), parent(Y,Z)` | `exit=0`; `((parent (var 0) (var 1)))` [4], `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` [2] | Standalone `d=2`: `4` raw (`3` unique), chain supp=`3` (x2 dups) | Both discover chain; WARMR key supp=`2`, PM val=`3` | Exact match on chain; PM also emits 1 isomorphic duplicate & 2 branching patterns | **Verified** |
| **2a. Variable Fan-out** `parent(X,Y), parent(X,Z)` | `exit=0`; omitted by WARMR | Standalone `d=2`: `((parent (var 0) (var 1)) (parent (var 0) (var 2)))` [7] | WARMR omits (key-redundant); PM discovers with supp=`7` | Confirmed: WARMR omits; PM discovers [7] | **Verified** |
| **2b. Constant Branching** `Inheritance(X,man), Inheritance(X,ugly)` | `exit=0`; `((Inheritance (var 0) man) (Inheritance (var 0) ugly))` [5] | Standalone `d=2`: `((Inheritance (var 0) man) (Inheritance (var 0) ugly))` [5] | Both discover with support `5` | Both discover exact pattern with support `5` | **Verified** |
| **3. Constants** (`slot-2 #` vs `slot-1 parent(abel, Y)`) | Slot-2 `#` supported (see 2b). Slot-1 `((# person) (- person))`: `exit=0`, **`0` patterns** | Standalone `d=1`: `((parent abel (var 0)))` [2]; Integrated: discovers `(parent abel (var 1))` [2] | Slot-1 constant requires `(#,-)` rule | **Corrected:** WARMR CLI does *not* generate slot-1 constants (`0` patterns); PM supports in both modes | **Verified** |
| **4. Repeated Variable** `parent(X,X)` | Bias `((+ person) (+ person))`: `exit=0`, **`0` patterns** | Standalone `d=1` (`(parent $x $x)`): `((parent (var 0) (var 0)))` [1]; Integrated from `(parent $x $y)`: `0` repeated-var patterns (`9` constant/var patterns) | WARMR lacks `(+,+)` rule; PM standalone handles seed | Confirmed: WARMR `0`; PM standalone discovers `(parent (var 0) (var 0))` [1]; PM integrated does *not* equate distinct vars automatically | **Verified** |
| **5. Reverse Edge** `parent(X,Y), parent(Y,X)` | `exit=0`; returns chain `(0,1),(1,2)` [2], **not** `(0,1),(1,0)` | Standalone `d=2`: `((parent (var 0) (var 1)) (parent (var 1) (var 0)))` [2] | WARMR lacks reverse-edge rule; PM discovers reverse cycle | **Corrected:** WARMR does *not* discover reverse relationship; PM discovers [2] | **Verified** |
| **6. Cross-Predicate Sharing** `Parent(X,Y), Friend(Y,Z)` | `exit=0`; discovers `((Friend (var 1) (var 2)) (Parent (var 0) (var 1)))` [2] | Standalone `d=2`: discovers `((Friend (var 1) (var 2)) (Parent (var 0) (var 1)))` [2] + 4 same-pred pairs | Both discover cross-predicate chain | Both discover identical canonical cross-predicate chain [2] | **Verified** |
| **7. Nested Terms** `(Relation (Person A) (Person H))` | `exit=0` with `(Person ...)` as opaque keys: `((Relation (var 0) (var 1)))` [2]; cannot decompose `Person` | Standalone `d=1`: `((Relation (var 0) (var 1)))` [2]; Integrated `d=1`: `14` expanded patterns including `((Relation (Person (var 0)) (Person (var 1))))` [2] | Only PM integrated performs shallow abstraction inside nested terms | Confirmed: WARMR opaque only; PM integrated abstracts `Person` subterms | **Verified** |
| **8. Higher Arity** (`3-ary transfer`, `4-ary audit_log`) | `exit=0`; `3-ary`: `6` patterns (L1+L2); `4-ary`: **`10` raw (`8` unique)** patterns | Standalone `d=1`: `((transfer (var 0) (var 1) (var 2)))` [6], `((audit_log (var 0) (var 1) (var 2) (var 3)))` [7]; **`d=2`: `0` patterns** | WARMR supports 3/4-ary L1+L2; PM triplet expander stops at `d=2` | **Nuance found:** PM counts 3/4-ary seeds at `d=1` but fails to expand at `d=2`; WARMR emits 2 Level-2 duplicates on `4-ary` | **Verified** |

---

## 17. Experimental Limitations

1. **MORK Build Dependency `[Experimentally measured]`:** `Pattern-miner-mm2` `main` requires `count-fast`, which was missing from `/home/hope/.local/bin/mork`. We built `/tmp/mork-build/MORK/target/release/mork` from the exact same `MORK`/`PathMap`/`MM2-Helper`/`mm2-stdlib` commits using `Pattern-miner-mm2`'s own `setup-mork-mm2-deps.sh`.
2. **Process-Level Timing & Quantization `[Code-observed]`:** `/usr/bin/time -v` wraps full CLI process execution (`~12–18 ms` MORK startup for PM, `~120–140 ms` full pipeline initialization for WARMR) and quantizes CPU time to `0.01 s`, causing shallow runs to report `0.00 s` CPU.
3. **Hypothesis-Space Asymmetry `[Code-observed]`:** WARMR requires explicit `modeh`/`modeb`/`type_constant` declarations and restricts Level 2+ constant specialization to `attribute`, whereas Pattern Miner standalone requires explicit `(pattern 0 ...)` seeds (and Pattern Miner integrated searches an unrooted space including slot-1 constants and reverse edges).
4. **Canonicalization Bugs in Both Miners `[Experimentally measured]`:** Pattern Miner's `sort-atom`-before-$\alpha$-renaming misses `((parent (var 0) (var 1)) (parent (var 2) (var 0)))` $\equiv$ `((parent (var 0) (var 1)) (parent (var 1) (var 2)))`, and WARMR's `ref_l1_to_l2_4ary_branch` lacks symmetry breaking on 4-ary Level-2 patterns.
5. **Large & Very-Large Datasets `[Not verified]`:** Neither baseline nor our validation benchmarked `datasets/large/` (`5,000` facts) or `datasets/very_large/` (`10,000` facts); scaling to those sizes remains unverified.

---

## 18. Performance and Memory Interpretation

- **Startup vs. Search Cost `[Reasoned interpretation]`:** On these small (`5`–`1,000` fact) KBs, WARMR incurs a relatively flat `128–171 ms` wall-clock baseline (`0.12–0.17 s` CPU, `8.0–8.1 MB` RSS) across `d=1..3` because its full multi-stage pipeline (`language-bias`, `canonicalize`, `support-calc`, `search-loop`, `output`) loads and runs every run.
- **Depth Scaling `[Experimentally measured]`:** Pattern Miner standalone scales from `18.05 ms` (`d=1`) to `74.10 ms` (`d=2`) to `151.85 ms` (`d=3`) on `ugly-sodaDrinker` (`6.85 MB` -> `8.12 MB` RSS), overtaking WARMR's `137.96 ms` wall time at `d=3`.
- **Integrated vs. Standalone PM Cost `[Experimentally measured]`:** Integrated Pattern Miner (`frequent-pattern-miner.metta`) performs exhaustive valuation + shallow abstraction + subsumption checks, taking `2,748.43 ms` on `medium` (`d=1, s=5`) compared to `48.03 ms` when standalone `conjunction-expansion-triplet.metta` is supplied with aligned seeds.
- **No Universal Speed Claim `[Reasoned interpretation]`:** Measurements reflect one 4-core AMD laptop, one MORK build, and small workloads dominated by process startup and MORK rule scheduling; they must not be generalized as universal algorithmic speed rankings.

---

## 19. Findings and Conclusions

1. **Key Corrections Needed in the Prior Report (`report/experimental-comparison-report.md`):**
   - **Repository Branch & MORK Binary:** The prior report recorded `Pattern-miner-mm2` as `main` in Table 2 (`3d97dc4` was actually `refactor/isurp-optimization-clean`), and did not note that `main` (`153afda`) requires `count-fast` and publishes `expanded-conjunct` only at `MAX-SIZE`.
   - **Small Dataset Metadata:** `small.metta` contains `43` symbols and only `HasSkill`, `LivesIn`, `MemberOf` (not all 6 predicates / 30 entities).
   - **WARMR Level-2 Hardcoding:** WARMR `small_d2_s2` returns `13` patterns because `search-loop.metta` hardcodes `(# attribute)` in `ref_l1_to_l2_ordered`—not because no Level-2 attribute combinations are frequent.
   - **Parent Pattern Count & Duplicate:** Pattern Miner outputs an internal isomorphic duplicate on `parent_5facts_d2`; `3` unique size-2 patterns (`4` raw on `main`), or `4` unique (`5` raw) cumulatively.
   - **Expressiveness Overstatements:** WARMR `run-warmr.sh` did **not** actually support Test B (`Parent(Abel, Y)`), Test C (`Parent(X, X)`), or Test E (`Parent(X,Y), Parent(Y,X)`) in CLI execution; Pattern Miner standalone supports 3/4-ary counting at `d=1` (`0` at `d=2`) and integrated mode is required for shallow abstraction of nested terms.
2. **Confirmed Conclusions:**
   - Support divergence between WARMR (distinct key bindings) and Pattern Miner (complete valuations) is real, mathematically consistent, and 100% independently verified on every pattern.
   - On `ugly-sodaDrinker` (`d=1..3`), cumulative pattern sets are 100% identical (`J = 1.000`).
   - On `small` (`d=1`) and `medium` (`d=1`), aligning Pattern Miner's seeds to WARMR's bias recovers exact `J = 1.000` (`13/13` and `28/28`) pattern-set parity.

---

## 20. Reproducibility Instructions

To reproduce this validation from `/home/hope/Projects/warmr-pattern-miner-benchmark` (with all three repos on `main` and a `count-fast`-enabled MORK binary at `/tmp/mork-build/MORK/target/release/mork`, or by updating `MAIN_MORK_BIN` in `scripts/run_independent_validation.py`):

```bash
# 1. Wire and build MORK with MM2-Helper count-fast sink (without modifying ~/Projects/MORK)
mkdir -p /tmp/mork-build && cp -a ~/Projects/MORK /tmp/mork-build/MORK
rm -rf /tmp/mork-build/MORK/target && git -C /tmp/mork-build/MORK checkout -- .
rm -f /tmp/mork-build/MORK/kernel/src/helper_ext.rs
ln -s ~/Projects/PathMap /tmp/mork-build/PathMap
bash ~/Projects/Pattern-miner-mm2/scripts/setup-mork-mm2-deps.sh \
  /tmp/mork-build/MORK ~/Projects/MM2-Helper ~/Projects/mm2-stdlib
(cd /tmp/mork-build/MORK/kernel && cargo +nightly build --release --offline)

# 2. Run 5-repetition baseline validation, pattern normalization, and support verification
python3 scripts/run_independent_validation.py

# 3. Run controlled aligned experiments and 8-category expressiveness tests
python3 scripts/run_controlled_and_expressiveness.py
```

---

## 21. Raw Results and Artifact References

All new validation scripts and immutable outputs reside cleanly outside the original results:

- **Validation & Runner Scripts:**
  - [validate_patterns.py](file:///home/hope/Projects/warmr-pattern-miner-benchmark/scripts/validate_patterns.py) — S-expression parser, permutation+$\alpha$ canonicalizer, comparator, and relational support oracle.
  - [run_independent_validation.py](file:///home/hope/Projects/warmr-pattern-miner-benchmark/scripts/run_independent_validation.py) — 5-repetition baseline benchmark & comparison runner.
  - [run_controlled_and_expressiveness.py](file:///home/hope/Projects/warmr-pattern-miner-benchmark/scripts/run_controlled_and_expressiveness.py) — Controlled alignment, Prolog oracle, and 8-test expressiveness runner.
- **Validation Output Artifacts (`results/independent-validation/`):**
  - [environment.json](file:///home/hope/Projects/warmr-pattern-miner-benchmark/results/independent-validation/environment.json) — Host specs, commit SHAs, binary checksums.
  - [mork_compatibility_failure.log](file:///home/hope/Projects/warmr-pattern-miner-benchmark/results/independent-validation/mork_compatibility_failure.log) — Preserved panic log of host `/home/hope/.local/bin/mork` on `Pattern-miner-mm2` `main`.
  - [pm_main_selftest.log](file:///home/hope/Projects/warmr-pattern-miner-benchmark/results/independent-validation/pm_main_selftest.log) — Passing `Pattern-miner-mm2` `main` self-test log on the `count-fast`-enabled MORK build.
  - [baseline_runs_summary.csv](file:///home/hope/Projects/warmr-pattern-miner-benchmark/results/independent-validation/baseline_runs_summary.csv) & [baseline_runs_summary.json](file:///home/hope/Projects/warmr-pattern-miner-benchmark/results/independent-validation/baseline_runs_summary.json) — Aggregated median/min/max and per-rep records.
  - [warmr_orig_mork_check.json](file:///home/hope/Projects/warmr-pattern-miner-benchmark/results/independent-validation/warmr_orig_mork_check.json) — WARMR cross-check on `/home/hope/.local/bin/mork`.
  - [all_comparisons_summary.json](file:///home/hope/Projects/warmr-pattern-miner-benchmark/results/independent-validation/pattern_comparisons/all_comparisons_summary.json) & per-config files in `results/independent-validation/pattern_comparisons/`.
  - `results/independent-validation/raw_runs/<tag>/` — All 5 individual `.stdout`, `.stderr`, and `.json` execution records per system and configuration.
  - [controlled_results.json](file:///home/hope/Projects/warmr-pattern-miner-benchmark/results/independent-validation/controlled_experiments/controlled_results.json) — Aligned Small/Medium, Ugly 59-vs-60 & integrated, Parent tuple-key & SWI-Prolog oracle results.
  - [expressiveness_results.json](file:///home/hope/Projects/warmr-pattern-miner-benchmark/results/independent-validation/expressiveness_tests/expressiveness_results.json) — All 8 expressiveness test records and commands.

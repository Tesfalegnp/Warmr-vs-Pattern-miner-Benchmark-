# Independent Validation of WARMR and Pattern Miner MM2

**Validation date:** 2026-12-01
**Repository:** `/home/hope/Projects/warmr-pattern-miner-benchmark`
**Validated branch:** `main`
**Benchmark commit:** `63553a5b412f3a2a046fdef4a6abefe317da60b5`

> Evidence labels: **Measured** = observed by running the experiments; **Code-observed** = established from source inspection; **Validated** = independently checked against the data; **Interpretation** = a reasoned explanation; **Not verified** = outside the evidence collected here.

## Start Here

This report compares two programs that discover relational patterns: WARMR and Pattern Miner MM2. It first describes the original validation runs, then adds a separate set of tests for the larger 5,000- and 10,000-fact datasets. The results are specific to the tested versions, machine, and configurations; they are not a universal ranking of the two systems.

For a quick, plain-language tour of all six benchmark charts, see the [visual benchmark guide](validated_benchmark.md).

### Main Takeaways

- **The baseline pattern counts are not always a fair comparison.** Some Pattern Miner runs were given only three relational seeds, while WARMR was configured to search additional constant-based patterns. When the seed inputs are aligned, the depth-1 pattern sets match exactly on the Small, Medium, Large, and Very Large datasets.
- **Support counts have different meanings in the two systems.** WARMR counts distinct key entities with a match. Pattern Miner counts every complete variable assignment that matches. An independent evaluator checked the reported values and found no mismatches.
- **Runtime depends on the workload.** Aligned depth-1 runs were faster for Pattern Miner on the tested Medium-to-Very-Large datasets. In the depth-2 Large and Very Large probes, Pattern Miner was slower, in part because its connected joins can produce many matching assignments around highly connected people.
- **The depth-2 results need extra context.** WARMR reports patterns from all searched levels up to depth 2; Pattern Miner `main` reports only patterns at the requested maximum size. Their depth-2 output counts therefore do not include the same levels.
- **The larger datasets are covered below.** Sections 1–21 report the initial validation and related analysis. Section 22 reports the extended Large and Very Large benchmark runs.
- **Correctness is verified within tested configurations, not universally proved.** Every checked emitted support matched an independent evaluator, and aligned depth-1 pattern sets matched exactly. Different biases, seeds, depth-output rules, and support definitions explain the non-identical comparisons. See the [focused correctness and pattern-set comparison](ALGORITHM_CORRECTNESS_COMPARISON.md).

### Quick Definitions

| Term | Meaning in this report |
|---|---|
| Fact | One relationship stored in a dataset, such as `Friend(Ada, Bo)`. |
| Pattern | One or more relationships with variables, such as `Friend(X, Y)`. |
| Depth / size | The number of relationships in a pattern. `d=2` means two relationships. |
| Seed | A starting pattern that Pattern Miner is asked to expand or evaluate. |
| Bias | WARMR's rules describing which patterns it may generate. |
| Support | How often a pattern matches. The exact counting unit differs by system. |
| Aligned run | A run where both systems are given equivalent candidate patterns. |
| Canonical pattern | A normalized pattern used to compare structure even when variable names or relationship order differ. |
| Jaccard similarity (`J`) | Shared patterns divided by all distinct patterns in either result set. `1.000` means an exact match; `0` means no overlap. |
| RSS | Peak resident memory used by a process, reported here in KB. |

### Report Map

- **Sections 1–6:** Findings, versions, environment, methods, and datasets.
- **Sections 7–10:** Timings, pattern overlap, and independent support checks for the initial runs.
- **Sections 11–16:** Explanations of the Parent, Ugly-sodaDrinker, Small, and Medium results, plus expressiveness tests.
- **Sections 17–21:** Limits, interpretation, conclusions, reproduction steps, and artifact links.
- **Section 22:** Extended Large and Very Large results, including the detailed tables and output examples.

## 1. What this report found

This report independently checks the WARMR and Pattern Miner MM2 benchmarks across the `main` branches of all three repositories. It also checks exact pattern identity and support values, rather than relying only on run counts.

The main findings are:

1. **The installed MORK binary is not compatible with Pattern Miner `main`.**  The pre-installed `/home/hope/.local/bin/mork` binary panics on `(count-fast ...)` with `unrecognized sink`. A separate MORK build containing the required `count-fast` support ran both miners successfully.
2. **Pattern Miner `main` reports only patterns at the requested maximum depth.**  A run at depth `d=2` does not return depth-1 patterns. Combined `d=1` and `d=2` runs reproduce all 14 Ugly-sodaDrinker patterns. Combined `d=1`, `d=2`, and `d=3` runs reproduce all 20 patterns.
3. **Pattern Miner can emit an internally duplicated Parent pattern.**  On `parent_5facts_d2`, it reports 4 raw size-2 patterns but 3 unique canonical patterns. The duplicate is the chain pattern written in two variable orderings.
4. **Several baseline mismatches come from different configurations.**  The Small baseline uses seeds that do not occur in the dataset, while the Medium baseline provides only 3 Pattern Miner seeds instead of the 28 seeds represented by the WARMR bias.
5. **Support values are independently correct across both systems.**  All checked results agree with an independent Python relational evaluator. The systems count support differently: WARMR counts distinct key bindings, while Pattern Miner counts complete valuations.
6. **The expressiveness results need correction.**  WARMR direct CLI runs do not find slot-1 constants, repeated variables, or reverse edges. Pattern Miner standalone supports 3-ary and 4-ary seeds at depth 1 but rejects depth-2 expansion.

## 2. Repository versions

| Repository | Path | Branch | Commit | State |
|---|---|---|---|---|
| WARMR Experimental | `/home/hope/Projects/warmr-experiment` | `main` | `2a599631897c75ff5ec6d9b7a503b2b17feff9f3` | Clean |
| Benchmark Suite | `/home/hope/Projects/warmr-pattern-miner-benchmark` | `main` | `63553a5b412f3a2a046fdef4a6abefe317da60b5` | Clean before validation |
| Pattern Miner MM2 | `/home/hope/Projects/Pattern-miner-mm2` | `main` | `153afdae240d5235cdd045112f5d04b4bfb397a0` | Untracked `src/surp/tests/training.metta` preserved |

Supporting sources used for the compatible MORK build:

- MORK: `/home/hope/Projects/MORK`, commit `5464713539c1c1cb491397f4c7bb1d9cdc8b74a0`
- PathMap: commit `233fbbac7c7b8d8b2414b54689a2da4331d234c7`
- MM2-Helper: commit `2e6189b` (`Add count-fast sink and related installation scripts`)
- mm2-stdlib: commit `6983ca3`

The prior experimental branch `refactor/isurp-optimization-clean` at commit `3d97dc4` is not the branch used for this validation. Pattern Miner MM2 was initially checked out on that branch, then switched to `main` because `src/surp/tests/training.metta` was absent from `main`. Neither implementation repository was modified.

## 3. Test environment

The environment is captured in [`results/independent-validation/environment.json`](../results/independent-validation/environment.json).

- Linux: `sandbox 7.0.0-44-generic #44-Ubuntu SMP PREEMPT_DYNAMIC Fri Nov 6 02:38:04 UTC 2026 x86_64 GNU/Linux`
- CPU: AMD A12-9720P RADEON R7, 12 compute cores, 4 cores reported
- Memory: 6.2 GiB RAM and 4.0 GiB swap
- Python: `3.14.4`
- SWI-Prolog: `11.0.0` for the x86_64 Linux platform
- Timing: `/usr/bin/time -v` for CPU and resident memory, plus `time.perf_counter()` for wall time

Two MORK binaries were observed:

- Host binary: `/home/hope/.local/bin/mork`, SHA-256 `70a2f91ceed8eb0c9fd7081a08219b87d02a73d68b7be98262974c82d7116c6f`
- Compatible build: `/tmp/mork-build/MORK/target/release/mork`, SHA-256 `8e73b7c5ba4f2c350291cf285037d1a442eb4523d849a25da3849a7e73f2a0fe`

The compatible build was used for all `main`-branch validation runs.

## 4. How the systems search

### WARMR

WARMR uses Level-wise breadth-first search. It starts at `(var 0)` and is controlled by the declared language bias, modes, types, and support threshold.

Relevant behavior:

- Level-1 generation uses root constants, root variables, unary patterns, ternary patterns, and 4-ary patterns.
- Level-2 and Level-3 constant refinement hardcodes the constant type `attribute` in `ref_l1_to_l2_ordered` and `ref_l2_to_l3_ordered`.
- Binary predicates can refine through `ref_l1_to_l2_chain` onto `(var 1)`.
- Patterns are canonicalized by sorting atoms, converting variables to indices, and then back to variables.
- Support counts distinct `positive_example` keys with at least one matching witness.
- The relative support denominator is `total_positive_keys`.

### Pattern Miner MM2

Standalone Pattern Miner requires:

- `(INPUT DB db)`
- `(INPUT MIN-SUPPORT k)`
- `(INPUT MAX-SIZE d)`
- `(INPUT SUPPORT-MODE cached|uncached)`
- Seed facts such as `(pattern 0 <seed>)`

It expands connected binary triplets and counts all complete matching valuations using MORK's `count-fast` sink. It publishes `(expanded-conjunct ...)` only when the candidate size equals `MAX-SIZE`; candidates are not emitted cumulatively for every depth below `MAX-SIZE`.

In integrated mode, the miner combines iterative mining, candidate generation, and conjunction expansion. Generic seeds can be specialized through valuation and shallow abstraction.

## 5. Dataset descriptions

Exact metrics from the dataset files:

| Dataset | File | Facts | Distinct entities or symbols | Predicates | SHA-256 prefix |
|---|---|---:|---:|---|---|
| Base Parent, WARMR | `warmr-experiment/data.metta` | 5 | 7 individuals | `parent`: 5 | `2dbeacbc52b5` |
| Base Parent, benchmark copy | `datasets/base-parent/parent_lowercase.metta` | 5 | 7 individuals | `parent`: 5 | `69a69f05cbaa` |
| Ugly-sodaDrinker, WARMR and benchmark | `warmr-experiment/benchmarks/ugly-sodaDrinker.metta` | 60 | 25, including 20 people and 5 attributes | `Inheritance`: 60 | `3b8b32224004` |
| Ugly-sodaDrinker, Pattern Miner | `Pattern-miner-mm2/data/ugly-sodaDrinker.metta` | 59 | 25 | `Inheritance`: 59; `(Inheritance Allen human)` is absent | `dc47fafc9827` |
| Synthetic Small | `datasets/small/small.metta` | 100 | 43, including 30 people, 2 orgs, 3 cities, and 8 skills | `HasSkill`: 64, `LivesIn`: 30, `MemberOf`: 6 | `4e18d34b43c6` |
| Synthetic Medium | `datasets/medium/medium.metta` | 1,000 | 175 | `HasSkill`: 284, `Parent`: 198, `LivesIn`: 150, `MemberOf`: 150, `Friend`: 146, `WorksWith`: 72 | `36c7e3e3c80c` |
| Synthetic Large, unused | `datasets/large/large.metta` | 5,000 | 454 | `Friend`: 1,604, `WorksWith`: 1,040, `HasSkill`: 817, `Parent`: 739, `LivesIn`: 400, `MemberOf`: 400 | `ddda263d3f97` |
| Synthetic Very Large, unused | `datasets/very_large/very_large.metta` | 10,000 | 901 | `Friend`: 3,148, `WorksWith`: 2,204, `HasSkill`: 1,570, `Parent`: 1,478, `LivesIn`: 800, `MemberOf`: 800 | `cdac37a0050e` |

### Correction to earlier metadata

The earlier report said that `small.metta` contained 30 entities and all six predicates. The actual file contains 43 symbols and only `HasSkill`, `LivesIn`, and `MemberOf`. It contains no `Parent`, `Friend`, or `WorksWith` facts.

The WARMR base-parent file is `warmr-experiment/data.metta`, with SHA-256 prefix `2dbeacbc52b5`, not `69a69f05cbaa`.

## 6. Benchmark procedure

Each configuration was run five times independently.

1. [`run_independent_validation.py`](../scripts/run_independent_validation.py) invoked each system end to end.
2. Wall time, CPU time, RSS, exit status, standard output, and standard error were saved for every run.
3. [`validate_patterns.py`](../scripts/validate_patterns.py) parsed, normalized, and canonicalized patterns.
4. Canonicalization considered conjunction commutativity and left-to-right alpha-renaming.
5. The same validator evaluated support independently against the source datasets.
6. Results were compared using set intersection and Jaccard similarity.

For Pattern Miner `main`, the report shows both:

- the result of a single run at `MAX-SIZE=d`; and
- the union of runs for depths `1` through `d`, where needed for a cumulative comparison.

## 7. Performance results

This section combines the independent and extended validation runs. The first table shows output and identity; the second shows performance. Repeated-run metrics are medians and observed min-max across five runs. Counts are raw/unique canonical patterns by actual size. WARMR reports all sizes up to its maximum depth; Pattern Miner standalone reports only the requested size. Aligned d=1 results are shown beside baseline results where recorded.

**Pattern Output and Identity**

| Dataset (facts / keys) | Depth, min support, mode | Generated patterns by actual size (raw / unique) | Pattern-set comparison | Maximum emitted-pattern support by size |
|---|---|---|---|---|
| Parent (5 / 7) | d2, s1 | W: d1 1/1, d2 1/1; PM: d2 4/3 | Single: PARTIALLY SAME, J=0.250, common/W-only/PM-only=1/1/2; cumulative: PARTIALLY SAME, J=0.500, 2/0/2 | W keys: d1 4, d2 2; PM valuations: d2 7 |
| Ugly-sodaDrinker (60 / 20) | d1, s1 | W: d1 5/5; PM: d1 5/5 | SAME, J=1.000 (5/5) | W keys: d1 20; PM valuations: d1 20 |
| Ugly-sodaDrinker (60 / 20) | d2, s2 | W: d1 5/5, d2 9/9; PM: d2 9/9 | Single: PARTIALLY SAME, J=0.643, 9/5/0; cumulative: SAME, J=1.000, 14/0/0 | W keys: d1 20, d2 10; PM valuations: d2 10 |
| Ugly-sodaDrinker (60 / 20) | d3, s2 | W: d1 5/5, d2 9/9, d3 6/6; PM: d3 6/6 | Single: PARTIALLY SAME, J=0.300, 6/14/0; cumulative: SAME, J=1.000, 20/0/0 | W keys: d1 20, d2 10, d3 5; PM valuations: d3 5 |
| Small (100 / 30) | d1, s2; baseline and aligned | W: d1 13/13; PM baseline: d1 0/0; PM aligned: d1 13/13 | Baseline: WARMR ONLY, J=0, 0/13/0; aligned: SAME, J=1.000, 13/0/0 | W keys: d1 12; PM aligned valuations: d1 12; baseline emitted none |
| Small (100 / 30) | d2, s2, baseline | W: d1 13/13, d2 0/0; PM: d2 0/0 | Single and cumulative: WARMR ONLY, J=0, 0/13/0 | W keys: d1 12; neither miner emitted size-2 patterns |
| Medium (1,000 / 150) | d1, s5; baseline and aligned | W: d1 28/28; PM baseline: d1 3/3; PM aligned: d1 28/28 | Baseline: PARTIALLY SAME, J=0.107, 3/25/0; aligned: SAME, J=1.000, 28/0/0 | W keys: d1 94; PM valuations: d1 198 (baseline and aligned) |
| Large (5,000 / 400) | d1, s5; baseline and aligned | W: d1 57/57; PM baseline: d1 3/3; PM aligned: d1 57/57 | Baseline: PARTIALLY SAME, J=0.053, 3/54/0; aligned: SAME, J=1.000, 57/0/0 | W keys: d1 392; PM valuations: d1 1,604 (baseline and aligned) |
| Large (5,000 / 400) | d2, s5, depth-2 probe | W: d1 57/57, d2 9/9; PM: d2 35/32 | PARTIALLY SAME, J=0.101, 9/57/23 | W keys: d1 392, d2 392; PM valuations: d2 44,076 |
| Very Large (10,000 / 800) | d1, s5; baseline and aligned | W: d1 104/104; PM baseline: d1 3/3; PM aligned: d1 104/104 | Baseline: PARTIALLY SAME, J=0.029, 3/101/0; aligned: SAME, J=1.000, 104/0/0 | W keys: d1 779; PM valuations: d1 3,148 (baseline and aligned) |
| Very Large (10,000 / 800) | d2, s5, depth-2 probe | W: d1 104/104, d2 9/9; PM: d2 30/27 | PARTIALLY SAME, J=0.069, 9/104/18 | W keys: d1 779, d2 779; PM valuations: d2 158,924 |

**Runtime and Peak Memory**

| Dataset (facts) | Depth and mode | WARMR wall ms, median (min-max) | Pattern Miner wall ms, median (min-max) | WARMR RSS KiB, median (min-max) | Pattern Miner RSS KiB, median (min-max) |
|---|---|---:|---:|---:|---:|
| Parent (5) | d2, s1 | 141.19 (129.17-1,146.66) | 37.09 (35.04-39.87) | 8,072 (8,024-8,176) | 7,144 (6,868-7,352) |
| Ugly-sodaDrinker (60) | d1, s1 | 128.11 (120.48-299.85) | 18.05 (17.40-30.01) | 8,088 (7,976-8,216) | 6,852 (6,772-7,088) |
| Ugly-sodaDrinker (60) | d2, s2 | 145.12 (139.93-156.89) | 74.10 (66.09-81.69) | 8,088 (8,040-8,192) | 7,588 (7,508-7,744) |
| Ugly-sodaDrinker (60) | d3, s2 | 137.96 (132.59-260.92) | 151.85 (143.05-168.12) | 8,088 (7,976-8,200) | 8,124 (8,004-8,236) |
| Small (100) | d1, s2 | 137.18 (124.19-152.99) | Baseline 12.69 (11.95-17.05); aligned timing not recorded | 8,040 (7,976-8,088) | Baseline 6,880 (6,756-7,172); aligned RSS not recorded |
| Small (100) | d2, s2, baseline | 132.32 (130.90-166.47) | 15.54 (12.32-17.29) | 8,144 (8,088-8,200) | 7,044 (6,772-7,072) |
| Medium (1,000) | d1, s5 | 170.96 (164.31-367.56) | Baseline 19.49 (18.00-23.46); aligned 48.03 ms (one timing, no range) | 8,008 (7,996-8,096) | Baseline 6,960 (6,852-7,108); aligned RSS not recorded |
| Large (5,000) | d1, s5 | 359.21 (357.09-863.02) | Baseline 29.35 (28.17-116.96); aligned 100.12 (92.58-108.60) | 8,136 (8,096-8,136) | Baseline 7,632 (7,556-7,680); aligned 7,752 (7,656-7,808) |
| Large (5,000) | d2, s5, depth-2 probe | 714.91 (696.74-779.35) | 2,395.26 (2,315.36-2,551.73) | 8,124 (8,088-8,244) | 8,056 (7,944-8,088) |
| Very Large (10,000) | d1, s5 | 703.30 (689.74-771.16) | Baseline 42.75 (40.23-49.42); aligned 186.81 (173.78-199.16) | 10,052 (10,028-10,052) | Baseline 8,268 (8,132-8,356); aligned 8,388 (8,240-8,460) |
| Very Large (10,000) | d2, s5, depth-2 probe | 1,460.38 (1,396.11-1,519.96) | 7,693.49 (7,353.28-8,108.40) | 10,168 (9,384-10,208) | 8,460 (8,368-8,548) |

`W` means WARMR and `PM` means Pattern Miner MM2. In the support column, WARMR counts distinct keys while Pattern Miner counts satisfying valuations; these are different units. The reported support maximum is the largest support attached to an emitted pattern at that size, not the total number of candidate evaluations or total work. The raw artifacts do not record a run-wide candidate/evaluation counter. Missing values are marked not recorded, never inferred. Dataset keys are 7 Parent individuals, 20 Ugly people, and 30/150/400/800 keys for Small/Medium/Large/Very Large.

Source files: [baseline run summary](../results/independent-validation/baseline_runs_summary.csv), [extended run summary](../results/extended-validation/extended_runs_summary.csv), [pattern comparison summary](../results/extended-validation/unified_pattern_comparison.csv), and [controlled aligned results](../results/independent-validation/controlled_experiments/controlled_results.json). In the depth-1 aligned comparisons, the WARMR timing/RSS is the same baseline run, not an additional execution.

Recorded maximum depths are Parent d2, Ugly-sodaDrinker d3, Small d2, Medium d1, Large d2, and Very Large d2. No results are recorded for Parent d3+, Small d3+, Medium d2+, or Large/Very Large d3+; these missing runs are not represented as zero-pattern results.

**Why the gaps appear**

- **Candidate scope explains the depth-1 baseline gaps.** WARMR receives its full bias, while baseline Pattern Miner receives only three relational seeds on Small through Very Large. Aligned depth-1 seeds recover exact pattern identity where recorded. Baseline Pattern Miner’s lower runtime therefore does not represent equal output work.
- **Depth outputs differ.** WARMR emits patterns at all sizes up to its maximum depth; standalone Pattern Miner emits only patterns at the requested size. That is why the table gives counts by actual size and why cumulative comparisons are listed separately for Parent and Ugly.
- **The depth-2 valuation spikes match broad joins.** Pattern Miner reports up to 44,076 valuations for a Large fan-out pattern and 158,924 for a Very Large one. The latter is the `Friend` star around the high-degree `person_0000` hub, not a run-wide evaluation total. WARMR's support is distinct key entities with an existential witness, so its support values are not directly comparable to those valuation counts.
- **Runtime separates sharply on the measured depth-2 probes.** Pattern Miner is 3.35x slower than WARMR on Large and 5.27x slower on Very Large by median wall time. These probes also search different candidate spaces: Pattern Miner checks connected joins; WARMR checks nine directed Level-2 chains. This scope difference, plus full join-match enumeration, explains the observed direction without claiming a universal ranking.
- **Peak memory does not track the largest support value.** The measured depth-2 RSS is similar on Large and lower for Pattern Miner on Very Large despite its larger valuation count. RSS records process peak memory, not the number of matches visited; the benchmark does not include memory profiling that would attribute this difference to a specific internal structure.
- **Aligned depth-1 timing favors Pattern Miner in the larger measured cases.** On Large, the aligned medians are 100.12 ms vs. 359.21 ms; on Very Large, 186.81 ms vs. 703.30 ms. The Medium aligned value is one stored timing without a range, and Small has no aligned timing/RSS record, so those are not presented as repeated-run comparisons.

The seven original baseline configurations were deterministic across five repetitions. A host-MORK sanity check also returned the same WARMR pattern counts for Parent and Ugly d3; see the environment and compatibility notes above.

## 8. Pattern identity results

### Parent, depth 2

WARMR produced 2 unique patterns:

- `((parent (var 0) (var 1)))`, support 4
- `((parent (var 0) (var 1)) (parent (var 1) (var 2)))`, support 2

Pattern Miner `main` produced 4 raw size-2 patterns, which normalize to 3 unique patterns:

- `((parent (var 0) (var 1)) (parent (var 0) (var 2)))`, support 7
- `((parent (var 0) (var 1)) (parent (var 1) (var 2)))`, support 3
- `((parent (var 0) (var 1)) (parent (var 2) (var 0)))`, support 3
- `((parent (var 0) (var 1)) (parent (var 2) (var 1)))`, support 5

The chain pattern is also emitted as `((parent (var 0) (var 1)) (parent (var 2) (var 0)))`. Swapping atoms and applying variable permutation makes this isomorphic to `((parent (var 0) (var 1)) (parent (var 1) (var 2)))`.

A cumulative Pattern Miner run containing depths 1 and 2 produces 5 raw patterns and 4 unique patterns.

### Ugly-sodaDrinker

- Depth 1: both systems return the same 5 constants: `human`, `man`, `woman`, `ugly`, and `sodaDrinker`.
- Depth 2: a single Pattern Miner run returns 9 size-2 patterns. Combined with the 5 depth-1 patterns, it returns the same 14 patterns as WARMR.
- Depth 3: a single Pattern Miner run returns 6 size-3 patterns. Combined with depths 1 and 2, it returns the same 20 patterns as WARMR.

For the cumulative comparisons, Jaccard similarity is 1.000 at depths 1, 2, and 3.

### Small and Medium

- Small returns 13 WARMR patterns but 0 baseline Pattern Miner patterns.
- Medium returns 28 WARMR patterns but 3 baseline Pattern Miner patterns.

## 9. Set comparison summary

The complete set comparison for every recorded dataset, depth, and mode is included in the Section 7 matrix. The following sections focus on pattern examples, support validation, and causes of differences rather than repeating summary counts.

## 10. Independent support validation

Across the seven baseline configurations, 71 pattern evaluations were checked: 68 WARMR evaluations and 25 Pattern Miner single-run evaluations, or 40 cumulative Pattern Miner evaluations. The independent evaluator found no mismatches (`W_bad = 0`, `PM_bad = 0`).

| Canonical pattern | Dataset | WARMR support | Expected WARMR support | Pattern Miner support | Independent expected support | Result |
|---|---|---:|---:|---:|---:|---|
| `((parent (var 0) (var 1)))` | Parent | 4 / 7 | 4 / 7 | 5 at cumulative d=1 | 5 valuations | Valid; key versus valuation |
| `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` | Parent | 2 / 7 | 2 / 7 | 3, twice due to duplicate | 3 valuations | Valid support; PM duplicate |
| `((parent (var 0) (var 1)) (parent (var 0) (var 2)))` | Parent | — | 4 / 7 | 7 | 7 valuations | Valid, PM only |
| `((parent (var 0) (var 1)) (parent (var 2) (var 1)))` | Parent | — | 4 / 7 | 5 | 5 valuations | Valid, PM only |
| `((Inheritance (var 0) human))` | Ugly, 60 facts | 20 / 20 | 20 / 20 | 20 | 20 valuations | Valid |
| `((Inheritance (var 0) man) (Inheritance (var 0) ugly))` | Ugly, 60 facts | 5 / 20 | 5 / 20 | 5 | 5 valuations | Valid |
| `((Inheritance (var 0) human) (Inheritance (var 0) man) (Inheritance (var 0) sodaDrinker))` | Ugly, 60 facts | 5 / 20 | 5 / 20 | 5 | 5 valuations | Valid |
| `((HasSkill (var 0) mining))` | Small, 100 facts | 12 / 30 | 12 / 30 | 12 in aligned run | 12 | Valid |
| `((MemberOf (var 0) org_00))` | Small, 100 facts | 3 / 30 | 3 / 30 | 3 in aligned run | 3 | Valid |
| `((Parent (var 0) (var 1)))` | Medium, 1,000 facts | 94 / 150 | 94 / 150 | 198 | 198 valuations | Valid; one-to-many |
| `((Friend (var 0) (var 1)))` | Medium, 1,000 facts | 88 / 150 | 88 / 150 | 146 | 146 valuations | Valid; one-to-many |
| `((WorksWith (var 0) (var 1)))` | Medium, 1,000 facts | 59 / 150 | 59 / 150 | 72 | 72 valuations | Valid; one-to-many |
| `((HasSkill (var 0) rust))` | Medium, 1,000 facts | 40 / 150 | 40 / 150 | 40 in aligned run | 40 | Valid |

### Why the Parent fan-out has 7 valuations

Pattern Miner counts homomorphic conjunction matching, where distinct variables may bind to the same value. For `((parent X Y) (parent X Z))` on the five-fact dataset:

- abel: $1^2 = 1$
- hana: $2^2 = 4$
- bereket: $1^2 = 1$
- sara: $1^2 = 1$

The total is `7` valuations.

## 11. Why the Parent results differ

WARMR uses `family-bias.metta` with mode `parent ((+ person) (- person))`. The search follows a chain rule, connecting the next `(var 1)` to `(var 2)`. It does not generate both branching forms or the input-mode violation in the reverse branch.

Pattern Miner expands every connected slot pairing for `(parent $x $y)`. It produces:

- out-branch: support 7
- chain: support 3
- inverse-ordered chain: support 3
- in-branch: support 5

The Pattern Miner duplicate is caused by sorting atoms before alpha-renaming. This can leave isomorphic patterns with variable numbers in different positions.

### Key denominator check

- `family-keys.metta` contains 7 individuals. WARMR reported relative support `2/7 = 0.2857`.
- `datasets/base-parent/parent_keys_tuples.metta` contains 5 parent pairs. WARMR returned 0 frequent patterns because `family-bias.metta` matches individual `positive_example` values to the first slot of `parent/2`.
- A SWI-Prolog oracle with `min_freq=2` and `key_index(1)` found 3 complete substitutions:
  - `[abel, hana, sami]`
  - `[abel, hana, lidiya]`
  - `[bereket, sara, noah]`
- There are 2 distinct ancestor keys: `[abel, bereket]`.

The earlier `2/5 = 0.40` pair-key ratio was therefore theoretical for that pair-key formulation, not the ratio returned by the MORK WARMR executable.

## 12. Why the Ugly-sodaDrinker results match

The 60-fact and 59-fact datasets differ by the fact `(Inheritance Allen human)`.

- The benchmark runner uses the 60-fact file for both miners.
- Pattern Miner’s own 59-fact copy has one fewer human person and may report human-related supports of 19 instead of 20, 9 instead of 10, and 4 instead of 5.
- Even with that dataset difference, the 59-fact copy still produces 5 depth-1 patterns, 9 depth-2 patterns, and 6 depth-3 patterns, for 20 cumulative patterns.

The output syntax differs slightly:

- WARMR wraps constants as `(const human)` and uses `default_attr_lt` ordering.
- Pattern Miner emits bare constants and uses `sort-atom` ordering.

After unwrapping constants and normalizing conjunction order, the pattern bodies are identical.

Support matches because every candidate binds at most one valuation per person: there is at most one fact for a person and constant pair.

### Integrated miner behavior

Running `frequent-pattern-miner.metta` directly with `(Inheritance $x $y)` at depth 3 and support 2 generated:

- 26 iterative patterns
- 672 size-3 expanded patterns
- Ungrounded and person-constant patterns in addition to the standalone results

This demonstrates a large search-space difference between curation of standalone seeds and integrated discovery.

## 13. Small dataset diagnosis

The baseline mismatch is explained by three facts:

1. `datasets/small/small.metta` has only `HasSkill`, `LivesIn`, and `MemberOf` facts.
2. The baseline runner seeded Pattern Miner with `Parent`, `Friend`, and `WorksWith`, which do not occur in the dataset.
3. WARMR hardcodes `attribute` constant refinement, so the small depth-2 run returns the same 13 depth-1 patterns as depth 1.

The controlled aligned run supplied the 14 constant-grounded seeds from `small_bias.metta` to standalone Pattern Miner. It found 13 patterns and matched WARMR exactly:

- Jaccard similarity: 1.000
- 13 of 13 patterns matched
- Numerical supports matched

Running Pattern Miner integrated from `HasSkill`, `LivesIn`, and `MemberOf` generated 36 patterns:

- 13 matched WARMR patterns
- 3 generic predicate patterns
- 20 person-constant patterns
- Jaccard similarity: 13/36 = 0.361

## 14. Medium dataset diagnosis

The baseline mismatch is also configuration-based:

- The Medium dataset contains all six predicates.
- WARMR searches all six and represents 28 patterns, including 3 relational patterns and 25 constant-grounded patterns.
- The baseline Pattern Miner runner supplied only 3 relational seeds: `Parent`, `Friend`, and `WorksWith`.

The 3 shared predicates have different supports:

| Predicate | WARMR distinct-key support | Pattern Miner valuation support |
|---|---:|---:|
| `Parent` | 94 | 198 |
| `Friend` | 88 | 146 |
| `WorksWith` | 59 | 72 |

When standalone Pattern Miner was supplied with all 28 aligned seeds, it produced 28 patterns in 48.03 ms and matched WARMR exactly with Jaccard similarity 1.000.

When integrated Pattern Miner used six generic predicate seeds, it produced 40 patterns in 2,748.43 ms:

- all 28 WARMR patterns
- 12 additional patterns
- Jaccard similarity: 28/40 = 0.700

## 15. Configuration compatibility

| Configuration | Dataset | Predicates | Seeds or bias | Support | Comparison status |
|---|---|---|---|---|---|
| Parent d=2 | Identical 5-fact data | Identical `parent/2` | Divergent candidate spaces; PM omits depth 1 on a single run | Key bindings versus homomorphic valuations | Partial comparison |
| Ugly d=1 to d=3 | Identical only when both use the 60-fact file | Identical `Inheritance/2` | Aligned constants; PM must accumulate depths | Equivalent for one valuation per key | Comparable; cumulative J=1.000 |
| Small d=1 and d=2 | Identical 100-fact data | Broken in baseline; PM only uses absent seeds | WARMR depth 2 is blocked by hardcoded attribute refinement | Equivalent after alignment | Invalid baseline; J=1.000 in aligned d=1 test |
| Medium d=1 | Identical 1,000-fact data | PM baseline covers 3 of 6 predicates | 28 WARMR bias slots versus 3 PM seeds | Divergent on one-to-many predicates | Mismatched baseline; J=1.000 when aligned |

## 16. Expressiveness tests

All eight categories were executed directly for both systems.

| Test | WARMR result | Pattern Miner result | Conclusion |
|---|---|---|---|
| Relational chain `parent(X,Y), parent(Y,Z)` | Found chain; key support 2 | Found 4 raw patterns, 3 unique; chain support 3, with one duplicate | Chain is found by both; PM also finds branching patterns |
| Variable fan-out `parent(X,Y), parent(X,Z)` | Omitted | Found support 7 | WARMR omits it as key-redundant |
| Constant branching `Inheritance(X,man), Inheritance(X,ugly)` | Found support 5 | Found support 5 | Exact match |
| Slot-1 constant `parent(abel,Y)` | 0 patterns | Standalone depth 1: support 2; integrated mode also found it | WARMR CLI does not generate slot-1 constants |
| Repeated variable `parent(X,X)` | 0 patterns | Standalone seed found support 1; integrated generic seed found 0 repeated-variable patterns | WARMR lacks repeated-variable handling; PM standalone handles it |
| Reverse edge `parent(X,Y), parent(Y,X)` | Returned chain; 0 reverse cycle | Found support 2 | PM supports the reverse cycle; WARMR CLI does not |
| Cross-predicate chain `Parent(X,Y), Friend(Y,Z)` | Found support 2 | Found support 2 plus 4 same-predicate pairs | Both find the common cross-predicate pattern |
| Nested terms `Relation(Person(A),Person(H))` | Treated `Person(...)` as opaque; found support 2 | Standalone found support 2; integrated shallow abstraction found 14 expanded patterns | Integrated PM can abstract nested subterms |
| 3-ary and 4-ary relations | 3-ary: 6 patterns; 4-ary: 10 raw and 8 unique | Depth 1 counted both seeds; depth 2 produced 0 patterns | PM counts arity at depth 1 but does not expand at depth 2; WARMR duplicate 4-ary Level-2 patterns |

The original expressiveness script was incomplete: it did not execute WARMR Test B or C, left Test A empty, and did not execute MORK for `/tmp/test_b_warmr.metta`. The direct executions above replace those unexecuted assumptions.

## 17. Main limitations

1. **MORK dependency.** Pattern Miner `main` requires `count-fast`, which was absent from the host binary. The isolated build used the exact pinned MORK ecosystem commits.
2. **Timing scope.** Measurements include the shell wrapper, MORK startup, parsing, execution, and stdout dump. They do not isolate the mining algorithm alone.
3. **Timer resolution.** `/usr/bin/time -v` reports CPU at 0.01-second resolution.
4. **Hypothesis-space differences.** WARMR uses explicit modes and bias declarations. Pattern Miner standalone uses explicit seeds, while integrated Pattern Miner searches a broader space.
5. **Canonicalization issues.** Pattern Miner has a sort-before-alpha-normalization duplicate. WARMR has symmetry issues in 4-ary branching.
6. **Scope of the initial runs.** Large and Very Large were not included in the initial baseline validation described in sections 1–21. Their separate extended benchmark results are reported in section 22.

## 18. How to interpret performance

For the tested workloads, WARMR had a relatively stable end-to-end wall time of 128–171 ms and used 8.0–8.1 MB RSS.

Pattern Miner standalone increased from 18.05 ms at Ugly depth 1 to 74.10 ms at depth 2 and 151.85 ms at depth 3. Its RSS increased from 6.85 MB to 8.12 MB. It overtook WARMR's 137.96 ms depth-3 wall time in this run.

Integrated Pattern Miner was much slower than standalone Pattern Miner:

- Medium integrated: 2,748.43 ms
- Medium standalone with 28 aligned seeds: 48.03 ms

These numbers describe one host and small datasets. They should not be generalized as universal algorithmic speed rankings.

## 19. Conclusions

1. The prior report's branch and MORK information needs updating. Pattern Miner `main` requires `count-fast` and returns patterns only at `MAX-SIZE`.
2. The Small dataset metadata and baseline seeds were incorrect or mismatched.
3. The Parent count differs because WARMR and Pattern Miner generate different candidate spaces and count different kinds of support.
4. Pattern Miner has one confirmed isomorphic duplicate on the Parent workload.
5. Ugly-sodaDrinker pattern sets match exactly when depth outputs are accumulated: Jaccard 1.000 at depths 1, 2, and 3.
6. Small and Medium achieve Jaccard 1.000 after Pattern Miner seeds are aligned with the WARMR bias.
7. WARMR does not directly discover several expressiveness cases claimed in the earlier report. The direct executions confirm no slot-1 constant support, no repeated variable, and no reverse edge.

## 20. Reproduce the validation

Run from `/home/hope/Projects/warmr-pattern-miner-benchmark` with the compatible MORK binary at `/tmp/mork-build/MORK/target/release/mork`.

```bash
# Create an isolated MORK build
mkdir -p /tmp/mork-build
cp -a /home/hope/Projects/MORK /tmp/mork-build/MORK
rm -rf /tmp/mork-build/MORK/target
git -C /tmp/mork-build/MORK checkout -- .
rm -f /tmp/mork-build/MORK/kernel/src/helper_ext.rs
ln -s /home/hope/Projects/PathMap /tmp/mork-build/PathMap

bash /home/hope/Projects/Pattern-miner-mm2/scripts/setup-mork-mm2-deps.sh \
  /tmp/mork-build/MORK \
  /home/hope/Projects/MM2-Helper \
  /home/hope/Projects/mm2-stdlib

(cd /tmp/mork-build/MORK/kernel && cargo +nightly build --release --offline)

# Run five-repetition baseline validation and support verification
python3 scripts/run_independent_validation.py

# Run controlled aligned and expressiveness tests
python3 scripts/run_controlled_and_expressiveness.py
```

## 21. Result files and scripts

- [`scripts/validate_patterns.py`](../scripts/validate_patterns.py): parsing, canonicalization, set comparison, and support oracle
- [`scripts/run_independent_validation.py`](../scripts/run_independent_validation.py): five-repetition baseline runner
- [`scripts/run_controlled_and_expressiveness.py`](../scripts/run_controlled_and_expressiveness.py): aligned, Oracle, and expressiveness runs
- [`results/independent-validation/environment.json`](../results/independent-validation/environment.json): host, repository, and binary details
- [`results/independent-validation/mork_compatibility_failure.log`](../results/independent-validation/mork_compatibility_failure.log): host-binary failure
- [`results/independent-validation/pm_main_selftest.log`](../results/independent-validation/pm_main_selftest.log): compatible-build self-test
- [`baseline_runs_summary.csv`](../results/independent-validation/baseline_runs_summary.csv): baseline performance and pattern summary
- [`baseline_runs_summary.json`](../results/independent-validation/baseline_runs_summary.json): baseline machine-readable summary
- [`warmr_orig_mork_check.json`](../results/independent-validation/warmr_orig_mork_check.json): WARMR sanity check on the host MORK
- [`all_comparisons_summary.json`](../results/independent-validation/pattern_comparisons/all_comparisons_summary.json): all pattern comparisons
- [`controlled_results.json`](../results/independent-validation/controlled_experiments/controlled_results.json): alignment and Oracle experiments
- [`expressiveness_results.json`](../results/independent-validation/expressiveness_tests/expressiveness_results.json): expressiveness test records

---

## 22. Extended Benchmark Results: Large and Very Large Datasets

This section extends the independent validation above (`main` branches: `warmr-experiment` `2a59963`, `Pattern-miner-mm2` `153afda`, benchmark repo `0bbad4f`, compatible MORK build `/tmp/mork-build/MORK/target/release/mork` from `MORK 5464713` + `PathMap 233fbba` + `MM2-Helper 2e6189b` + `mm2-stdlib 6983ca3`) to the previously unexecuted **Large (`5,000` facts)** and **Very Large (`10,000` facts)** synthetic datasets.

> All numbers below are **Measured** across 5 independent repetitions per configuration (`timeout=60 s` per run) and **Validated** against the datasets via [`results/extended-validation/support_validation_all.json`](../results/extended-validation/support_validation_all.json).

### 22.1 Experimental Setup and Exact Configurations

| Tag | Mode | Dataset (`Facts`, `People`) | Depth / `MAX-SIZE` | Min Support | WARMR Configuration | Pattern-miner-MM2 Seeds |
|---|---|---|---:|---:|---|---|
| `large_d1_s5` | Baseline-style (matches `medium_d1_s5`) | `large.metta` (`5,000`, `400`) | `1` | `5` | `large_keys.metta` (`400` keys), `large_bias.metta` (`6` preds, `54` constants) | `3` relational seeds: `(Parent $x $y)`, `(Friend $x $y)`, `(WorksWith $x $y)` |
| `large_aligned_d1_s5` | Aligned fair comparison | `large.metta` (`5,000`, `400`) | `1` | `5` | Same WARMR run as `large_d1_s5` | `57` aligned seeds (`3` relational + `54` constant-grounded from `large_bias.metta`) |
| `large_d2_s5` | Depth-2 scalability probe | `large.metta` (`5,000`, `400`) | `2` | `5` | `large_keys.metta`, `large_bias.metta`, `--max-length 2` | `3` relational seeds: `(Parent $x $y)`, `(Friend $x $y)`, `(WorksWith $x $y)` |
| `very_large_d1_s5` | Baseline-style (matches `medium_d1_s5`) | `very_large.metta` (`10,000`, `800`) | `1` | `5` | `very_large_keys.metta` (`800` keys), `very_large_bias.metta` (`6` preds, `101` constants) | `3` relational seeds: `(Parent $x $y)`, `(Friend $x $y)`, `(WorksWith $x $y)` |
| `very_large_aligned_d1_s5` | Aligned fair comparison | `very_large.metta` (`10,000`, `800`) | `1` | `5` | Same WARMR run as `very_large_d1_s5` | `104` aligned seeds (`3` relational + `101` constant-grounded from `very_large_bias.metta`) |
| `very_large_d2_s5` | Depth-2 scalability probe | `very_large.metta` (`10,000`, `800`) | `2` | `5` | `very_large_keys.metta`, `very_large_bias.metta`, `--max-length 2` | `3` relational seeds: `(Parent $x $y)`, `(Friend $x $y)`, `(WorksWith $x $y)` |

Exact execution commands:

```bash
# WARMR (example: large_d1_s5; MORK_BIN=/tmp/mork-build/MORK/target/release/mork)
/home/hope/Projects/warmr-experiment/scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_bias.metta \
  --min-support 5 --max-length 1 --dataset-id large_d1_s5

# Pattern-miner-MM2 (example: large_d1_s5)
/tmp/mork-build/MORK/target/release/mork run \
  results/extended-validation/runners/pm_large_d1_s5.metta \
  --aux-path datasets/large/large.metta \
  --aux-path /home/hope/Projects/Pattern-miner-mm2/src/common-utils/utils.metta \
  --aux-path /home/hope/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta
```

All runs exited with code `0`, `0` timeouts, `100%` output completeness (`all_complete = True`), and identical canonical pattern sets across all 5 repetitions (`deterministic_across_reps = True`).

### 22.2 Large Dataset Results (`5,000` Facts)

The consolidated Section 7 matrix contains the measured counts, comparison results, runtime, and RSS for Large d1 baseline/aligned runs and the d2 probe. Pattern structure and self-loop details remain in Sections 22.8-22.11.

### 22.3 Very Large Dataset Results (`10,000` Facts)

The consolidated Section 7 matrix contains the measured counts, comparison results, runtime, and RSS for Very Large d1 baseline/aligned runs and the d2 probe. The high-support d2 fan-out example is discussed below with its exact reported valuation count.

### 22.4 Wall-Clock and CPU-Time Method

**Methodology:** Wall-clock time was measured via Python `time.perf_counter()` around each end-to-end `/usr/bin/time -v` invocation (including shell wrapper, MORK startup, `.metta` parsing, mining, and stdout dump). CPU time (`user + sys`) and peak RSS were parsed from `/usr/bin/time -v` (`0.01 s` timer quantization).

The Section 7 matrix reports the median and observed min-max for each repeated-run configuration. Full individual repetition records remain in [`extended_runs_summary.json`](../results/extended-validation/extended_runs_summary.json) and [`raw_runs/`](../results/extended-validation/raw_runs/).

### 22.5 Memory / RSS Method

Peak resident set size was collected from `/usr/bin/time -v`. The Section 7 matrix reports median and observed min-max in KiB; the individual measurements are retained in the extended raw-run artifacts.

### 22.6 Number of Discovered Patterns and Support Validation

Every discovered pattern across the six extended configurations was independently checked against the Large and Very Large datasets. The validator reported no support mismatches (`W_bad = 0`, `PM_bad = 0`); the measured pattern totals and raw/unique counts are in Section 7.

### 22.7 Unified Benchmark Comparison with Discovered Pattern Comparison Column

The complete comparison matrix, including aligned and baseline modes, is now consolidated in Section 7. The source CSV and JSON remain available in [`results/extended-validation/`](../results/extended-validation/).

### 22.8 Actual WARMR Output Examples (Large and Very Large)

**Large `d=1` (`large_d1_s5`, `57` total patterns — `9` representative lines shown below, `48` omitted; complete file: [`large_d1_s5_warmr_patterns.txt`](../results/extended-validation/pattern_outputs/large_d1_s5_warmr_patterns.txt)):**

```text
(warmr_pattern (id (cand_l1 ai)) (length 1) (body ((HasSkill (var 0) (const ai)))) (absolute_support 92) (relative_support 92 400) (classification frequent) (dataset large_d1_s5) (min_support 5))
(warmr_pattern (id (cand_l1 db)) (length 1) (body ((HasSkill (var 0) (const db)))) (absolute_support 99) (relative_support 99 400) (classification frequent) (dataset large_d1_s5) (min_support 5))
(warmr_pattern (id (cand_l1 city_00)) (length 1) (body ((LivesIn (var 0) (const city_00)))) (absolute_support 21) (relative_support 21 400) (classification frequent) (dataset large_d1_s5) (min_support 5))
(warmr_pattern (id (cand_l1 org_00)) (length 1) (body ((MemberOf (var 0) (const org_00)))) (absolute_support 16) (relative_support 16 400) (classification frequent) (dataset large_d1_s5) (min_support 5))
(warmr_pattern (id (cand_l1 Friend var1)) (length 1) (body ((Friend (var 0) (var 1)))) (absolute_support 392) (relative_support 392 400) (classification frequent) (dataset large_d1_s5) (min_support 5))
(warmr_pattern (id (cand_l1 Parent var1)) (length 1) (body ((Parent (var 0) (var 1)))) (absolute_support 313) (relative_support 313 400) (classification frequent) (dataset large_d1_s5) (min_support 5))
(warmr_pattern (id (cand_l1 WorksWith var1)) (length 1) (body ((WorksWith (var 0) (var 1)))) (absolute_support 370) (relative_support 370 400) (classification frequent) (dataset large_d1_s5) (min_support 5))
```

**Large `d=2` Level-2 chains (`large_d2_s5`, all `9` Level-2 lines shown; `57` Level-1 lines omitted; complete file: [`large_d2_s5_warmr_patterns.txt`](../results/extended-validation/pattern_outputs/large_d2_s5_warmr_patterns.txt)):**

```text
(warmr_pattern (id (cand_l2_chain Friend Friend)) (length 2) (body ((Friend (var 0) (var 1)) (Friend (var 1) (var 2)))) (absolute_support 392) (relative_support 392 400) (classification frequent) (dataset large_d2_s5) (min_support 5))
(warmr_pattern (id (cand_l2_chain Friend Parent)) (length 2) (body ((Friend (var 0) (var 1)) (Parent (var 1) (var 2)))) (absolute_support 382) (relative_support 382 400) (classification frequent) (dataset large_d2_s5) (min_support 5))
(warmr_pattern (id (cand_l2_chain Friend WorksWith)) (length 2) (body ((Friend (var 0) (var 1)) (WorksWith (var 1) (var 2)))) (absolute_support 391) (relative_support 391 400) (classification frequent) (dataset large_d2_s5) (min_support 5))
(warmr_pattern (id (cand_l2_chain Parent Friend)) (length 2) (body ((Parent (var 0) (var 1)) (Friend (var 1) (var 2)))) (absolute_support 308) (relative_support 308 400) (classification frequent) (dataset large_d2_s5) (min_support 5))
(warmr_pattern (id (cand_l2_chain Parent Parent)) (length 2) (body ((Parent (var 0) (var 1)) (Parent (var 1) (var 2)))) (absolute_support 279) (relative_support 279 400) (classification frequent) (dataset large_d2_s5) (min_support 5))
(warmr_pattern (id (cand_l2_chain Parent WorksWith)) (length 2) (body ((Parent (var 0) (var 1)) (WorksWith (var 1) (var 2)))) (absolute_support 302) (relative_support 302 400) (classification frequent) (dataset large_d2_s5) (min_support 5))
(warmr_pattern (id (cand_l2_chain WorksWith Friend)) (length 2) (body ((WorksWith (var 0) (var 1)) (Friend (var 1) (var 2)))) (absolute_support 369) (relative_support 369 400) (classification frequent) (dataset large_d2_s5) (min_support 5))
(warmr_pattern (id (cand_l2_chain WorksWith Parent)) (length 2) (body ((WorksWith (var 0) (var 1)) (Parent (var 1) (var 2)))) (absolute_support 350) (relative_support 350 400) (classification frequent) (dataset large_d2_s5) (min_support 5))
(warmr_pattern (id (cand_l2_chain WorksWith WorksWith)) (length 2) (body ((WorksWith (var 0) (var 1)) (WorksWith (var 1) (var 2)))) (absolute_support 370) (relative_support 370 400) (classification frequent) (dataset large_d2_s5) (min_support 5))
```

**Very Large `d=1` (`very_large_d1_s5`, `104` total patterns — `6` representative lines shown below, `98` omitted; complete file: [`very_large_d1_s5_warmr_patterns.txt`](../results/extended-validation/pattern_outputs/very_large_d1_s5_warmr_patterns.txt)):**

```text
(warmr_pattern (id (cand_l1 ai)) (length 1) (body ((HasSkill (var 0) (const ai)))) (absolute_support 220) (relative_support 220 800) (classification frequent) (dataset very_large_d1_s5) (min_support 5))
(warmr_pattern (id (cand_l1 db)) (length 1) (body ((HasSkill (var 0) (const db)))) (absolute_support 179) (relative_support 179 800) (classification frequent) (dataset very_large_d1_s5) (min_support 5))
(warmr_pattern (id (cand_l1 rust)) (length 1) (body ((HasSkill (var 0) (const rust)))) (absolute_support 186) (relative_support 186 800) (classification frequent) (dataset very_large_d1_s5) (min_support 5))
(warmr_pattern (id (cand_l1 Friend var1)) (length 1) (body ((Friend (var 0) (var 1)))) (absolute_support 779) (relative_support 779 800) (classification frequent) (dataset very_large_d1_s5) (min_support 5))
(warmr_pattern (id (cand_l1 Parent var1)) (length 1) (body ((Parent (var 0) (var 1)))) (absolute_support 615) (relative_support 615 800) (classification frequent) (dataset very_large_d1_s5) (min_support 5))
(warmr_pattern (id (cand_l1 WorksWith var1)) (length 1) (body ((WorksWith (var 0) (var 1)))) (absolute_support 743) (relative_support 743 800) (classification frequent) (dataset very_large_d1_s5) (min_support 5))
```

Complete `very_large_d2_s5` WARMR output (`113` patterns): [`very_large_d2_s5_warmr_patterns.txt`](../results/extended-validation/pattern_outputs/very_large_d2_s5_warmr_patterns.txt).

### 22.9 Actual Pattern-miner-MM2 Output Examples (Large and Very Large)

**Large `d=1` baseline (complete, `3/3` lines; [`large_d1_s5_pm_patterns.txt`](../results/extended-validation/pattern_outputs/large_d1_s5_pm_patterns.txt)):**

```text
(expanded-conjunct 1 ((Friend (var 0) (var 1))) 1604)
(expanded-conjunct 1 ((Parent (var 0) (var 1))) 739)
(expanded-conjunct 1 ((WorksWith (var 0) (var 1))) 1040)
```

**Large `d=1` aligned (`57` total — `6` representative lines shown, `51` omitted; complete file: [`large_aligned_d1_s5_pm_patterns.txt`](../results/extended-validation/pattern_outputs/large_aligned_d1_s5_pm_patterns.txt)):**

```text
(expanded-conjunct 1 ((Friend (var 0) (var 1))) 1604)
(expanded-conjunct 1 ((Parent (var 0) (var 1))) 739)
(expanded-conjunct 1 ((LivesIn (var 0) city_00)) 21)
(expanded-conjunct 1 ((HasSkill (var 0) ai)) 92)
(expanded-conjunct 1 ((MemberOf (var 0) org_25)) 16)
(expanded-conjunct 1 ((WorksWith (var 0) (var 1))) 1040)
```

**Large `d=2` (`35` raw total — `10` representative lines shown, `25` omitted; complete file: [`large_d2_s5_pm_patterns.txt`](../results/extended-validation/pattern_outputs/large_d2_s5_pm_patterns.txt)):**

```text
(expanded-conjunct 2 ((Friend (var 0) (var 0)) (Friend (var 0) (var 1))) 194)
(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Friend (var 0) (var 2))) 44076)
(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Friend (var 1) (var 0))) 1417)
(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Friend (var 1) (var 2))) 8461)
(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Friend (var 2) (var 0))) 8461)
(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Friend (var 2) (var 1))) 8002)
(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Parent (var 1) (var 2))) 3079)
(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Parent (var 2) (var 0))) 2561)
(expanded-conjunct 2 ((Parent (var 0) (var 1)) (Parent (var 1) (var 2))) 1334)
(expanded-conjunct 2 ((WorksWith (var 0) (var 1)) (WorksWith (var 1) (var 2))) 3680)
```

**Very Large `d=1` baseline (complete, `3/3` lines; [`very_large_d1_s5_pm_patterns.txt`](../results/extended-validation/pattern_outputs/very_large_d1_s5_pm_patterns.txt)):**

```text
(expanded-conjunct 1 ((Friend (var 0) (var 1))) 3148)
(expanded-conjunct 1 ((Parent (var 0) (var 1))) 1478)
(expanded-conjunct 1 ((WorksWith (var 0) (var 1))) 2204)
```

**Very Large `d=2` (`30` raw total — `8` representative lines shown, `22` omitted; complete file: [`very_large_d2_s5_pm_patterns.txt`](../results/extended-validation/pattern_outputs/very_large_d2_s5_pm_patterns.txt)):**

```text
(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Friend (var 0) (var 2))) 158924)
(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Friend (var 1) (var 0))) 2770)
(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Friend (var 1) (var 2))) 15423)
(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Friend (var 2) (var 0))) 15423)
(expanded-conjunct 2 ((Friend (var 0) (var 1)) (Friend (var 2) (var 1))) 15184)
(expanded-conjunct 2 ((Parent (var 0) (var 1)) (Parent (var 1) (var 2))) 2624)
(expanded-conjunct 2 ((Parent (var 0) (var 1)) (Parent (var 2) (var 0))) 2624)
(expanded-conjunct 2 ((WorksWith (var 0) (var 1)) (WorksWith (var 1) (var 2))) 8258)
```

Complete aligned Very Large `d=1` output (`104` patterns): [`very_large_aligned_d1_s5_pm_patterns.txt`](../results/extended-validation/pattern_outputs/very_large_aligned_d1_s5_pm_patterns.txt).

### 22.10 Normalized Pattern Identity Comparison (Large and Very Large)

- **`large_d1_s5` & `very_large_d1_s5` (Baseline):** `PARTIALLY SAME`. The `3` common patterns are `((Friend (var 0) (var 1)))`, `((Parent (var 0) (var 1)))`, and `((WorksWith (var 0) (var 1)))`. Their supports differ because WARMR counts distinct keys (`392, 313, 370` of `400` on Large; `779, 615, 743` of `800` on Very Large) whereas Pattern Miner counts total matching edges/valuations (`1,604, 739, 1,040` on Large; `3,148, 1,478, 2,204` on Very Large).
- **`large_aligned_d1_s5` & `very_large_aligned_d1_s5` (Aligned):** `SAME` (`J = 1.0000`; `57/57` on Large, `104/104` on Very Large). All `54` (`101`) attribute constant patterns also have identical numerical supports (`1` fact per person-constant pair), while the `3` relational patterns retain key-vs-valuation support differences.
- **`large_d2_s5` & `very_large_d2_s5` (Depth-2):** `PARTIALLY SAME`. Under unrooted conjunction normalization, all `9` WARMR Level-2 chains intersect with Pattern Miner's size-2 outputs (`6` cross-predicate chains canonicalize to `(P1 (var 0) (var 1)) (P2 (var 2) (var 0))` / `(P1 (var 0) (var 1)) (P2 (var 1) (var 2))` forms, plus the `3` same-predicate chains). However, for WARMR, swapping atom order changes the key root (`(var 0)`), so `Friend(0,1) ∧ Parent(1,2)` (`382` keys) and `Parent(0,1) ∧ Friend(1,2)` (`308` keys) are distinct key-rooted queries in WARMR even though they correspond to the same unrooted relational join (`2,561` valuations in Pattern Miner, written `((Friend (var 0) (var 1)) (Parent (var 2) (var 0)))`!).

### 22.11 WARMR-Only and Pattern-miner-MM2-Only Patterns

- **`d=1` baseline (`large_d1_s5`, `very_large_d1_s5`):**
  - **WARMR-only (`54` on Large, `101` on Very Large):** All constant-grounded `HasSkill` (`8`), `LivesIn` (`20` Large, `40` Very Large), and `MemberOf` (`26` Large, `53` Very Large) patterns—present in WARMR's `*_bias.metta` and omitted from Pattern Miner's `3`-seed baseline configuration.
  - **Pattern-miner-MM2-only:** `0`.
- **`d=2` (`large_d2_s5`, `very_large_d2_s5`):**
  - **WARMR-only (`57` on Large, `104` on Very Large):** All `57` (`104`) Level-1 patterns—because WARMR outputs Levels `1..2` cumulatively whereas Pattern Miner `main` outputs only `size == MAX-SIZE = 2` (and WARMR generates `0` Level-2 attribute patterns due to hardcoded `(# attribute)` in `search-loop.metta`).
  - **Pattern-miner-MM2-only (`23` on Large, `18` on Very Large):**
    - Out-branch (`(0,1),(0,2)`) and in-branch (`(0,1),(2,1)`) patterns across `Friend`, `Parent`, `WorksWith` (e.g., `((Friend (var 0) (var 1)) (Friend (var 0) (var 2)))` with `44,076` valuations on Large and `158,924` on Very Large!).
    - Reverse-edge (`(0,1),(1,0)`) and parallel-edge (`Friend(0,1) ∧ Parent(0,1)`, `Friend(0,1) ∧ WorksWith(0,1)`) patterns.
    - On Large only (`5` patterns): self-loop conjunctions anchored on `((Friend (var 0) (var 0)) ...)` (`194`, `9`, `6`, `6`, `7` valuations), triggered by `(Friend person_0000 person_0000)` in `large.metta`.
  - Complete machine-readable lists: [`large_d2_s5.json`](../results/extended-validation/pattern_comparisons/large_d2_s5.json) and [`very_large_d2_s5.json`](../results/extended-validation/pattern_comparisons/very_large_d2_s5.json).

### 22.12 Computation Cost Interpretation

Performance gaps and their measured limits are discussed immediately after the consolidated Section 7 matrix. The raw output examples and candidate-space differences are detailed in Sections 22.8-22.11.

### 22.13 Limitations and Possible Sources of Unfairness

1. **Seed vs. Bias Asymmetry in `d=1` Baseline:** Running Pattern Miner with `3` seeds against WARMR's `57` (`104`) bias slots undercounts Pattern Miner's capability; the aligned `d=1` experiments correct this (`J = 1.000`).
2. **Hardcoded `attribute` Type in WARMR `d=2`:** Because `search-loop.metta` hardcodes `(# attribute)` in `ref_l1_to_l2_ordered`, WARMR evaluates `0` Level-2 constant combinations on `large` and `very_large` (while `large_bias.metta` uses `org`, `location`, `skill`), underestimating WARMR's potential `d=2` cost if all attribute pairs were expanded.
3. **Output Contract Difference (`d=2`):** Pattern Miner `main` emits only `size=2`, whereas WARMR emits `length=1` and `length=2` together.
4. **Synthetic Generator Self-Loop Artifact:** `generate_datasets.py` accidentally creates `(Friend person_0000 person_0000)` in `large.metta` (`1` self-loop) and `0` in `very_large.metta`, causing `5` extra self-loop patterns on Large `d=2` that disappear on Very Large `d=2`.
5. **Unrooted vs. Key-Rooted Equivalence:** Standard conjunctive isomorphism treats `Parent(0,1) ∧ Friend(1,2)` and `Friend(0,1) ∧ Parent(2,0)` as equivalent, whereas WARMR's key-projection distinguishes which predicate supplies root key `(var 0)`.

### 22.14 Overall Findings from Small Through Very Large Datasets (`100` to `10,000` Facts)

1. **Both miners completed the recorded configurations through 10,000 facts.** Repetition counts, completeness, and peak RSS are available in the raw summaries.
2. **Depth-1 pattern parity depends on aligned candidate seeds.** Exact identity is observed for the saved aligned runs; baseline mismatches reflect different input candidates.
3. **Depth-2 runtime increases more sharply for Pattern Miner on the two recorded large-graph probes.** The measured ratios and candidate-space context are consolidated in Section 7.
4. **Known implementation limitations remain.** See Section 22.13 for the depth-2 bias and pattern canonicalization caveats.

### 22.15 Extended Validation Artifacts (`results/extended-validation/`)

- [`extended_runs_summary.csv`](../results/extended-validation/extended_runs_summary.csv) & [`extended_runs_summary.json`](../results/extended-validation/extended_runs_summary.json) — Individual and aggregated timings, CPU, RSS, exit status, and completeness.
- [`unified_pattern_comparison.csv`](../results/extended-validation/unified_pattern_comparison.csv) & [`unified_pattern_comparison.json`](../results/extended-validation/unified_pattern_comparison.json) — Small-through-Very-Large comparison with the `SAME` / `PARTIALLY SAME` / `WARMR ONLY` column.
- [`support_validation_all.json`](../results/extended-validation/support_validation_all.json) — Independent support validation for all `6` extended configurations (`0` mismatches).
- [`pattern_outputs/`](../results/extended-validation/pattern_outputs/) — Complete raw pattern outputs for every Large and Very Large run.
- [`pattern_comparisons/`](../results/extended-validation/pattern_comparisons/) — Per-configuration normalized pattern intersections, duplicates, and WARMR-only / PM-only lists.
- [`raw_runs/`](../results/extended-validation/raw_runs/) — All individual `.stdout`, `.stderr`, and `.json` execution records for every repetition.
- [`scripts/run_extended_validation.py`](../scripts/run_extended_validation.py) — Reproducible extended runner script.


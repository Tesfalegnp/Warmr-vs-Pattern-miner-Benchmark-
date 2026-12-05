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

The following medians are from five repetitions on `main` branches. CPU time is quantized to 0.01 seconds, so `0.00 s` means a value below the timer resolution rather than no CPU activity.

| Configuration | System | Wall median | Wall range | CPU median | CPU range | RSS median | RSS range | Raw patterns | Unique patterns |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Parent, d=2, s=1 | WARMR | 141.19 ms | 129.17–1146.66 ms | 0.12 s | 0.12–0.14 s | 8,072 KB | 8,024–8,176 KB | 2 | 2 |
| Parent, d=2, s=1 | Pattern Miner | 37.09 ms | 35.04–39.87 ms | 0.02 s | 0.02–0.02 s | 7,144 KB | 6,868–7,352 KB | 4 | 3 |
| Ugly, d=1, s=1 | WARMR | 128.11 ms | 120.48–299.85 ms | 0.12 s | 0.11–0.12 s | 8,088 KB | 7,976–8,216 KB | 5 | 5 |
| Ugly, d=1, s=1 | Pattern Miner | 18.05 ms | 17.40–30.01 ms | 0.00 s | 0.00–0.01 s | 6,852 KB | 6,772–7,088 KB | 5 | 5 |
| Ugly, d=2, s=2 | WARMR | 145.12 ms | 139.93–156.89 ms | 0.13 s | 0.13–0.14 s | 8,088 KB | 8,040–8,192 KB | 14 | 14 |
| Ugly, d=2, s=2 | Pattern Miner | 74.10 ms | 66.09–81.69 ms | 0.06 s | 0.05–0.07 s | 7,588 KB | 7,508–7,744 KB | 9 | 9 |
| Ugly, d=3, s=2 | WARMR | 137.96 ms | 132.59–260.92 ms | 0.13 s | 0.12–0.14 s | 8,088 KB | 7,976–8,200 KB | 20 | 20 |
| Ugly, d=3, s=2 | Pattern Miner | 151.85 ms | 143.05–168.12 ms | 0.14 s | 0.13–0.15 s | 8,124 KB | 8,004–8,236 KB | 6 | 6 |
| Small, d=1, s=2 | WARMR | 137.18 ms | 124.19–152.99 ms | 0.13 s | 0.12–0.13 s | 8,040 KB | 7,976–8,088 KB | 13 | 13 |
| Small, d=1, s=2 | Pattern Miner | 12.69 ms | 11.95–17.05 ms | 0.00 s | 0.00–0.00 s | 6,880 KB | 6,756–7,172 KB | 0 | 0 |
| Small, d=2, s=2 | WARMR | 132.32 ms | 130.90–166.47 ms | 0.13 s | 0.12–0.14 s | 8,144 KB | 8,088–8,200 KB | 13 | 13 |
| Small, d=2, s=2 | Pattern Miner | 15.54 ms | 12.32–17.29 ms | 0.00 s | 0.00–0.00 s | 7,044 KB | 6,772–7,072 KB | 0 | 0 |
| Medium, d=1, s=5 | WARMR | 170.96 ms | 164.31–367.56 ms | 0.17 s | 0.17–0.20 s | 8,008 KB | 7,996–8,096 KB | 28 | 28 |
| Medium, d=1, s=5 | Pattern Miner | 19.49 ms | 18.00–23.46 ms | 0.00 s | 0.00–0.01 s | 6,960 KB | 6,852–7,108 KB | 3 | 3 |

All seven configurations were deterministic across all five repetitions.

A sanity check using `/home/hope/.local/bin/mork` showed that WARMR produces the same 2 Parent and 20 Ugly depth-3 patterns, with median wall times of 127.22 ms and 151.44 ms respectively. This confirms that WARMR was not affected by the host-MORK incompatibility.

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

The first row for depths above 1 is the single Pattern Miner `main` run. The cumulative row unions depths 1 through the target depth.

| Configuration | WARMR unique | Pattern Miner unique | Common | WARMR only | PM only | Jaccard | Internal duplicate |
|---|---:|---:|---:|---:|---:|---:|---|
| Parent d=2, single run | 2 | 3 (4 raw) | 1 | 1 | 2 | 0.250 = 1/4 | 1 chain duplicate |
| Parent d=2, cumulative | 2 | 4 (5 raw) | 2 | 0 | 2 | 0.500 = 2/4 | 1 chain duplicate |
| Ugly d=1 | 5 | 5 (5 raw) | 5 | 0 | 0 | 1.000 = 5/5 | None |
| Ugly d=2, single run | 14 | 9 (9 raw) | 9 | 5 | 0 | 0.643 = 9/14 | None |
| Ugly d=2, cumulative | 14 | 14 (14 raw) | 14 | 0 | 0 | 1.000 = 14/14 | None |
| Ugly d=3, single run | 20 | 6 (6 raw) | 6 | 14 | 0 | 0.300 = 6/20 | None |
| Ugly d=3, cumulative | 20 | 20 (20 raw) | 20 | 0 | 0 | 1.000 = 20/20 | None |
| Small d=1 | 13 | 0 (0 raw) | 0 | 13 | 0 | 0.000 = 0/13 | None |
| Small d=2 | 13 | 0 (0 raw) | 0 | 13 | 0 | 0.000 = 0/13 | None |
| Medium d=1 | 28 | 3 (3 raw) | 3 | 25 | 0 | 0.107 = 3/28 | None |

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

- **`large_d1_s5` (Baseline-style):** WARMR completed in `359.21 ms` median (`8,136 KB` RSS) discovering `57` patterns (`3` relational + `54` constant-grounded). Pattern-miner-MM2 completed in `29.35 ms` median (`7,632 KB` RSS) discovering `3` patterns (`Friend`, `Parent`, `WorksWith`).
- **`large_aligned_d1_s5` (Aligned `57` seeds):** Pattern-miner-MM2 completed in `100.12 ms` median (`7,752 KB` RSS) discovering all `57` patterns (`J = 1.0000`, `SAME`).
- **`large_d2_s5` (Depth-2 probe):** WARMR completed in `714.91 ms` median (`8,124 KB` RSS) discovering `66` patterns (`57` Level-1 + `9` Level-2 chains). Pattern-miner-MM2 completed in `2,395.26 ms` median (`8,056 KB` RSS) discovering `35` raw (`32` unique) size-2 patterns, including `3` internal isomorphic chain duplicates and `5` self-loop conjunctions anchored on `(Friend person_0000 person_0000)`.

### 22.3 Very Large Dataset Results (`10,000` Facts)

- **`very_large_d1_s5` (Baseline-style):** WARMR completed in `703.30 ms` median (`10,052 KB` RSS) discovering `104` patterns (`3` relational + `101` constant-grounded). Pattern-miner-MM2 completed in `42.75 ms` median (`8,268 KB` RSS) discovering `3` patterns (`Friend`, `Parent`, `WorksWith`).
- **`very_large_aligned_d1_s5` (Aligned `104` seeds):** Pattern-miner-MM2 completed in `186.81 ms` median (`8,388 KB` RSS) discovering all `104` patterns (`J = 1.0000`, `SAME`).
- **`very_large_d2_s5` (Depth-2 probe):** WARMR completed in `1,460.38 ms` median (`10,168 KB` RSS) discovering `113` patterns (`104` Level-1 + `9` Level-2 chains). Pattern-miner-MM2 completed in `7,693.49 ms` median (`8,460 KB` RSS) discovering `30` raw (`27` unique) size-2 patterns, including `3` internal isomorphic chain duplicates (and `0` self-loop conjunctions because `very_large.metta` contains no self-loops).

### 22.4 Wall-Clock and CPU-Time Comparison (Individual + Aggregated Runs)

**Methodology:** Wall-clock time was measured via Python `time.perf_counter()` around each end-to-end `/usr/bin/time -v` invocation (including shell wrapper, MORK startup, `.metta` parsing, mining, and stdout dump). CPU time (`user + sys`) and peak RSS were parsed from `/usr/bin/time -v` (`0.01 s` timer quantization).

| Configuration | System | Individual Wall Times (ms) | Median Wall (ms) | Min–Max Wall (ms) | Median CPU (s) | Individual CPU Times (s) | Exit Status / Complete |
|---|---|---|---:|---:|---:|---|---|
| `large_d1_s5` | WARMR | `686.30, 359.21, 357.09, 358.73, 863.02` | `359.21` | `357.09–863.02` | `0.36` | `0.39, 0.36, 0.36, 0.35, 0.40` | `0` (`5/5` complete) |
| `large_d1_s5` | Pattern-miner-mm2 | `116.96, 29.35, 28.17, 29.10, 31.27` | `29.35` | `28.17–116.96` | `0.01` | `0.02, 0.02, 0.01, 0.01, 0.01` | `0` (`5/5` complete) |
| `large_aligned_d1_s5` | Pattern-miner-mm2 (`57` seeds) | `108.60, 100.12, 99.96, 102.52, 92.58` | `100.12` | `92.58–108.60` | `0.09` | `0.09, 0.09, 0.09, 0.09, 0.08` | `0` (`5/5` complete) |
| `large_d2_s5` | WARMR | `719.21, 779.35, 696.74, 714.91, 712.03` | `714.91` | `696.74–779.35` | `0.72` | `0.72, 0.76, 0.70, 0.72, 0.71` | `0` (`5/5` complete) |
| `large_d2_s5` | Pattern-miner-mm2 | `2419.10, 2551.73, 2395.26, 2335.19, 2315.36` | `2395.26` | `2315.36–2551.73` | `2.38` | `2.38, 2.51, 2.38, 2.32, 2.28` | `0` (`5/5` complete) |
| `very_large_d1_s5` | WARMR | `703.30, 734.49, 692.44, 689.74, 771.16` | `703.30` | `689.74–771.16` | `0.72` | `0.72, 0.74, 0.72, 0.70, 0.77` | `0` (`5/5` complete) |
| `very_large_d1_s5` | Pattern-miner-mm2 | `49.20, 42.75, 41.95, 40.23, 49.42` | `42.75` | `40.23–49.42` | `0.03` | `0.03, 0.03, 0.02, 0.02, 0.04` | `0` (`5/5` complete) |
| `very_large_aligned_d1_s5` | Pattern-miner-mm2 (`104` seeds) | `199.16, 185.71, 187.84, 186.81, 173.78` | `186.81` | `173.78–199.16` | `0.17` | `0.17, 0.16, 0.17, 0.17, 0.16` | `0` (`5/5` complete) |
| `very_large_d2_s5` | WARMR | `1478.14, 1519.96, 1420.79, 1460.38, 1396.11` | `1460.38` | `1396.11–1519.96` | `1.47` | `1.47, 1.51, 1.44, 1.48, 1.42` | `0` (`5/5` complete) |
| `very_large_d2_s5` | Pattern-miner-mm2 | `7693.49, 7655.16, 8108.40, 7759.07, 7353.28` | `7693.49` | `7353.28–8108.40` | `7.63` | `7.61, 7.63, 7.92, 7.74, 7.33` | `0` (`5/5` complete) |

### 22.5 Memory / RSS Comparison

| Configuration | System | Median Peak RSS (KB) | Min–Max Peak RSS (KB) | Individual Peak RSS (KB) |
|---|---|---:|---:|---|
| `large_d1_s5` | WARMR | `8,136` | `8,096–8,136` | `8136, 8096, 8136, 8120, 8136` |
| `large_d1_s5` | Pattern-miner-mm2 | `7,632` | `7,556–7,680` | `7556, 7680, 7624, 7632, 7676` |
| `large_aligned_d1_s5` | Pattern-miner-mm2 | `7,752` | `7,656–7,808` | `7752, 7664, 7808, 7656, 7784` |
| `large_d2_s5` | WARMR | `8,124` | `8,088–8,244` | `8244, 8136, 8124, 8096, 8088` |
| `large_d2_s5` | Pattern-miner-mm2 | `8,056` | `7,944–8,088` | `8088, 8024, 8088, 8056, 7944` |
| `very_large_d1_s5` | WARMR | `10,052` | `10,028–10,052` | `10028, 10052, 10052, 10036, 10052` |
| `very_large_d1_s5` | Pattern-miner-mm2 | `8,268` | `8,132–8,356` | `8268, 8132, 8356, 8248, 8352` |
| `very_large_aligned_d1_s5` | Pattern-miner-mm2 | `8,388` | `8,240–8,460` | `8420, 8460, 8240, 8388, 8360` |
| `very_large_d2_s5` | WARMR | `10,168` | `9,384–10,208` | `10208, 9384, 9896, 10168, 10172` |
| `very_large_d2_s5` | Pattern-miner-mm2 | `8,460` | `8,368–8,548` | `8456, 8516, 8460, 8548, 8368` |

Both implementations stay below `10.5 MB` peak RSS even on `10,000` facts.

### 22.6 Number of Discovered Patterns and Support Validation

Every single discovered pattern across all `6` extended runs was independently validated against `large.metta` and `very_large.metta` (`0` mismatches: `W_bad = 0`, `PM_bad = 0`):

- **`large_d1_s5`:** WARMR `57` (`57/57` valid); PM baseline `3` (`3/3` valid); PM aligned `57` (`57/57` valid).
- **`large_d2_s5`:** WARMR `66` (`66/66` valid); PM `35` raw / `32` unique (`35/35` valid, `3` chain duplicates).
- **`very_large_d1_s5`:** WARMR `104` (`104/104` valid); PM baseline `3` (`3/3` valid); PM aligned `104` (`104/104` valid).
- **`very_large_d2_s5`:** WARMR `113` (`113/113` valid); PM `30` raw / `27` unique (`30/30` valid, `3` chain duplicates).

### 22.7 Unified Benchmark Comparison with Discovered Pattern Comparison Column

Combines all earlier configurations ([`results/independent-validation/`](../results/independent-validation/)) and the new Large / Very Large runs ([`results/extended-validation/unified_pattern_comparison.csv`](../results/extended-validation/unified_pattern_comparison.csv)):

| Configuration | Scope / Mode | WARMR Unique (Raw) | PM Unique (Raw) | Common | WARMR Only | PM Only | Jaccard | Discovered Pattern Comparison |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `parent_5facts_d2` | Existing (`main` single run) | 2 (2) | 3 (4) | 1 | 1 | 2 | `0.2500` | **PARTIALLY SAME** |
| `parent_5facts_d2` | Existing (`main` cumulative `d=1..2`) | 2 (2) | 4 (5) | 2 | 0 | 2 | `0.5000` | **PARTIALLY SAME** |
| `ugly_d1_s1` | Existing (`main` single run) | 5 (5) | 5 (5) | 5 | 0 | 0 | `1.0000` | **SAME** |
| `ugly_d2_s2` | Existing (`main` single run) | 14 (14) | 9 (9) | 9 | 5 | 0 | `0.6429` | **PARTIALLY SAME** |
| `ugly_d2_s2` | Existing (`main` cumulative `d=1..2`) | 14 (14) | 14 (14) | 14 | 0 | 0 | `1.0000` | **SAME** |
| `ugly_d3_s2` | Existing (`main` single run) | 20 (20) | 6 (6) | 6 | 14 | 0 | `0.3000` | **PARTIALLY SAME** |
| `ugly_d3_s2` | Existing (`main` cumulative `d=1..3`) | 20 (20) | 20 (20) | 20 | 0 | 0 | `1.0000` | **SAME** |
| `small_d1_s2` | Existing baseline | 13 (13) | 0 (0) | 0 | 13 | 0 | `0.0000` | **WARMR ONLY** |
| `small_d2_s2` | Existing baseline (single & cumulative) | 13 (13) | 0 (0) | 0 | 13 | 0 | `0.0000` | **WARMR ONLY** |
| `small_aligned_d1_s2` | Controlled aligned (`14` seeds) | 13 (13) | 13 (13) | 13 | 0 | 0 | `1.0000` | **SAME** |
| `medium_d1_s5` | Existing baseline | 28 (28) | 3 (3) | 3 | 25 | 0 | `0.1071` | **PARTIALLY SAME** |
| `medium_aligned_d1_s5` | Controlled aligned (`28` seeds) | 28 (28) | 28 (28) | 28 | 0 | 0 | `1.0000` | **SAME** |
| `large_d1_s5` | Extended baseline (`5,000` facts) | 57 (57) | 3 (3) | 3 | 54 | 0 | `0.0526` | **PARTIALLY SAME** |
| `large_aligned_d1_s5` | Extended aligned (`57` seeds) | 57 (57) | 57 (57) | 57 | 0 | 0 | `1.0000` | **SAME** |
| `large_d2_s5` | Extended depth-2 probe (`5,000` facts) | 66 (66) | 32 (35) | 9 | 57 | 23 | `0.1011` | **PARTIALLY SAME** |
| `very_large_d1_s5` | Extended baseline (`10,000` facts) | 104 (104) | 3 (3) | 3 | 101 | 0 | `0.0288` | **PARTIALLY SAME** |
| `very_large_aligned_d1_s5` | Extended aligned (`104` seeds) | 104 (104) | 104 (104) | 104 | 0 | 0 | `1.0000` | **SAME** |
| `very_large_d2_s5` | Extended depth-2 probe (`10,000` facts) | 113 (113) | 27 (30) | 9 | 104 | 18 | `0.0687` | **PARTIALLY SAME** |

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

- **Depth-1 Linear Scaling `[Measured]`:** Moving from Medium (`1,000` facts) -> Large (`5,000` facts) -> Very Large (`10,000` facts) at `d=1, s=5`:
  - **WARMR:** `170.96 ms` -> `359.21 ms` (`2.10x`) -> `703.30 ms` (`1.96x`), tracking the ~2x increase in facts and constant slots (`28` -> `57` -> `104` patterns).
  - **Pattern Miner baseline (`3` seeds):** `19.49 ms` -> `29.35 ms` -> `42.75 ms`.
  - **Pattern Miner aligned (`28` -> `57` -> `104` seeds):** `48.03 ms` -> `100.12 ms` -> `186.81 ms`—roughly `3.6x–3.8x` faster than WARMR end-to-end at `d=1` on equal pattern sets.
- **Depth-2 Crossover and Hub Join Blowup `[Measured]` `[Interpretation]`:** At `d=2`, the ranking reverses sharply:
  - **WARMR:** `714.91 ms` (`large_d2_s5`) -> `1,460.38 ms` (`very_large_d2_s5`).
  - **Pattern Miner (`3` seeds only):** `2,395.26 ms` (`large_d2_s5`, `3.35x` slower than WARMR) -> `7,693.49 ms` (`very_large_d2_s5`, **`5.27x` slower than WARMR**).
  - *Interpretation:* Pattern Miner evaluates `35` (`30`) unconstrained connected size-2 joins and enumerates up to `158,924` valuations around the `person_0000` `Friend` hub (`count-fast` still traverses every join match), whereas WARMR restricts Level 2 to `9` directed chains and checks existential key witnesses.

### 22.13 Limitations and Possible Sources of Unfairness

1. **Seed vs. Bias Asymmetry in `d=1` Baseline:** Running Pattern Miner with `3` seeds against WARMR's `57` (`104`) bias slots undercounts Pattern Miner's capability; the aligned `d=1` experiments correct this (`J = 1.000`).
2. **Hardcoded `attribute` Type in WARMR `d=2`:** Because `search-loop.metta` hardcodes `(# attribute)` in `ref_l1_to_l2_ordered`, WARMR evaluates `0` Level-2 constant combinations on `large` and `very_large` (while `large_bias.metta` uses `org`, `location`, `skill`), underestimating WARMR's potential `d=2` cost if all attribute pairs were expanded.
3. **Output Contract Difference (`d=2`):** Pattern Miner `main` emits only `size=2`, whereas WARMR emits `length=1` and `length=2` together.
4. **Synthetic Generator Self-Loop Artifact:** `generate_datasets.py` accidentally creates `(Friend person_0000 person_0000)` in `large.metta` (`1` self-loop) and `0` in `very_large.metta`, causing `5` extra self-loop patterns on Large `d=2` that disappear on Very Large `d=2`.
5. **Unrooted vs. Key-Rooted Equivalence:** Standard conjunctive isomorphism treats `Parent(0,1) ∧ Friend(1,2)` and `Friend(0,1) ∧ Parent(2,0)` as equivalent, whereas WARMR's key-projection distinguishes which predicate supplies root key `(var 0)`.

### 22.14 Overall Findings from Small Through Very Large Datasets (`100` to `10,000` Facts)

1. **Both miners run reliably up to `10,000` facts:** Every Small, Medium, Large, and Very Large configuration completed with `0` crashes, `0` timeouts, `100%` determinism across 5 repetitions, and `< 10.5 MB` peak RSS.
2. **Pattern parity depends on configuration alignment, not dataset size:** Whenever Pattern Miner standalone is given aligned `d=1` seeds matching WARMR's `*_bias.metta`, both systems achieve **exact `SAME` (`J = 1.0000`)** across Small (`13/13`), Medium (`28/28`), Large (`57/57`), and Very Large (`104/104`).
3. **Scaling regimes invert between depth 1 and depth 2:** At `d=1`, aligned Pattern Miner is `3.6x–3.8x` faster end-to-end than WARMR (`186.81 ms` vs. `703.30 ms` on `10,000` facts). At `d=2` on dense hub graphs, Pattern Miner becomes **`3.35x` (`5,000` facts) to `5.27x` (`10,000` facts) slower** than WARMR even with only `3` seeds (`7.69 s` vs. `1.46 s`), because unconstrained star/fan-out joins explode quadratically around high-degree nodes.
4. **Structural bugs persist at scale:** Pattern Miner's `sort-atom`-before-$\alpha$-renaming produces the same `3` internal chain duplicates at `d=2` on both Large and Very Large, and WARMR's hardcoded `attribute` constant check blocks Level-2 attribute combinations across all four synthetic sizes.

### 22.15 Extended Validation Artifacts (`results/extended-validation/`)

- [`extended_runs_summary.csv`](../results/extended-validation/extended_runs_summary.csv) & [`extended_runs_summary.json`](../results/extended-validation/extended_runs_summary.json) — Individual and aggregated timings, CPU, RSS, exit status, and completeness.
- [`unified_pattern_comparison.csv`](../results/extended-validation/unified_pattern_comparison.csv) & [`unified_pattern_comparison.json`](../results/extended-validation/unified_pattern_comparison.json) — Small-through-Very-Large comparison with the `SAME` / `PARTIALLY SAME` / `WARMR ONLY` column.
- [`support_validation_all.json`](../results/extended-validation/support_validation_all.json) — Independent support validation for all `6` extended configurations (`0` mismatches).
- [`pattern_outputs/`](../results/extended-validation/pattern_outputs/) — Complete raw pattern outputs for every Large and Very Large run.
- [`pattern_comparisons/`](../results/extended-validation/pattern_comparisons/) — Per-configuration normalized pattern intersections, duplicates, and WARMR-only / PM-only lists.
- [`raw_runs/`](../results/extended-validation/raw_runs/) — All individual `.stdout`, `.stderr`, and `.json` execution records for every repetition.
- [`scripts/run_extended_validation.py`](../scripts/run_extended_validation.py) — Reproducible extended runner script.


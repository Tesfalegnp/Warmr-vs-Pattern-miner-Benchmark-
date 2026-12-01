# Independent Validation of WARMR and Pattern Miner MM2

**Validation date:** 2026-12-01
**Repository:** `/home/hope/Projects/warmr-pattern-miner-benchmark`
**Validated branch:** `main`
**Benchmark commit:** `63553a5b412f3a2a046fdef4a6abefe317da60b5`

> Evidence labels: **Measured** = observed by running the experiments; **Code-observed** = established from source inspection; **Validated** = independently checked against the data; **Interpretation** = a reasoned explanation; **Not verified** = outside the evidence collected here.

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
6. **Unverified scaling.** The Large and Very-Large datasets were not benchmarked in this validation.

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

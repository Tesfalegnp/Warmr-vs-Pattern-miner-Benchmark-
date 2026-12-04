# Algorithm Correctness and Pattern-Set Comparison

**Purpose:** Determine whether the tested WARMR implementation behaves correctly on the benchmark datasets, and explain when its discoveries match or differ from Pattern Miner MM2.

## Verdict

The benchmark supports this limited, evidence-based conclusion:

- **WARMR's emitted patterns and support values were correct for the tested runs.** The independent relational evaluator reported zero support mismatches in the baseline validation and in the extended Large and Very Large validation.
- **WARMR and Pattern Miner found identical depth-1 pattern sets when candidate inputs were aligned.** This held for Small, Medium, Large, and Very Large. The Ugly-sodaDrinker cumulative results also matched after comparing the same dataset and combining Pattern Miner outputs from each size.
- **This does not prove that either implementation is universally correct or complete.** The runs cover selected datasets, support thresholds, biases, and pattern forms. WARMR's search is bounded by its bias and refinement rules; Pattern Miner standalone is bounded by its seeds and supported expansion rules.
- **A difference in output is not, by itself, a WARMR defect.** Several comparisons use different candidate spaces, output-level conventions, or support-counting units. The small Parent example also demonstrates patterns Pattern Miner can generate that WARMR's configured search does not.

In short: WARMR passed the checks performed, and is verified for the tested outputs and configurations. It should not be described as equivalent to Pattern Miner across all relational patterns.

## What Was Verified

| Check | Evidence | Conclusion |
|---|---|---|
| Support correctness | Independent evaluator checked the emitted patterns; `W_bad = 0` and `PM_bad = 0` in baseline and extended validation. | Reported support agrees with the respective counting definition on checked patterns. |
| Aligned depth-1 identity | Small: 13/13; Medium: 28/28; Large: 57/57; Very Large: 104/104 patterns matched after canonicalization (`J = 1.000`). | Exact match when both systems examine the same candidates at the same depth. |
| Ugly-sodaDrinker identity | Cumulative sets matched at depths 1, 2, and 3 (`J = 1.000`) when using the benchmark's shared 60-fact data. | WARMR and Pattern Miner discover the same configured unary-property conjunctions in this test. |
| Repeated execution | Five runs per benchmark configuration were deterministic in the reported validations. | No run-to-run pattern variation was observed in these configurations. |

The aligned synthetic depth-1 results establish that WARMR's tested constant-grounded and relational candidates are not being lost or miscounted when Pattern Miner receives the equivalent seeds. They do not establish completeness for patterns outside those candidates.

## Pattern-Set Comparison

`J` is the Jaccard similarity of canonical pattern sets: shared patterns divided by the union. Canonicalization removes variable-name and atom-order differences. “Cumulative” means combining Pattern Miner runs for sizes 1 through the target size; it is necessary because Pattern Miner `main` emits only patterns at its configured `MAX-SIZE`.

| Dataset and configuration | WARMR | Pattern Miner | Comparison | Why it matches or differs |
|---|---:|---:|---|---|
| Small, baseline `d=1`, `s=2` | 13 | 0 | `J = 0.000` | Pattern Miner was seeded with `Parent`, `Friend`, and `WorksWith`, none of which occur in Small. With 14 seeds aligned to WARMR's bias, it found the same 13 patterns (`J = 1.000`). |
| Medium, baseline `d=1`, `s=5` | 28 | 3 | `J = 0.107` | Pattern Miner received only 3 relational seeds while WARMR's bias included 28 candidates. With all 28 seeds, the sets matched (`J = 1.000`). |
| Large, baseline `d=1`, `s=5` | 57 | 3 | `J = 0.053` | Same seed mismatch; with 57 aligned seeds, all 57 matched (`J = 1.000`). |
| Very Large, baseline `d=1`, `s=5` | 104 | 3 | `J = 0.029` | Same seed mismatch; with 104 aligned seeds, all 104 matched (`J = 1.000`). |
| Ugly-sodaDrinker, `d=1` | 5 | 5 | `J = 1.000` | Same five constant-grounded patterns. For deeper comparisons, Pattern Miner sizes must be accumulated. |
| Ugly-sodaDrinker, cumulative `d=1..2` | 14 | 14 | `J = 1.000` | Exact canonical set match. |
| Ugly-sodaDrinker, cumulative `d=1..3` | 20 | 20 | `J = 1.000` | Exact canonical set match. |
| Parent, cumulative through `d=2` | 2 | 4 unique (5 raw) | `J = 0.500` | WARMR's bias generates a chain; Pattern Miner also generates fan-out and in-branch patterns. Pattern Miner emits one chain twice in isomorphic variable orderings. |
| Large, `d=2` probe | 66 | 32 unique (35 raw) | `J = 0.101` | WARMR includes all frequent levels and bias candidates; Pattern Miner reports only size-2 results for three relational seeds. Three PM outputs are internal isomorphic duplicates. |
| Very Large, `d=2` probe | 113 | 27 unique (30 raw) | `J = 0.069` | Same depth and candidate-space mismatch as Large; three PM outputs are internal isomorphic duplicates. |

The baseline comparisons are useful for diagnosing the original configurations, but they are not fair tests of which implementation finds more: the candidate inputs are not equivalent. The aligned comparisons are the stronger evidence for matching behavior.

## Why Supports Differ

The systems use different support definitions:

- **WARMR** counts distinct key entities with at least one match. Multiple satisfying assignments for one key count once.
- **Pattern Miner** counts complete variable assignments (homomorphic valuations). Different witnesses for one key each contribute to the count; variables are not required to bind to distinct entities.

For the five-fact Parent data, the chain `parent(X,Y) AND parent(Y,Z)` has 3 complete assignments but only 2 distinct starting keys. Both values are correct under their respective definitions. Likewise, on Very Large, the single pattern `Friend(X,Y)` has 779 matching WARMR keys but 3,148 matching Pattern Miner valuations (the facts/edges). Comparing the raw support integers without stating the definition would be misleading.

The benchmark validator checked each output against both the complete-valuation count and the key-projected count, then compared the appropriate one with each miner's reported value.

## Root Causes of Non-Identity

1. **Different input data.** The WARMR Ugly-sodaDrinker report uses 60 facts; Pattern Miner's project-local report uses a 59-fact copy missing `(Inheritance Allen human)`. Human-related support values can differ even when pattern shapes remain the same. The benchmark's identity comparison deliberately runs both systems on its shared dataset.
2. **Different candidate spaces.** WARMR generates candidates allowed by declarative modes, types, and bias. Pattern Miner standalone expands explicitly supplied seeds; its integrated mode can search a broader space. A seed list that omits predicates or constants makes its output appear incomplete relative to WARMR even if its miner is operating as configured.
3. **Different level-output semantics.** WARMR's `--max-length 3` searches levels 1, 2, and 3. Pattern Miner `MAX-SIZE 3` emits size-3 patterns only. Compare like levels or union Pattern Miner runs for sizes 1 through 3.
4. **Different pattern-generation constraints.** On Parent, Pattern Miner generates connected slot pairings such as fan-out and in-branch patterns. The tested WARMR bias/refinement path generates the chain but not these alternatives. This is a real expressiveness difference for the tested setup, not an incorrect support result.
5. **Implementation limits and duplicates.** The expressiveness tests found WARMR CLI gaps for slot-1 constants, repeated variables, and reverse edges. Pattern Miner standalone does not expand 3-ary/4-ary seeds at depth 2 and can emit isomorphic duplicates (observed on Parent and depth-2 probes). Neither output should be treated as a complete oracle for the other's entire hypothesis space.

## Reading the Two Project Reports

The source reports are useful run records, but their raw totals should not be compared directly:

- The WARMR run report describes cumulative level counts and a 60-fact Ugly-sodaDrinker input.
- The Pattern Miner run report describes separate `MAX-SIZE` runs on its 59-fact copy and includes generic variable patterns beyond the WARMR constant-grounded bias.
- The Pattern Miner run report records 46 passing tests and one failing `iterative-miner-test.metta` test. This benchmark does not resolve that separate test failure.
- The benchmark's controlled runs and canonicalized comparisons are the appropriate evidence for direct identity claims because they align the input dataset, support threshold, candidate set, and size semantics as far as the tested interfaces allow.

The source run reports are in the sibling project files `~/Projects/warmr-experiment/warmr_reports.md` and `~/Projects/Pattern-miner-mm2/pattern-miner-mm2_reports.md`.

## Remaining Limit

This is empirical verification, not a proof of implementation correctness. A stronger cross-implementation completeness claim would require exhaustive tiny-dataset tests with a formally shared pattern language, matching candidate bias, matching support semantics, and an independent oracle that enumerates every admissible pattern. The present results do not make that universal claim.

## Evidence and Reproduction Artifacts

- [Validated benchmark results](VALIDATED_BENCHMARK_RESULTS.md): full methods, per-configuration metrics, expressiveness tests, and extended Large/Very Large results.
- [Controlled alignment results](../results/independent-validation/controlled_experiments/controlled_results.json): exact Small and Medium pattern and support comparisons.
- [Baseline set comparisons](../results/independent-validation/pattern_comparisons/all_comparisons_summary.json): Parent and Ugly-sodaDrinker overlaps, including the isomorphic duplicate.
- [Unified comparison table](../results/extended-validation/unified_pattern_comparison.csv): identity counts and Jaccard values across baseline, aligned, and depth-2 runs.
- [Extended support validation](../results/extended-validation/support_validation_all.json): independent validity records for Large and Very Large outputs.
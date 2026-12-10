# Adopting WARMR Ideas in Pattern-miner-mm2

## Purpose and Scope

This document reviews the supplied `WARMR  Report.pdf` and the current local
implementations of WARMR-Experimental and Pattern-miner-mm2. It turns the
report's cross-adoption ideas into a practical, non-breaking roadmap for
Pattern-miner-mm2 (PM), with specific weaknesses, reasons, proposed solutions,
and checks for each.

The PDF is useful as a design reference, not as the source of the current
benchmark's results. It describes an earlier or different experiment: for
example, it says the 5,000- and 10,000-fact datasets were not executed. Those
claims and the PDF's timing/count values must not be mixed with the later
results in this repository's [benchmark report](BENCHMARK_REPORT.md). The
recommendations below do not change or reinterpret any measured value.


### Implementation Evidence Reviewed

The implementation observations refer to these local source files:

- PM expansion and exact-size output: `~/Projects/Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta`
- PM shared support cache and `cached`/`uncached` gate: `~/Projects/Pattern-miner-mm2/src/common-utils/utils.metta`
- PM expander contract, canonicalization, and single-run limitation: `~/Projects/Pattern-miner-mm2/docs/conjunction-expansion-walkthrough.md`
- WARMR bias declarations and compiler: `~/Projects/warmr-experiment/src/language-bias.metta`
- WARMR candidate refinement and pruning: `~/Projects/warmr-experiment/src/search-loop.metta`
- WARMR key-witness support calculation: `~/Projects/warmr-experiment/src/support-calc.metta`

These are implementation-specific observations, not claims that either
repository fully implements every feature of the original WARMR paper.

## Executive Recommendation

Adopt WARMR's **explicit language-bias controls** and offer **key-projected
support as an opt-in metric**. Keep PM's current valuation support and broad
connected expansion as the defaults. Make the semantics visible in outputs,
and include the support mode, key definition, and database identity in support
cache scope.

This adds a controlled, comparable way to mine without turning PM into a copy
of WARMR. WARMR's search restrictions, support definition, and result depth
semantics are part of its behavior; importing them silently would change PM's
meaning and invalidate comparisons with existing PM runs.

## What PM Should Preserve

PM already has useful capabilities that a WARMR-inspired update should not
remove:

- **Valuation support:** the shared `count-fast` path counts complete matches.
  This is useful when the number of satisfying assignments is the intended
  measure.
- **Reusable cached support:** `utils.metta` exposes a shared support gate with
  `cached` and `uncached` modes. Keep both paths available.
- **Connected structural expansion:** the standalone conjunction expander
  creates connected binary-triplet variants and canonicalizes constructed
  candidates before their next support cycle.
- **Anti-monotonic pruning:** PM filters candidates by minimum support and only
  expands frequent candidates. This is already a core WARMR-like property; it
  should be preserved and tested, not described as missing.
- **Separation of frequency and interestingness:** surprisingness scoring is
  a separate PM capability. Keep it downstream from frequent-pattern mining
  so a score does not alter frequency or support.

## Weaknesses and Proposed Solutions

| Priority | Current limitation or risk | Why it matters | WARMR idea and recommended PM change |
|---|---|---|---|
| High | No general declarative language-bias contract for the standalone triplet expander. Its input patterns act as seeds, while connected expansion explores their permitted slot mappings. | A seed set can omit predicates or admit joins a user did not intend. The benchmark showed seed coverage can change which patterns are found, so output and runtime can be misread as algorithmic differences. | Add an optional bias configuration for allowed predicates, argument types, slot modes, constants, and allowed predicate transitions. Compile it into expansion constraints before candidates are built. Keep today's unrestricted seed behavior as the compatibility default. |
| High | PM's default support counts complete valuations, not distinct key bindings. | Multiple assignments to non-key variables can increase valuation support for one entity/key. The count can therefore differ from WARMR even when the pattern and facts are the same. A threshold has a different meaning under each metric. | Add an opt-in `key_projected` support mode. Require an explicit key predicate or key projection, project successful matches onto that key tuple, deduplicate projected tuples, then count them. Keep `valuations` as the default and label support semantics in result records. |
| High | Candidate volume can grow sharply with depth, especially with a broad seed pool and many possible connected joins. | More candidates mean more canonicalization, support requests, cache entries, memory, and runtime. Minimum-support pruning helps only after a candidate has been constructed and evaluated. | Apply language-bias and type/slot constraints during generation, before support counting. Add safe canonical duplicate suppression as early as the current representation permits. Measure candidate counts and stage costs to verify that each restriction actually reduces work. |
| High | The shared support cache is keyed by canonical candidate, not by support interpretation or database identity. | This is safe only when a cache is used within one consistent database and support definition. Reusing the same atomspace/cache across datasets or support modes could return a count computed under a different context. | Extend cache identity to include database/run identity and support semantics, including the key projection for keyed mode. Do not include minimum support in the support-count key: the raw count is independent of the threshold. Define and test cache cleanup/lifetime. |
| Medium | The standalone expander publishes only patterns at `MAX-SIZE`; cumulative results require combining separate exact-size runs. | This is a different output contract from WARMR, which emits frequent patterns from every level up to its maximum. Re-running each depth adds setup cost and makes a careless comparison misleading. | Add an explicit output option such as `exact` or `cumulative`. Preserve `exact` as the default. In cumulative mode, publish each frequent size once with its actual size; document whether runtime covers one run or a union of separate runs. |
| Medium | The standalone conjunction expander is specifically organized around binary triplet atoms. | Unary, ternary, and higher-arity relations cannot be assumed to receive the same complete expansion coverage from this component. Calling the entire PM project “binary-only” would also overstate the limitation because other PM components handle structural expressions. | Generalize the expander's slot model to arbitrary arity in a separate, tested extension. Specify how each slot can reuse a variable, introduce a variable, or bind a constant; define connectedness for each arity. Keep binary behavior and its tests unchanged. |
| Medium | The current `ce-*` working facts are not run-scoped; PM's own walkthrough says to run one conjunction expansion at a time in an atomspace. | Concurrent or overlapping runs can share temporary state and interfere, even though integrated candidate intake is filtered by run ID. | Thread a run/context ID through all temporary expansion facts, support-cache requests, and cleanup rules, or use isolated atomspaces. Add a test that starts two differently configured runs and proves their outputs and cleanup do not cross. |
| Medium | Canonicalization and duplicate behavior need stronger invariance tests. The expander sorts, converts indexed variables to variables, and re-indexes; the benchmark's evaluated patterns also recorded isomorphic duplicates in some configurations. | If structurally equivalent patterns survive as distinct work or output, PM can spend time recounting them and inflate raw pattern counts. A canonicalizer should not be assumed complete merely because it exists. | Test all atom-order permutations and alpha-renamings for small patterns, including repeated variables, reverse edges, constants, and symmetric structures. Require one canonical identity and one support-cache entry per equivalence class. If tests expose duplicates, fix canonical generation/deduplication before adding more search features. |
| Lower | Background rules and derived facts are not a defined part of the current benchmark contract. | Mining stored facts and mining inferred facts can produce different supports and costs. Doing inference implicitly inside the counting loop makes results hard to explain and reproduce. | If needed, add an explicit, optional preprocessing/materialization stage that produces a named derived-fact set. Record its rules and outputs; run mining against that fixed set. Keep inference out of the default support path. |

## How to Adopt the Main WARMR Ideas

### 1. Add Bias as a Constraint Layer

Do not port WARMR's search loop wholesale. Its configuration compiler has useful
ideas (`modeh`, `modeb`, `determination`, and typed constants), but
WARMR-Experimental also contains specialized refinement/evaluation rules and
does not implement full semantic theta-subsumption. Port the declarative
contract, not assumptions of complete equivalence.

A PM bias should describe, at minimum:

- allowed predicates and their arities;
- argument types/domains;
- whether a slot reuses an existing variable, introduces a variable, or takes
  a constant;
- which predicates may follow or join the current pattern;
- optional maximum variable count or constant restrictions, if needed by the
  use case.

Apply these constraints while constructing candidates, rather than generating
the unrestricted set and filtering it afterward. The default configuration
must preserve today's PM search behavior. A biased configuration is a new,
explicit search mode and must be reported as such.

### 2. Add Key-Projected Support Without Replacing Valuation Support

Expose support as a documented choice, for example:

```metta
(INPUT SUPPORT-MODE valuations)
```

or, when the caller provides a key definition:

```metta
(INPUT SUPPORT-MODE key_projected)
(INPUT KEY-PATTERN (positive_example $key))
```

The exact input syntax should follow PM's established configuration
conventions. The implementation must count **distinct projected key tuples**,
not matching rows or full assignments. For keys with multiple fields, project
and deduplicate the complete tuple. Document the key domain/denominator
separately from absolute support.

The existing cache contract requires a canonical candidate. Extend its key so
that the same pattern under another database or support mode cannot reuse an
incompatible result. A reasonable conceptual cache record is:

```text
(support-cache database-id support-spec canonical-pattern count)
```

Here `support-spec` includes the mode and key projection when applicable.
Retain the existing `cached`/`uncached` switch for measuring cache effects.

### 3. Make Depth and Output Semantics Explicit

Keep exact-size publication as the default because it is the current expander
contract. Add cumulative output only as an explicit option. For any comparison,
state whether the result contains patterns of exactly size `d` or the union of
sizes `1..d`. Do not compare one mode's cumulative output to the other's
exact-size output.

### 4. Stage Generalization and Isolation Separately

After the bias and support contracts are stable, generalize beyond binary
triplets and add derived/background facts only if users need them. Treat each
as a separate feature with its own inputs and benchmarks. Make temporary
expansion state run-scoped before supporting concurrent requests in one
atomspace.

## Validation Plan

Before describing any feature as adopted or faster, add tests that establish
its semantics and compare it with the current behavior:

1. **Support distinction:** On the five-fact Parent example, verify that
   valuation support and key-projected support can differ, and that each is
   correct under its own definition. The supplied PDF's example gives 3
   complete assignments versus 2 distinct designated key bindings for the
   two-edge chain; use the repository's exact fixture and declared key domain
   when writing the test.
2. **Cache isolation:** Verify that valuation support, keyed support, and two
   database contexts do not share an incompatible cache entry.
3. **Bias constraints:** Include positive and negative tests for allowed and
   forbidden predicates, slot modes, constants, and joins. Verify that the
   no-bias default preserves current PM outputs.
4. **Canonical identity:** Permute atoms and consistently rename variables;
   equivalent patterns should have one canonical form and one support count.
5. **Depth contract:** Confirm exact mode emits only size `d`; cumulative mode
   equals the union of exact-size outputs for sizes `1..d`.
6. **Structure coverage:** Test unary, binary, ternary, and higher-arity atoms
   separately before claiming generalized arity support.
7. **Isolation and cleanup:** Run separate contexts and confirm no temporary
   `ce-*` or cache state leaks between them.
8. **Benchmark parity:** Compare miners only after predicate vocabulary,
   language bias, key definition, minimum-support interpretation, and depth
   output semantics have been aligned. Keep the existing benchmark records
   immutable; run new experiments for new modes and report them separately.

## Recommended Order

1. **Document contracts and add semantic tests** for support, cache scope,
   canonicalization, and output depth.
2. **Implement optional declarative bias** with the existing behavior as the
   default; benchmark candidate-count and runtime effects.
3. **Implement optional key-projected support** with isolated cache identity
   and independently validated results.
4. **Make expansion state run-scoped** and add explicit cumulative output.
5. **Consider higher arity and background-rule materialization** as separate
   extensions, only after requirements and semantics are specified.

## Bottom Line

The most useful WARMR contributions to PM are **controllable candidate
generation** and **an optional key-based support definition**. Both should be
additive modes, not replacements. PM already has support caching, connected
expansion, and anti-monotonic pruning; improve their cache scope, invariants,
and tests rather than duplicating them. The current benchmark is evidence about
the tested configurations only. New support or bias modes require new results
and must not be presented as if the old benchmark measured them.
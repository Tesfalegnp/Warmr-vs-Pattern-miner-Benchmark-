# Repository Architecture Analysis: Pattern-miner-mm2, WARMR-Algorithms, and Benchmark Suite

This document provides a source-verified architectural breakdown of all three repositories involved in the comparative study, detailing directory layouts, entry points, execution flows, dependencies, capabilities, and limitations.

---

## 1. Repository Overview

| Repository | Local Directory | Role in Study | Core Language / Engine |
|---|---|---|---|
| **Pattern-miner-mm2** | `/home/hope/Projects/Pattern-miner-mm2` | Original/current Hyperon MM2 pattern miner (frequent + surprisingness) | MeTTa / MM2 on MORK (Rust) |
| **WARMR-Algorithms** | `/home/hope/Projects/warmr-experiment` | Independent WARMR relational pattern miner (plus opt-in `--compat mm2` branch) | MeTTa / MM2 on MORK (Rust) |
| **Warmr-vs-Pattern-miner-Benchmark** | `/home/hope/Projects/warmr-pattern-miner-benchmark` | Independent orchestration, dataset preparation, normalization, analysis, plots, reports | Python 3.14 + Matplotlib + pytest |

> [!IMPORTANT]
> Only **native WARMR** (`--compat none`, the default in `scripts/run-warmr.sh`) is compared as WARMR against **Pattern-miner-mm2**. The opt-in `--compat mm2` files in `warmr-experiment/src/conjunction/` and `warmr-experiment/src/surprisingness/` are a compatibility port of Pattern-miner-mm2 and are never substituted for native WARMR in comparative runs.

---

## 2. Pattern-miner-mm2 Architecture (`/home/hope/Projects/Pattern-miner-mm2`)

### 2.1 Directory Structure & Key Source Files

```text
Pattern-miner-mm2/
├── data/
│   ├── freq-db.metta                 # Small unit-test fixture
│   ├── isurp-mock-coupled.metta      # ISurp validation fixture
│   ├── isurp-true-nested.metta       # Nested expression ISurp fixture
│   └── ugly-sodaDrinker.metta        # 59-fact Inheritance knowledge base
├── docs/
│   ├── conjunction-expansion-walkthrough.md
│   ├── data-model.md                 # Priority scheme (freq f000..f999, surp s000..s999)
│   ├── isurp-module-validation.md
│   ├── isurp-old-validation.md
│   └── testing.md
├── scripts/
│   ├── run-metta.sh                  # Direct MORK runner (reads ;; TEST-AUX & ;; TEST-STEPS)
│   └── run-tests.sh                  # 46-suite test runner (45/46 pass; 1 known failure)
└── src/
    ├── common-utils/utils.metta      # Shared callables: support-gate, canonicalize, size, prob, dst
    ├── freq/
    │   ├── frequent-pattern-miner.metta              # Integrated freq entry point
    │   └── components/
    │       ├── candidate-patterns.metta              # Valuation, shallow abstraction, prefix pruning
    │       ├── iterative-miner.metta                 # Recursive nested-expression miner (HNE + not_subsumed)
    │       └── conjunction-expansion-triplet.metta     # Connected triplet conjunction expansion
    ├── miner/
    │   ├── pattern-miner.metta       # Full public entry point (freq -> surp -> output)
    │   └── tests/                    # End-to-end tests: freq-none, freq-isurp, freq-isurp-old, freq-jsd
    └── surp/
        ├── surp.metta                # Surprisingness dispatcher (none | isurp | isurp-old | jsd)
        ├── isurp-old.metta           # Legacy ISurp (C(DB-SIZE, k) universe)
        ├── isurp/
        │   ├── isurp.metta           # Modular ISurp pipeline
        │   └── components/           # bootstrap-partitions, block-support, abstractness-sort,
        │                             # eq-prob, pro-prob-wout-joint, ji-prob-est, do-ji-prob, emp-prob-pbs
        ├── truth-values/
        │   ├── emp/                  # emp-tv, block-tv
        │   └── est/                  # truth-value-defs, beta-distribution, average-tv, pro-tv-wout-joint, ji-tv-est, do-ji-tv-est, est-tv
        └── jsd/                      # beta-cdf, average-cdf, kld, do-jsd, jsd-surprisingness
```

### 2.2 Execution Architecture

```mermaid
flowchart TD
    A["Active Facts + INPUT Configs<br/>(MIN-SUPPORT, MAX-SIZE, DB-SIZE, SURP-MODE)"] --> B["pattern-miner-fn<br/>(src/miner/pattern-miner.metta)"]
    B -->|"freq f000"| C["Materialize Facts<br/>(FACT $root-pattern)"]
    B -->|"freq f010"| D["frequent-pattern-miner-fn<br/>(src/freq/frequent-pattern-miner.metta)"]
    D -->|"freq f010..f970"| E["iterative-miner-fn + frequent-miner-fn<br/>Valuation -> Shallow Abstraction -> Pruned Prefix Spec<br/>-> HNE / not_subsumed recursion"]
    E -->|"iterative-candidate-pattern"| F["conjunction-expansion-fn (freq f999)<br/>(conjunction-expansion-triplet.metta)"]
    F -->|"support-gate (count-fast + support-cache)<br/>ce-build-fn -> canonicalize -> abstract-check"| G["expanded-conjunct at MAX-SIZE"]
    G -->|"surp s000..s930"| H["do-surp-fn (src/surp/surp.metta)"]
    H -->|"SURP-MODE none"| I["frequent-pattern"]
    H -->|"SURP-MODE isurp / isurp-old"| J["Partitions (Bell(k)-1) -> Block Support<br/>-> Interval [emin, emax] -> Distance -> Norm"]
    H -->|"SURP-MODE jsd"| K["EMPTV vs Beta-Averaged STV<br/>-> 10-bin Beta CDF -> KLD -> sqrt(JSD)"]
    J --> L["frequent-with-surprisingness"]
    K --> L
```

### 2.3 Entry Points, Dependencies, and Two Execution Modes

1. **Full End-to-End Entry Point (`src/miner/pattern-miner.metta`):**
   - Invoked via `(run-pattern-miner $root-pattern)` with `scripts/run-metta.sh`.
   - Automatically discovers constant-grounded and nested-expression 1-clause candidates from `(FACT ...)` via `candidate-patterns.metta` and `iterative-miner.metta`, passes them to `conjunction-expansion-triplet.metta`, and optionally scores final `MAX-SIZE` conjunctions via `src/surp/surp.metta` (`none`, `isurp`, `isurp-old`, `jsd`).
2. **Standalone Conjunction Expansion Entry Point (`src/freq/components/conjunction-expansion-triplet.metta`):**
   - Used in the prior benchmark (`results/final_benchmark/`) and in `src/freq/tests/components/conjunction-expansion-test.metta`.
   - Accepts explicit `(pattern 0 ($pred $left $right))` seeds directly, skipping `candidate-patterns.metta`, `iterative-miner.metta`, and `surp.metta`.
3. **Runtime Dependency:** Requires the compiled Rust **MORK** binary (`/home/hope/Projects/MORK/target/release/mork`, symlinked at `/home/hope/.local/bin/mork`) built with MM2-Helper pure builtins (`count-fast`, `partitions`, `vars_to_indices`, `indices_to_vars`, `not_subsumed`, `beta_cdf_f64`, `sort-atom`, `union-atom`).

### 2.4 Current Capabilities & Limitations

- **Capabilities:** Homomorphic valuation counting (`count-fast`), global `support-cache`, connected triplet conjunction expansion (fan-out, fan-in, chains, cycles, self-joins), nested-expression mining in `iterative-miner.metta`, size-3 abstract-clause pruning (`ce-drop-abstract-*`), and three information-theoretic surprisingness pipelines (`isurp`, `isurp-old`, `jsd`).
- **Limitations:**
  - `conjunction-expansion-triplet.metta` is strictly limited to binary triplet atoms `($pred $left $right)` (unary/3-ary/4-ary conjunction expansion is unsupported).
  - Emits `(expanded-conjunct ...)` **only** at `size == MAX-SIZE`, not cumulative levels `1..MAX-SIZE`.
  - `canonicalize-indexed-conjunction` in `src/common-utils/utils.metta` runs `sort-atom` **before** `indices_to_vars` -> `vars_to_indices`, allowing alpha-isomorphic permutations to emit duplicate raw outputs.
  - `pattern-miner.metta` materializes `(FACT $root-pattern)` and runs `valuation` across every matching fact, discovering slot-1 constants like `(HasSkill person_0002 (var 0))` in addition to slot-2 constants, and holds `support-cache` globally in AtomSpace without bound.
  - One pre-existing unit test (`src/freq/tests/components/iterative-miner-test.metta`) fails on `iterative-miner-nested-all` (45/46 pass).

---

## 3. WARMR-Algorithms Architecture (`/home/hope/Projects/warmr-experiment`)

### 3.1 Directory Structure & Key Source Files

```text
warmr-experiment/ (branch: feat/complete-warmr-adoption)
├── benchmarks/                       # 8 relational datasets + keys + final-compatibility fixtures
├── config/                           # Language bias files (*-bias.metta)
├── docs/                             # algorithm.md, architecture.md, limitations.md, comparisio_idea.md
├── scripts/
│   ├── run-warmr.sh                  # Primary CLI (--compat none [default] | --compat mm2)
│   ├── run-tests.sh                  # 24 MORK test suites (373/373 assertions pass)
│   └── test-cli-e2e.sh               # 6 CLI E2E checks
├── src/
│   ├── data-model.metta              # PoC key-witness semantics
│   ├── language-bias.metta           # Compiles modeh, modeb, mode_slot, determination, type_constant
│   ├── candidate-gen.metta           # Standalone refinement tests
│   ├── canonicalize.metta            # Literal sorting + pair dedup + alpha-renaming
│   ├── support-calc.metta            # Distinct key-witness projection + counting (Levels 1..8)
│   ├── pruning.metta                 # 64-bit gte_i64 threshold classification & prune_branch
│   ├── search-loop.metta             # Level-wise BFS search driver (Levels 1..8)
│   ├── warmr.metta                   # Top-level native pipeline coordinator (stages 150..239)
│   ├── output.metta                  # Standardized (warmr_pattern ...) emitter (stage 700)
│   ├── conjunction/                  # Opt-in --compat mm2 only (NOT native WARMR):
│   │   ├── utils.metta, candidate-abstraction.metta, conjunction-expansion.metta, conjunction-pipeline.metta
│   └── surprisingness/               # Opt-in --compat mm2 only (NOT native WARMR):
│       └── dispatch.metta, isurp.metta, isurp-old.metta, jsd.metta, truth-values.metta
└── tests/                            # 24 MeTTa test suites + Python differential suite
```

### 3.2 Native WARMR Execution Flow (`--compat none`)

```mermaid
flowchart TD
    A["Facts (.metta) + Keys (positive_example $k)<br/>+ Bias (modeh/modeb/determination/type_constant)"] --> B["Stage 110-149: language-bias.metta<br/>& search-loop.metta orderings (attr_lt, unary_lt)"]
    B --> C["Stage 150: warmr.metta<br/>Count total_positive_keys & init root candidate Q0"]
    C --> D["Stage 215-219: Level 1 Refinement rho(Q0)<br/>binary (+,-)/(+,#), unary (+), ternary (+,-,#), 4-ary (+,#,#,#)"]
    D --> E["Stage 220-236: Evaluate & Count Key Witnesses<br/>gte_i64(cnt, MIN_SUPPORT) -> frequent / prune_branch"]
    E --> F["Stage 365-675: search-loop.metta BFS Levels 2..8<br/>Ordered (# attribute) branches (L2..L5)<br/>Directed linear chains (L2..L8)"]
    F --> G["Stage 230-234: canonicalize.metta<br/>& Stage 305-343: support-calc.metta"]
    G --> H["Stage 350-369: pruning.metta<br/>Anti-monotonic prune_branch"]
    H --> I["Stage 700: output.metta<br/>Emit cumulative (warmr_pattern ...) for L=1..MAX_LENGTH"]
```

### 3.3 Note on `src/conjunction/` and `src/surprisingness/`

In `/home/hope/Projects/warmr-experiment`, the files `src/conjunction/utils.metta`, `src/conjunction/candidate-abstraction.metta`, `src/conjunction/conjunction-expansion.metta`, `src/conjunction/conjunction-pipeline.metta`, and `src/surprisingness/*` are an opt-in `--compat mm2` compatibility mode implementing Pattern-miner-mm2 semantics inside the WARMR repository. They do **not** run in native WARMR (`--compat none`), and must never be conflated with native WARMR in benchmarks.

### 3.4 Current Capabilities & Limitations

- **Capabilities:** Declarative language bias (`modeh`, `modeb`, `determination`, `type_constant`), multi-arity support (arities 1–4), key-projected distinct-entity support with multi-proof deduplication, recursive Datalog derivation in AtomSpace, anti-monotonic pruning, cumulative output across all frequent levels `1..MAX_LENGTH`, and deterministic O(1)-growth key-witness cleanup.
- **Limitations:**
  - **Hardcoded Refinement Topologies (`search-loop.metta`):** Ordered constant expansion rules (`ref_l1_to_l2_ordered`..`ref_l4_to_l5_ordered`) hardcode `(# attribute)`, producing zero Level-2+ constant combinations when bias uses `(# org)`, `(# location)`, or `(# skill)`. Relational expansion (`ref_l1_to_l2_chain`..`ref_l7_to_l8_chain`) only generates directed linear chains `(var 0)->(var 1)->...->(var k)`, omitting fan-out stars, in-stars, reverse edges, and cycles.
  - **Closed-World Constants:** Only constants explicitly declared via `(type_constant ...)` are considered.
  - **No Interestingness / Rule Generation:** Native WARMR outputs frequency (`absolute_support`, `relative_support`) only; Phase 2 association rules, ISurp, and JSD are absent from native WARMR.
  - **Fixed Level Templates:** BFS driver explicitly templates up to Level 8 (chains) and Level 5 (ordered attribute constants).

---

## 4. Comparative Benchmark Architecture (`/home/hope/Projects/warmr-pattern-miner-benchmark`)

### 4.1 Current State vs. Extended Research Pipeline

- **Datasets (`datasets/`):** 6 shared datasets (`base-parent`, `ugly-sodaDrinker`, `small`, `medium`, `large`, `very_large`) ranging from 5 to 10,000 facts, with SHA-256 manifest, WARMR `*_keys.metta` and `*_bias.metta`, and baseline/aligned Pattern-miner-mm2 seed sets.
- **Existing 5-Repetition Suite (`results/final_benchmark/`):** Executed native WARMR vs. standalone `conjunction-expansion-triplet.metta` (52/58 configurations completed 5/5 reps; 91,665 pattern instances independently validated via `scripts/validate_patterns.py`).
- **Missing Pieces Identified During Audit (Being Completed in Phases 1–13):**
  1. End-to-end execution of **full native Pattern-miner-mm2** (`src/miner/pattern-miner.metta` with `SURP-MODE = none`, `isurp`, `isurp-old`, `jsd`) alongside native WARMR so interestingness (`ISurp`, `JSD`) and iterative mining are directly measured.
  2. Instrumented level-by-level candidate/partition/pruning extraction (Phase 7).
  3. Standardized `experiments/` layout with Phase 5 normalized JSON buckets (`matched_patterns`, `pattern_miner_only_patterns`, `warmr_only_patterns`, `uncertain_matches`).
  4. Statistical analysis (95% CIs, effect sizes, Wilcoxon/Mann-Whitney tests), all 20+ PNG+SVG figures, unified `scripts/run_comparison.py` CLI, pytest suite, and 20-section `report/final_research_report.md`.

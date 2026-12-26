# Complete Algorithmic and Experimental Comparison of Pattern-miner-mm2 vs. Native WARMR on MORK

---

## 1. Abstract

This study presents an independent, reproducible, source-verified comparison between **Pattern-miner-mm2** (`/home/hope/Projects/Pattern-miner-mm2`) and **Native WARMR** (`/home/hope/Projects/warmr-experiment`, `--compat none`) executed on the Rust **MORK** rule kernel. Both implementations execute strictly through their native pipelines over identical underlying `.metta` datasets (`5` to `10,000` facts) without shared candidate pools or output cross-imitation.

We evaluate three complementary experimental tracks: **(A)** a 5-repetition scaling suite comparing Native WARMR against Pattern-miner-mm2's standalone `conjunction-expansion-triplet.metta` (`52/58` configurations completed = `260` runs; `91,665` pattern instances independently validated); **(B)** a 5-repetition end-to-end suite comparing Native WARMR against full `Pattern-miner-mm2` (`src/miner/pattern-miner.metta`) across frequency-only (`none`), modular `isurp`, legacy `isurp-old`, and Beta-CDF `jsd` modes (`36/36` configurations = `180` runs); and **(C)** instrumented per-level candidate, pruning, and Bell-partition probes (`28` level records).

Key findings reveal fundamental algorithmic divergence: at depth 1, standalone `conjunction-expansion-triplet.metta` outperforms Native WARMR across all 6 datasets (`1.97x`–`10.23x` faster; Mann-Whitney $p = 0.0079$, Cliff's $\delta = 1.0$ on 5/6 datasets). At depth $\ge 2$, Native WARMR maintains flat memory (`7.91–19.85 MiB` peak RSS) and finishes all `21/21` configurations (up to `17.47 min` at `10,000` facts, depth 5) because its refinement rules explore only directed linear chains and hardcoded `(# attribute)` constants. Conversely, Pattern-miner-mm2 expands arbitrary connected joins (stars, in-stars, cycles, reverse edges, multi-attribute conjunctions), causing combinatorial growth (`138,834` cached candidates and `30,247` unique patterns on `Medium` aligned depth 4 in `30.07 min / 1,389.15 MiB` RSS; `104,678` cached candidates on `Very Large` aligned depth 3 in `61.50 min / 1,495.58 MiB` RSS). Full `pattern-miner.metta` additionally discovers data-driven slot-1/slot-2 constants and computes `ISurp`/`JSD` scores (`0` native equivalents in WARMR), with `isurp` and `isurp-old` agreeing strongly on rank ($\rho = 0.903$, $p = 9.05 \times 10^{-9}$) while `jsd` exhibits weak or negative rank correlation with `isurp` ($\rho \in [-0.449, +0.218]$).

---

## 2. Introduction

Frequent relational pattern mining discovers recurring structural regularities across interconnected entities and relations without flattening multi-relational knowledge bases into propositional tables. Two independent implementations have been developed on OpenCog Hyperon's **MORK/MM2** engine:

1. **Pattern-miner-mm2** (`iCog-Labs-Dev/Pattern-miner-mm2`): An MM2 port and optimization of Hyperon's Pattern Miner combining valuation-based specialization, iterative nested-expression mining, connected binary-triplet conjunction expansion, and information-theoretic surprisingness measures (`ISurp`, `ISurp-old`, `JSD`).
2. **WARMR-Algorithms** (`Tesfalegnp/WARMR-Algorithms`, local `warmr-experiment`): An independent first-principles implementation of Dehaspe & Toivonen's (1999) Inductive Logic Programming (ILP) WARMR algorithm in MeTTa/MM2 using declarative language bias (`modeh`, `modeb`, `determination`, `type_constant`) and key-projected support.

Prior informal comparisons risked conflating standalone component benchmarks with full pipelines, ignoring incompatible support semantics, or referencing opt-in compatibility branches (`--compat mm2` in `warmr-experiment`). This study resolves those gaps through source-level mathematical auditing and independent native experiments.

---

## 3. Research Objectives

1. **Architecture & Execution:** How do Pattern-miner-mm2 and Native WARMR actually execute on MORK?
2. **Algorithmic Differences:** What are their fundamental differences in candidate generation, search topology, support semantics, canonicalization, pruning, and interestingness?
3. **Capabilities:** What capabilities are unique to Pattern-miner-mm2 vs. unique to Native WARMR?
4. **Discovery & Overlap:** On identical datasets, which algorithm discovers more patterns, and why do pattern sets diverge at depth $\ge 2$?
5. **Performance & Scalability:** How do wall time, CPU utilization, peak memory, candidate-to-pattern ratio, and scalability compare across `5` to `10,000` facts and depths `1` to `5`?
6. **Pattern Quality & Surprisingness:** How do support distributions, `ISurp`, `ISurp-old`, and `JSD` compare, and can interestingness be evaluated independently?

---

## 4. Background

**WARMR** (Dehaspe & Toivonen, 1999) traverses a lattice of Datalog queries rooted at a designated `key` entity (`positive_example(X)`). Support counts the number of **distinct key entities** satisfying the existential query, ensuring anti-monotonicity ($\text{supp}(Q \wedge L) \le \text{supp}(Q)$) and eliminating multi-proof inflation.

**Pattern-miner-mm2** descends from OpenCog's hypergraph pattern mining framework: it extracts concrete constants from data via `valuation` and `shallow-abstraction`, expands connected triplet conjunctions via `conjunction-expansion-triplet.metta`, counts **all homomorphic valuations** via MORK's `count-fast` sink, and scores surprisingness by comparing empirical pattern probability against joint-independent partition estimates (`ISurp`) or Beta-CDF Jensen-Shannon distance (`JSD`).

---

## 5. Algorithm Architecture

Detailed source-level architectural diagrams and module inventories are documented in [repository_architecture.md](file:///home/hope/Projects/warmr-pattern-miner-benchmark/docs/research/repository_architecture.md).

- **Pattern-miner-mm2 (`src/miner/pattern-miner.metta`):** Uses `(freq f000..f999)` and `(surp s000..s999)` priority tuples so all frequent mining finishes before surprisingness begins. `frequent-pattern-miner.metta` runs `iterative-miner.metta` (`candidate-patterns.metta` + `not_subsumed`), hands `iterative-candidate-pattern` facts to `conjunction-expansion-triplet.metta` at `f999`, and passes `MAX-SIZE` `expanded-conjunct` facts to `surp.metta`.
- **Native WARMR (`src/warmr.metta` + `src/search-loop.metta`):** Compiles `modeh`/`modeb`/`determination`/`type_constant` in `language-bias.metta` (`110..149`), runs Level 1 `rho(Q0)` (`215..236`), expands Levels 2–8 in `search-loop.metta` (`365..675`), evaluates distinct `key_witness` sets in `support-calc.metta`, prunes via `gte_i64` in `pruning.metta`, and emits cumulative `(warmr_pattern ...)` facts in `output.metta` (`700`).

> [!IMPORTANT]
> `warmr-experiment` (`feat/complete-warmr-adoption` branch) also includes an opt-in `--compat mm2` layer (`src/conjunction/*`, `src/surprisingness/*`). Consistent with the experimental fairness rule, **all WARMR experiments in this benchmark execute `--compat none` (Native WARMR) exclusively**.

---

## 6. Methodology

Full experimental methodology and dataset details are in [methodology.md](file:///home/hope/Projects/warmr-pattern-miner-benchmark/docs/research/methodology.md) and [dataset_inventory.md](file:///home/hope/Projects/warmr-pattern-miner-benchmark/docs/experiments/dataset_inventory.md).

### Datasets (SHA-256 Pinned in [experiments/datasets/manifest.json](file:///home/hope/Projects/warmr-pattern-miner-benchmark/experiments/datasets/manifest.json))

| Dataset | Tier | Facts | Entities | Keys | Constants | Min Support | Depths |
|---|---|---:|---:|---:|---:|---:|---|
| `parent` | Small (Correctness) | 5 | 7 | 7 | 0 | 1 | `[1, 2]` |
| `ugly_soda_drinker` | Small (Correctness) | 60 | 25 | 20 | 5 | 2 (and 5 in Track B) | `[1, 2, 3]` |
| `small` | Small | 100 | 43 | 30 | 14 | 2 | `[1, 2, 3]` |
| `medium` | Medium (Performance) | 1,000 | 175 | 150 | 25 | 5 | `[1, 2, 3, 4]` |
| `large` | Large (Scalability) | 5,000 | 454 | 400 | 54 | 5 | `[1, 2, 3, 4]` |
| `very_large` | Large (Scalability) | 10,000 | 901 | 800 | 101 | 5 | `[1, 2, 3, 4, 5]` |

### Experimental Tracks
- **Track A (`results/final_benchmark/`):** Native WARMR vs. Pattern-miner-mm2 standalone `conjunction-expansion-triplet.metta` (`baseline` and `aligned` seed modes), $n=5$ repetitions, `/usr/bin/time -v` + `time.perf_counter()`.
- **Track B (`experiments/raw_results/`):** Native WARMR vs. Full `Pattern-miner-mm2` (`pattern-miner.metta`) across `SURP-MODE` $\in \{\text{none}, \text{isurp}, \text{isurp-old}, \text{jsd}\}$, $n=5$ repetitions.
- **Track C (`experiments/metrics/level_generation_comparison.csv`):** Direct per-level candidate, pruning, and partition probes.

---

## 7. Fairness and Reproducibility

1. **Zero Cross-Contamination:** Each algorithm executes from its native repository using its own CLI/runner in isolated subprocesses (`start_new_session=True`, isolated `TMPDIR`).
2. **Data Equivalence:** Both miners read the exact same `.metta` fact files (verified via SHA-256 checksums, 0 missing values, 0 duplicates). Note that `Pattern-miner-mm2/data/ugly-sodaDrinker.metta` contains 59 facts whereas `datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta` contains 60 facts; both miners in our benchmark run on the exact 60-fact file.
3. **Seed Alignment:** Track A `aligned` mode extracts every `type_constant` from WARMR's `*_bias.metta` into Pattern-miner-mm2's seeds; Track B `pattern-miner.metta` discovers constants automatically from `(FACT ...)`.
4. **No Fabricated Metrics:** Unavailable fields (e.g., WARMR `isurp`/`jsd`, or internal MORK phase wall clocks) remain `null` and are explicitly documented.

---

## 8. Algorithmic Differences

Full 13-dimension classification, formulas, and pseudocode are in [algorithmic_differences.md](file:///home/hope/Projects/warmr-pattern-miner-benchmark/docs/research/algorithmic_differences.md). Core structural contrasts:

| Dimension | Pattern-miner-mm2 | Native WARMR | Classification |
|---|---|---|---|
| **Support calculation** | Homomorphic valuations (`count-fast`), unbounded, non-anti-monotonic under new vars | Distinct `(positive_example $k)` keys (`key_witness`), bounded $\le N$, anti-monotonic | Conceptually similar, mathematically different |
| **Pattern expansion** | Connected triplet joins (stars, in-stars, cycles, reverse edges, multi-constants) | Templated directed chains (`L2..L8`) & hardcoded `(# attribute)` branches (`L2..L5`) | Conceptually similar, mathematically different |
| **Canonicalization** | `sort-atom` *before* `indices_to_vars` -> `vars_to_indices` (leaves isomorphic duplicates) | `sort-atom` + pair dedup + alpha-norm + `attr_lt`/`unary_lt` symmetry breaking | Conceptually similar, mathematically different |
| **Output depth** | Exact `size == MAX-SIZE` only | Cumulative levels `1..MAX_LENGTH` | Conceptually similar, mathematically different |
| **Arity & Nesting** | Nested terms in `iterative-miner`; strictly binary triplets in expansion | Flat arities 1–4; no nested expressions | Conceptually similar, mathematically different |
| **ISurp / JSD** | Modular `isurp` (`DB-SIZE^k` + `eq-prob`), `isurp-old` ($\binom{D}{k}$), Beta-CDF `jsd` | Not implemented natively | Available in Pattern-miner-mm2 only |
| **Recursive Datalog** | Not supported | Supported via `exec` derivation rules in AtomSpace | Available in Native WARMR only |

---

## 9. Experimental Results

### Track A Summary (`52/58` configs completed = `260` runs; `6` incomplete deep PM runs)

![Overall Performance Summary](../experiments/plots/20_overall_performance_summary.png)

| Dataset | Algorithm / Mode | Depth | Mean Wall | 95% CI (ms) | Mean RSS (MiB) | Unique Patterns | Candidates |
|---|---|---:|---:|---|---:|---:|---:|
| Parent | WARMR (native) | 2 | 165.2 ms | [97.3, 233.1] | 7.93 | 2 | 2 |
| Parent | PM (baseline) | 2 | 43.4 ms | [30.8, 56.1] | 7.11 | 3 | 7 |
| Ugly-sodaDrinker | WARMR (native) | 3 | 136.9 ms | [127.3, 146.5] | 8.01 | 20 | 23 |
| Ugly-sodaDrinker | PM (baseline) | 3 | 186.9 ms | [151.5, 222.4] | 7.96 | 6 | 25 |
| Small | WARMR (native) | 3 | 123.7 ms | [118.8, 128.6] | 7.93 | 13 | 17 |
| Small | PM (aligned) | 3 | 2.44 s | [2049.7, 2826.1] | 18.06 | 18 | 834 |
| Medium | WARMR (native) | 4 | 859.1 ms | [594.0, 1124.1] | 8.00 | 145 | 145 |
| Medium | PM (baseline) | 4 | 9.80 min | [551314, 624365] | 39.54 | 1,919 | 6,256 |
| Medium | PM (aligned) | 4 | 30.07 min | [1777101, 1831453] | 1,389.15 | 30,247 | 138,834 |
| Large | WARMR (native) | 3 | 5.46 s | [5310.2, 5603.7] | 8.06 | 93 | 93 |
| Large | PM (aligned) | 3 | 12.15 min | [709473, 748467] | 471.73 | 9,171 | 33,450 |
| Large | WARMR (native) | 4 | 56.29 s | [49234, 63338] | 9.31 | 174 | 174 |
| Very Large | WARMR (native) | 3 | 10.34 s | [10089, 10586] | 10.38 | 140 | 140 |
| Very Large | PM (aligned) | 3 | 61.50 min | [3544371, 3835734] | 1,495.58 | 15,855 | 104,678 |
| Very Large | WARMR (native) | 5 | 17.47 min | [1036283, 1060197] | 19.85 | 464 | 464 |

### Track B Summary (Full End-to-End `pattern-miner.metta`, `36/36` configs completed = `180` runs)

| Dataset (s) | Depth | WARMR Wall (ms) | PM Full `none` Wall (ms) | PM Full `isurp` Wall (ms) | PM Full `isurp-old` Wall (ms) | PM Full `jsd` Wall (ms) | PM Unique Patterns |
|---|---:|---:|---:|---:|---:|---:|---:|
| Parent (`s=1`) | 1 | 166.5 | 176.9 | — | — | — | 15 (W=1) |
| Parent (`s=1`) | 2 | 157.3 | 479.6 | 755.1 | 599.2 (0 out) | 1,170.7 | 21 (W=2 cum) |
| Ugly (`s=5`) | 2 | 166.6 | 338.2 | 457.9 | — | 970.5 | 16 (W=14 cum) |
| Ugly (`s=5`) | 3 | 177.2 | 819.4 | 1,491.6 | 1,102.7 | 2,556.0 | 22 (W=20 cum) |
| Ugly (`s=2`) | 2 | 167.3 | 1,502.9 | 2,647.9 | — | 3,951.5 | 176 (W=14 cum) |
| Ugly (`s=2`) | 3 | 166.3 | 12,789.2 | — | — | — | 672 (W=20 cum) |
| Small (`s=2`) | 1 | 167.1 | 580.1 | — | — | — | 36 (W=13 cum) |
| Small (`s=2`) | 2 | 167.0 | 3,138.2 | 4,173.5 | — | 7,807.0 | 130 (W=13 cum) |
| Small (`s=2`) | 3 | 167.0 | 22,325.3 | — | — | — | 527 (W=13 cum) |
| Medium (`s=5`) | 1 | 248.0 | 2,738.7 | — | — | — | 40 (W=28 cum) |

---

## 10. Pattern Discovery Comparison

![Pattern Overlap Comparison](../experiments/plots/16_pattern_overlap_comparison.png)
![Unique Patterns per Algorithm](../experiments/plots/17_unique_patterns_per_algorithm.png)

1. **Exact Agreement Cases:** Track A aligned depth 1 (`Small` through `Very Large`, $J=1.000$) and `Ugly-sodaDrinker` cumulative depths `1..3` ($J=1.000$) match identically.
2. **Track A Divergence at Depth $\ge 2$:** On `Medium` aligned depth 4, cumulative Jaccard drops to $J = 0.004$ (`145` shared vs. `32,822` PM-only patterns). Two verified implementation reasons drive this gap:
   - Native WARMR's `search-loop.metta` hardcodes `(# attribute)` in `ref_l1_to_l2_ordered`..`ref_l4_to_l5_ordered`, generating `0` Level-2+ constant combinations on `org`/`location`/`skill` biases.
   - Native WARMR's binary-relation rules generate directed chains only, whereas Pattern-miner-mm2 explores fan-outs, in-stars, reverse edges, and parallel predicates.
3. **Track B Full Pipeline Discovery:** `pattern-miner.metta` automatically discovers slot-1 entity constants (e.g., `(HasSkill person_0002 (var 0))` on `Small`, yielding `36` size-1 patterns vs. WARMR's `13`), achieving `100%` coverage of WARMR's exact-depth patterns across all Track B pairs where WARMR finds patterns, while producing larger supersets (`527` vs `0` at `Small` d=3; `672` vs `6` at `Ugly s=2` d=3).
4. **Pre-Alpha Duplicate Emission:** Sorting before alpha-renaming in `utils.metta` produced `20,363` isomorphic duplicate raw records out of `50,610` on `Medium` aligned depth 4 (`20,937` cumulative), and `28` duplicates out of `555` on Track B `Small` depth 3 (`527` unique).

---

## 11. Performance, Search-Space Efficiency, and Level-by-Level Partitions

![Runtime Comparison](../experiments/plots/06_runtime_comparison.png)
![Memory Comparison](../experiments/plots/07_memory_comparison.png)
![Candidate Generation Comparison](../experiments/plots/04_candidate_generation_comparison.png)
![Phase 7 Level Generation and Partitions](../experiments/plots/21_level_generation_and_partitions.png)

### Statistical Significance ($n=5$ Independent Runs per Configuration)
Across `31` completed Track A paired configurations ([statistical_analysis.csv](file:///home/hope/Projects/warmr-pattern-miner-benchmark/experiments/metrics/statistical_analysis.csv)):
- Pattern-miner-mm2 is faster in `14/31` pairs (all depth-1 pairs, `Parent` d=2, `Ugly` d=2, and `Small` baseline where 0 facts match); Native WARMR is faster in `17/31` pairs (all multi-relational aligned pairs at $d \ge 2$).
- `29/31` pairs achieve the minimum possible two-sided Mann-Whitney $U$ $p$-value for $n_1=n_2=5$ ($p = 0.0079$, $|\delta| = 1.0$, $|g| \in [1.93, 58.85]$ for runtime and up to $1528.7$ for RSS). Only `Parent` baseline d=1 ($p=0.0952$, cold-start variance on PM rep 1) and `Small` baseline RSS/wall pairs with near-tied values exceed $0.01$.

### Phase 7: Level-by-Level Candidate Generation & Bell Partitions

| Dataset (`min_supp`) | Algorithm | Level | Candidates Gen | Unique Cands | Accepted | Pruned | ISurp Partitions ($B_L - 1$) |
|---|---|---:|---:|---:|---:|---:|---:|
| Parent (`s=1`) | WARMR | L1 / L2 | 1 / 1 | 1 / 1 | 1 / 1 | 0 / 0 | N/A |
| Parent (`s=1`) | PM (base) | L1 / L2 | 1 / 7 | 1 / 6 | 1 / 4 (3 uniq) | 0 / 3 | 0 / 1 |
| Ugly (`s=2`) | WARMR | L1 / L2 / L3 | 5 / 10 / 8 | 5 / 10 / 8 | 5 / 9 / 6 | 0 / 1 / 2 | N/A |
| Ugly (`s=2`) | PM (base) | L1 / L2 / L3 | 5 / 10 / 10 | 5 / 10 / 10 | 5 / 9 / 6 | 0 / 1 / 4 | 0 / 1 / 4 |
| Small (`s=2`) | WARMR | L1 / L2 / L3 | 17 / 0 / 0 | 17 / 0 / 0 | 13 / 0 / 0 | 4 / 0 / 0 | N/A |
| Small (`s=2`) | PM (align) | L1 / L2 / L3 | 17 / 208 / 609 | 17 / 208 / 609 | 13 / 37 / 18 | 4 / 171 / 591 | 0 / 1 / 4 |
| Medium (`s=5`) | WARMR | L1 / L2 / L3 | 28 / 9 / 27 | 28 / 9 / 27 | 28 / 9 / 27 | 0 / 0 / 0 | N/A |
| Medium (`s=5`) | PM (align) | L1 / L2 / L3 | 28 / 576 / 9,136 | 28 / 573 / 8,264 | 28 / 250 / 3,016 | 0 / 326 / 6,120 | 0 / 1 / 4 |

Note on the $2 \to 5 \to 16$ reference observation: Bell numbers $B_2 = 2, B_3 = 5, B_4 = 15$ govern ISurp's partition generator ($B_k - 1 = 1, 4, 14$ non-trivial partitions in `MORK/kernel/src/helper_ext.rs`); on `Pattern-miner-mm2`'s `ugly-sodaDrinker` ($s=5$) run, full `pattern-miner.metta` emitted $6 \to 16 \to 22$ patterns at sizes $1 \to 2 \to 3$ on the 60-fact benchmark dataset (vs. $6 \to 16 \to 19$ on the 59-fact repo copy).

---

## 12. Pattern Quality, Support, ISurp, and JSD

![Support Distribution](../experiments/plots/12_support_distribution.png)
![Interestingness Distribution](../experiments/plots/13_interestingness_distribution.png)
![ISurp Comparison](../experiments/plots/14_isurp_comparison.png)
![JSD Comparison](../experiments/plots/15_jsd_comparison.png)

- **Support Divergence:** On `Parent` d=2, `((parent (var 0) (var 1)) (parent (var 1) (var 2)))` has WARMR support `2` keys vs. PM valuation support `3`. On `Very Large` d=2, PM's hub fan-out `((Friend (var 0) (var 1)) (Friend (var 0) (var 2)))` reaches `158,924` valuations.
- **ISurp vs. ISurp-old:** On `Ugly-sodaDrinker` (`d=3, s=5`, 22 patterns), `isurp` spans `[0.6111, 0.9333]` (mean `0.6932`) whereas `isurp-old` clusters tightly in `[0.9993, 0.9999]` (mean `0.9995`) because `isurp-old` divides block supports by $\binom{60}{3} = 34{,}220$ without `eq-prob` ($1/60^2$). Rank correlation remains high ($\rho = 0.903$, $p = 9.05 \times 10^{-9}$). Independent Python verification of modular `isurp` matches all `22/22` MORK scores within `< 1e-9`.
- **JSD vs. ISurp:** `jsd` ranks patterns inversely or orthogonally to `isurp` (`Parent d=2`: $\rho = -0.449$, $p=0.041$; `Small d=2`: $\rho = -0.446$, $p=1.05 \times 10^{-7}$; `Ugly d=2 s=2`: $\rho = -0.415$, $p=1.03 \times 10^{-8}$; `Ugly d=3 s=5`: $\rho = -0.164$, $p=0.465$). `isurp` assigns its highest scores to high-valuation star joins whose observed count vastly exceeds independence expectations, whereas `jsd` gives lower divergence to high-variance/low-confidence joint estimates when `EMPTV` confidence is tiny ($0.1 \cdot U/(U+800)$).
- **Bug/Scope Discovery in `isurp-old.metta`:** `isurp-old` emits `0` patterns on `Parent d=2` and `Ugly d=2` because its `interval-bounds` rule explicitly matches 3-conjunct tuples `($c1 $c2 $c3)` only.

---

## 13. Scalability

![Runtime vs Dataset Size](../experiments/plots/08_runtime_vs_dataset_size.png)
![Memory vs Dataset Size](../experiments/plots/09_memory_vs_dataset_size.png)
![Scalability Comparison](../experiments/plots/19_scalability_comparison.png)

- **Dataset Size Scaling:** At depth 1, both miners scale linearly and sub-second (`< 1 s` up to `10,000` facts). At depth 3 (aligned), PM wall time jumps from `2.44 s` (`100` facts) $\to$ `47.90 s` (`1,000`) $\to$ `12.15 min` (`5,000`) $\to$ `61.50 min` (`10,000`), and RSS grows from `18.06 MiB` $\to$ `1,495.58 MiB`. Native WARMR scales from `123.7 ms` $\to$ `10.34 s` with `7.93–10.38 MiB` RSS across the same span.
- **Depth Scaling:** Native WARMR completes depth 4 on `Large` (`56.29 s`, `9.31 MiB`) and depth 5 on `Very Large` (`17.47 min`, `19.85 MiB`), whereas PM depth 4/5 on `Large` and `Very Large` did not finish (`1` interrupted at `133.02 min`, `5` earlier 180s timeouts).

---

## 14. Discussion

The dramatic runtime and memory gap at depth $\ge 2$ is primarily **search-space-driven**, not purely implementation overhead:
1. Pattern-miner-mm2 explores the full connected binary-triplet space ($O(10^4\text{--}10^5)$ candidates on `Medium`–`Very Large`) and caches every evaluated pattern globally in `(support-cache ...)` inside AtomSpace, driving memory to `1.4–1.5 GiB`.
2. Native WARMR restricts expansion via declarative bias and templated chains (`O(10^1\text{--}10^2)` candidates) and immediately retracts temporary `key_witness` atoms after each level, holding RSS below `20 MiB`.
3. However, WARMR's speed comes at the cost of **missing** connected fan-outs, cycles, reverse edges, and multi-constant combinations on non-`attribute` types (`org`, `location`, `skill`).

---

## 15. Advantages and Limitations

- **Pattern-miner-mm2 Advantages:** Expressive connected join discovery; automatic data-driven constant discovery (`pattern-miner.metta`); nested-expression recursion (`iterative-miner.metta`); built-in `ISurp` and `JSD` interestingness ranking; fast `count-fast` depth-1 execution.
- **Pattern-miner-mm2 Limitations:** Strictly binary triplets in conjunction expansion; unbounded `support-cache` memory growth; pre-alpha `sort-atom` duplicates; non-anti-monotonic valuation counts; `isurp-old` limited to $k=3$.
- **Native WARMR Advantages:** Declarative language bias (`modeh`, `modeb`, `determination`); multi-arity support (arities 1–4); anti-monotonic key-projected support; recursive Datalog support; flat `< 20 MiB` memory footprint and cumulative output.
- **Native WARMR Limitations:** Hardcoded `(# attribute)` and linear chain templates in `search-loop.metta`; closed-world `type_constant` requirement; no nested terms; no native `ISurp`, `JSD`, or Phase 2 association-rule confidence.

---

## 16. Threats to Validity

See [limitations.md](file:///home/hope/Projects/warmr-pattern-miner-benchmark/docs/results/limitations.md) for the complete 8-point threat catalog (asymmetric search spaces at $d \ge 2$, non-comparable support scales, $n=5$ minimum Mann-Whitney $p=0.0079$, sub-10ms CPU timer quantization, 6 incomplete deep Track A PM runs, and absence of internal MORK phase timers).

---

## 17. Conclusion

1. **How they work:** Pattern-miner-mm2 mines connected homomorphic conjunctions (`count-fast`) optionally scored by `ISurp`/`JSD`; Native WARMR mines mode-constrained Datalog queries with key-projected anti-monotonic support.
2. **Discovery:** Pattern-miner-mm2 discovers vastly more patterns at $d \ge 2$ (`30,247` vs. `145` on `Medium d=4`) and covers `100%` of WARMR's exact-depth patterns in Track B, while WARMR discovers higher-arity (3/4-ary), unary, and recursive Datalog patterns inaccessible to triplet expansion.
3. **Efficiency:** Pattern-miner-mm2 is `1.97x–10.23x` faster at depth 1; Native WARMR is orders of magnitude faster and uses `70x–150x` less peak memory at depths 3–5 on multi-relational KBs.
4. **Quality:** `ISurp` and `JSD` provide meaningful surprisingness ranking natively in Pattern-miner-mm2 (with `isurp` fixing `isurp-old`'s $k=3$-only and missing `eq-prob` limitations), whereas Native WARMR provides rational `relative_support` only.

---

## 18. Future Work

1. Fix `canonicalize-indexed-conjunction` in `Pattern-miner-mm2/src/common-utils/utils.metta` to alpha-normalize before sorting (or take minimum permutation) and add `unique-atom` to eliminate duplicate candidates prior to `count-fast`.
2. Generalize `warmr-experiment/src/search-loop.metta` to parameterize `(# $any_type)` instead of hardcoded `(# attribute)` and support fan-out/star joins.
3. Port WARMR's key-projected anti-monotonic support option into `Pattern-miner-mm2`, and add optional `support-cache` eviction/pruning for deep runs.

---

## 19. References

1. Dehaspe, L., & Toivonen, H. (1999). *Discovery of Frequent Datalog Patterns*. Data Mining and Knowledge Discovery, 3(1), 7–36.
2. Dehaspe, L., & De Raedt, L. (1997). *Mining Association Rules in Multiple Relations*. ILP-97, LNAI 1297, 125–132.
3. iCog-Labs-Dev. *Pattern-miner-mm2* (`/home/hope/Projects/Pattern-miner-mm2`).
4. Tesfalegnp. *WARMR-Algorithms* (`/home/hope/Projects/warmr-experiment`).
5. MORK Kernel & MM2-Helper (`/home/hope/Projects/MORK`).

---

## 20. Reproduction Instructions

```bash
# 1. Verify environment, paths, and dataset SHA-256 checksums
python3 scripts/run_comparison.py --validate

# 2. Run central reproducible pipeline (Track B 5-rep full PM + WARMR, Track C probes, normalization, stats, 21 PNG+SVG plots)
python3 scripts/run_comparison.py --all --reps 5

# 3. Optionally re-run Track A long scaling suite (unlimited timeout)
python3 scripts/run_benchmark_suite.py --reps 5 --timeout 0
python3 scripts/analyze_and_report.py

# 4. Run automated validation & test suites across all repositories
pytest -q
(cd /home/hope/Projects/warmr-experiment && MORK_BIN=/home/hope/.local/bin/mork ./scripts/run-tests.sh)
(cd /home/hope/Projects/Pattern-miner-mm2 && MORK_BIN=/home/hope/.local/bin/mork ./scripts/run-tests.sh)
```

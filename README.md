# WARMR and Pattern Miner MM2 Benchmark

This project compares two systems that find patterns in relational data: **WARMR** and **Pattern-miner-MM2**. The benchmark includes six datasets, from a five-fact Parent example to a 10,000-fact synthetic dataset.

It measures runtime and memory, compares the patterns each system finds, and independently checks the reported support counts. The goal is to show what each system does under the tested configurations, including where a comparison is not like-for-like.

## Main Findings

- **The systems find the same patterns when their candidate inputs are aligned.** For the Small, Medium, Large, and Very Large datasets, matching Pattern Miner seeds to WARMR's bias gives exact pattern-set agreement at depth 1 (`J = 1.000`). The Ugly-sodaDrinker results also match when Pattern Miner outputs from each depth are combined.
- **The baseline differences mostly reflect different inputs.** For example, the baseline Pattern Miner runs use only three relational seeds, while WARMR also searches constant-based patterns. When the seed sets differ, pattern counts are not a fair measure of which miner can find more.
- **The faster system depends on search depth and configuration.** With aligned depth-1 inputs, Pattern Miner takes about 3.6 to 3.8 times less end-to-end time than WARMR on the Medium, Large, and Very Large datasets. In the depth-2 probes, it takes 3.35 times longer on Large and 5.27 times longer on Very Large. Those probes also search different candidate spaces, so treat them as measured workload comparisons, not universal speed rankings.
- **The systems count support differently.** WARMR counts distinct key entities that match at least once. Pattern Miner counts all complete variable assignments that match. An independently implemented evaluator checked the reported values, with zero mismatches.
- **Pattern Miner has a specific runtime requirement and output behavior.** The tested `main` branch requires a MORK build with the `count-fast` sink. A run reports patterns at the requested maximum size, not all sizes up to it.

For the detailed correctness verdict, including what was verified and why some pattern sets differ, see [Algorithm Correctness and Pattern-Set Comparison](docs/ALGORITHM_CORRECTNESS_COMPARISON.md).

## How to Read This Page

The results table below gives representative measurements; the linked report contains individual repetitions, detailed comparisons, validation methods, and limitations. `d` means pattern depth (the number of relations in a pattern), and `s` means minimum support. `J` is the Jaccard similarity between two pattern sets: `1.000` means the sets match exactly; `0` means they have no patterns in common.

“Aligned” means both systems were given equivalent candidate patterns to examine. “Baseline” means the original configurations, which can use different candidate inputs. Keep that distinction in mind when comparing pattern counts or runtimes.

---

## Visual Overview

---

## Visual Overview

### 1. Depth-1 Scaling Across Small → Medium → Large → Very Large (`100` to `10,000` Facts)

Pattern-miner-MM2 scales near-linearly at `d=1` even when aligned to all `57` (`Large`) and `104` (`Very Large`) bias patterns, while both miners stay under `10.5 MB` peak RSS.

![Depth-1 Runtime and Memory Scaling](results/plots/validated_scaling_d1_small_to_very_large.png)

### 2. Depth-2 Runtime Crossover on Large (`5k`) and Very Large (`10k`) Graphs

Unconstrained connected joins at `d=2` cause Pattern-miner-MM2 runtime to overtake WARMR as graph density and hub degree grow (`158,924` valuations for `((Friend (var 0) (var 1)) (Friend (var 0) (var 2)))` on `Very Large`).

![Depth-2 Runtime Crossover](results/plots/validated_depth2_crossover_large_vs_very_large.png)

### 3. Normalized Pattern Identity Similarity (`SAME` / `PARTIALLY SAME` / `WARMR ONLY`)

Rather than comparing raw counts alone, every output is alpha-normalized and atom-order canonicalized to measure true structural overlap (`Jaccard = |Intersection| / |Union|`).

![Normalized Pattern Identity Similarity](results/plots/validated_pattern_identity_jaccard.png)

---

## Summary Results Table (`main` Branches, 5 Repetitions Each)

| Dataset (`Facts`) | Config / Mode | WARMR Wall Median | PM Wall Median | WARMR RSS | PM RSS | WARMR Patterns (Unique) | PM Patterns (Unique / Raw) | Discovered Pattern Comparison (Jaccard) |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **Parent** (`5`) | `d=2, s=1` *(single run)* | `141.19 ms` | `37.09 ms` | `8,072 KB` | `7,144 KB` | `2` | `3` (`4` raw) | **PARTIALLY SAME** (`0.250`) |
| **Parent** (`5`) | `d=2, s=1` *(cumulative `d=1..2`)* | — | — | — | — | `2` | `4` (`5` raw) | **PARTIALLY SAME** (`0.500`) |
| **Ugly** (`60`) | `d=1, s=1` | `128.11 ms` | `18.05 ms` | `8,088 KB` | `6,852 KB` | `5` | `5` (`5` raw) | **SAME** (`1.000`) |
| **Ugly** (`60`) | `d=2, s=2` *(cumulative `d=1..2`)* | `145.12 ms` | `74.10 ms` *(d=2)* | `8,088 KB` | `7,588 KB` | `14` | `14` (`14` raw) | **SAME** (`1.000`) |
| **Ugly** (`60`) | `d=3, s=2` *(cumulative `d=1..3`)* | `137.96 ms` | `151.85 ms` *(d=3)* | `8,088 KB` | `8,124 KB` | `20` | `20` (`20` raw) | **SAME** (`1.000`) |
| **Small** (`100`) | `d=1, s=2` *(baseline)* | `137.18 ms` | `12.69 ms` | `8,040 KB` | `6,880 KB` | `13` | `0` (`0` raw) | **WARMR ONLY** (`0.000`) |
| **Small** (`100`) | `d=1, s=2` *(aligned `14` seeds)* | `137.18 ms` | — *(single ctrl)* | `8,040 KB` | — | `13` | `13` (`13` raw) | **SAME** (`1.000`) |
| **Medium** (`1,000`) | `d=1, s=5` *(baseline)* | `170.96 ms` | `19.49 ms` | `8,008 KB` | `6,960 KB` | `28` | `3` (`3` raw) | **PARTIALLY SAME** (`0.107`) |
| **Medium** (`1,000`) | `d=1, s=5` *(aligned `28` seeds)* | `170.96 ms` | `48.03 ms` *(ctrl)* | `8,008 KB` | — | `28` | `28` (`28` raw) | **SAME** (`1.000`) |
| **Large** (`5,000`) | `d=1, s=5` *(baseline)* | `359.21 ms` | `29.35 ms` | `8,136 KB` | `7,632 KB` | `57` | `3` (`3` raw) | **PARTIALLY SAME** (`0.053`) |
| **Large** (`5,000`) | `d=1, s=5` *(aligned `57` seeds)* | `359.21 ms` | `100.12 ms` | `8,136 KB` | `7,752 KB` | `57` | `57` (`57` raw) | **SAME** (`1.000`) |
| **Large** (`5,000`) | `d=2, s=5` *(depth-2 probe)* | `714.91 ms` | `2,395.26 ms` | `8,124 KB` | `8,056 KB` | `66` | `32` (`35` raw) | **PARTIALLY SAME** (`0.101`) |
| **Very Large** (`10,000`) | `d=1, s=5` *(baseline)* | `703.30 ms` | `42.75 ms` | `10,052 KB` | `8,268 KB` | `104` | `3` (`3` raw) | **PARTIALLY SAME** (`0.029`) |
| **Very Large** (`10,000`) | `d=1, s=5` *(aligned `104` seeds)* | `703.30 ms` | `186.81 ms` | `10,052 KB` | `8,388 KB` | `104` | `104` (`104` raw) | **SAME** (`1.000`) |
| **Very Large** (`10,000`) | `d=2, s=5` *(depth-2 probe)* | `1,460.38 ms` | `7,693.49 ms` | `10,168 KB` | `8,460 KB` | `113` | `27` (`30` raw) | **PARTIALLY SAME** (`0.069`) |

*Full individual run metrics, min/max ranges, CPU times, and raw logs are archived in [`docs/VALIDATED_BENCHMARK_RESULTS.md`](docs/VALIDATED_BENCHMARK_RESULTS.md), [`results/independent-validation/`](results/independent-validation/), and [`results/extended-validation/`](results/extended-validation/).*

---

## Systems & Support Semantics

| System | Implementation Role | Support Semantics |
|---|---|---|
| **WARMR** | Independent MeTTa/MM2 implementation of Dehaspe–Toivonen-style relational mining using a key domain, declarative language bias (`modeh`/`modeb`/`type_constant`), typed argument modes (`+`, `-`, `#`), and BFS specialization. | **Key-projected:** counts distinct `positive_example` keys with at least one matching proof (multi-proofs collapse to `1`). |
| **Pattern-miner-mm2** | Hyperon MORK/MM2 miner (`conjunction-expansion-triplet.metta` standalone + `frequent-pattern-miner.metta` integrated) expanding connected binary triplet conjunctions with `support-cache`. | **Valuation-based:** counts all complete matching homomorphic variable substitutions (`count-fast`). |

### Concrete Output Examples

**5-fact Parent chain (`Parent(X,Y) AND Parent(Y,Z)`):**

```text
# WARMR (2 distinct ancestor keys: abel, bereket out of 7 individuals)
(warmr_pattern (id (cand_l2_chain parent parent)) (length 2) (body ((parent (var 0) (var 1)) (parent (var 1) (var 2)))) (absolute_support 2) (relative_support 2 7) (classification frequent) (dataset parent_5facts_d2) (min_support 1))

# Pattern-miner-mm2 (3 complete valuations; also emits isomorphic ((parent (var 0) (var 1)) (parent (var 2) (var 0))) duplicate)
(expanded-conjunct 2 ((parent (var 0) (var 1)) (parent (var 1) (var 2))) 3)
```

**Very Large `d=1` (`10,000` facts, `800` people):**

```text
# WARMR (key-projected prevalence: 779 distinct people have at least one Friend)
(warmr_pattern (id (cand_l1 Friend var1)) (length 1) (body ((Friend (var 0) (var 1)))) (absolute_support 779) (relative_support 779 800) (classification frequent) (dataset very_large_d1_s5) (min_support 5))

# Pattern-miner-mm2 (valuation count: 3,148 total Friend edges)
(expanded-conjunct 1 ((Friend (var 0) (var 1))) 3148)
```

---

## Repository Layout

```text
.
├── datasets/
│   ├── manifest.json                         # Dataset metadata and SHA-256 checksums
│   ├── base-parent/                          # 5-fact parent dataset + individual/tuple keys
│   ├── small/                                # 100 facts (HasSkill, LivesIn, MemberOf)
│   ├── medium/                               # 1,000 facts (all 6 predicates)
│   ├── large/                                # 5,000 facts (all 6 predicates)
│   └── very_large/                           # 10,000 facts (all 6 predicates)
├── docs/
│   └── VALIDATED_BENCHMARK_RESULTS.md        # Full independent + Large/Very Large validation report
├── scripts/
│   ├── generate_datasets.py                  # Deterministic synthetic dataset generator
│   ├── validate_patterns.py                  # Independent S-expr parser, canonicalizer, comparator & support oracle
│   ├── run_independent_validation.py         # 5-rep main-branch baseline validation runner
│   ├── run_controlled_and_expressiveness.py  # Controlled alignment, Prolog oracle & 8 expressiveness tests
│   ├── run_extended_validation.py            # Large (5k) & Very Large (10k) benchmark + d=2 probe runner
│   ├── generate_validated_plots.py           # Generates validated scaling, crossover & Jaccard charts
│   ├── run_benchmarks.py                     # Original baseline runner
│   ├── run_expressiveness_tests.sh           # Original expressiveness script
│   ├── generate_plots.py                     # Original ugly-sodaDrinker plots
│   └── md_to_pdf.py / txt_to_pdf.py
├── results/
│   ├── independent-validation/               # 5-rep baseline logs, comparisons, controlled & expressiveness results
│   ├── extended-validation/                  # Large & Very Large logs, raw outputs, support checks & unified CSV/JSON
│   ├── plots/                                # Original + validated scaling/crossover/Jaccard PNG charts
│   ├── benchmark-summary.csv / .json         # Original historical benchmark summary (preserved)
│   └── representation_tests.txt              # Original expressiveness output (preserved)
├── report/
│   ├── experimental-comparison-report.md     # Initial experimental comparison report (preserved)
│   └── experimental-comparison-report.pdf
└── LICENSE
```

---

## Datasets

| Dataset | Facts | People | Distinct Symbols | Predicates |
|---|---:|---:|---:|---|
| **Base Parent** | `5` | `7` | `7` | `parent` (`5`) |
| **ugly-sodaDrinker** | `60` *(WARMR)* / `59` *(PM repo)* | `20` | `25` | `Inheritance` (`60` / `59`) |
| **Small** | `100` | `30` | `43` | `HasSkill` (`64`), `LivesIn` (`30`), `MemberOf` (`6`) |
| **Medium** | `1,000` | `150` | `175` | `HasSkill` (`284`), `Parent` (`198`), `LivesIn` (`150`), `MemberOf` (`150`), `Friend` (`146`), `WorksWith` (`72`) |
| **Large** | `5,000` | `400` | `454` | `Friend` (`1,604`), `WorksWith` (`1,040`), `HasSkill` (`817`), `Parent` (`739`), `LivesIn` (`400`), `MemberOf` (`400`) |
| **Very Large** | `10,000` | `800` | `901` | `Friend` (`3,148`), `WorksWith` (`2,204`), `HasSkill` (`1,570`), `Parent` (`1,478`), `LivesIn` (`800`), `MemberOf` (`800`) |

---

## Prerequisites & Reproducing the Validated Benchmarks

The validation scripts expect:
- `~/Projects/warmr-experiment` on `main` (`2a59963`)
- `~/Projects/Pattern-miner-mm2` on `main` (`153afda`)
- `~/Projects/warmr-pattern-miner-benchmark` on `main`
- A **MORK binary wired with `MM2-Helper` `count-fast` and `mm2-stdlib`** (using `Pattern-miner-mm2/scripts/setup-mork-mm2-deps.sh`). Note that a host MORK build lacking `install_fast_count_sink.sh` panics on `Pattern-miner-mm2` `main` (`unrecognized sink` for `count-fast`).
- GNU `/usr/bin/time`, Python 3 (`pandas`, `matplotlib`), and optionally `swipl` (SWI-Prolog) for the Prolog oracle.

```bash
# 1. Build an isolated count-fast-enabled MORK binary (without altering ~/Projects/MORK)
mkdir -p /tmp/mork-build && cp -a ~/Projects/MORK /tmp/mork-build/MORK
rm -rf /tmp/mork-build/MORK/target && git -C /tmp/mork-build/MORK checkout -- .
rm -f /tmp/mork-build/MORK/kernel/src/helper_ext.rs
ln -s ~/Projects/PathMap /tmp/mork-build/PathMap
bash ~/Projects/Pattern-miner-mm2/scripts/setup-mork-mm2-deps.sh \
  /tmp/mork-build/MORK ~/Projects/MM2-Helper ~/Projects/mm2-stdlib
(cd /tmp/mork-build/MORK/kernel && cargo +nightly build --release --offline)

# 2. Run 5-rep baseline validation, controlled aligned tests, and expressiveness suite
python3 scripts/run_independent_validation.py
python3 scripts/run_controlled_and_expressiveness.py

# 3. Run extended Large (5k) & Very Large (10k) benchmarks + d=2 probes
python3 scripts/run_extended_validation.py

# 4. Generate validated scaling, crossover, and pattern-identity plots
MPLCONFIGDIR=/tmp/mpl python3 scripts/generate_validated_plots.py
```

---

## Expressiveness & Capability Summary (Experimentally Verified)

| Capability / Test Case | WARMR (`run-warmr.sh`) | Pattern-miner-MM2 (`main`) |
|---|---|---|
| **Relational chains** `parent(X,Y), parent(Y,Z)` | Supported (`support = 2` keys) | Supported (`support = 3` valuations; emits 1 isomorphic duplicate) |
| **Branching / fan-out** `parent(X,Y), parent(X,Z)` | Omitted (redundant under key-projection) | Supported (`support = 7` homomorphic valuations) |
| **Slot-2 constants** `Inheritance(X, man)` | Supported via `#` mode + `type_constant` | Supported via explicit seed or integrated mode |
| **Slot-1 constants** `parent(abel, Y)` | `0` patterns (`search-loop` lacks `(#, -)` rule) | Supported (`(parent abel (var 0))`, support `2`) |
| **Repeated variables** `parent(X, X)` | `0` patterns (`search-loop` lacks `(+, +)` rule) | Supported in standalone seed mode (`support = 1`) |
| **Reverse edges** `parent(X,Y), parent(Y,X)` | `0` reverse cycles (generates chain only) | Supported (`support = 2`) |
| **Nested MeTTa terms** `(Relation (Person A) (Person H))` | Treated as opaque keys only | Integrated mode abstracts nested subterms (`14` patterns) |
| **Higher-arity relations** (`3-ary`, `4-ary`) | Supported at L1+L2 (`4-ary` L2 emits 2 duplicates) | Counts 3/4-ary seeds at `d=1`; `0` patterns at `d=2` (triplet expander) |

---

## Historical Study Charts (`ugly-sodaDrinker`, Initial Study)

The original study charts generated by `scripts/generate_plots.py` from `results/benchmark-summary.csv` are preserved under `results/plots/`:

- [`results/plots/runtime_vs_depth_ugly.png`](results/plots/runtime_vs_depth_ugly.png)
- [`results/plots/memory_vs_depth_ugly.png`](results/plots/memory_vs_depth_ugly.png)
- [`results/plots/patterns_count_comparison.png`](results/plots/patterns_count_comparison.png)

## Full Reports & Presentation Cheatsheet

- **Six-chart Visual Benchmark Guide:** [`docs/validated_benchmark.md`](docs/validated_benchmark.md)
- **Live Presentation Copy-Paste Commands:** [`DEMO_RUN_COMMANDS.md`](DEMO_RUN_COMMANDS.md)
- **Primary Validated & Extended Report (Small → Very Large):** [`docs/VALIDATED_BENCHMARK_RESULTS.md`](docs/VALIDATED_BENCHMARK_RESULTS.md)
- **Initial Comparison Report (Historical):** [`report/experimental-comparison-report.md`](report/experimental-comparison-report.md) ([PDF](report/experimental-comparison-report.pdf))

## License

This project is licensed under the MIT License. See [`LICENSE`](LICENSE).

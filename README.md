# WARMR vs. Pattern Miner Benchmark

A reproducible benchmark and experimental study comparing **WARMR**, an ILP-style relational pattern miner, with **Pattern-miner-mm2**, Hyperon's MORK/MM2 pattern-mining implementation.

The repository includes deterministic datasets, benchmark and plotting scripts, raw and summarized results, expressiveness tests, and a detailed experimental report.

## Research Objective

The suite answers three practical questions:

1. What kinds of relational patterns can each miner represent and discover?
2. How do their support semantics differ, especially for one-to-many relationships?
3. How do runtime and memory scale across pattern depth and dataset size?

The systems are compared on the same host and MORK engine. Timing and peak memory are measured with `/usr/bin/time -v`; each benchmark configuration is run five times, and median wall time, median CPU time, and median peak RSS are stored.

## Systems Compared

| System | Implementation and role |
|---|---|
| **WARMR** | Independent MeTTa/MM2 implementation of Dehaspe–Toivonen-style relational mining. It uses a designated key/example domain, declarative language bias, typed argument modes, and breadth-first candidate specialization. |
| **Pattern-miner-mm2** | Hyperon pattern-mining implementation for MORK/MM2. It expands conjunctions of binary, triplet-style patterns and reports the number of matching valuation tuples. |

The systems share the MORK/MM2 runtime but do not define support in exactly the same way:

- **WARMR support** is key-projected: it counts distinct key entities for which at least one match exists. Additional proofs for the same key are collapsed.
- **Pattern-miner-mm2 support** is valuation-based: it counts matching substitutions or hypergraph instances.

Therefore, raw support values are not always directly comparable. The 5-fact parent example demonstrates the distinction:

- Pattern body: `Parent(X,Y) AND Parent(Y,Z)`
- Three complete valuations exist.
- WARMR reports support `2`, because the valuations reduce to two distinct ancestor keys: `abel` and `bereket`.
- Pattern Miner MM2 reports support `3`, because it counts all three substitutions.

## Repository Layout

```text
.
├── datasets/
│   ├── manifest.json              # Generated dataset metadata and SHA-256 checksums
│   ├── base-parent/               # 5-fact parent dataset and its key/bias files
│   ├── small/                     # 100 facts
│   ├── medium/                    # 1,000 facts
│   ├── large/                     # 5,000 facts
│   └── very_large/                # 10,000 facts
├── scripts/
│   ├── generate_datasets.py       # Deterministic synthetic dataset generator
│   ├── run_benchmarks.py          # Runs both miners and writes summaries
│   ├── run_expressiveness_tests.sh
│   ├── generate_plots.py
│   └── md_to_pdf.py / txt_to_pdf.py
├── results/
│   ├── benchmark-summary.csv      # Flat benchmark summary
│   ├── benchmark-summary.json     # Full configuration and pattern output
│   ├── representation_tests.txt   # Expressiveness-test evidence
│   ├── plots/                     # Generated comparison charts
│   ├── raw-logs/                  # Additional execution logs
│   ├── warmr/                     # WARMR artifacts
│   ├── pattern-miner/             # Pattern Miner artifacts
│   └── support-comparison/        # Support-semantics evidence
├── report/
│   ├── experimental-comparison-report.md
│   └── experimental-comparison-report.pdf
└── LICENSE
```

## Datasets

The deterministic synthetic generator creates facts for these predicates:

- `Parent(Person, Person)`
- `Friend(Person, Person)`
- `WorksWith(Person, Person)`
- `MemberOf(Person, Org)`
- `LivesIn(Person, Location)`
- `HasSkill(Person, Skill)`

Dataset sizes are recorded in `datasets/manifest.json`:

| Dataset | Facts | People |
|---|---:|---:|
| Small | 100 | 30 |
| Medium | 1,000 | 150 |
| Large | 5,000 | 400 |
| Very large | 10,000 | 800 |

The benchmark runner currently executes the base parent dataset, the 60-fact `ugly-sodaDrinker` dataset, and the small/medium synthetic datasets. The large and very-large datasets are generated and available for extension or targeted experiments.

## Prerequisites

The scripts assume the following local layout:

- Benchmark workspace: `/home/hope/Projects/warmr-pattern-miner-benchmark`
- WARMR repository: `/home/hope/Projects/warmr-experiment`
- Pattern Miner repository: `/home/hope/Projects/Pattern-miner-mm2`
- MORK executable: `/home/hope/.local/bin/mork`
- GNU `/usr/bin/time`
- Python 3 with `pandas` and `matplotlib`

Both external miner repositories must be checked out and compatible with the installed MORK binary. The benchmark scripts currently use absolute paths, so update the path constants and shell variables if the project is moved or checked out elsewhere.

## Quick Start

From the benchmark repository:

```bash
python3 scripts/generate_datasets.py
python3 scripts/run_benchmarks.py
bash scripts/run_expressiveness_tests.sh
python3 scripts/generate_plots.py
```

For a PDF copy of the written report:

```bash
python3 scripts/md_to_pdf.py
```

The generated report and plots are written beneath `report/` and `results/`, respectively.

## Benchmark Methodology

`run_benchmarks.py` performs the following steps:

1. Creates a temporary MORK runner for Pattern Miner configurations.
2. Starts each WARMR or Pattern Miner process through `/usr/bin/time -v`.
3. Runs five independent repetitions per configuration.
4. Records wall time, CPU time, maximum RSS, return status, and raw stdout.
5. Extracts miner-specific pattern records from the final run.
6. Writes:
   - `results/benchmark-summary.csv` for tabular analysis
   - `results/benchmark-summary.json` for complete records and patterns

The reported value in `wall_median`, `cpu_median`, and `rss_median_kb` is the median across the five repetitions.

## Benchmark Configurations

| Dataset | Maximum depth | Minimum support |
|---|---:|---:|
| Base parent | 2 | 1 |
| ugly-sodaDrinker | 1–3 | 1 or 2 |
| Small synthetic | 1–2 | 2 |
| Medium synthetic | 1 | 5 |

Depth terminology differs slightly between implementations:

- WARMR uses `max-length` / pattern length.
- Pattern Miner uses `MAX-SIZE` / conjunction size.

## Experimental Summary

Recorded results for the shared `ugly-sodaDrinker` dataset show both miners returning 20 patterns at depth 3 and minimum support 2:

| Depth | WARMR median wall time | Pattern Miner median wall time | WARMR median RSS | Pattern Miner median RSS |
|---:|---:|---:|---:|---:|
| 1 | 163.4 ms | 17.5 ms | 8056 KB | 6960 KB |
| 2 | 166.4 ms | 64.9 ms | 8132 KB | 7432 KB |
| 3 | 177.7 ms | 129.4 ms | 8128 KB | 8120 KB |

Interpretation:

- Pattern Miner is faster on the shared shallow configurations, but its runtime rises with depth as conjunction expansion grows.
- WARMR has a higher baseline startup cost but remains comparatively stable through depth 3 for this dataset.
- Both systems use a small, stable memory footprint in the recorded runs.
- Small speed differences should not be generalized beyond this host and workload: `/usr/bin/time -v` captures an entire process invocation, including MORK startup.

## Benchmark Plots

### Wall-clock Runtime vs. Search Depth

For the shared `ugly-sodaDrinker` dataset, this plot compares median wall-clock runtime as search depth increases.

![Runtime versus search depth](results/plots/runtime_vs_depth_ugly.png)

### Peak Memory Usage vs. Search Depth

The following chart compares median peak resident set size (RSS) at depths 1–3.

![Memory versus search depth](results/plots/memory_vs_depth_ugly.png)

### Frequent Pattern Counts

This chart compares the number of patterns returned for the base parent and `ugly-sodaDrinker` configurations.

![Frequent pattern count comparison](results/plots/patterns_count_comparison.png)

The plots are generated by `scripts/generate_plots.py` from `results/benchmark-summary.csv`.

## Representation and Expressiveness

WARMR and Pattern Miner support overlapping but distinct hypothesis spaces.

| Capability | WARMR | Pattern Miner MM2 |
|---|---|---|
| Predicate arity | Unary through 4-ary relations | Primarily binary triplets |
| Constants | Declared through `type_constant` and `#` mode slots | Dynamically extracted from facts |
| Variable reuse | Possible in constrained language-bias settings | Directly supported |
| Nested MeTTa terms | Requires flattening/reification | Supports shallow term abstraction |
| Shared variables across predicates | Supported through typed mode declarations | Supported through conjunction expansion |
| Search control | Explicit modes, determinations, key domain, maximum length | Seed patterns, support threshold, maximum size |
| Support semantics | Distinct key/projection support | Complete matching valuation tuple support |
| Statistical ranking | Frequent-pattern threshold | ISURP/JSD/Beta-CDF components in the source ecosystem |

The expressiveness script checks repeated variables and nested MeTTa expressions. Its output is stored in `results/representation_tests.txt`.

## Output Formats

A WARMR pattern uses a record such as:

```text
(warmr_pattern
  (id (cand_l2_chain parent parent))
  (length 2)
  (body ((parent (var 0) (var 1)) (parent (var 1) (var 2))))
  (absolute_support 2)
  (relative_support 2 7)
  (classification frequent))
```

A Pattern Miner expansion uses:

```text
(expanded-conjunct 2
  ((parent (var 0) (var 1))
   (parent (var 1) (var 2)))
  3)
```

The final integer in an `expanded-conjunct` record is its counting result.

## Cross-Implementation Findings

The experimental report identifies two main areas for interoperability:

- **Add key-projected support to Pattern Miner:** This would make it possible to count unique examples without losing WARMR's prevalence-oriented semantics.
- **Add declarative bias and arbitrary arity to Pattern Miner:** Typed modes and determination rules could reduce invalid expansions and avoid treating n-ary facts as artificial binary reifications.

Conversely, WARMR can benefit from:

- Intermediate support-result caching,
- direct nested-expression handling,
- and optional statistical surprisingness ranking.

## Limitations and Interpretation

- Support counts are not normalized to the same domain unless a key domain is explicitly used.
- Pattern Miner synthetic results depend strongly on seed selection and repeated relational motifs.
- The existing 100-fact and 1,000-fact Pattern Miner runs return 0 or sparse seeded patterns because the generated seed predicates and random fact sampling do not produce enough matching motifs above the selected thresholds. This is a workload limitation, not necessarily evidence that the implementation is broken.
- Benchmarks were measured on one Linux host and one MORK build.
- CPU, RSS, and wall-time distributions contain startup and environment noise.
- Absolute-path constants make the suite less portable until they are replaced with repository discovery or environment variables.

For detailed findings, the full analysis is available in:

- [`report/experimental-comparison-report.md`](report/experimental-comparison-report.md)
- [`report/experimental-comparison-report.pdf`](report/experimental-comparison-report.pdf)

## License

This project is licensed under the MIT License. See [`LICENSE`](LICENSE).

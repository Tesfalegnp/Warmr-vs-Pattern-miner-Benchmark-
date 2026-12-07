# Benchmark Results: Visual Guide

This page gives a visual tour of the benchmark results. The first two figures cover all summary-reported performance configurations and saved pattern comparisons; the remaining figures give selected views and the original Ugly-sodaDrinker study. The detailed methods, configurations, and limitations are in [the full validation report](VALIDATED_BENCHMARK_RESULTS.md).

## Full Recorded Coverage

### 1. Runtime and peak RSS for every recorded run

Summary-file points are measured medians; whiskers show the recorded minimum and maximum. The diamond is the controlled Medium aligned Pattern Miner runtime from one stored timing; that record has no RSS or range. Runtime is shown on a logarithmic axis. RSS is converted from KiB to MiB using 1 MiB = 1,024 KiB. No values are estimated or filled in for missing measurements.

![Runtime and peak RSS medians with observed min-max ranges for all recorded benchmark runs](../results/plots/validated_full_performance_coverage.png)

### 2. Pattern identity for every recorded comparison

Bars show Jaccard similarity over normalized unique pattern sets. The labels report each system's unique pattern count, the shared count, any Pattern Miner raw-count duplicates, and the classification: `SAME` means J = 1, `PARTIAL` means some overlap, and `NO OVERLAP` means J = 0. Aligned comparisons are separate from baseline and depth-2 probe comparisons. Cumulative rows compare WARMR's cumulative output with the union of Pattern Miner outputs from depths 1 through the target depth.

![Jaccard similarity, pattern counts, shared patterns, and match classification for all recorded comparisons](../results/plots/validated_full_pattern_identity.png)

### Measured depth coverage

These are the maximum depths present in the saved validation summaries and comparisons. A missing depth is unmeasured, not a zero result.

| Dataset | Facts | Measured depth and minimum support |
|---|---:|---|
| Base Parent | 5 | d2, support 1 |
| Ugly-sodaDrinker | 60 | d1, support 1; d2-d3, support 2 |
| Small | 100 | d1-d2, support 2 |
| Medium | 1,000 | d1, support 5 |
| Large | 5,000 | d1-d2, support 5 |
| Very Large | 10,000 | d1-d2, support 5 |

No depth-3 run is recorded for Parent, Small, Medium, Large, or Very Large, and no depth beyond 3 is recorded for any dataset. Runtime/RSS figures contain the configurations in the independent and extended validation summary files; pattern comparisons additionally include the saved aligned Small and Medium checks. Results from baseline configurations with different seed sets are labeled as such and should not be read as an apples-to-apples identity comparison.

## Selected Validated Results

### 3. Depth-1 runtime and memory scaling

The left plot compares runtime as dataset size grows from 100 to 10,000 facts. WARMR's median runtime rises from about 137 ms to 703 ms. Pattern Miner is faster in the aligned runs, with runtime rising from about 48 ms on Medium to 187 ms on Very Large. The right plot shows peak memory staying below about 10 MB for both systems. Baseline Pattern Miner runs use fewer seeds, so the aligned series is the fairer pattern-coverage comparison.

![Depth-1 runtime and memory scaling from Small to Very Large](../results/plots/validated_scaling_d1_small_to_very_large.png)

### 4. Depth-2 runtime comparison

These bars compare median runtime on the Large and Very Large datasets. Pattern Miner is faster in the aligned depth-1 runs, but slower in the depth-2 probes: about 2.4 seconds versus 715 ms on Large, and 7.7 seconds versus 1.46 seconds on Very Large. The depth-2 probes use different candidate spaces, so this is a result for these measured workloads, not a universal speed ranking.

![Depth-2 runtime comparison on Large and Very Large datasets](../results/plots/validated_depth2_crossover_large_vs_very_large.png)

### 5. Pattern identity, not just pattern counts

Each bar reports Jaccard similarity between normalized pattern sets. A value of `1.000` means an exact match; lower values mean partial overlap. The aligned depth-1 comparisons match exactly, while several baseline comparisons do not because the candidate seeds differ. This is why raw pattern counts alone are not enough to judge agreement.

![Normalized pattern identity similarity across benchmarks](../results/plots/validated_pattern_identity_jaccard.png)

## Original Study Results

These three charts come from the historical Ugly-sodaDrinker study. They help show how runtime, memory, and output counts changed with search depth in that experiment. Their configurations are not identical to the later aligned validation runs.

### 6. Runtime by search depth

The chart shows median wall-clock runtime for depths 1, 2, and 3. Pattern Miner is faster at depths 1 and 2 in this small dataset, while WARMR is slightly faster at depth 3. These timings describe this dataset and configuration only.

![Ugly-sodaDrinker runtime by search depth](../results/plots/runtime_vs_depth_ugly.png)

### 7. Peak memory by search depth

This chart shows peak resident memory (RSS) in megabytes. Both systems use roughly 7 to 8 MB in these runs; Pattern Miner's measured memory rises as depth increases, while WARMR remains nearly flat.

![Ugly-sodaDrinker peak memory by search depth](../results/plots/memory_vs_depth_ugly.png)

### 8. Number of patterns returned

The bars show how many patterns each system returned for four configurations. The counts agree for the Ugly depth-1, depth-2, and depth-3 runs, but differ for the Parent depth-2 run. Matching counts do not guarantee matching pattern identities; use the Jaccard chart above for that comparison.

![Frequent pattern counts by configuration](../results/plots/patterns_count_comparison.png)

For full tables and experiment details, continue to [the validated benchmark report](VALIDATED_BENCHMARK_RESULTS.md) or return to the [project README](../README.md).

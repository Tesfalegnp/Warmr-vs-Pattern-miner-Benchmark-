# Benchmark Results: Visual Guide

This page gives a quick visual tour of the benchmark charts. The first three figures summarize the validated results; the last three are from the original Ugly-sodaDrinker study. The detailed methods, configurations, and limitations are in [the full validation report](VALIDATED_BENCHMARK_RESULTS.md).

## Validated Results

### 1. Depth-1 runtime and memory scaling

The left plot compares runtime as dataset size grows from 100 to 10,000 facts. WARMR's median runtime rises from about 137 ms to 703 ms. Pattern Miner is faster in the aligned runs, with runtime rising from about 48 ms on Medium to 187 ms on Very Large. The right plot shows peak memory staying below about 10 MB for both systems. Baseline Pattern Miner runs use fewer seeds, so the aligned series is the fairer pattern-coverage comparison.

![Depth-1 runtime and memory scaling from Small to Very Large](../results/plots/validated_scaling_d1_small_to_very_large.png)

### 2. Depth-2 runtime comparison

These bars compare median runtime on the Large and Very Large datasets. Pattern Miner is faster in the aligned depth-1 runs, but slower in the depth-2 probes: about 2.4 seconds versus 715 ms on Large, and 7.7 seconds versus 1.46 seconds on Very Large. The depth-2 probes use different candidate spaces, so this is a result for these measured workloads, not a universal speed ranking.

![Depth-2 runtime comparison on Large and Very Large datasets](../results/plots/validated_depth2_crossover_large_vs_very_large.png)

### 3. Pattern identity, not just pattern counts

Each bar reports Jaccard similarity between normalized pattern sets. A value of `1.000` means an exact match; lower values mean partial overlap. The aligned depth-1 comparisons match exactly, while several baseline comparisons do not because the candidate seeds differ. This is why raw pattern counts alone are not enough to judge agreement.

![Normalized pattern identity similarity across benchmarks](../results/plots/validated_pattern_identity_jaccard.png)

## Original Study Results

These three charts come from the historical Ugly-sodaDrinker study. They help show how runtime, memory, and output counts changed with search depth in that experiment. Their configurations are not identical to the later aligned validation runs.

### 4. Runtime by search depth

The chart shows median wall-clock runtime for depths 1, 2, and 3. Pattern Miner is faster at depths 1 and 2 in this small dataset, while WARMR is slightly faster at depth 3. These timings describe this dataset and configuration only.

![Ugly-sodaDrinker runtime by search depth](../results/plots/runtime_vs_depth_ugly.png)

### 5. Peak memory by search depth

This chart shows peak resident memory (RSS) in megabytes. Both systems use roughly 7 to 8 MB in these runs; Pattern Miner's measured memory rises as depth increases, while WARMR remains nearly flat.

![Ugly-sodaDrinker peak memory by search depth](../results/plots/memory_vs_depth_ugly.png)

### 6. Number of patterns returned

The bars show how many patterns each system returned for four configurations. The counts agree for the Ugly depth-1, depth-2, and depth-3 runs, but differ for the Parent depth-2 run. Matching counts do not guarantee matching pattern identities; use the Jaccard chart above for that comparison.

![Frequent pattern counts by configuration](../results/plots/patterns_count_comparison.png)

For full tables and experiment details, continue to [the validated benchmark report](VALIDATED_BENCHMARK_RESULTS.md) or return to the [project README](../README.md).

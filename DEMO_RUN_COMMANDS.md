# Demo & Manual Reproduction Commands

Verified copy-paste terminal commands for running **WARMR** (`~/Projects/warmr-experiment$`), **Pattern-miner-mm2** (`~/Projects/Pattern-miner-mm2$`), inspecting MORK's default `ms` execution timing and generated patterns, and manually computing **Jaccard similarity** across all 6 datasets.

## 1. Manual Pattern Generation & Similarity Check (Step-by-Step)

Example below compares **Parent (`min_support=1`, `depth=2`)** directly from both repositories, saves outputs to `/tmp/`, prints MORK's default `executing ... steps took ... ms` timing + raw patterns, and computes exact Jaccard similarity:

### Step A — Run WARMR from `hope@hope-laptop:~/Projects/warmr-experiment$`

Option 1 (formatted CLI wrapper `run-warmr.sh` + shell `time`):
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_keys_individuals.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_bias.metta \
  --min-support 1 --max-length 2 --dataset-id parent_demo | tee /tmp/warmr_parent_d2.out
```

Option 2 (raw `mork run` directly — prints MORK's exact `executing N steps took X ms` line alongside `(warmr_pattern ...)`):
```bash
cd ~/Projects/warmr-experiment
printf '(INPUT MIN_SUPPORT 1)\n(INPUT MAX_LENGTH 2)\n(INPUT DATASET_ID parent_demo)\n(configured_limits (min_support 1) (max_length 2))\n' > /tmp/warmr_cfg.metta
mork run /tmp/warmr_cfg.metta \
  --aux-path src/language-bias.metta --aux-path src/canonicalize.metta \
  --aux-path src/support-calc.metta --aux-path src/warmr.metta \
  --aux-path src/pruning.metta --aux-path src/search-loop.metta \
  --aux-path src/output.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_keys_individuals.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_bias.metta \
  | grep -E "executing|^\(warmr_pattern" | tee /tmp/warmr_parent_d2.out
```

### Step B — Run Pattern-miner-mm2 from `hope@hope-laptop:~/Projects/Pattern-miner-mm2$`

MORK prints `executing N steps took X ms (...)` by default (unless `--instrumentation 0` is passed), followed by every `(expanded-conjunct <depth> <pattern> <support>)`:
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/parent__pm__baseline__d2_s1.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_parent_d2.out
```

### Step C — Manually Check Pattern Similarity, Jaccard & Differences

```bash
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_parent_d2.out --pm /tmp/pm_parent_d2.out --exact-depth 2
# For cumulative comparison across depths 1..2, also save d=1 and pass both PM files:
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_parent_d2.out --pm /tmp/pm_parent_d1.out /tmp/pm_parent_d2.out
```

## 2. Commands for All 6 Benchmark Datasets (All Planned Depths)

All commands below were verified from each repository root. In `~/Projects/Pattern-miner-mm2`, replace `_d1_` with any required depth `d` shown for that dataset (for example `d1`..`d5`), and toggle `baseline` vs `aligned` where listed.

### Parent (`5` facts, `7` keys, `min_support=1`, depths `[1, 2]`)

**WARMR (`hope@hope-laptop:~/Projects/warmr-experiment$`, replace `--max-length <d>` with any depth in `[1, 2]`):**
```bash
cd ~/Projects/warmr-experiment
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_keys_individuals.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_bias.metta --min-support 1 --max-length 1 --dataset-id parent__warmr__native__d1_s1
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_keys_individuals.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_bias.metta --min-support 1 --max-length 2 --dataset-id parent__warmr__native__d2_s1
```

**To also see MORK's raw `executing ... steps took ... ms` for WARMR (example `d=1`):**
```bash
cd ~/Projects/warmr-experiment
printf '(INPUT MIN_SUPPORT 1)\n(INPUT MAX_LENGTH 1)\n(INPUT DATASET_ID parent_d1)\n(configured_limits (min_support 1) (max_length 1))\n' > /tmp/warmr_parent.metta
mork run /tmp/warmr_parent.metta --aux-path src/language-bias.metta --aux-path src/canonicalize.metta --aux-path src/support-calc.metta --aux-path src/warmr.metta --aux-path src/pruning.metta --aux-path src/search-loop.metta --aux-path src/output.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_keys_individuals.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_bias.metta | grep -E "executing|^\(warmr_pattern"
```

**Pattern-miner-mm2 (`hope@hope-laptop:~/Projects/Pattern-miner-mm2$` — prints MORK `executing ... steps took ... ms` + generated patterns):**
```bash
cd ~/Projects/Pattern-miner-mm2
# Mode: baseline
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/parent__pm__baseline__d1_s1.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/parent__pm__baseline__d2_s1.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
```

### Ugly-sodaDrinker (`60` facts, `20` keys, `min_support=2`, depths `[1, 2, 3]`)

**WARMR (`hope@hope-laptop:~/Projects/warmr-experiment$`, replace `--max-length <d>` with any depth in `[1, 2, 3]`):**
```bash
cd ~/Projects/warmr-experiment
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker_bias.metta --min-support 2 --max-length 1 --dataset-id ugly_soda_drinker__warmr__native__d1_s2
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker_bias.metta --min-support 2 --max-length 2 --dataset-id ugly_soda_drinker__warmr__native__d2_s2
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker_bias.metta --min-support 2 --max-length 3 --dataset-id ugly_soda_drinker__warmr__native__d3_s2
```

**To also see MORK's raw `executing ... steps took ... ms` for WARMR (example `d=1`):**
```bash
cd ~/Projects/warmr-experiment
printf '(INPUT MIN_SUPPORT 2)\n(INPUT MAX_LENGTH 1)\n(INPUT DATASET_ID ugly_soda_drinker_d1)\n(configured_limits (min_support 2) (max_length 1))\n' > /tmp/warmr_ugly_soda_drinker.metta
mork run /tmp/warmr_ugly_soda_drinker.metta --aux-path src/language-bias.metta --aux-path src/canonicalize.metta --aux-path src/support-calc.metta --aux-path src/warmr.metta --aux-path src/pruning.metta --aux-path src/search-loop.metta --aux-path src/output.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker_keys.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker_bias.metta | grep -E "executing|^\(warmr_pattern"
```

**Pattern-miner-mm2 (`hope@hope-laptop:~/Projects/Pattern-miner-mm2$` — prints MORK `executing ... steps took ... ms` + generated patterns):**
```bash
cd ~/Projects/Pattern-miner-mm2
# Mode: baseline
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/ugly_soda_drinker__pm__baseline__d1_s2.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/ugly_soda_drinker__pm__baseline__d2_s2.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/ugly_soda_drinker__pm__baseline__d3_s2.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
```

### Small (`100` facts, `30` keys, `min_support=2`, depths `[1, 2, 3]`)

**WARMR (`hope@hope-laptop:~/Projects/warmr-experiment$`, replace `--max-length <d>` with any depth in `[1, 2, 3]`):**
```bash
cd ~/Projects/warmr-experiment
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small_bias.metta --min-support 2 --max-length 1 --dataset-id small__warmr__native__d1_s2
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small_bias.metta --min-support 2 --max-length 2 --dataset-id small__warmr__native__d2_s2
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small_bias.metta --min-support 2 --max-length 3 --dataset-id small__warmr__native__d3_s2
```

**To also see MORK's raw `executing ... steps took ... ms` for WARMR (example `d=1`):**
```bash
cd ~/Projects/warmr-experiment
printf '(INPUT MIN_SUPPORT 2)\n(INPUT MAX_LENGTH 1)\n(INPUT DATASET_ID small_d1)\n(configured_limits (min_support 2) (max_length 1))\n' > /tmp/warmr_small.metta
mork run /tmp/warmr_small.metta --aux-path src/language-bias.metta --aux-path src/canonicalize.metta --aux-path src/support-calc.metta --aux-path src/warmr.metta --aux-path src/pruning.metta --aux-path src/search-loop.metta --aux-path src/output.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small_keys.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small_bias.metta | grep -E "executing|^\(warmr_pattern"
```

**Pattern-miner-mm2 (`hope@hope-laptop:~/Projects/Pattern-miner-mm2$` — prints MORK `executing ... steps took ... ms` + generated patterns):**
```bash
cd ~/Projects/Pattern-miner-mm2
# Mode: baseline
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/small__pm__baseline__d1_s2.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/small__pm__baseline__d2_s2.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/small__pm__baseline__d3_s2.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
# Mode: aligned
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/small__pm__aligned__d1_s2.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/small__pm__aligned__d2_s2.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/small__pm__aligned__d3_s2.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
```

### Medium (`1,000` facts, `150` keys, `min_support=5`, depths `[1, 2, 3, 4]`)

**WARMR (`hope@hope-laptop:~/Projects/warmr-experiment$`, replace `--max-length <d>` with any depth in `[1, 2, 3, 4]`):**
```bash
cd ~/Projects/warmr-experiment
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_bias.metta --min-support 5 --max-length 1 --dataset-id medium__warmr__native__d1_s5
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_bias.metta --min-support 5 --max-length 2 --dataset-id medium__warmr__native__d2_s5
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_bias.metta --min-support 5 --max-length 3 --dataset-id medium__warmr__native__d3_s5
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_bias.metta --min-support 5 --max-length 4 --dataset-id medium__warmr__native__d4_s5
```

**To also see MORK's raw `executing ... steps took ... ms` for WARMR (example `d=1`):**
```bash
cd ~/Projects/warmr-experiment
printf '(INPUT MIN_SUPPORT 5)\n(INPUT MAX_LENGTH 1)\n(INPUT DATASET_ID medium_d1)\n(configured_limits (min_support 5) (max_length 1))\n' > /tmp/warmr_medium.metta
mork run /tmp/warmr_medium.metta --aux-path src/language-bias.metta --aux-path src/canonicalize.metta --aux-path src/support-calc.metta --aux-path src/warmr.metta --aux-path src/pruning.metta --aux-path src/search-loop.metta --aux-path src/output.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_keys.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_bias.metta | grep -E "executing|^\(warmr_pattern"
```

**Pattern-miner-mm2 (`hope@hope-laptop:~/Projects/Pattern-miner-mm2$` — prints MORK `executing ... steps took ... ms` + generated patterns):**
```bash
cd ~/Projects/Pattern-miner-mm2
# Mode: baseline
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__baseline__d1_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__baseline__d2_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__baseline__d3_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__baseline__d4_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
# Mode: aligned
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__aligned__d1_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__aligned__d2_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__aligned__d3_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__aligned__d4_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
```

### Large (`5,000` facts, `400` keys, `min_support=5`, depths `[1, 2, 3, 4]`)

**WARMR (`hope@hope-laptop:~/Projects/warmr-experiment$`, replace `--max-length <d>` with any depth in `[1, 2, 3, 4]`):**
```bash
cd ~/Projects/warmr-experiment
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_bias.metta --min-support 5 --max-length 1 --dataset-id large__warmr__native__d1_s5
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_bias.metta --min-support 5 --max-length 2 --dataset-id large__warmr__native__d2_s5
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_bias.metta --min-support 5 --max-length 3 --dataset-id large__warmr__native__d3_s5
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_bias.metta --min-support 5 --max-length 4 --dataset-id large__warmr__native__d4_s5
```

**To also see MORK's raw `executing ... steps took ... ms` for WARMR (example `d=1`):**
```bash
cd ~/Projects/warmr-experiment
printf '(INPUT MIN_SUPPORT 5)\n(INPUT MAX_LENGTH 1)\n(INPUT DATASET_ID large_d1)\n(configured_limits (min_support 5) (max_length 1))\n' > /tmp/warmr_large.metta
mork run /tmp/warmr_large.metta --aux-path src/language-bias.metta --aux-path src/canonicalize.metta --aux-path src/support-calc.metta --aux-path src/warmr.metta --aux-path src/pruning.metta --aux-path src/search-loop.metta --aux-path src/output.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_keys.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_bias.metta | grep -E "executing|^\(warmr_pattern"
```

**Pattern-miner-mm2 (`hope@hope-laptop:~/Projects/Pattern-miner-mm2$` — prints MORK `executing ... steps took ... ms` + generated patterns):**
```bash
cd ~/Projects/Pattern-miner-mm2
# Mode: baseline
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__baseline__d1_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__baseline__d2_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__baseline__d3_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__baseline__d4_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"  # [previously cancelled/not finished at full depth]
# Mode: aligned
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__aligned__d1_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__aligned__d2_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__aligned__d3_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__aligned__d4_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"  # [previously cancelled/not finished at full depth]
```

### Very Large (`10,000` facts, `800` keys, `min_support=5`, depths `[1, 2, 3, 4, 5]`)

**WARMR (`hope@hope-laptop:~/Projects/warmr-experiment$`, replace `--max-length <d>` with any depth in `[1, 2, 3, 4, 5]`):**
```bash
cd ~/Projects/warmr-experiment
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_bias.metta --min-support 5 --max-length 1 --dataset-id very_large__warmr__native__d1_s5
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_bias.metta --min-support 5 --max-length 2 --dataset-id very_large__warmr__native__d2_s5
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_bias.metta --min-support 5 --max-length 3 --dataset-id very_large__warmr__native__d3_s5
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_bias.metta --min-support 5 --max-length 4 --dataset-id very_large__warmr__native__d4_s5
./scripts/run-warmr.sh --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_keys.metta --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_bias.metta --min-support 5 --max-length 5 --dataset-id very_large__warmr__native__d5_s5
```

**To also see MORK's raw `executing ... steps took ... ms` for WARMR (example `d=1`):**
```bash
cd ~/Projects/warmr-experiment
printf '(INPUT MIN_SUPPORT 5)\n(INPUT MAX_LENGTH 1)\n(INPUT DATASET_ID very_large_d1)\n(configured_limits (min_support 5) (max_length 1))\n' > /tmp/warmr_very_large.metta
mork run /tmp/warmr_very_large.metta --aux-path src/language-bias.metta --aux-path src/canonicalize.metta --aux-path src/support-calc.metta --aux-path src/warmr.metta --aux-path src/pruning.metta --aux-path src/search-loop.metta --aux-path src/output.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_keys.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_bias.metta | grep -E "executing|^\(warmr_pattern"
```

**Pattern-miner-mm2 (`hope@hope-laptop:~/Projects/Pattern-miner-mm2$` — prints MORK `executing ... steps took ... ms` + generated patterns):**
```bash
cd ~/Projects/Pattern-miner-mm2
# Mode: baseline
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__baseline__d1_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__baseline__d2_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__baseline__d3_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__baseline__d4_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"  # [previously cancelled/not finished at full depth]
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__baseline__d5_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"  # [previously cancelled/not finished at full depth]
# Mode: aligned
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__aligned__d1_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__aligned__d2_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__aligned__d3_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__aligned__d4_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"  # [previously cancelled/not finished at full depth]
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__aligned__d5_s5.metta --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta --aux-path src/common-utils/utils.metta --aux-path src/freq/components/conjunction-expansion-triplet.metta | grep -E "executing|^\(expanded-conjunct"  # [previously cancelled/not finished at full depth]
```

## 3. Full Benchmark Suite & Post-Processing Pipeline

```bash
cd /home/hope/Projects/warmr-pattern-miner-benchmark
python3 scripts/run_benchmark_suite.py --reps 5 --timeout 0
python3 scripts/analyze_and_report.py
python3 scripts/run_controlled_and_expressiveness.py
MPLCONFIGDIR=/tmp/mpl python3 scripts/generate_benchmark_plots.py
python3 scripts/generate_docs.py
```

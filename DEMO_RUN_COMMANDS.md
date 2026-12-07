# Demo & Reproduction Commands

Copy-paste terminal commands for running **WARMR** and **Pattern-miner-mm2** across all 6 benchmark datasets using the unified configuration (`MORK_BIN=/home/hope/.local/bin/mork`).

```bash
cd /home/hope/Projects/warmr-pattern-miner-benchmark
export WARMR_DIR="/home/hope/Projects/warmr-experiment"
export PM_DIR="/home/hope/Projects/Pattern-miner-mm2"
export MORK_BIN="/home/hope/.local/bin/mork"
```

## 1. Full Unified Benchmark Suite (8 Repetitions, Depths 1–4)

```bash
python3 scripts/run_benchmark_suite.py --reps 8 --timeout 60
python3 scripts/analyze_and_report.py
MPLCONFIGDIR=/tmp/mpl python3 scripts/generate_benchmark_plots.py
python3 scripts/generate_docs.py
```

## 2. Individual Dataset Examples (WARMR vs Pattern-miner-mm2)

### Base Parent (`5` facts, `min_support=1`)

**Depth 1:**
```bash
"$WARMR_DIR/scripts/run-warmr.sh" --dataset datasets/base-parent/parent_lowercase.metta --keys datasets/base-parent/parent_keys_individuals.metta --bias datasets/base-parent/parent_bias.metta --min-support 1 --max-length 1 --dataset-id base_parent__warmr__baseline__d1_s1
"$MORK_BIN" run results/unified-benchmark/runners/base_parent__pm__baseline__d1_s1.metta --aux-path datasets/base-parent/parent_lowercase.metta --aux-path "$PM_DIR/src/common-utils/utils.metta" --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

**Depth 2:**
```bash
"$WARMR_DIR/scripts/run-warmr.sh" --dataset datasets/base-parent/parent_lowercase.metta --keys datasets/base-parent/parent_keys_individuals.metta --bias datasets/base-parent/parent_bias.metta --min-support 1 --max-length 2 --dataset-id base_parent__warmr__baseline__d2_s1
"$MORK_BIN" run results/unified-benchmark/runners/base_parent__pm__baseline__d2_s1.metta --aux-path datasets/base-parent/parent_lowercase.metta --aux-path "$PM_DIR/src/common-utils/utils.metta" --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

### ugly-sodaDrinker (`60` facts, `min_support=2`)

**Depth 1:**
```bash
"$WARMR_DIR/scripts/run-warmr.sh" --dataset datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta --keys datasets/ugly-sodaDrinker/ugly-sodaDrinker_keys.metta --bias datasets/ugly-sodaDrinker/ugly-sodaDrinker_bias.metta --min-support 2 --max-length 1 --dataset-id ugly_sodaDrinker__warmr__baseline__d1_s2
"$MORK_BIN" run results/unified-benchmark/runners/ugly_sodaDrinker__pm__baseline__d1_s2.metta --aux-path datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta --aux-path "$PM_DIR/src/common-utils/utils.metta" --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

**Depth 2:**
```bash
"$WARMR_DIR/scripts/run-warmr.sh" --dataset datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta --keys datasets/ugly-sodaDrinker/ugly-sodaDrinker_keys.metta --bias datasets/ugly-sodaDrinker/ugly-sodaDrinker_bias.metta --min-support 2 --max-length 2 --dataset-id ugly_sodaDrinker__warmr__baseline__d2_s2
"$MORK_BIN" run results/unified-benchmark/runners/ugly_sodaDrinker__pm__baseline__d2_s2.metta --aux-path datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta --aux-path "$PM_DIR/src/common-utils/utils.metta" --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

### Small (`100` facts, `min_support=2`)

**Depth 1:**
```bash
"$WARMR_DIR/scripts/run-warmr.sh" --dataset datasets/small/small.metta --keys datasets/small/small_keys.metta --bias datasets/small/small_bias.metta --min-support 2 --max-length 1 --dataset-id small__warmr__baseline__d1_s2
"$MORK_BIN" run results/unified-benchmark/runners/small__pm__aligned__d1_s2.metta --aux-path datasets/small/small.metta --aux-path "$PM_DIR/src/common-utils/utils.metta" --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

**Depth 2:**
```bash
"$WARMR_DIR/scripts/run-warmr.sh" --dataset datasets/small/small.metta --keys datasets/small/small_keys.metta --bias datasets/small/small_bias.metta --min-support 2 --max-length 2 --dataset-id small__warmr__baseline__d2_s2
"$MORK_BIN" run results/unified-benchmark/runners/small__pm__baseline__d2_s2.metta --aux-path datasets/small/small.metta --aux-path "$PM_DIR/src/common-utils/utils.metta" --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

### Medium (`1,000` facts, `min_support=5`)

**Depth 1:**
```bash
"$WARMR_DIR/scripts/run-warmr.sh" --dataset datasets/medium/medium.metta --keys datasets/medium/medium_keys.metta --bias datasets/medium/medium_bias.metta --min-support 5 --max-length 1 --dataset-id medium__warmr__baseline__d1_s5
"$MORK_BIN" run results/unified-benchmark/runners/medium__pm__aligned__d1_s5.metta --aux-path datasets/medium/medium.metta --aux-path "$PM_DIR/src/common-utils/utils.metta" --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

**Depth 2:**
```bash
"$WARMR_DIR/scripts/run-warmr.sh" --dataset datasets/medium/medium.metta --keys datasets/medium/medium_keys.metta --bias datasets/medium/medium_bias.metta --min-support 5 --max-length 2 --dataset-id medium__warmr__baseline__d2_s5
"$MORK_BIN" run results/unified-benchmark/runners/medium__pm__baseline__d2_s5.metta --aux-path datasets/medium/medium.metta --aux-path "$PM_DIR/src/common-utils/utils.metta" --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

### Large (`5,000` facts, `min_support=5`)

**Depth 1:**
```bash
"$WARMR_DIR/scripts/run-warmr.sh" --dataset datasets/large/large.metta --keys datasets/large/large_keys.metta --bias datasets/large/large_bias.metta --min-support 5 --max-length 1 --dataset-id large__warmr__baseline__d1_s5
"$MORK_BIN" run results/unified-benchmark/runners/large__pm__aligned__d1_s5.metta --aux-path datasets/large/large.metta --aux-path "$PM_DIR/src/common-utils/utils.metta" --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

**Depth 2:**
```bash
"$WARMR_DIR/scripts/run-warmr.sh" --dataset datasets/large/large.metta --keys datasets/large/large_keys.metta --bias datasets/large/large_bias.metta --min-support 5 --max-length 2 --dataset-id large__warmr__baseline__d2_s5
"$MORK_BIN" run results/unified-benchmark/runners/large__pm__baseline__d2_s5.metta --aux-path datasets/large/large.metta --aux-path "$PM_DIR/src/common-utils/utils.metta" --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

### Very Large (`10,000` facts, `min_support=5`)

**Depth 1:**
```bash
"$WARMR_DIR/scripts/run-warmr.sh" --dataset datasets/very_large/very_large.metta --keys datasets/very_large/very_large_keys.metta --bias datasets/very_large/very_large_bias.metta --min-support 5 --max-length 1 --dataset-id very_large__warmr__baseline__d1_s5
"$MORK_BIN" run results/unified-benchmark/runners/very_large__pm__aligned__d1_s5.metta --aux-path datasets/very_large/very_large.metta --aux-path "$PM_DIR/src/common-utils/utils.metta" --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

**Depth 2:**
```bash
"$WARMR_DIR/scripts/run-warmr.sh" --dataset datasets/very_large/very_large.metta --keys datasets/very_large/very_large_keys.metta --bias datasets/very_large/very_large_bias.metta --min-support 5 --max-length 2 --dataset-id very_large__warmr__baseline__d2_s5
"$MORK_BIN" run results/unified-benchmark/runners/very_large__pm__baseline__d2_s5.metta --aux-path datasets/very_large/very_large.metta --aux-path "$PM_DIR/src/common-utils/utils.metta" --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

## 3. Controlled Oracle & Expressiveness Suite

```bash
python3 scripts/run_controlled_and_expressiveness.py
swipl -q -s "$WARMR_DIR/warmr_family_experiment.pl" -g run_experiment -t halt
```

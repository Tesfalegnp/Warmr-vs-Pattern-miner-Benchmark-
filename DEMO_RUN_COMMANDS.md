# Demo & Manual Terminal Commands (All Datasets & Depths)

Ready-to-copy terminal commands to run **WARMR** (`~/Projects/warmr-experiment`) and **Pattern-miner-mm2** (`~/Projects/Pattern-miner-mm2`), inspect MORK's default `executing ... steps took ... ms` timing and generated patterns, and compare canonical patterns & **Jaccard similarity** using [`scripts/compare_manual.py`](scripts/compare_manual.py).

> **How each section works:** Every `(dataset, depth)` block below uses the exact same 3-step copy-paste format (`WARMR -> Pattern-miner-mm2 -> Compare`), saving outputs in `/tmp/` so you can compare runs immediately.
> For raw MORK `ms` timing on WARMR (instead of wrapper wall time), use the optional `mork run` template at the bottom.

## 1. Parent (`5` facts, `7` keys, `min_support=1`, depths `[1, 2]`)

### Parent — Depth 1

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_keys_individuals.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_bias.metta \
  --min-support 1 --max-length 1 --dataset-id parent__warmr__native__d1_s1 | tee /tmp/warmr_parent_d1.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/parent__pm__baseline__d1_s1.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_parent_baseline_d1.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Parent Depth 1`):**
```bash
# Exact depth 1 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_parent_d1.out --pm /tmp/pm_parent_baseline_d1.out --exact-depth 1
```

### Parent — Depth 2

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_keys_individuals.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_bias.metta \
  --min-support 1 --max-length 2 --dataset-id parent__warmr__native__d2_s1 | tee /tmp/warmr_parent_d2.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/parent__pm__baseline__d2_s1.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_parent_baseline_d2.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Parent Depth 2`):**
```bash
# Exact depth 2 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_parent_d2.out --pm /tmp/pm_parent_baseline_d2.out --exact-depth 2
# Cumulative depths 1..2 (baseline, requires d=1..2 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_parent_d2.out --pm /tmp/pm_parent_baseline_d1.out /tmp/pm_parent_baseline_d2.out
```

## 2. Ugly-sodaDrinker (`60` facts, `20` keys, `min_support=2`, depths `[1, 2, 3]`)

### Ugly-sodaDrinker — Depth 1

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker_bias.metta \
  --min-support 2 --max-length 1 --dataset-id ugly_soda_drinker__warmr__native__d1_s2 | tee /tmp/warmr_ugly_soda_drinker_d1.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/ugly_soda_drinker__pm__baseline__d1_s2.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_ugly_soda_drinker_baseline_d1.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Ugly-sodaDrinker Depth 1`):**
```bash
# Exact depth 1 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_ugly_soda_drinker_d1.out --pm /tmp/pm_ugly_soda_drinker_baseline_d1.out --exact-depth 1
```

### Ugly-sodaDrinker — Depth 2

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker_bias.metta \
  --min-support 2 --max-length 2 --dataset-id ugly_soda_drinker__warmr__native__d2_s2 | tee /tmp/warmr_ugly_soda_drinker_d2.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/ugly_soda_drinker__pm__baseline__d2_s2.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_ugly_soda_drinker_baseline_d2.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Ugly-sodaDrinker Depth 2`):**
```bash
# Exact depth 2 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_ugly_soda_drinker_d2.out --pm /tmp/pm_ugly_soda_drinker_baseline_d2.out --exact-depth 2
# Cumulative depths 1..2 (baseline, requires d=1..2 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_ugly_soda_drinker_d2.out --pm /tmp/pm_ugly_soda_drinker_baseline_d1.out /tmp/pm_ugly_soda_drinker_baseline_d2.out
```

### Ugly-sodaDrinker — Depth 3

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker_bias.metta \
  --min-support 2 --max-length 3 --dataset-id ugly_soda_drinker__warmr__native__d3_s2 | tee /tmp/warmr_ugly_soda_drinker_d3.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/ugly_soda_drinker__pm__baseline__d3_s2.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_ugly_soda_drinker_baseline_d3.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Ugly-sodaDrinker Depth 3`):**
```bash
# Exact depth 3 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_ugly_soda_drinker_d3.out --pm /tmp/pm_ugly_soda_drinker_baseline_d3.out --exact-depth 3
# Cumulative depths 1..3 (baseline, requires d=1..3 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_ugly_soda_drinker_d3.out --pm /tmp/pm_ugly_soda_drinker_baseline_d1.out /tmp/pm_ugly_soda_drinker_baseline_d2.out /tmp/pm_ugly_soda_drinker_baseline_d3.out
```

## 3. Small (`100` facts, `30` keys, `min_support=2`, depths `[1, 2, 3]`)

### Small — Depth 1

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small_bias.metta \
  --min-support 2 --max-length 1 --dataset-id small__warmr__native__d1_s2 | tee /tmp/warmr_small_d1.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/small__pm__baseline__d1_s2.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_small_baseline_d1.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/small__pm__aligned__d1_s2.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_small_aligned_d1.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Small Depth 1`):**
```bash
# Exact depth 1 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_small_d1.out --pm /tmp/pm_small_baseline_d1.out --exact-depth 1
# Exact depth 1 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_small_d1.out --pm /tmp/pm_small_aligned_d1.out --exact-depth 1
```

### Small — Depth 2

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small_bias.metta \
  --min-support 2 --max-length 2 --dataset-id small__warmr__native__d2_s2 | tee /tmp/warmr_small_d2.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/small__pm__baseline__d2_s2.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_small_baseline_d2.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/small__pm__aligned__d2_s2.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_small_aligned_d2.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Small Depth 2`):**
```bash
# Exact depth 2 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_small_d2.out --pm /tmp/pm_small_baseline_d2.out --exact-depth 2
# Cumulative depths 1..2 (baseline, requires d=1..2 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_small_d2.out --pm /tmp/pm_small_baseline_d1.out /tmp/pm_small_baseline_d2.out
# Exact depth 2 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_small_d2.out --pm /tmp/pm_small_aligned_d2.out --exact-depth 2
# Cumulative depths 1..2 (aligned, requires d=1..2 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_small_d2.out --pm /tmp/pm_small_aligned_d1.out /tmp/pm_small_aligned_d2.out
```

### Small — Depth 3

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small_bias.metta \
  --min-support 2 --max-length 3 --dataset-id small__warmr__native__d3_s2 | tee /tmp/warmr_small_d3.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/small__pm__baseline__d3_s2.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_small_baseline_d3.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/small__pm__aligned__d3_s2.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/small/small.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_small_aligned_d3.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Small Depth 3`):**
```bash
# Exact depth 3 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_small_d3.out --pm /tmp/pm_small_baseline_d3.out --exact-depth 3
# Cumulative depths 1..3 (baseline, requires d=1..3 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_small_d3.out --pm /tmp/pm_small_baseline_d1.out /tmp/pm_small_baseline_d2.out /tmp/pm_small_baseline_d3.out
# Exact depth 3 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_small_d3.out --pm /tmp/pm_small_aligned_d3.out --exact-depth 3
# Cumulative depths 1..3 (aligned, requires d=1..3 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_small_d3.out --pm /tmp/pm_small_aligned_d1.out /tmp/pm_small_aligned_d2.out /tmp/pm_small_aligned_d3.out
```

## 4. Medium (`1,000` facts, `150` keys, `min_support=5`, depths `[1, 2, 3, 4]`)

### Medium — Depth 1

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_bias.metta \
  --min-support 5 --max-length 1 --dataset-id medium__warmr__native__d1_s5 | tee /tmp/warmr_medium_d1.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__baseline__d1_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_medium_baseline_d1.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__aligned__d1_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_medium_aligned_d1.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Medium Depth 1`):**
```bash
# Exact depth 1 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_medium_d1.out --pm /tmp/pm_medium_baseline_d1.out --exact-depth 1
# Exact depth 1 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_medium_d1.out --pm /tmp/pm_medium_aligned_d1.out --exact-depth 1
```

### Medium — Depth 2

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_bias.metta \
  --min-support 5 --max-length 2 --dataset-id medium__warmr__native__d2_s5 | tee /tmp/warmr_medium_d2.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__baseline__d2_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_medium_baseline_d2.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__aligned__d2_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_medium_aligned_d2.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Medium Depth 2`):**
```bash
# Exact depth 2 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_medium_d2.out --pm /tmp/pm_medium_baseline_d2.out --exact-depth 2
# Cumulative depths 1..2 (baseline, requires d=1..2 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_medium_d2.out --pm /tmp/pm_medium_baseline_d1.out /tmp/pm_medium_baseline_d2.out
# Exact depth 2 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_medium_d2.out --pm /tmp/pm_medium_aligned_d2.out --exact-depth 2
# Cumulative depths 1..2 (aligned, requires d=1..2 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_medium_d2.out --pm /tmp/pm_medium_aligned_d1.out /tmp/pm_medium_aligned_d2.out
```

### Medium — Depth 3

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_bias.metta \
  --min-support 5 --max-length 3 --dataset-id medium__warmr__native__d3_s5 | tee /tmp/warmr_medium_d3.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__baseline__d3_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_medium_baseline_d3.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__aligned__d3_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_medium_aligned_d3.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Medium Depth 3`):**
```bash
# Exact depth 3 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_medium_d3.out --pm /tmp/pm_medium_baseline_d3.out --exact-depth 3
# Cumulative depths 1..3 (baseline, requires d=1..3 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_medium_d3.out --pm /tmp/pm_medium_baseline_d1.out /tmp/pm_medium_baseline_d2.out /tmp/pm_medium_baseline_d3.out
# Exact depth 3 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_medium_d3.out --pm /tmp/pm_medium_aligned_d3.out --exact-depth 3
# Cumulative depths 1..3 (aligned, requires d=1..3 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_medium_d3.out --pm /tmp/pm_medium_aligned_d1.out /tmp/pm_medium_aligned_d2.out /tmp/pm_medium_aligned_d3.out
```

### Medium — Depth 4

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium_bias.metta \
  --min-support 5 --max-length 4 --dataset-id medium__warmr__native__d4_s5 | tee /tmp/warmr_medium_d4.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__baseline__d4_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_medium_baseline_d4.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/medium__pm__aligned__d4_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/medium/medium.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_medium_aligned_d4.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Medium Depth 4`):**
```bash
# Exact depth 4 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_medium_d4.out --pm /tmp/pm_medium_baseline_d4.out --exact-depth 4
# Cumulative depths 1..4 (baseline, requires d=1..4 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_medium_d4.out --pm /tmp/pm_medium_baseline_d1.out /tmp/pm_medium_baseline_d2.out /tmp/pm_medium_baseline_d3.out /tmp/pm_medium_baseline_d4.out
# Exact depth 4 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_medium_d4.out --pm /tmp/pm_medium_aligned_d4.out --exact-depth 4
# Cumulative depths 1..4 (aligned, requires d=1..4 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_medium_d4.out --pm /tmp/pm_medium_aligned_d1.out /tmp/pm_medium_aligned_d2.out /tmp/pm_medium_aligned_d3.out /tmp/pm_medium_aligned_d4.out
```

## 5. Large (`5,000` facts, `400` keys, `min_support=5`, depths `[1, 2, 3, 4]`)

### Large — Depth 1

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_bias.metta \
  --min-support 5 --max-length 1 --dataset-id large__warmr__native__d1_s5 | tee /tmp/warmr_large_d1.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__baseline__d1_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_large_baseline_d1.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__aligned__d1_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_large_aligned_d1.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Large Depth 1`):**
```bash
# Exact depth 1 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_large_d1.out --pm /tmp/pm_large_baseline_d1.out --exact-depth 1
# Exact depth 1 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_large_d1.out --pm /tmp/pm_large_aligned_d1.out --exact-depth 1
```

### Large — Depth 2

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_bias.metta \
  --min-support 5 --max-length 2 --dataset-id large__warmr__native__d2_s5 | tee /tmp/warmr_large_d2.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__baseline__d2_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_large_baseline_d2.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__aligned__d2_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_large_aligned_d2.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Large Depth 2`):**
```bash
# Exact depth 2 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_large_d2.out --pm /tmp/pm_large_baseline_d2.out --exact-depth 2
# Cumulative depths 1..2 (baseline, requires d=1..2 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_large_d2.out --pm /tmp/pm_large_baseline_d1.out /tmp/pm_large_baseline_d2.out
# Exact depth 2 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_large_d2.out --pm /tmp/pm_large_aligned_d2.out --exact-depth 2
# Cumulative depths 1..2 (aligned, requires d=1..2 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_large_d2.out --pm /tmp/pm_large_aligned_d1.out /tmp/pm_large_aligned_d2.out
```

### Large — Depth 3

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_bias.metta \
  --min-support 5 --max-length 3 --dataset-id large__warmr__native__d3_s5 | tee /tmp/warmr_large_d3.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__baseline__d3_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_large_baseline_d3.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__aligned__d3_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_large_aligned_d3.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Large Depth 3`):**
```bash
# Exact depth 3 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_large_d3.out --pm /tmp/pm_large_baseline_d3.out --exact-depth 3
# Cumulative depths 1..3 (baseline, requires d=1..3 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_large_d3.out --pm /tmp/pm_large_baseline_d1.out /tmp/pm_large_baseline_d2.out /tmp/pm_large_baseline_d3.out
# Exact depth 3 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_large_d3.out --pm /tmp/pm_large_aligned_d3.out --exact-depth 3
# Cumulative depths 1..3 (aligned, requires d=1..3 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_large_d3.out --pm /tmp/pm_large_aligned_d1.out /tmp/pm_large_aligned_d2.out /tmp/pm_large_aligned_d3.out
```

### Large — Depth 4 *(long-running / previously stopped before completion at this depth)*

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large_bias.metta \
  --min-support 5 --max-length 4 --dataset-id large__warmr__native__d4_s5 | tee /tmp/warmr_large_d4.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__baseline__d4_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_large_baseline_d4.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/large__pm__aligned__d4_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/large/large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_large_aligned_d4.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Large Depth 4`):**
```bash
# Exact depth 4 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_large_d4.out --pm /tmp/pm_large_baseline_d4.out --exact-depth 4
# Cumulative depths 1..4 (baseline, requires d=1..4 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_large_d4.out --pm /tmp/pm_large_baseline_d1.out /tmp/pm_large_baseline_d2.out /tmp/pm_large_baseline_d3.out /tmp/pm_large_baseline_d4.out
# Exact depth 4 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_large_d4.out --pm /tmp/pm_large_aligned_d4.out --exact-depth 4
# Cumulative depths 1..4 (aligned, requires d=1..4 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_large_d4.out --pm /tmp/pm_large_aligned_d1.out /tmp/pm_large_aligned_d2.out /tmp/pm_large_aligned_d3.out /tmp/pm_large_aligned_d4.out
```

## 6. Very Large (`10,000` facts, `800` keys, `min_support=5`, depths `[1, 2, 3, 4, 5]`)

### Very Large — Depth 1

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_bias.metta \
  --min-support 5 --max-length 1 --dataset-id very_large__warmr__native__d1_s5 | tee /tmp/warmr_very_large_d1.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__baseline__d1_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_very_large_baseline_d1.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__aligned__d1_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_very_large_aligned_d1.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Very Large Depth 1`):**
```bash
# Exact depth 1 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d1.out --pm /tmp/pm_very_large_baseline_d1.out --exact-depth 1
# Exact depth 1 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d1.out --pm /tmp/pm_very_large_aligned_d1.out --exact-depth 1
```

### Very Large — Depth 2

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_bias.metta \
  --min-support 5 --max-length 2 --dataset-id very_large__warmr__native__d2_s5 | tee /tmp/warmr_very_large_d2.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__baseline__d2_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_very_large_baseline_d2.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__aligned__d2_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_very_large_aligned_d2.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Very Large Depth 2`):**
```bash
# Exact depth 2 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d2.out --pm /tmp/pm_very_large_baseline_d2.out --exact-depth 2
# Cumulative depths 1..2 (baseline, requires d=1..2 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d2.out --pm /tmp/pm_very_large_baseline_d1.out /tmp/pm_very_large_baseline_d2.out
# Exact depth 2 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d2.out --pm /tmp/pm_very_large_aligned_d2.out --exact-depth 2
# Cumulative depths 1..2 (aligned, requires d=1..2 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d2.out --pm /tmp/pm_very_large_aligned_d1.out /tmp/pm_very_large_aligned_d2.out
```

### Very Large — Depth 3 *(~22–65 min for PM)*

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_bias.metta \
  --min-support 5 --max-length 3 --dataset-id very_large__warmr__native__d3_s5 | tee /tmp/warmr_very_large_d3.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__baseline__d3_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_very_large_baseline_d3.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__aligned__d3_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_very_large_aligned_d3.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Very Large Depth 3`):**
```bash
# Exact depth 3 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d3.out --pm /tmp/pm_very_large_baseline_d3.out --exact-depth 3
# Cumulative depths 1..3 (baseline, requires d=1..3 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d3.out --pm /tmp/pm_very_large_baseline_d1.out /tmp/pm_very_large_baseline_d2.out /tmp/pm_very_large_baseline_d3.out
# Exact depth 3 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d3.out --pm /tmp/pm_very_large_aligned_d3.out --exact-depth 3
# Cumulative depths 1..3 (aligned, requires d=1..3 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d3.out --pm /tmp/pm_very_large_aligned_d1.out /tmp/pm_very_large_aligned_d2.out /tmp/pm_very_large_aligned_d3.out
```

### Very Large — Depth 4 *(long-running / previously stopped before completion at this depth)*

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_bias.metta \
  --min-support 5 --max-length 4 --dataset-id very_large__warmr__native__d4_s5 | tee /tmp/warmr_very_large_d4.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__baseline__d4_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_very_large_baseline_d4.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__aligned__d4_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_very_large_aligned_d4.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Very Large Depth 4`):**
```bash
# Exact depth 4 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d4.out --pm /tmp/pm_very_large_baseline_d4.out --exact-depth 4
# Cumulative depths 1..4 (baseline, requires d=1..4 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d4.out --pm /tmp/pm_very_large_baseline_d1.out /tmp/pm_very_large_baseline_d2.out /tmp/pm_very_large_baseline_d3.out /tmp/pm_very_large_baseline_d4.out
# Exact depth 4 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d4.out --pm /tmp/pm_very_large_aligned_d4.out --exact-depth 4
# Cumulative depths 1..4 (aligned, requires d=1..4 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d4.out --pm /tmp/pm_very_large_aligned_d1.out /tmp/pm_very_large_aligned_d2.out /tmp/pm_very_large_aligned_d3.out /tmp/pm_very_large_aligned_d4.out
```

### Very Large — Depth 5 *(long-running / previously stopped before completion at this depth)*

**Step A — WARMR (`~/Projects/warmr-experiment`):**
```bash
cd ~/Projects/warmr-experiment
time ./scripts/run-warmr.sh \
  --dataset /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --keys /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_keys.metta \
  --bias /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large_bias.metta \
  --min-support 5 --max-length 5 --dataset-id very_large__warmr__native__d5_s5 | tee /tmp/warmr_very_large_d5.out
```

**Step B (Baseline) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__baseline__d5_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_very_large_baseline_d5.out
```

**Step B (Aligned) — Pattern-miner-mm2 (`~/Projects/Pattern-miner-mm2`):**
```bash
cd ~/Projects/Pattern-miner-mm2
mork run /home/hope/Projects/warmr-pattern-miner-benchmark/results/final_benchmark/runners/very_large__pm__aligned__d5_s5.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/very_large/very_large.metta \
  --aux-path src/common-utils/utils.metta \
  --aux-path src/freq/components/conjunction-expansion-triplet.metta \
  | grep -E "executing|^\(expanded-conjunct" | tee /tmp/pm_very_large_aligned_d5.out
```

**Step C — Compare Pattern Similarity & Jaccard (`Very Large Depth 5`):**
```bash
# Exact depth 5 (baseline):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d5.out --pm /tmp/pm_very_large_baseline_d5.out --exact-depth 5
# Cumulative depths 1..5 (baseline, requires d=1..5 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d5.out --pm /tmp/pm_very_large_baseline_d1.out /tmp/pm_very_large_baseline_d2.out /tmp/pm_very_large_baseline_d3.out /tmp/pm_very_large_baseline_d4.out /tmp/pm_very_large_baseline_d5.out
# Exact depth 5 (aligned):
python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d5.out --pm /tmp/pm_very_large_aligned_d5.out --exact-depth 5
# Cumulative depths 1..5 (aligned, requires d=1..5 PM files saved):
# python3 /home/hope/Projects/warmr-pattern-miner-benchmark/scripts/compare_manual.py --warmr /tmp/warmr_very_large_d5.out --pm /tmp/pm_very_large_aligned_d1.out /tmp/pm_very_large_aligned_d2.out /tmp/pm_very_large_aligned_d3.out /tmp/pm_very_large_aligned_d4.out /tmp/pm_very_large_aligned_d5.out
```

## 7. Optional: Raw `mork run` Command for WARMR (Shows MORK `executing ... steps took ... ms`)

`./scripts/run-warmr.sh` formats patterns cleanly and hides MORK's `executing ... steps took ... ms` line. Replace `<MIN_SUPPORT>`, `<MAX_DEPTH>`, and `<DATASET_FILES>` below if you want MORK's direct step/ms timing from WARMR:

```bash
cd ~/Projects/warmr-experiment
printf '(INPUT MIN_SUPPORT 1)\n(INPUT MAX_LENGTH 2)\n(INPUT DATASET_ID parent_d2)\n(configured_limits (min_support 1) (max_length 2))\n' > /tmp/warmr_cfg.metta
mork run /tmp/warmr_cfg.metta \
  --aux-path src/language-bias.metta --aux-path src/canonicalize.metta \
  --aux-path src/support-calc.metta --aux-path src/warmr.metta \
  --aux-path src/pruning.metta --aux-path src/search-loop.metta \
  --aux-path src/output.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_lowercase.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_keys_individuals.metta \
  --aux-path /home/hope/Projects/warmr-pattern-miner-benchmark/datasets/base-parent/parent_bias.metta \
  | grep -E "executing|^\(warmr_pattern"
```

## 8. Full Automated Benchmark Suite Commands

```bash
cd /home/hope/Projects/warmr-pattern-miner-benchmark
python3 scripts/run_benchmark_suite.py --reps 5 --timeout 0
python3 scripts/analyze_and_report.py
python3 scripts/run_controlled_and_expressiveness.py
MPLCONFIGDIR=/tmp/mpl python3 scripts/generate_benchmark_plots.py
python3 scripts/generate_docs.py
```

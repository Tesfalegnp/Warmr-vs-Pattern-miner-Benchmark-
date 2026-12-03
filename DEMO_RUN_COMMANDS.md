# Presentation & Local Demo Run Commands

Copy-paste terminal commands for running **WARMR** and **Pattern-miner-MM2** locally across every dataset in this benchmark suite—including the standalone WARMR feature demos imported from `warmr-experiment/Run_demo-Command-code.md`.

---

## 0. One-Time Terminal Setup (Copy & Paste First)

Run this once in your terminal before running any block below:

```bash
cd /home/hope/Projects/warmr-pattern-miner-benchmark
export WARMR_DIR="/home/hope/Projects/warmr-experiment"
export PM_DIR="/home/hope/Projects/Pattern-miner-mm2"
export MORK_BIN="/tmp/mork-build/MORK/target/release/mork"
```

> **Note on `MORK_BIN`:**
> - **WARMR** works with any of `/tmp/mork-build/MORK/target/release/mork`, `/home/hope/.local/bin/mork`, or `$WARMR_DIR/bin/mork`.
> - **Pattern-miner-MM2 (`main` branch)** requires the `count-fast`-enabled MORK binary (`/tmp/mork-build/MORK/target/release/mork`). If `/tmp/mork-build` was cleared after a reboot, rebuild it in one block:
>
> ```bash
> mkdir -p /tmp/mork-build && cp -a ~/Projects/MORK /tmp/mork-build/MORK && rm -rf /tmp/mork-build/MORK/target && git -C /tmp/mork-build/MORK checkout -- . && rm -f /tmp/mork-build/MORK/kernel/src/helper_ext.rs && ln -s ~/Projects/PathMap /tmp/mork-build/PathMap && bash "$PM_DIR/scripts/setup-mork-mm2-deps.sh" /tmp/mork-build/MORK ~/Projects/MM2-Helper ~/Projects/mm2-stdlib && (cd /tmp/mork-build/MORK/kernel && cargo +nightly build --release --offline)
> ```

---

## Part A: All Benchmark Datasets — Side-by-Side (WARMR vs. Pattern-miner-MM2)

### 1. Base Parent Dataset (`5` facts, `depth=2, min_support=1`)

```bash
# WARMR (returns 2 patterns: length 1 [supp 4/7] and length 2 chain [supp 2/7])
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset "$WARMR_DIR/data.metta" \
  --keys "$WARMR_DIR/benchmarks/family-keys.metta" \
  --bias "$WARMR_DIR/config/family-bias.metta" \
  --min-support 1 \
  --max-length 2 \
  --dataset-id parent_5facts_d2
```

```bash
# Pattern-miner-MM2 (returns 4 size-2 patterns; grep filters to discovered patterns)
"$MORK_BIN" run results/independent-validation/runners/pm_parent_5facts_d2.metta \
  --aux-path "$WARMR_DIR/data.metta" \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

```bash
# Optional: SWI-Prolog Validation Oracle (shows 3 substitutions vs 2 distinct ancestor keys)
swipl -q -s "$WARMR_DIR/warmr_family_experiment.pl" -g run_experiment -t halt
```

---

### 2. Shared MM2 Benchmark: `ugly-sodaDrinker` (`60` facts, Depths 1–3)

**Depth 1 (`min_support=1`, both return `5` identical patterns):**

```bash
# WARMR
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset "$WARMR_DIR/benchmarks/ugly-sodaDrinker.metta" \
  --keys "$WARMR_DIR/benchmarks/ugly-sodaDrinker-keys.metta" \
  --bias "$WARMR_DIR/config/mm2-bias.metta" \
  --min-support 1 \
  --max-length 1 \
  --dataset-id ugly_d1_s1
```

```bash
# Pattern-miner-MM2
"$MORK_BIN" run results/independent-validation/runners/pm_ugly_d1_s1.metta \
  --aux-path "$WARMR_DIR/benchmarks/ugly-sodaDrinker.metta" \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

**Depth 2 (`min_support=2`, WARMR returns `14`, PM `main` returns `9` size-2 patterns):**

```bash
# WARMR
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset "$WARMR_DIR/benchmarks/ugly-sodaDrinker.metta" \
  --keys "$WARMR_DIR/benchmarks/ugly-sodaDrinker-keys.metta" \
  --bias "$WARMR_DIR/config/mm2-bias.metta" \
  --min-support 2 \
  --max-length 2 \
  --dataset-id ugly_d2_s2
```

```bash
# Pattern-miner-MM2
"$MORK_BIN" run results/independent-validation/runners/pm_ugly_d2_s2.metta \
  --aux-path "$WARMR_DIR/benchmarks/ugly-sodaDrinker.metta" \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

**Depth 3 (`min_support=2`, WARMR returns `20`, PM `main` returns `6` size-3 patterns):**

```bash
# WARMR
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset "$WARMR_DIR/benchmarks/ugly-sodaDrinker.metta" \
  --keys "$WARMR_DIR/benchmarks/ugly-sodaDrinker-keys.metta" \
  --bias "$WARMR_DIR/config/mm2-bias.metta" \
  --min-support 2 \
  --max-length 3 \
  --dataset-id ugly_d3_s2
```

```bash
# Pattern-miner-MM2
"$MORK_BIN" run results/independent-validation/runners/pm_ugly_d3_s2.metta \
  --aux-path "$WARMR_DIR/benchmarks/ugly-sodaDrinker.metta" \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

---

### 3. Small Synthetic Dataset (`100` facts, `30` people)

**Depth 1 (`min_support=2`, WARMR returns `13`; PM baseline returns `0`, PM aligned returns `13`):**

```bash
# WARMR (d=1)
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset datasets/small/small.metta \
  --keys datasets/small/small_keys.metta \
  --bias datasets/small/small_bias.metta \
  --min-support 2 \
  --max-length 1 \
  --dataset-id small_d1_s2
```

```bash
# Pattern-miner-MM2 (Baseline 3 seeds -> 0 patterns because Small has no Parent/Friend/WorksWith)
"$MORK_BIN" run results/independent-validation/runners/pm_small_d1_s2.metta \
  --aux-path datasets/small/small.metta \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct" || echo "(0 patterns)"
```

```bash
# Pattern-miner-MM2 (Aligned 14 constant seeds -> 13 exact matching patterns, J = 1.000)
"$MORK_BIN" run results/independent-validation/controlled_experiments/runners/pm_small_const_d1.metta \
  --aux-path datasets/small/small.metta \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

**Depth 2 (`min_support=2`):**

```bash
# WARMR (d=2)
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset datasets/small/small.metta \
  --keys datasets/small/small_keys.metta \
  --bias datasets/small/small_bias.metta \
  --min-support 2 \
  --max-length 2 \
  --dataset-id small_d2_s2
```

```bash
# Pattern-miner-MM2 (d=2 baseline)
"$MORK_BIN" run results/independent-validation/runners/pm_small_d2_s2.metta \
  --aux-path datasets/small/small.metta \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct" || echo "(0 patterns)"
```

---

### 4. Medium Synthetic Dataset (`1,000` facts, `150` people, `d=1, min_support=5`)

```bash
# WARMR (returns 28 patterns)
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset datasets/medium/medium.metta \
  --keys datasets/medium/medium_keys.metta \
  --bias datasets/medium/medium_bias.metta \
  --min-support 5 \
  --max-length 1 \
  --dataset-id medium_d1_s5
```

```bash
# Pattern-miner-MM2 (Baseline 3 seeds -> 3 patterns)
"$MORK_BIN" run results/independent-validation/runners/pm_medium_d1_s5.metta \
  --aux-path datasets/medium/medium.metta \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

```bash
# Pattern-miner-MM2 (Aligned 28 seeds -> 28 exact matching patterns, J = 1.000)
"$MORK_BIN" run results/independent-validation/controlled_experiments/runners/pm_med_aligned_d1.metta \
  --aux-path datasets/medium/medium.metta \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

---

### 5. Large Synthetic Dataset (`5,000` facts, `400` people, `min_support=5`)

**Depth 1 (WARMR `57` patterns; PM baseline `3`, PM aligned `57`):**

```bash
# WARMR (d=1)
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset datasets/large/large.metta \
  --keys datasets/large/large_keys.metta \
  --bias datasets/large/large_bias.metta \
  --min-support 5 \
  --max-length 1 \
  --dataset-id large_d1_s5
```

```bash
# Pattern-miner-MM2 (Baseline 3 seeds -> 3 patterns)
"$MORK_BIN" run results/extended-validation/runners/pm_large_d1_s5.metta \
  --aux-path datasets/large/large.metta \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

```bash
# Pattern-miner-MM2 (Aligned 57 seeds -> 57 exact matching patterns, J = 1.000)
"$MORK_BIN" run results/extended-validation/runners/pm_large_aligned_d1_s5.metta \
  --aux-path datasets/large/large.metta \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

**Depth 2 (WARMR `~0.71 s`, `66` patterns; PM `~2.40 s`, `35` raw / `32` unique patterns):**

```bash
# WARMR (d=2)
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset datasets/large/large.metta \
  --keys datasets/large/large_keys.metta \
  --bias datasets/large/large_bias.metta \
  --min-support 5 \
  --max-length 2 \
  --dataset-id large_d2_s5
```

```bash
# Pattern-miner-MM2 (d=2)
"$MORK_BIN" run results/extended-validation/runners/pm_large_d2_s5.metta \
  --aux-path datasets/large/large.metta \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

---

### 6. Very Large Synthetic Dataset (`10,000` facts, `800` people, `min_support=5`)

**Depth 1 (WARMR `104` patterns; PM baseline `3`, PM aligned `104`):**

```bash
# WARMR (d=1)
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset datasets/very_large/very_large.metta \
  --keys datasets/very_large/very_large_keys.metta \
  --bias datasets/very_large/very_large_bias.metta \
  --min-support 5 \
  --max-length 1 \
  --dataset-id very_large_d1_s5
```

```bash
# Pattern-miner-MM2 (Baseline 3 seeds -> 3 patterns)
"$MORK_BIN" run results/extended-validation/runners/pm_very_large_d1_s5.metta \
  --aux-path datasets/very_large/very_large.metta \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

```bash
# Pattern-miner-MM2 (Aligned 104 seeds -> 104 exact matching patterns, J = 1.000)
"$MORK_BIN" run results/extended-validation/runners/pm_very_large_aligned_d1_s5.metta \
  --aux-path datasets/very_large/very_large.metta \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

**Depth 2 (WARMR `~1.46 s`, `113` patterns; PM `~7.69 s`, `30` raw / `27` unique patterns):**

```bash
# WARMR (d=2)
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset datasets/very_large/very_large.metta \
  --keys datasets/very_large/very_large_keys.metta \
  --bias datasets/very_large/very_large_bias.metta \
  --min-support 5 \
  --max-length 2 \
  --dataset-id very_large_d2_s5
```

```bash
# Pattern-miner-MM2 (d=2)
"$MORK_BIN" run results/extended-validation/runners/pm_very_large_d2_s5.metta \
  --aux-path datasets/very_large/very_large.metta \
  --aux-path "$PM_DIR/src/common-utils/utils.metta" \
  --aux-path "$PM_DIR/src/freq/components/conjunction-expansion-triplet.metta" | grep "^(expanded-conjunct"
```

---

## Part B: WARMR Standalone Feature Demos (Imported from `warmr-experiment/Run_demo-Command-code.md`)

Run these directly from anywhere after running the setup block in Section 0 (or from `/home/hope/Projects/warmr-experiment` using `MORK_BIN=bin/mork`):

### 1. Shared MM2 Benchmark (`ugly-sodaDrinker`, `s=2` and `s=5`)

```bash
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset "$WARMR_DIR/benchmarks/ugly-sodaDrinker.metta" \
  --keys "$WARMR_DIR/benchmarks/ugly-sodaDrinker-keys.metta" \
  --bias "$WARMR_DIR/config/mm2-bias.metta" \
  --min-support 2 \
  --max-length 3
```

```bash
# Stricter threshold (min-support 5)
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset "$WARMR_DIR/benchmarks/ugly-sodaDrinker.metta" \
  --keys "$WARMR_DIR/benchmarks/ugly-sodaDrinker-keys.metta" \
  --bias "$WARMR_DIR/config/mm2-bias.metta" \
  --min-support 5 \
  --max-length 3
```

### 2. Family Dataset (`data.metta` — Classic Grandparent Chain)

```bash
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset "$WARMR_DIR/data.metta" \
  --keys "$WARMR_DIR/benchmarks/family-keys.metta" \
  --bias "$WARMR_DIR/config/family-bias.metta" \
  --min-support 2 \
  --max-length 2
```

### 3. Recursive Family Datalog (`recursive-family.metta` — Intensional Rules + Chaining)

```bash
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset "$WARMR_DIR/benchmarks/recursive-family.metta" \
  --keys "$WARMR_DIR/benchmarks/family-keys.metta" \
  --bias "$WARMR_DIR/config/family-bias.metta" \
  --min-support 2 \
  --max-length 2
```

### 4. Unary Properties (`unary-properties.metta` — Arity 1 Attributes)

```bash
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset "$WARMR_DIR/benchmarks/unary-properties.metta" \
  --keys "$WARMR_DIR/benchmarks/unary-properties-keys.metta" \
  --bias "$WARMR_DIR/config/unary-bias.metta" \
  --min-support 5 \
  --max-length 2
```

### 5. Ternary Transactions (`ternary-transactions.metta` — Arity 3 Banking Transfers)

```bash
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset "$WARMR_DIR/benchmarks/ternary-transactions.metta" \
  --keys "$WARMR_DIR/benchmarks/ternary-transactions-keys.metta" \
  --bias "$WARMR_DIR/config/ternary-bias.metta" \
  --min-support 2 \
  --max-length 2
```

### 6. 4-Ary Security Events (`events-4ary.metta` — Arity 4 Audit Logs)

```bash
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset "$WARMR_DIR/benchmarks/events-4ary.metta" \
  --keys "$WARMR_DIR/benchmarks/events-4ary-keys.metta" \
  --bias "$WARMR_DIR/config/events-4ary-bias.metta" \
  --min-support 2 \
  --max-length 2
```

### 7. Deep Relational Chain — 5 Hops (`deep-chain.metta`)

```bash
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset "$WARMR_DIR/benchmarks/deep-chain.metta" \
  --keys "$WARMR_DIR/benchmarks/deep-chain-keys.metta" \
  --bias "$WARMR_DIR/config/deep-chain-bias.metta" \
  --min-support 2 \
  --max-length 5
```

### 8. Deep Relational Chain — 8 Hops (`deep-chain-8.metta`)

```bash
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset "$WARMR_DIR/benchmarks/deep-chain-8.metta" \
  --keys "$WARMR_DIR/benchmarks/deep-chain-keys.metta" \
  --bias "$WARMR_DIR/config/deep-chain-bias.metta" \
  --min-support 1 \
  --max-depth 8
```

### 9. Synthetic Gene Pathways (`synthetic-genes.metta` — Constants & Regulation)

```bash
"$WARMR_DIR/scripts/run-warmr.sh" \
  --dataset "$WARMR_DIR/benchmarks/synthetic-genes.metta" \
  --keys "$WARMR_DIR/benchmarks/synthetic-genes-keys.metta" \
  --bias "$WARMR_DIR/config/synthetic-bias.metta" \
  --min-support 2 \
  --max-length 2
```

### 10. Automated Test Suites

```bash
# WARMR unit & integration test suite
(cd "$WARMR_DIR" && ./scripts/run-tests.sh)
```

```bash
# WARMR end-to-end CLI regression suite
(cd "$WARMR_DIR" && ./scripts/test-cli-e2e.sh)
```

```bash
# Pattern-miner-MM2 frequent miner & conjunction expansion tests (requires count-fast MORK_BIN)
(cd "$PM_DIR" && "$PM_DIR/scripts/run-tests.sh" \
  src/freq/tests/components/conjunction-expansion-test.metta \
  src/freq/tests/frequent-pattern-miner-test.metta)
```

---

## Part C: Full Reproducible Benchmark & Chart Scripts

```bash
# 1. Baseline 5-rep validation + pattern normalization + support verification
python3 scripts/run_independent_validation.py

# 2. Controlled alignment + SWI-Prolog oracle + 8 expressiveness tests
python3 scripts/run_controlled_and_expressiveness.py

# 3. Extended Large (5k) and Very Large (10k) benchmarks + depth-2 probes
python3 scripts/run_extended_validation.py

# 4. Regenerate validated comparison plots
MPLCONFIGDIR=/tmp/mpl python3 scripts/generate_validated_plots.py
```

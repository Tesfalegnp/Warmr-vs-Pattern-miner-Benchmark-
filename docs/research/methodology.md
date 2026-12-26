# Experimental Methodology

This document defines the scientific methodology governing the comparative evaluation of **Pattern-miner-mm2** and **Native WARMR** (`warmr-experiment` `--compat none`).

---

## 1. Core Principle: Independent Native Execution

Both algorithms execute **independently** from their original repositories using their own native entry points, preprocessing, candidate generation, support calculation, pruning, and output emission:

1. **Native WARMR (`/home/hope/Projects/warmr-experiment`)**:
   - Invoked via `scripts/run-warmr.sh` with `--compat none` (default).
   - Receives ground facts (`.metta`), key individuals (`*_keys.metta`), and declarative language bias (`*_bias.metta`).
   - Executes `language-bias.metta`, `canonicalize.metta`, `support-calc.metta`, `warmr.metta`, `pruning.metta`, `search-loop.metta`, `output.metta` on MORK.
2. **Pattern-miner-mm2 (`/home/hope/Projects/Pattern-miner-mm2`)**:
   - **Track A (Standalone Triplet Conjunction Miner)**: Invokes `src/freq/components/conjunction-expansion-triplet.metta` + `src/common-utils/utils.metta` in two seed configurations:
     - *Baseline*: minimal relational seeds (`Parent`, `Friend`, `WorksWith`).
     - *Aligned*: adds every constant-grounded `MemberOf`, `LivesIn`, `HasSkill` seed from WARMR's `*_bias.metta`.
   - **Track B (Full End-to-End Pipeline)**: Invokes `src/miner/pattern-miner.metta` (orchestrating `candidate-patterns.metta`, `iterative-miner.metta`, `conjunction-expansion-triplet.metta`, `frequent-pattern-miner.metta`, and `surp.metta`) across `SURP-MODE` $\in \{\text{none}, \text{isurp}, \text{isurp-old}, \text{jsd}\}$.

Neither algorithm shares candidate pools, intermediate state, or support caches with the other.

---

## 2. Experimental Isolation & Instrumentation

- **Repetition Count:** $n = 5$ independent sequential repetitions per executable configuration.
- **Process Isolation:** Each run executes in an isolated subprocess (`start_new_session=True`, isolated `TMPDIR`) with stdout/stderr streamed directly to disk.
- **Resource & Time Measurement:**
  - Wall-clock time: Python `time.perf_counter()` (nanosecond resolution).
  - CPU time (`user + sys`, $0.01\text{ s}$ resolution) and Peak RSS ($\text{KiB}$, converted using $1\text{ MiB} = 1024\text{ KiB}$): `/usr/bin/time -v`.
- **Internal Phase Timings:** MORK executes rewrite rules inside a single Rust binary pass without emitting per-phase wall timers for preprocessing vs. candidate generation vs. support counting vs. surprisingness. Therefore, internal phase timings are **not fabricated**; instead, end-to-end wall/CPU differences between `SURP-MODE=none` and `SURP-MODE=isurp/isurp-old/jsd` in Track B isolate the marginal cost of surprisingness scoring.

---

## 3. Output Normalization & Equivalence Rules

Independent parsers (`scripts/validate_patterns.py` and `scripts/exp_common.py`) convert native outputs into a common JSON schema (`experiments/normalized_results/`) without altering mining outputs:
1. Strip WARMR `(const c)` wrappers while preserving literal structure.
2. Convert `$x, $a, ...` variables in `frequent-pattern` to `(var k)` indices.
3. Canonicalize conjunctions by minimizing over all $k!$ literal permutations ($k \le 7$) followed by sequential left-to-right alpha-renaming (`(var 0), (var 1), ...`).
4. Preserve unavailable fields (e.g., `isurp`, `jsd`, `confidence` for WARMR) explicitly as `null`.
5. Classify pattern overlap using set intersection, difference, overlap percentage, and Jaccard similarity $J(A, B) = |A \cap B| / |A \cup B|$.

---

## 4. Statistical Methodology

Because $n = 5$ independent runs per configuration are small-sample and potentially skewed by OS scheduling or warm page-cache effects on sub-second runs:
- Report **mean**, **median**, **sample standard deviation**, **min–max range**, and **95% Student-$t$ confidence intervals** ($\text{df}=4$, $t_{0.975, 4} = 2.7764$).
- Use non-parametric **two-sided Mann-Whitney $U$** test and **Cliff's $\delta$** effect size alongside **Hedges' $g$**.
- Document exact small-sample bounds: for $n_1 = n_2 = 5$, the smallest achievable two-sided Mann-Whitney $p$-value is $2 / \binom{10}{5} = 0.007937$, and the smallest two-sided paired Wilcoxon $p$-value is $0.0625$.

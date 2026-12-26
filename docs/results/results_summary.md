# Experimental Results Summary

This summary synthesizes verified measurements from **Track A** (5-rep scaling benchmark: Native WARMR vs. Pattern-miner-mm2 standalone `conjunction-expansion-triplet.metta`, 52/58 configs completed, 260 runs), **Track B** (5-rep full end-to-end Pattern-miner-mm2 `src/miner/pattern-miner.metta` with `none`, `isurp`, `isurp-old`, `jsd` vs. Native WARMR, 36/36 configs completed, 180 runs), and **Track C** (28 level-by-level candidate/partition probes).

---

## 1. Key Findings at a Glance

1. **Depth 1 vs. Deeper Conjunctions (Track A):**
   - At depth 1, standalone `conjunction-expansion-triplet.metta` is faster than Native WARMR on all 6 datasets (`1.97x`–`10.23x` mean speedup; Mann-Whitney $p = 0.0079$, Cliff's $\delta = 1.0$ on 5/6 datasets, and $2.71\times$ on `parent` where rep 1 had cold-cache variance).
   - At depths $\ge 2$ on multi-relational datasets (`medium`, `large`, `very_large`), Native WARMR is dramatically faster (`8.2\times` to `2,100\times`) and keeps peak RSS flat at `7.91–19.85 MiB`, whereas Pattern-miner-mm2 aligned mode reaches `30.07 min / 1,389.15 MiB` on `medium d=4` and `61.50 min / 1,495.58 MiB` on `very_large d=3`.
2. **Full End-to-End Pipeline Overhead & Surprisingness (Track B):**
   - Running full `pattern-miner.metta` adds data-driven `valuation` + `shallow-abstraction` + `pruned-specialization` before conjunction expansion. On `ugly_soda_drinker (s=5, d=3)`, mean runtime rises from `819.4 ms` (`none`) to `1,102.7 ms` (`isurp-old`), `1,491.6 ms` (`isurp`), and `2,556.0 ms` (`jsd`).
   - On `small (d=2, s=2)`, `pattern-miner.metta` takes `3,138.2 ms` (`none`), `4,173.5 ms` (`isurp`), and `7,807.0 ms` (`jsd`), compared to `167.0 ms` for Native WARMR.
3. **Pattern Discovery & Coverage:**
   - Normalized records across Track A + Track B total `65,011` PM records (`62,572` Track A + `2,439` Track B) and `1,935` WARMR records (`1,787` Track A + `148` Track B), yielding `694` exact alpha-matched entries (`611` Track A + `83` Track B) and `0` uncertain matches.
   - Track B `pattern-miner.metta` covers **100%** of WARMR's exact-depth patterns across all completed Track B pairs where WARMR finds patterns, while additionally discovering slot-1 constants (`(HasSkill person_0002 (var 0))`), fan-outs, in-stars, cycles, and multi-attribute conjunctions that Native WARMR's hardcoded chain/`(# attribute)` rules miss.
4. **ISurp vs. ISurp-old vs. JSD Quality Findings:**
   - On `ugly_soda_drinker (d=3, s=5)`, `isurp` and `isurp-old` correlate strongly ($\rho = 0.903$, $p = 9.05 \times 10^{-9}$), though `isurp-old` saturates near `0.9993–0.9999` because it omits `eq-prob` and divides block supports by $\binom{60}{3} = 34{,}220$.
   - `jsd` ranks patterns oppositely or orthogonally to `isurp` across `parent` ($\rho = -0.449$), `small` ($\rho = -0.446$), and `ugly_soda_drinker` ($\rho = -0.415$ at $s=2$; $\rho = -0.164$ at $s=5, d=3$), because JSD measures Beta-CDF divergence weighted by confidence $c \propto U/(U+800)$ rather than relative probability distance.

---

## 2. Detailed Data Locations

- Machine-readable tables: [results/tables/](file:///home/hope/Projects/warmr-pattern-miner-benchmark/results/tables/) and [experiments/tables/](file:///home/hope/Projects/warmr-pattern-miner-benchmark/experiments/tables/)
- Normalized pattern sets: [experiments/normalized_results/](file:///home/hope/Projects/warmr-pattern-miner-benchmark/experiments/normalized_results/)
- Full statistical tests: [experiments/metrics/statistical_analysis.csv](file:///home/hope/Projects/warmr-pattern-miner-benchmark/experiments/metrics/statistical_analysis.csv)
- All 21 PNG + SVG charts: [results/figures/](file:///home/hope/Projects/warmr-pattern-miner-benchmark/results/figures/)

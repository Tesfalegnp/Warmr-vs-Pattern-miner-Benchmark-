# Study Limitations and Threats to Validity

1. **Non-Identical Search Spaces at Depth $\ge 2$:**
   Native WARMR (`search-loop.metta`) restricts Level 2+ binary expansion to directed linear chains and hardcoded `(# attribute)` constants, whereas Pattern-miner-mm2 expands arbitrary connected joins (stars, in-stars, reverse edges, cycles). Runtime and memory differences at $d \ge 2$ therefore reflect fundamentally different candidate spaces in addition to engine efficiency.
2. **Incompatible Support Semantics:**
   WARMR's key-projected support ($\le |\mathcal{K}|$) is anti-monotonic and bounded; Pattern-miner-mm2's homomorphic valuation count (`count-fast`) is unbounded and can increase when adding unconstrained variables. Raw support counts cannot be equated directly across algorithms.
3. **Incomplete Deep Combinatorial Runs in Track A:**
   Six deep Pattern-miner-mm2 configurations (`large` d=4 baseline/aligned; `very_large` d=4/5 baseline/aligned) did not complete 5 repetitions (`1` manually interrupted at `7,981.4 s`, `5` retained from earlier `180 s` timeout runs) and are excluded from completed-run means.
4. **Track B Scope Limits:**
   Full `pattern-miner.metta` (`Track B`) was benchmarked on `parent`, `ugly_soda_drinker`, `small`, and `medium (d=1)` where end-to-end `valuation` + `surp` completes within practical bounds; deeper `medium`/`large`/`very_large` full-pipeline runs explode combinatorially due to slot-1 entity constants discovered by `valuation`.
5. **Statistical Sample Size ($n=5$):**
   With 5 independent runs per configuration, the minimum achievable two-sided Mann-Whitney $U$ $p$-value is $2/\binom{10}{5} = 0.007937$, and paired Wilcoxon cannot achieve $p < 0.05$ (minimum $0.0625$). Sub-10 ms CPU times also hit `/usr/bin/time -v` $0.01\text{ s}$ quantization.
6. **Unavailable Internal Phase Timers:**
   MORK executes rewrite rules inside one Rust process without per-stage wall clocks; internal phase costs (e.g., preprocessing vs. support counting) are not fabricated. Track B's delta between `SURP-MODE=none` and `isurp`/`jsd` provides an exact empirical measure of surprisingness overhead only.
7. **Legacy `isurp-old` Scope Limit:**
   `src/surp/isurp-old.metta` only matches 3-conjunct patterns (`($c1 $c2 $c3)`), emitting `0` scored records at depth 2 (`parent`, `ugly_soda_drinker d=2`).
8. **Absent Interestingness & Rule Generation in Native WARMR:**
   Native WARMR (`--compat none`) implements Phase 1 frequent pattern discovery only (`ISurp`, `JSD`, and Phase 2 rule confidence are unavailable natively; `--compat mm2` in `warmr-experiment` is an opt-in port of Pattern-miner-mm2 and excluded from native WARMR measurements).

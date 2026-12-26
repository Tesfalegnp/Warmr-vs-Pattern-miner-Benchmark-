# Metrics Definition

## A. Pattern Discovery Metrics
- **Total / Raw Patterns:** Count of emitted pattern records before deduplicating alpha-isomorphic permutations.
- **Unique Canonical Patterns:** Cardinality of canonicalized pattern set $\mathcal{C}(A)$ where patterns are equivalent up to literal reordering and variable bijection.
- **Common / Shared Patterns:** $|A \cap B|$.
- **Algorithm-Specific Patterns:** $|A \setminus B|$ (WARMR-only) and $|B \setminus A|$ (PM-only).
- **Jaccard Similarity:** $J(A, B) = |A \cap B| / |A \cup B|$ (undefined when $A = B = \emptyset$).
- **WARMR Coverage (%):** $100 \times |A \cap B| / |A|$.

## B. Performance Metrics
- **Wall Time (ms / s):** Mean, median, sample stddev, min, max, and 95% Student-$t$ CI across $n=5$ independent runs via `time.perf_counter()`.
- **CPU Time (s) & CPU Utilization (%):** Sum of user + system CPU time from `/usr/bin/time -v` divided by wall seconds ($\times 100$).
- **Peak RSS (MiB):** Maximum resident set size from `/usr/bin/time -v` (`max_rss_kb / 1024`).
- **Discovery Throughput:** `unique_patterns / (wall_mean_ms / 1000)`.

## C. Search-Space Efficiency Metrics
- **Candidates Reported:**
  - *WARMR:* Distinct `(candidate ...)` facts generated across BFS levels $1 \dots d$.
  - *Pattern-miner-mm2:* Distinct `(support-cache ...)` entries evaluated (note: standalone `conjunction-expansion-triplet.metta` does not expose pre-cache pruned duplicates; Track C probes measure per-level `support-cache` counts).
- **Candidate-to-Pattern Ratio:** `candidates_reported / unique_patterns`.
- **Duplicate Rate:** `raw_patterns - unique_patterns` (caused by `sort-atom` running prior to alpha-renaming in PM's `utils.metta`).

## D. Pattern Quality & Surprisingness Metrics
- **Support:** WARMR key-projected support $\in [0, |\mathcal{K}|]$ vs. PM homomorphic valuation count $\in [0, \infty)$.
- **Modular ISurp (`isurp`):** Normalized distance from joint-independent interval $[e_{\min}, e_{\max}]$ over $B_k - 1$ non-trivial partitions using $\text{DB-SIZE}^k$ and `eq-prob`.
- **Legacy ISurp (`isurp-old`):** Normalized distance using $\binom{\text{DB-SIZE}}{k}$ without `eq-prob` (supports $k=3$ only).
- **Beta-CDF JSD (`jsd`):** $\sqrt{(\text{KLD}(\text{EMPTV} \parallel M) + \text{KLD}(\text{STV} \parallel M))/2}$ over 10 Beta CDF bins.
- **Rank Correlation:** Spearman $\rho$ and Kendall $\tau$ between `isurp`, `isurp-old`, and `jsd`.

## E. Statistical Metrics
- **95% CI:** $\bar{x} \pm t_{0.975, n-1} \cdot s / \sqrt{n}$.
- **Effect Sizes:** Cliff's $\delta \in [-1, 1]$ and Hedges' $g$.
- **Significance Tests:** Two-sided Mann-Whitney $U$ (primary, independent groups) and Wilcoxon signed-rank (reference).

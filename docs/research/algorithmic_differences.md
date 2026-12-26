# Algorithmic Difference Analysis: Pattern-miner-mm2 vs. Native WARMR

This document analyzes the fundamental algorithmic, mathematical, and representational differences between **Pattern-miner-mm2** (`/home/hope/Projects/Pattern-miner-mm2`) and **Native WARMR** (`/home/hope/Projects/warmr-experiment`, default `--compat none`). Every classification is verified against actual MeTTa/MM2 and Rust/MORK source code.

---

## 1. Comprehensive 13-Dimension Classification Matrix

Classification taxonomy:
- **Directly equivalent**: Identical mathematical semantics and algorithmic role.
- **Conceptually similar but mathematically different**: Serves an analogous role in the mining pipeline, but differs in mathematical definition, scope, or structural guarantees.
- **Available in one implementation only**: Present and operational in only one native implementation.
- **Not implemented**: Absent in both native implementations.
- **Not applicable**: Inherently inapplicable due to the paradigm of the implementation.

| Dimension | Pattern-miner-mm2 (Native) | Native WARMR (`--compat none`) | Classification |
|---|---|---|---|
| **Mining approach** | Data-driven frequent valuation + shallow abstraction + connected triplet conjunction expansion + optional information-theoretic surprisingness (`isurp`, `isurp-old`, `jsd`) | Inductive Logic Programming (ILP) / Datalog level-wise relational frequent-query discovery constrained by declarative language bias (`modeh`, `modeb`, `determination`) | **Conceptually similar but mathematically different** |
| **Candidate generation** | Two-phase: (1) `candidate-patterns.metta` + `iterative-miner.metta` extract constants/nested structures via `valuation` + `shallow-abstraction` + `pruned-specialization`; (2) `conjunction-expansion-triplet.metta` joins frequent base triplets over existing, fresh (`max+1`), or constant slots | Mode-directed refinement operator $\rho(Q)$ (`warmr.metta`, `search-loop.metta`): Level 1 instantiates `modeb`; Levels 2–8 extend along templated chains `(var 0)->...->(var k)` or ordered `(# attribute)` branches | **Conceptually similar but mathematically different** |
| **Search strategy** | Level-by-level expansion driven by `ce-support-cycle` and `ce-pending` queue (`size 1 -> MAX-SIZE`), preceded by recursive `iterative-miner` depth expansion on nested terms | Breadth-First Search (BFS) across query lengths $L = 1 \dots \text{MAX\_LENGTH}$ with explicit stage priorities (`warmr 215..675`) | **Conceptually similar but mathematically different** |
| **Pattern representation** | Indexed conjunction list `((Pred arg1 arg2) ...)` using `(var k)` markers; full `pattern-miner.metta` also emits display `(, ...)` with `$a, $b, ...`; supports nested expressions in `iterative-miner` | Query record `(warmr_pattern (id ...) (length L) (body (...)) ...)` with explicit `(const c)` wrappers and `(var k)` indices; supports arities 1–4; flat atoms only | **Conceptually similar but mathematically different** |
| **Pattern expansion** | `ce-schedule-map-fn` pairs any frequent conjunction $C$ of size $s < \text{MAX-SIZE}$ with any frequent base $B$ sharing at least one `(var i)` (covers fan-out, fan-in, chains, cycles, self-joins, and multi-predicate constant joins) | $\rho(Q) = Q \wedge L$ restricted to: (a) directed binary chains `(var k-1) -> (var k)` (`L2..L8`), (b) ordered `(# attribute)` conjunctions (`L2..L5`), (c) ordered unary predicates (`L2..L3`), (d) ternary/4-ary chains (`L2`) | **Conceptually similar but mathematically different** |
| **Support calculation** | **Homomorphic valuation count** via MORK `count-fast`: $\text{supp}_{\text{PM}}(C) = |\{\theta : \text{Vars}(C) \to \mathcal{E} \mid \forall A \in C, \theta(A) \in \mathcal{D}\}|$ | **Key-projected distinct-entity count** via `(key_witness $qid $k)`: $\text{supp}_{\text{WARMR}}(Q) = |\{k \in \mathcal{K} \mid \exists \theta : \theta(X_0) = k \land \mathcal{D} \cup \mathcal{B} \models \theta(Q)\}|$ | **Conceptually similar but mathematically different** |
| **Pruning** | 1. Anti-monotonic prefix pruning in `pruned-specialization-combinations-fn`<br>2. `MIN-SUPPORT` check (`support-at-least`)<br>3. `not_subsumed` in `iterative-miner`<br>4. Size-3 redundant abstract-clause rejection (`ce-drop-abstract-*`) | 1. Anti-monotonic `prune_branch` via `gte_i64(cnt, MIN_SUPPORT)` (`pruning.metta`)<br>2. Ordered constant/unary symmetry breaking (`attr_lt`, `unary_lt`)<br>3. Level-2 tautological duplicate literal pruning (`prune_tautological_l2`) | **Conceptually similar but mathematically different** |
| **Search-space management** | Priority-scheduled AtomSpace rewrite rules (`freq f000..f999`, `surp s000..s999`), global `(support-cache $cand $supp)` in `cached` mode; `DEF` splitting to stay under MORK's 64-var limit | Staged integer priorities (`warmr 100..700`), explicit `candidate_pool`, run-scoped `SUPPORT_CACHE` (`CACHE_RUN_ID`), immediate `key_witness` retraction at stage 340/430/530 | **Conceptually similar but mathematically different** |
| **Duplicate handling** | `canonicalize-indexed-conjunction` (`utils.metta`) calls `sort-atom` **before** `indices_to_vars` -> `vars_to_indices`, leaving alpha-isomorphic variable renumberings as distinct raw outputs; `ce-build-candidate-fn` checks `new_size > old_size` | `canonicalize.metta` calls `sort-atom`, eliminates identical pairs, and alpha-normalizes; additionally, `search-loop.metta` enforces `attr_lt` / `unary_lt` strict total orders to prevent duplicate generation | **Conceptually similar but mathematically different** |
| **Interestingness** | Three scoring modes in `src/surp/`: `isurp` (modular ISurp), `isurp-old` (legacy ISurp), and `jsd` (Beta-CDF Jensen-Shannon Distance) | Rational `relative_support = count / total_positive_keys` only; no surprisingness or Phase 2 rule confidence implemented | **Available in one implementation only** (Pattern-miner-mm2) |
| **ISurp** | Implemented in `src/surp/isurp/isurp.metta` (modular, $\text{DB-SIZE}^k$ + `eq-prob`) and `src/surp/isurp-old.metta` (legacy, $\binom{\text{DB-SIZE}}{k}$ without `eq-prob`) | **Not implemented** in native WARMR (only exists in opt-in `--compat mm2` port) | **Available in one implementation only** (Pattern-miner-mm2) |
| **JSD** | Implemented in `src/surp/jsd/` + `src/surp/truth-values/` (10-bin Beta-CDF Jensen-Shannon Distance between `EMPTV` and Beta-averaged `STV`) | **Not implemented** in native WARMR (only exists in opt-in `--compat mm2` port) | **Available in one implementation only** (Pattern-miner-mm2) |
| **Output representation** | Standalone `conjunction-expansion-triplet.metta`: `(expanded-conjunct $size $indexed-cand $support)` at `size == MAX-SIZE` only.<br>Full `pattern-miner.metta`: `(frequent-pattern $pat $supp)` or `(frequent-with-surprisingness $id $pat $supp $score)` at `MAX-SIZE` only | `(warmr_pattern (id ...) (length L) (body ...) (absolute_support C) (relative_support C N) (classification frequent) (dataset D) (min_support S))` emitted cumulatively for all $1 \le L \le \text{MAX\_LENGTH}$ | **Conceptually similar but mathematically different** |

---

## 2. Mathematical Formulations

### 2.1 Support Definitions

Let $\mathcal{D}$ be the extensional database of ground facts, $\mathcal{B}$ optional intensional Datalog rules, and $\mathcal{K} = \{k \mid \text{positive\_example}(k) \in \mathcal{D}\}$ the key domain with $N = |\mathcal{K}|$.

**Pattern-miner-mm2 (Homomorphic Valuation Support):**
For a conjunction $C = \{A_1, \dots, A_k\}$ with variables $V(C) = \{v_0, \dots, v_{m-1}\}$:
$$\text{supp}_{\text{PM}}(C) = \left|\left\{ \theta : V(C) \to \text{Terms}(\mathcal{D}) \;\middle|\; \forall i \in \{1,\dots,k\},\; \theta(A_i) \in \mathcal{D} \right\}\right|$$
Note that $\text{supp}_{\text{PM}}(C)$ can **exceed** $|\mathcal{D}|$ when variables fan out (e.g., `(Inheritance $a $b) ∧ (Inheritance $c $b) ∧ (Inheritance $d $b)` yields $10,859$ valuations on a $59$-fact database!). Moreover, $\text{supp}_{\text{PM}}$ is **not necessarily anti-monotonic** when an unbound variable $v_{\text{new}}$ introduces multiple matches per existing assignment (adding a new branch `(Parent $x $z)` to `(Parent $x $y)` can *increase* total valuations from $5$ to $7$!).

**Native WARMR (Key-Projected Existential Support):**
For a query $Q(X_0) = \text{positive\_example}(X_0) \leftarrow A_1 \wedge \dots \wedge A_k$ where $X_0 \equiv (\text{var } 0)$:
$$\text{supp}_{\text{WARMR}}(Q) = \left|\left\{ k \in \mathcal{K} \;\middle|\; \mathcal{D} \cup \mathcal{B} \models \exists \vec{Y}\; (A_1 \wedge \dots \wedge A_k)[X_0 := k] \right\}\right|$$
$$\text{rel\_supp}_{\text{WARMR}}(Q) = \frac{\text{supp}_{\text{WARMR}}(Q)}{N}$$
WARMR support is strictly bounded by $0 \le \text{supp}_{\text{WARMR}}(Q) \le N$ and strictly **anti-monotonic**:
$$\text{supp}_{\text{WARMR}}(Q \wedge L) \le \text{supp}_{\text{WARMR}}(Q)$$

### 2.2 Canonicalization Difference

**Pattern-miner-mm2 (`utils.metta`):**
$$\text{canon}_{\text{PM}}(C) = \text{vars\_to\_indices}\!\big(\text{indices\_to\_vars}(\text{sort-atom}(C))\big)$$
Because `sort-atom` compares raw variable indices `(var i)` **before** alpha-renaming, two isomorphic patterns such as `((P (var 0) (var 1)) (P (var 2) (var 0)))` and `((P (var 0) (var 2)) (P (var 1) (var 0)))` stay in different sorted positions and produce distinct canonical strings after re-indexing.

**Benchmark Independent Equivalence (`scripts/validate_patterns.py`):**
$$\text{canon}_{\text{true}}(C) = \min_{\pi \in S_k} \text{alpha\_norm}\!\big(\pi(\text{strip\_const}(C))\big)$$
This computes the true minimum over all $k!$ literal permutations (for $k \le 7$), collapsing all isomorphic variable renumberings.

### 2.3 ISurp (Legacy `isurp-old` vs. Modular `isurp`) in Pattern-miner-mm2

Let pattern $C$ have $k$ conjuncts and database size parameter $D = \text{DB-SIZE}$. Let $\mathcal{P}(C)$ be the set of non-trivial set partitions of the $k$ conjuncts ($|\mathcal{P}(C)| = B_k - 1$, where $B_k$ is the $k$-th Bell number: $0, 1, 4, 14$ for $k=1,2,3,4$).

**Legacy `isurp-old` (`src/surp/isurp-old.metta`):**
1. Universe count (without replacement): $U_{\text{old}} = \binom{D}{k} = \frac{D^{\underline{k}}}{k!}$.
2. Empirical probability: $p_{\text{emp}}^{\text{old}}(C) = \frac{\text{supp}_{\text{PM}}(C)}{U_{\text{old}}}$.
3. Partition product (without joint-variable correction; divides every block's support by the *full-pattern* $U_{\text{old}}$):
   $$e_{\text{old}}(\pi) = \prod_{B \in \pi} \frac{\text{supp}_{\text{PM}}(B)}{U_{\text{old}}}$$
4. Interval $[e_{\min}, e_{\max}] = [\min_{\pi \in \mathcal{P}(C)} e_{\text{old}}(\pi),\; \max_{\pi \in \mathcal{P}(C)} e_{\text{old}}(\pi)]$, distance $d = \max(e_{\min} - p_{\text{emp}}, p_{\text{emp}} - e_{\max}, 0)$, and if `NORMALIZATION = TRUE`:
   $$\text{ISurp}_{\text{old}}(C) = \min\!\left(\frac{d}{\max(e_{\max}, p_{\text{emp}})}, 1.0\right)$$

**Modular `isurp` (`src/surp/isurp/isurp.metta` + `components/`):**
1. Block universe count (with replacement): $U(B) = D^{|B|}$, so $p_{\text{emp}}(C) = \frac{\text{supp}_{\text{PM}}(C)}{D^k}$.
2. Independent block probability product:
   $$p_{\text{wout}}(\pi) = \prod_{B \in \pi} \frac{\text{supp}_{\text{PM}}(B)}{D^{|B|}}$$
3. Joint-variable equality correction (`eq-prob.metta`): For each variable $v$ appearing in $b(v) \ge 2$ distinct blocks of $\pi$, the equality-constraint probability factor is $D^{-(b(v)-1)}$:
   $$p_{\text{eq}}(\pi) = D^{-\sum_{v \in J(\pi)} (b(v) - 1)}$$
   Note: `abstractness-sort.metta` computes an abstractness ranking for future exact value-count denominators, while the active executable path uses the $D^{-(b(v)-1)}$ factor (`eq-prob.metta` lines 206–218).
4. Joint-independent estimate: $e(\pi) = p_{\text{wout}}(\pi) \cdot p_{\text{eq}}(\pi)$.
5. Interval $[e_{\min}, e_{\max}]$, distance $d = \max(e_{\min} - p_{\text{emp}}, p_{\text{emp}} - e_{\max}, 0)$, and:
   $$\text{ISurp}(C) = \begin{cases} \min\!\left(\frac{d}{\max(e_{\max}, p_{\text{emp}})}, 1.0\right) & \text{if NORMALIZATION = TRUE} \\ \min(d, 1.0) & \text{if NORMALIZATION = FALSE} \end{cases}$$

### 2.4 Beta-CDF JSD (`src/surp/jsd/` + `src/surp/truth-values/`)

1. **Empirical Truth Value (`EMPTV`):**
   $$s_{\text{emp}} = \frac{\text{supp}_{\text{PM}}(C)}{D^k}, \qquad c_{\text{emp}} = 0.1 \cdot \frac{D^k}{D^k + 800.0}$$
2. **Estimated Truth Value (`STV`):** For each partition $\pi \in \mathcal{P}(C)$, convert each block's `EMPTV` to $\text{Beta}(\alpha, \beta)$ via $n = 800 \cdot \frac{\min(c, 0.9999998)}{1 - \min(c, 0.9999998)}$, $\alpha = 1 + s n$, $\beta = 1 + (1 - s) n$; average means and relative variances across blocks (`avrg-tv`), reconstruct mode $s_{\text{pro}}$ and confidence $c_{\text{pro}}$, multiply strength by $p_{\text{eq}}(\pi)$ and confidence by $0.1$ (`ji-tv-est`), then average across all $\pi \in \mathcal{P}(C)$ (`do-ji-tv-est`) to obtain $\text{STV}(s_{\text{est}}, c_{\text{est}})$.
3. **Jensen-Shannon Distance (`jsd`):** Sample the Beta CDF at $B = 10$ points $x_i = i / 10$ ($i=1\dots 10$), form discrete bin probabilities $\Delta F_i = F(x_i) - F(x_{i-1})$ for $L = \text{EMPTV}$ and $R = \text{STV}$, midpoint $M_i = (L_i + R_i)/2$, compute $\text{KLD}(P \parallel M) = \sum_{i : \Delta P_i > 10^{-32},\, \Delta M_i > 10^{-32}} \Delta P_i \log_2 \frac{\Delta P_i}{\Delta M_i}$, and return the **Jensen-Shannon Distance**:
   $$\text{JSD}_{\text{dist}}(L, R) = \sqrt{\frac{\text{KLD}(L \parallel M) + \text{KLD}(R \parallel M)}{2}}$$

---

## 3. Pseudocode Comparison

### Pattern-miner-mm2 (`pattern-miner.metta`)
```text
Input: Database D, root_pattern R, MIN_SUPPORT, MAX_SIZE, DB_SIZE, SUPPORT_MODE, SURP_MODE
1. Materialize (FACT R) for matching facts in D.
2. Run iterative-miner(R):
   a. Valuation + shallow abstraction + pruned prefix specialization -> 1-clause candidates C_1 with supp >= MIN_SUPPORT.
   b. Recursively specialize nested-expression candidates (not_subsumed).
3. Register all C_1 as ce-base and size-1 ce-pending.
4. While queue has frequent conjunction C of size s < MAX_SIZE:
   a. Pair C with every base B in ce-base via connected variable/constant mappings.
   b. Union B into C, canonicalize (sort-atom -> alpha-norm), check size > s and size <= MAX_SIZE.
   c. Reject size-3 redundant abstract variable-only clauses (ce-drop-abstract-*).
   d. Count homomorphic valuations via support-gate (cached/uncached count-fast).
   e. If supp >= MIN_SUPPORT: queue for expansion if s+1 < MAX_SIZE, else emit expanded-conjunct.
5. If SURP_MODE != none:
   Score each emitted MAX-SIZE conjunction with isurp, isurp-old, or jsd -> frequent-with-surprisingness.
```

### Native WARMR (`warmr.metta` + `search-loop.metta`)
```text
Input: Database D, positive keys K, language bias L (modeh/modeb/determination/type_constant), MIN_SUPPORT, MAX_LENGTH
1. Compile bias declarations and synthesize strict attr_lt / unary_lt total orders.
2. Count N = |K|; initialize Q0 = () at level 0.
3. Level 1: Generate rho(Q0) from modeb declarations; evaluate distinct key_witness count; prune supp < MIN_SUPPORT.
4. For level L = 2 .. MAX_LENGTH:
   a. Expand frequent level-(L-1) candidates using templated chain rules (L2..L8) or ordered (# attribute) rules (L2..L5).
   b. Deduplicate/canonicalize (sort-atom + pair dedup + alpha-norm).
   c. Join against D and positive_example(k); count distinct k in key_witness; retract witnesses.
   d. Mark supp >= MIN_SUPPORT as candidate_frequent; mark supp < MIN_SUPPORT as prune_branch.
5. Emit (warmr_pattern ...) for EVERY frequent pattern across all levels 1 .. MAX_LENGTH.
```

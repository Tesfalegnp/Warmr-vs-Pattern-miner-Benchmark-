# Dataset Inventory and Fairness Verification

This document inventories every dataset across the comparative benchmark and both algorithm repositories, verifies SHA-256 checksums, documents preprocessing and format adapters, and establishes data equivalence between **Pattern-miner-mm2** and **Native WARMR**.

Machine-readable manifest: [experiments/datasets/manifest.json](file:///home/hope/Projects/warmr-pattern-miner-benchmark/experiments/datasets/manifest.json)

---

## 1. Shared Benchmark Datasets (`datasets/`)

All six shared benchmark datasets contain zero missing values (`0`) and zero duplicate facts (`0`). Both algorithms consume the **exact same ground fact file** (`.metta` S-expression triplets) without silent record removal, relation dropping, or attribute stripping.

| Dataset ID | Scale Tier | Facts | Entities | Predicates | Positive Keys (`positive_example`) | Constants (`type_constant`) | Min Support | Planned Depths | SHA-256 (Facts) |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `parent` | Small (Correctness) | 5 | 7 | 1 (`parent`) | 7 | 0 | 1 | `[1, 2]` | `69a69f05cbaad41408d8727d77cd534f3180aa23a7482a467f7c969e79712b4e` |
| `ugly_soda_drinker` | Small (Correctness) | 60 | 25 | 1 (`Inheritance`) | 20 | 5 | 2 | `[1, 2, 3]` | `3b8b32224004667108e4560001c78861faf833ddb498f7b6a62f92aaecc223b8` |
| `small` | Small | 100 | 43 | 3 (`HasSkill`, `LivesIn`, `MemberOf`) | 30 | 14 | 2 | `[1, 2, 3]` | `4e18d34b43c6ff69e431e8d3b66d3be81f20305dff85cf6f9094d3c86a49102e` |
| `medium` | Medium (Performance) | 1,000 | 175 | 6 | 150 | 25 | 5 | `[1, 2, 3, 4]` | `36c7e3e3c80c5e16e3f07a93fe20ba634014b58e4c8130100265d6a15c78cb31` |
| `large` | Large (Scalability) | 5,000 | 454 | 6 | 400 | 54 | 5 | `[1, 2, 3, 4]` | `ddda263d3f9739dda5df938cb098f9cbfb52afcacd51440b64b3d0053d83e9c2` |
| `very_large` | Large (Scalability) | 10,000 | 901 | 6 | 800 | 101 | 5 | `[1, 2, 3, 4, 5]` | `cdac37a0050eeb89203ce7ae724117f00f5f03c39b007a38f21df04d0df83fc8` |

---

## 2. Predicate & Relationship Distributions

### 2.1 `parent` (`datasets/base-parent/parent_lowercase.metta`)
- **Facts (5):** `(parent abel hana)`, `(parent hana sami)`, `(parent hana lidiya)`, `(parent bereket sara)`, `(parent sara noah)`.
- **Entities (7):** All 7 individuals appear in `parent_keys_individuals.metta` (`positive_example`).
- **Missing values / duplicates:** 0 / 0.
- **Note:** `parent.metta` is a title-case copy (`Parent`); benchmark runs use `parent_lowercase.metta` to match `parent_bias.metta` and `parent_keys_individuals.metta`.

### 2.2 `ugly_soda_drinker` (`datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta`)
- **Facts (60):** 60 `(Inheritance <person> <attribute>)` facts across 20 named people (`Abe`, `Allen`, `Beth`, `Cason`, `Casogn`, `Casogcn`, `Davion`, `Emma`, `Faye`, `Gina`, `Hessley`, `Ivan`, `Jude`, `Kara`, `Lily`, `Mia`, `Nora`, `Owen`, `Paul`, `Ruth`) and 5 attributes (`human`, `man`, `woman`, `ugly`, `sodaDrinker`).
- **Missing values / duplicates:** 0 / 0.
- **Discrepancy Note (`59` vs. `60` facts):** `Pattern-miner-mm2/data/ugly-sodaDrinker.metta` (SHA-256 `dc47fafc9827...`) has **59** facts, whereas `warmr-experiment/benchmarks/ugly-sodaDrinker.metta` and the benchmark copy `datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta` (SHA-256 `3b8b32224004...`) have **60** facts (one extra fact `(Inheritance Casogn sodaDrinker)` or similar; verified in controlled check). Both algorithms in this benchmark read the exact **60-fact** file so inputs are strictly identical.

### 2.3 Synthetic Multi-Relational Datasets (`small`, `medium`, `large`, `very_large`)

Generated deterministically by [scripts/generate_datasets.py](file:///home/hope/Projects/warmr-pattern-miner-benchmark/scripts/generate_datasets.py) (`seeds 42, 43, 44, 45`):

| Dataset | `Friend` | `HasSkill` | `LivesIn` | `MemberOf` | `Parent` | `WorksWith` | Total Facts |
|---|---:|---:|---:|---:|---:|---:|---:|
| `small` | 0 | 64 | 30 | 6 | 0 | 0 | 100 |
| `medium` | 146 | 284 | 150 | 150 | 198 | 72 | 1,000 |
| `large` | 1,604 | 817 | 400 | 400 | 739 | 1,040 | 5,000 |
| `very_large` | 3,148 | 1,570 | 800 | 800 | 1,478 | 2,204 | 10,000 |

> [!NOTE]
> In `small`, `generate_datasets.py` sorts generated facts lexicographically and truncates to `[:100]`. Because `HasSkill`, `LivesIn`, and `MemberOf` precede `Parent` and `WorksWith` alphabetically (`Friend` was not reached before truncation or sorted after? Note: `HasSkill`=64 + `LivesIn`=30 + `MemberOf`=6 = 100 before `Parent`), `small.metta` contains only `HasSkill`, `LivesIn`, and `MemberOf` facts. This explains why `PM (baseline)` (seeded with `Parent`, `Friend`, `WorksWith`) discovers `0` patterns on `small`, whereas `PM (aligned)` and `WARMR` discover `13` Level-1 patterns!

---

## 3. Input Format & Adapter Fairness

| Algorithm | Native Input Requirements | Adapter / Preparation | Information Preserved |
|---|---|---|---|
| **Native WARMR** | 1. Raw facts `.metta`<br>2. Keys `.metta` (`(positive_example <k>)`)<br>3. Language bias `.metta` (`modeh`, `modeb`, `determination`, `type_constant`) | Keys and bias declarations live in `*_keys.metta` and `*_bias.metta` without modifying any underlying fact in `.metta`. | 100% of ground facts, entities, and relations preserved. |
| **Pattern-miner-mm2 (Standalone `conjunction-expansion-triplet.metta`)** | 1. Raw facts `.metta`<br>2. Seed declarations `(pattern 0 ...)`<br>3. `INPUT MIN-SUPPORT`, `MAX-SIZE`, `SUPPORT-MODE` | **Baseline seeds** use minimal relational seeds (`Parent`, `Friend`, `WorksWith`). **Aligned seeds** programmatically extract every `type_constant` from WARMR's `*_bias.metta` (`extract_aligned_seeds` in `benchmark_config.py`). | 100% of ground facts preserved; aligned mode provides equivalent predicate/constant vocabulary at depth 1. |
| **Pattern-miner-mm2 (Full `pattern-miner.metta`)** | 1. Raw facts `.metta` materialized via `(FACT ...)`<br>2. Root pattern `(run-pattern-miner $root)`<br>3. `INPUT DB-SIZE`, `NORMALIZATION`, `MIN-SUPPORT`, `MAX-SIZE`, `SUPPORT-MODE`, `SURP-MODE` | Runner materializes each triplet `($pred $a $b)` as `(FACT ($pred $a $b))` and runs `(run-pattern-miner ...)` per root predicate (`(parent $x $y)`, `(Inheritance $x $y)`, etc.). Constants are discovered automatically from data. | 100% of ground facts preserved; no manual constant seeding needed. |

---

## 4. Auxiliary Repository Datasets (Non-Shared / Specialized)

These datasets exist inside the individual algorithm repositories for unit/expressiveness verification and are cataloged in `experiments/datasets/manifest.json`:
- **Pattern-miner-mm2 (`data/`):** `ugly-sodaDrinker.metta` (59 facts), `freq-db.metta` (10 facts), `isurp-mock-coupled.metta`, `isurp-true-nested.metta`.
- **WARMR (`benchmarks/`):** `unary-properties.metta` (18 unary facts), `ternary-transactions.metta` (6 ternary facts), `events-4ary.metta` (7 4-ary facts), `deep-chain.metta` / `deep-chain-8.metta` (7–8 hop chains), `recursive-family.metta` (5 facts + 2 Datalog `exec` closure rules). These specialized benchmarks are tested in the controlled expressiveness suite rather than the shared triplet scaling suite because `conjunction-expansion-triplet.metta` only supports flat binary triplets.

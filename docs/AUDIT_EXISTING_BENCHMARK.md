# Phase 1 Audit of the Existing WARMR vs Pattern-miner-mm2 Benchmark

**Audit Date:** 2026-12-08  
**Audited Repository:** `/home/hope/Projects/warmr-pattern-miner-benchmark` (HEAD `647e314`)  
**Algorithm Repositories Verified:**
- **WARMR:** `/home/hope/Projects/warmr-experiment` (branch `main`, commit `2a599631897c75ff5ec6d9b7a503b2b17feff9f3`)
- **Pattern-miner-mm2:** `/home/hope/Projects/Pattern-miner-mm2` (branch `main`, commit `153afdae240d5235cdd045112f5d04b4bfb397a0`)
- **MORK Binary:** `/home/hope/.local/bin/mork` -> `/home/hope/Projects/MORK/target/release/mork` (SHA-256 `e33e50905266185a5dedf24a4f1ced5770894c4ad95e58c7d5cee50828e0d3a0`)

---

## 1. Existing Directory Structure & Artifacts

- `datasets/`: Contains 6 datasets (`base-parent`, `ugly-sodaDrinker`, `small`, `medium`, `large`, `very_large`) plus `manifest.json` with SHA-256 checksums.
- `scripts/`: Contains `benchmark_config.py`, `run_benchmark_suite.py`, `validate_patterns.py`, `analyze_and_report.py`, `generate_benchmark_plots.py`, `generate_docs.py`, `run_controlled_and_expressiveness.py`, `generate_datasets.py`, and `md_to_pdf.py`.
- `results/`:
  - `benchmark-summary.csv`, `benchmark-summary.json`, `representation_tests.txt` (from an older Nov 28–30 study).
  - `unified-benchmark/` (from Dec 7, 8 repetitions, 60 s timeout, depths 1–4 across all 6 datasets).
  - `plots/` (9 PNG charts from the Dec 7 run).
- `report/`: Contains obsolete `experimental-comparison-report.md` and `.pdf` from Nov 28–30 (`commit 0ff982d` / `3d97dc4`).
- `docs/`: Contains `BENCHMARK_REPORT.md` generated from the Dec 7 8-rep 60 s run.

---

## 2. Findings on the 13 Audit Questions

1. **Does every dataset currently run through both algorithms?**
   - In `results/unified-benchmark/`, all 6 datasets were run through both WARMR and Pattern-miner-mm2 (standalone `conjunction-expansion-triplet.metta`).
   - However, the older `results/benchmark-summary.csv` and `report/` covered only a subset of datasets/depths from earlier algorithm commits.

2. **Does every algorithm run at the required depth for every dataset?**
   - **Gap:** The existing runner uses a uniform `DEPTHS = [1, 2, 3, 4]` for all datasets.
   - It **omits `Very Large` depth 5**, which is required (`1, 2, 3, 4, 5`).
   - It also runs depths beyond the newly specified matrix on `Parent` (ran 3, 4; required `1, 2`), `Ugly-sodaDrinker` (ran 4; required `1, 2, 3`), and `Small` (ran 4; required `1, 2, 3`).

3. **Is the maximum-depth interpretation consistent?**
   - Both algorithms treat the depth parameter (`--max-length` in WARMR, `INPUT MAX-SIZE` in Pattern-miner-mm2) as the maximum number of literals (atoms) in a conjunction.
   - WARMR `src/search-loop.metta` implements levels 1 through 8 (including Level 5 via `ref_l4_to_l5_chain` and `ref_l4_to_l5_ordered`).
   - Pattern-miner-mm2 `conjunction-expansion-triplet.metta` accepts any integer `MAX-SIZE >= 1`.

4. **Are exact-depth and cumulative pattern counts distinguished?**
   - Yes, in `analyze_and_report.py` and `comparison_summary.csv` (`exact_depth` vs `cumulative`).
   - However, in `summary.csv` (`unique_canonical_count`), WARMR's number is cumulative (`1..d`) while Pattern-miner-mm2's number is exact (`size == d`). Explicit separate columns (`exact_depth_unique_count` and `cumulative_unique_count`) are needed in the per-configuration summary so the two semantics are never conflated.

5. **Does WARMR emit patterns from all levels up to the requested maximum depth?**
   - **Verified in `warmr-experiment/src/output.metta`:** `emit_warmr_pattern` matches all `(candidate_frequent $cid $count)` facts across all levels `1..MAX_LENGTH` in a single run.

6. **Does Pattern-miner-mm2 return exact-depth patterns or cumulative patterns?**
   - **Verified in `Pattern-miner-mm2/src/freq/components/conjunction-expansion-triplet.metta` (lines 143–145):** `ce-save-pass-fn` schedules `publish-final-conjunct` guarded by `(INPUT MAX-SIZE $size)`, emitting `(expanded-conjunct $size $candidate $support)` **only at `size == MAX-SIZE`**. Intermediate candidates at sizes `1..MAX-SIZE` remain in `(support-cache ...)`.

7. **Are both algorithms using the same underlying dataset?**
   - Yes, both consume the exact same `.metta` fact file per dataset:
     - `Base Parent`: `datasets/base-parent/parent_lowercase.metta` (5 facts, 100 B; lowercase form matching `parent_bias.metta` and `parent_keys_individuals.metta` with 7 keys; `parent.metta` is the title-case source variant with identical 5 facts).
     - `Ugly-sodaDrinker`: `datasets/ugly-sodaDrinker/ugly-sodaDrinker.metta` (60 facts, 1,603 B; 20 keys).
     - `Small`: `datasets/small/small.metta` (100 facts, 2,948 B; 30 keys; generated via `generate_datasets.py` and truncated lexicographically to 100 facts, containing only `HasSkill`, `LivesIn`, `MemberOf`).
     - `Medium`: `datasets/medium/medium.metta` (1,000 facts, 31,046 B; 150 keys).
     - `Large`: `datasets/large/large.metta` (5,000 facts, 162,078 B; 400 keys).
     - `Very Large`: `datasets/very_large/very_large.metta` (10,000 facts, 324,599 B; 800 keys).

8. **Are support semantics equivalent or different?**
   - **Different (verified in source):**
     - **WARMR (`support-calc.metta`, `warmr.metta`, `search-loop.metta`):** Emits `(key_witness $qid $k)` joined with `(positive_example $k)` and deduplicates witnesses per key in AtomSpace before counting, measuring **distinct matching `positive_example` keys**.
     - **Pattern-miner-mm2 (`utils.metta`):** Uses `count-fast` over `(, <conjunction>)`, counting **all complete homomorphic variable assignments** satisfying the conjunction.

9. **Are baseline and aligned configurations properly distinguished?**
   - Yes in `benchmark_config.py`:
     - WARMR runs once per `(dataset, depth)` under its native declarative `*_bias.metta`.
     - Pattern-miner-mm2 runs in `baseline` mode (minimal/relational seeds) on all 6 datasets, and in `aligned` mode (all relational + `type_constant` seeds extracted from WARMR's `*_bias.metta`) on `Small`, `Medium`, `Large`, and `Very Large`.
     - On `Base Parent` and `Ugly-sodaDrinker`, PM's baseline seeds already equal WARMR's full bias, so aligned runs are genuinely redundant (`Not applicable`).

10. **Are pattern outputs canonicalized correctly?**
    - `scripts/validate_patterns.py` strips WARMR `(const c)` wrappers, enumerates all `k!` atom permutations (`k <= 7`, exact for all depths 1–5), and applies left-to-right alpha-renaming `(var 0), (var 1), ...`, choosing the lexicographically minimum tuple. This reliably handles variable renaming and literal ordering without conflating distinct predicates or constant bindings.

11. **Are all current measurements traceable to individual runs?**
    - The Dec 7 `unified-benchmark/` run recorded individual `rep_1.json..rep_8.json` files, **except**:
      - It used **8 repetitions** and a **60 s timeout**, whereas the new specification mandates **5 independent repetitions** and a **180 s per-run timeout**.
      - It aborted after `rep_1` on timeout (`executed_reps = 1`).
      - **Critical runner bug:** `run_benchmark_suite.py` used `subprocess.run(..., timeout=timeout_s)` without a dedicated process group (`start_new_session=True` + `os.killpg`), meaning on timeout Python only killed `/usr/bin/time` and could leave child `run-warmr.sh` / `mork` processes running in the background.
      - Per-run working directory / temp isolation was not enforced for each repetition, and `stdout`/`raw_patterns`/`canonical_patterns` were not stored in the hierarchical `raw_runs/<dataset>/<algorithm>/.../depth_<d>/run_<k>/` layout.

12. **Are existing result files complete, duplicated, or outdated?**
    - Outdated / superseded: `results/benchmark-summary.csv`, `results/benchmark-summary.json`, `results/representation_tests.txt`, `report/` (Nov 2026), and `results/unified-benchmark/` + `results/plots/` (Dec 7, 8-rep 60 s d=1–4).
    - These must be safely archived under `results/archive/` and replaced cleanly by `results/final_benchmark/`.

13. **Incorrect assumptions or gaps affecting the new benchmark**
    - **Process-group timeout cleanup:** Must kill the entire process group on 180 s timeout to prevent orphan `mork` processes from corrupting subsequent repetitions.
    - **Missing depth 5 on `Very Large`:** Must add per-dataset depth schedules so `Very Large` runs depths `1..5` while smaller datasets run their exact required depths.
    - **Repetition & statistics completeness:** Must run 5 independent repetitions (`run_1`..`run_5`), compute mean, median, min, max, range, and standard deviation strictly from completed runs, and explicitly handle any partial completions (`k/5`) or full timeouts (`0/5`).
    - **Required result directory layout & charts:** Must adopt the clean `results/final_benchmark/` hierarchy and generate all required tables and charts (including mean + observed range plots, scalability plots, and dataset coverage/completion plots).

14. **Which datasets and configurations have previously failed, timed out, or crashed?**
    - Under the initial `60 s` limit (`results/archive/unified_benchmark_8rep_60s/`), **12 configurations** timed out (`Medium` PM baseline/aligned d=4; `Large` PM baseline/aligned d=3..4 & WARMR d=4; `Very Large` PM baseline/aligned d=3..4 & WARMR d=4).
    - Under the subsequent `180 s` limit (`results/final_benchmark/` prior pass), `Large` WARMR d=4 (`56.29 s` mean) and `Very Large` WARMR d=4 (`106.77 s` mean) completed cleanly `5/5`, leaving **13 configurations** terminated at `180 s` (`Medium` PM baseline/aligned d=4; `Large` PM baseline/aligned d=3..4; `Very Large` WARMR d=5 and PM baseline/aligned d=3..5).

15. **What caused those failures, and can the benchmark infrastructure be improved to complete them?**
    - **Cause:** All 13 prior unfinished configurations were terminated solely by the **arbitrary `180 s` fixed timeout** (none crashed or returned a non-zero algorithm error). Furthermore, the prior runner aborted repetitions 2–5 after a single timeout and did not maintain live checkpointing, `execution_logs/`, `partial_runs/`, or memory supervision.
    - **Infrastructure improvement:** Remove the arbitrary short timeout (`timeout = None` / unlimited by default), stream stdout/stderr directly to disk so large outputs do not buffer in Python RAM, poll child process-group RSS and host `MemAvailable`/`SwapFree` continuously into `checkpoints/` and `execution_logs/`, preserve `45` already-completed `5/5` configurations (`225` valid runs), and retry the `13` previously-timed-out configurations under unlimited-timeout supervision until completion or a genuine host memory/resource boundary (`Out of memory` / `Execution error`) is observed.


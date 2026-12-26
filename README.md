# WARMR vs. Pattern-miner-mm2 Comparative Benchmark

![WARMR vs Pattern-miner-mm2 benchmark cover](docs/assets/cover_page.gif)

A complete, scientifically fair, independently executed comparative study of **Pattern-miner-mm2** (`/home/hope/Projects/Pattern-miner-mm2`) and **Native WARMR** (`/home/hope/Projects/warmr-experiment`, `--compat none`) on the MORK/MM2 rule kernel across **6 shared datasets** (`5` to `10,000` facts), **5 independent repetitions** per configuration, **3 experimental tracks** (standalone triplet miner, full end-to-end `pattern-miner.metta` with `ISurp`/`ISurp-old`/`JSD`, and level-by-level candidate/partition probes), statistical hypothesis testing, and 21 publication-quality PNG + SVG visualizations.

> **Final Research Report (20 Sections):** [report/final_research_report.md](report/final_research_report.md)  
> **Prior Track A Technical Report:** [docs/BENCHMARK_REPORT.md](docs/BENCHMARK_REPORT.md)  
> **WARMR-to-PM Adoption Roadmap:** [docs/ADOPT_WARMR_IDEAS_IN_PATTERN_MINER.md](docs/ADOPT_WARMR_IDEAS_IN_PATTERN_MINER.md)

---

## Documentation Map

- **Research & Architecture**
  - [docs/research/repository_architecture.md](docs/research/repository_architecture.md) — Architecture diagrams, entry points, and capabilities of all 3 repositories
  - [docs/research/algorithmic_differences.md](docs/research/algorithmic_differences.md) — 13-dimension classification matrix, mathematical definitions (`ISurp`, `JSD`, support, canonicalization), and pseudocode
  - [docs/research/methodology.md](docs/research/methodology.md) — Independent execution, isolation, normalization, and statistical test methodology
- **Experiments & Reproducibility**
  - [docs/experiments/dataset_inventory.md](docs/experiments/dataset_inventory.md) & [experiments/datasets/manifest.json](experiments/datasets/manifest.json) — SHA-256 checksums, entity/relation distributions, and format adapters
  - [docs/experiments/execution_guide.md](docs/experiments/execution_guide.md) — CLI and reproduction commands
  - [docs/experiments/metrics_definition.md](docs/experiments/metrics_definition.md) — Exact definitions of discovery, performance, search-space, quality, and statistical metrics
  - [docs/experiments/reproducibility.md](docs/experiments/reproducibility.md) — Environment fingerprint and resumable execution
- **Results & Limitations**
  - [docs/results/results_summary.md](docs/results/results_summary.md) — Cross-track synthesis of findings
  - [docs/results/limitations.md](docs/results/limitations.md) — Methodological and implementation threats to validity

---

## Main Findings

- **Depth 1 Performance:** Standalone `conjunction-expansion-triplet.metta` outperformed Native WARMR across all 6 datasets (`1.97x`–`10.23x` faster; Mann-Whitney $p = 0.0079$, Cliff's $\delta = 1.0$ on 5/6 datasets).
- **Deep Relational Scaling (`d >= 2`):** Native WARMR completed `21/21` Track A configurations with flat memory (`7.91–19.85 MiB` RSS) up to `10,000` facts / depth 5 (`17.47 min`), whereas Pattern-miner-mm2 aligned mode expanded connected joins up to `138,834` cached candidates (`30.07 min / 1,389.15 MiB` on `Medium` d=4; `61.50 min / 1,495.58 MiB` on `Very Large` d=3). Six deep PM Track A configurations (`Large` d=4; `Very Large` d=4/5) did not finish.
- **Full Pipeline & Interestingness (Track B, `36/36` configs = `180` runs):** Full `pattern-miner.metta` covered `100%` of WARMR's exact-depth patterns across completed Track B pairs where WARMR found patterns, and natively scored `ISurp`, `ISurp-old`, and `JSD` (`isurp` vs `isurp-old` $\rho = 0.903$, $p = 9.05 \times 10^{-9}$; `jsd` vs `isurp` $\rho \in [-0.449, +0.218]$). Native WARMR has no `ISurp` or `JSD`.
- **Support & Depth Semantics:** WARMR counts distinct `(positive_example $k)` keys (anti-monotonic, cumulative `1..d`); Pattern-miner-mm2 counts homomorphic valuations via `count-fast` (unbounded, exact `size == d`).

---

## Key Figures & Artifacts

| Artifact Category | Location |
|---|---|
| **21 PNG + SVG Visualizations** | [experiments/plots/](experiments/plots/) & [results/figures/](results/figures/) |
| **Normalized Pattern Outputs** | [experiments/normalized_results/](experiments/normalized_results/) (`pattern_miner_patterns.json`, `warmr_patterns.json`, `matched_patterns.json`, `pattern_miner_only_patterns.json`, `warmr_only_patterns.json`, `uncertain_matches.json`) |
| **Metrics & Statistical Tables** | [experiments/metrics/](experiments/metrics/), [experiments/tables/](experiments/tables/), [results/tables/](results/tables/) |
| **Raw Native Runs & Logs** | [results/final_benchmark/raw_runs/](results/final_benchmark/raw_runs/) (Track A), [experiments/raw_results/](experiments/raw_results/) & [experiments/logs/](experiments/logs/) (Track B), [results/raw/](results/raw/) |

---

## Quick Reproduction

```bash
# Run validation, Track B/C native execution, normalization, stats, and all 21 PNG+SVG plots
python3 scripts/run_comparison.py --all --reps 5

# Run automated pytest verification suite
pytest -q
```

## License

Licensed under the MIT License ([LICENSE](LICENSE)).

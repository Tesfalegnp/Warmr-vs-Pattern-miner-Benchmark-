# Execution Guide

## Prerequisites

- **OS:** Linux x86_64
- **Python:** 3.10+ (tested on 3.14.4) with `numpy`, `scipy`, `pandas`, `matplotlib`, `pytest`
- **MORK Binary:** `/home/hope/Projects/MORK/target/release/mork` (or `MORK_BIN=/home/hope/.local/bin/mork`)
- **Repositories:**
  - `/home/hope/Projects/Pattern-miner-mm2`
  - `/home/hope/Projects/warmr-experiment`
  - `/home/hope/Projects/warmr-pattern-miner-benchmark`

## Central Comparison CLI (`scripts/run_comparison.py`)

```bash
# Run full validation, native experiments, normalization, metrics, plots, and report checks
python3 scripts/run_comparison.py --all

# Run only Pattern-miner-mm2 full-pipeline experiments (5 reps)
python3 scripts/run_comparison.py --algorithm pattern-miner --reps 5

# Run only Native WARMR experiments (5 reps)
python3 scripts/run_comparison.py --algorithm warmr --reps 5

# Run normalization, metrics, statistical analysis, and visualizations on existing raw results
python3 scripts/run_comparison.py --analyze

# Verify and summarize final report & deliverables
python3 scripts/run_comparison.py --report
```

## Individual Track Commands

```bash
# Track A (5-rep scaling benchmark: Native WARMR vs PM standalone conjunction-expansion-triplet)
python3 scripts/run_benchmark_suite.py --reps 5 --timeout 0
python3 scripts/analyze_and_report.py

# Track B (5-rep full pattern-miner.metta w/ ISurp/JSD vs Native WARMR) & Track C (level probes)
python3 scripts/run_full_pipeline_experiments.py --reps 5 --only all

# Phase 5-9 normalization, metrics, statistical tests, and 21 PNG+SVG charts
python3 scripts/normalize_and_analyze.py
MPLCONFIGDIR=/tmp/mpl python3 scripts/generate_all_visualizations.py

# Controlled & expressiveness checks
python3 scripts/run_controlled_and_expressiveness.py

# Run test suites across all 3 repositories
pytest -q
(cd /home/hope/Projects/warmr-experiment && MORK_BIN=/home/hope/.local/bin/mork ./scripts/run-tests.sh)
(cd /home/hope/Projects/Pattern-miner-mm2 && MORK_BIN=/home/hope/.local/bin/mork ./scripts/run-tests.sh)
```

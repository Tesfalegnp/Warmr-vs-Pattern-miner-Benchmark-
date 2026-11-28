# WARMR vs. Hyperon Pattern Miner (Pattern-miner-mm2) Benchmark Suite

This benchmark suite contains the code, data, scripts, and logs for a reproducible experimental comparison between:
- **WARMR**: Independent Relational Pattern Miner in MeTTa/MM2 (`/home/hope/Projects/warmr-experiment`)
- **Pattern-miner-mm2**: Hyperon Pattern Miner in MeTTa/MM2 (`/home/hope/Projects/Pattern-miner-mm2`)

Both systems run natively on **MORK** (`/home/hope/.local/bin/mork`).

## Directory Structure
- `datasets/`: Deterministic synthetic and standard benchmark knowledge bases (Parent, ugly-sodaDrinker, small, medium, large, very large) and `generate_datasets.py`.
- `scripts/`: Execution scripts (`generate_datasets.py`, `run_benchmarks.py`, `run_expressiveness_tests.sh`, `generate_plots.py`, `md_to_pdf.py`).
- `results/`:
  - `benchmark-summary.csv`: Aggregated median and min/max metrics (wall-clock time, CPU time, peak RSS memory, candidate counts).
  - `benchmark-summary.json`: Complete execution records including pattern strings.
  - `plots/`: Comparison charts (`runtime_vs_depth_ugly.png`, `memory_vs_depth_ugly.png`, `patterns_count_comparison.png`).
  - `representation_tests.txt`: Evidence for expressiveness tests (constants, repeated variables, nested expressions).
- `report/`:
  - `experimental-comparison-report.md`: Detailed markdown research report.
  - `experimental-comparison-report.pdf`: Generated PDF report.

## Running the Benchmark
```bash
python3 scripts/run_benchmarks.py
bash scripts/run_expressiveness_tests.sh
python3 scripts/generate_plots.py
```

# Reproducibility Guide

## 1. Environment Fingerprint
- **Host OS:** Linux x86_64 (`Ubuntu` kernel `7.0.0-44-generic`)
- **CPU:** `AMD A12-9720P RADEON R7, 12 COMPUTE CORES 4C+8G` (4 cores)
- **Memory:** `6.2 GiB` RAM + `4.0 GiB` Swap
- **Python:** `3.14.4` (`numpy 2.5.3`, `scipy 1.18.1`, `pandas 3.0.6`, `matplotlib 3.11.2`, `pytest 9.1.1`)
- **MORK Binary:** `/home/hope/.local/bin/mork -> /home/hope/Projects/MORK/target/release/mork`

## 2. Repository Commits & Dataset Checksums
All datasets are pinned by SHA-256 in [experiments/datasets/manifest.json](file:///home/hope/Projects/warmr-pattern-miner-benchmark/experiments/datasets/manifest.json):
- `parent`: `69a69f05cbaad41408d8727d77cd534f3180aa23a7482a467f7c969e79712b4e`
- `ugly_soda_drinker`: `3b8b32224004667108e4560001c78861faf833ddb498f7b6a62f92aaecc223b8`
- `small`: `4e18d34b43c6ff69e431e8d3b66d3be81f20305dff85cf6f9094d3c86a49102e`
- `medium`: `36c7e3e3c80c5e16e3f07a93fe20ba634014b58e4c8130100265d6a15c78cb31`
- `large`: `ddda263d3f9739dda5df938cb098f9cbfb52afcacd51440b64b3d0053d83e9c2`
- `very_large`: `cdac37a0050eeb89203ce7ae724117f00f5f03c39b007a38f21df04d0df83fc8`

## 3. Exact Reproduction Workflow

1. **Validate datasets & dependencies:**
   `python3 scripts/run_comparison.py --validate`
2. **Execute full benchmark + analysis + plots:**
   `python3 scripts/run_comparison.py --all --reps 5`
3. **Resuming interrupted runs:**
   Both `scripts/run_benchmark_suite.py` and `scripts/run_full_pipeline_experiments.py` check completed `config_meta.json` records and skip already-completed `(experiment_id, reps)` configurations unless `--no-resume` is specified.
4. **Verify tests:**
   `pytest -q`

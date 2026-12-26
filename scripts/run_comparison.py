#!/usr/bin/env python3
"""
scripts/run_comparison.py

Central reproducible experiment runner and orchestrator for the
Pattern-miner-mm2 vs. WARMR comparative study.

Supports:
  --all                 Validate, run both miners, normalize, analyze, plot, check report
  --algorithm pattern-miner   Run Pattern-miner-mm2 experiments independently
  --algorithm warmr           Run Native WARMR experiments independently
  --analyze             Run Phase 5-9 normalization, metrics, stats, and 21 plots
  --report              Validate report/table/figure consistency and print status
  --validate            Validate repository paths, dependencies, datasets, and configs
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark_config as cfg
import exp_common as ec


def validate_environment() -> Dict[str, Any]:
    checks: Dict[str, Any] = {"ok": True, "errors": [], "warnings": []}

    for label, p in [
        ("Pattern-miner-mm2", cfg.PM_DIR),
        ("WARMR-Algorithms", cfg.WARMR_DIR),
        ("Benchmark", cfg.BENCH_DIR),
        ("MORK binary", cfg.MORK_BIN),
    ]:
        if not p.exists():
            checks["ok"] = False
            checks["errors"].append(f"Missing {label}: {p}")

    for py_mod in ("numpy", "scipy", "pandas", "matplotlib", "pytest"):
        try:
            __import__(py_mod)
        except ImportError:
            checks["ok"] = False
            checks["errors"].append(f"Missing Python dependency: {py_mod}")

    manifest_path = ec.EXP_DATASETS_DIR / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for entry in manifest.get("shared_benchmark_datasets", []):
            fp = Path(entry["facts_path"])
            if not fp.exists():
                checks["ok"] = False
                checks["errors"].append(f"Missing dataset facts file: {fp}")
            else:
                actual_sha = hashlib.sha256(fp.read_bytes()).hexdigest()
                if actual_sha != entry["sha256_facts"]:
                    checks["ok"] = False
                    checks["errors"].append(
                        f"Checksum mismatch for {entry['dataset_id']}: expected {entry['sha256_facts']}, got {actual_sha}"
                    )
    else:
        checks["warnings"].append(f"Dataset manifest not yet generated at {manifest_path}")

    return checks


def run_step(cmd: List[str], label: str, extra_env: Dict[str, str] | None = None) -> None:
    print(f"\n=== [{label}] ===", flush=True)
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    res = subprocess.run(cmd, env=env)
    if res.returncode != 0:
        raise SystemExit(f"ERROR: Step '{label}' failed with exit code {res.returncode}")


def verify_report_and_deliverables() -> Dict[str, Any]:
    required_files = [
        cfg.BENCH_DIR / "README.md",
        cfg.BENCH_DIR / "docs/research/repository_architecture.md",
        cfg.BENCH_DIR / "docs/research/algorithmic_differences.md",
        cfg.BENCH_DIR / "docs/research/methodology.md",
        cfg.BENCH_DIR / "docs/experiments/dataset_inventory.md",
        cfg.BENCH_DIR / "docs/experiments/execution_guide.md",
        cfg.BENCH_DIR / "docs/experiments/metrics_definition.md",
        cfg.BENCH_DIR / "docs/experiments/reproducibility.md",
        cfg.BENCH_DIR / "docs/results/results_summary.md",
        cfg.BENCH_DIR / "docs/results/limitations.md",
        cfg.BENCH_DIR / "report/final_research_report.md",
        ec.EXP_DATASETS_DIR / "manifest.json",
        ec.EXP_NORM_DIR / "pattern_miner_patterns.json",
        ec.EXP_NORM_DIR / "warmr_patterns.json",
        ec.EXP_NORM_DIR / "matched_patterns.json",
        ec.EXP_NORM_DIR / "pattern_miner_only_patterns.json",
        ec.EXP_NORM_DIR / "warmr_only_patterns.json",
        ec.EXP_NORM_DIR / "uncertain_matches.json",
        ec.EXP_METRICS_DIR / "statistical_analysis.csv",
        ec.EXP_METRICS_DIR / "level_generation_comparison.csv",
    ]
    missing = [str(p) for p in required_files if not p.exists()]
    pngs = list(ec.EXP_PLOTS_DIR.glob("*.png"))
    svgs = list(ec.EXP_PLOTS_DIR.glob("*.svg"))
    status = {
        "missing_required_files": missing,
        "plots_png_count": len(pngs),
        "plots_svg_count": len(svgs),
        "tables_csv_count": len(list(ec.RESULTS_TABLES_DIR.glob("*.csv"))),
        "all_ok": (len(missing) == 0 and len(pngs) >= 20 and len(svgs) >= 20),
    }
    print(json.dumps(status, indent=2), flush=True)
    return status


def mirror_raw_metadata() -> None:
    """Populate results/raw/ with index & manifest pointers to preserved raw runs."""
    ec.RESULTS_RAW_DIR.mkdir(parents=True, exist_ok=True)
    index = {
        "track_a_raw_runs_dir": str(cfg.RAW_RUNS_DIR),
        "track_b_raw_results_dir": str(ec.EXP_RAW_DIR),
        "track_b_manifest": str(ec.EXP_MANIFESTS_DIR / "track_b_manifest.json"),
    }
    (ec.RESULTS_RAW_DIR / "raw_index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    for src in (ec.EXP_MANIFESTS_DIR / "track_b_manifest.json", cfg.SUMMARY_DIR / "run_summary.json"):
        if src.exists():
            shutil.copy2(src, ec.RESULTS_RAW_DIR / src.name)


def main() -> None:
    parser = argparse.ArgumentParser(description="Central Pattern-miner-mm2 vs WARMR comparison orchestrator.")
    parser.add_argument("--all", action="store_true", help="Run full validation, execution, analysis, plots, and report checks.")
    parser.add_argument("--validate", action="store_true", help="Validate repository paths, dependencies, and dataset checksums.")
    parser.add_argument("--algorithm", choices=["pattern-miner", "warmr"], help="Run only one algorithm's Track B experiments.")
    parser.add_argument("--analyze", action="store_true", help="Run normalization, metrics, statistical analysis, and plots.")
    parser.add_argument("--report", action="store_true", help="Verify deliverables and report status.")
    parser.add_argument("--reps", type=int, default=5, help="Number of independent repetitions (default: 5).")
    parser.add_argument("--include-track-a", action="store_true", help="Also run Track A long scaling suite (run_benchmark_suite.py).")
    parser.add_argument("--no-resume", action="store_true", help="Re-run even completed configs.")
    args = parser.parse_args()

    if not any([args.all, args.validate, args.algorithm, args.analyze, args.report]):
        parser.print_help()
        sys.exit(2)

    ec.ensure_experiment_dirs()
    val = validate_environment()
    print(f"Validation: ok={val['ok']}, errors={val['errors']}, warnings={val['warnings']}", flush=True)
    if not val["ok"]:
        sys.exit(1)
    if args.validate and not args.all:
        return

    extra_resume = ["--no-resume"] if args.no_resume else []

    if args.all:
        if args.include_track_a:
            run_step([sys.executable, str(cfg.BENCH_DIR / "scripts/run_benchmark_suite.py"), "--reps", str(args.reps), "--timeout", "0"], "Track A Benchmark Suite")
            run_step([sys.executable, str(cfg.BENCH_DIR / "scripts/analyze_and_report.py")], "Track A Analysis")
        run_step([sys.executable, str(cfg.BENCH_DIR / "scripts/run_full_pipeline_experiments.py"), "--reps", str(args.reps), "--only", "all"] + extra_resume, "Track B & C Native Execution")
        run_step([sys.executable, str(cfg.BENCH_DIR / "scripts/normalize_and_analyze.py")], "Phases 5-7 & 9 Normalization and Metrics")
        run_step([sys.executable, str(cfg.BENCH_DIR / "scripts/generate_all_visualizations.py")], "Phase 8 Visualizations", extra_env={"MPLCONFIGDIR": "/tmp/mpl"})
        mirror_raw_metadata()
        verify_report_and_deliverables()
        return

    if args.algorithm == "warmr":
        run_step([sys.executable, str(cfg.BENCH_DIR / "scripts/run_full_pipeline_experiments.py"), "--reps", str(args.reps), "--only", "warmr"] + extra_resume, "WARMR Track B Execution")
    elif args.algorithm == "pattern-miner":
        run_step([sys.executable, str(cfg.BENCH_DIR / "scripts/run_full_pipeline_experiments.py"), "--reps", str(args.reps), "--only", "pm"] + extra_resume, "Pattern-miner-mm2 Track B Execution")

    if args.analyze:
        run_step([sys.executable, str(cfg.BENCH_DIR / "scripts/normalize_and_analyze.py")], "Phases 5-7 & 9 Normalization and Metrics")
        run_step([sys.executable, str(cfg.BENCH_DIR / "scripts/generate_all_visualizations.py")], "Phase 8 Visualizations", extra_env={"MPLCONFIGDIR": "/tmp/mpl"})
        mirror_raw_metadata()

    if args.report:
        verify_report_and_deliverables()


if __name__ == "__main__":
    main()

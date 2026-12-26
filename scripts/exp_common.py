#!/usr/bin/env python3
"""
scripts/exp_common.py

Shared independent execution, parsing, canonicalization, and schema-normalization
utilities for Pattern-miner-mm2 (both full pattern-miner.metta and standalone
conjunction-expansion-triplet.metta) and Native WARMR (--compat none).
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
import resource
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark_config as cfg
import validate_patterns as vp


EXP_DIR = cfg.BENCH_DIR / "experiments"
EXP_DATASETS_DIR = EXP_DIR / "datasets"
EXP_CONFIGS_DIR = EXP_DIR / "configs"
EXP_RAW_DIR = EXP_DIR / "raw_results"
EXP_RAW_PM_DIR = EXP_RAW_DIR / "pattern_miner"
EXP_RAW_WARMR_DIR = EXP_RAW_DIR / "warmr"
EXP_LOGS_DIR = EXP_DIR / "logs"
EXP_LOGS_PM_DIR = EXP_LOGS_DIR / "pattern_miner"
EXP_LOGS_WARMR_DIR = EXP_LOGS_DIR / "warmr"
EXP_NORM_DIR = EXP_DIR / "normalized_results"
EXP_METRICS_DIR = EXP_DIR / "metrics"
EXP_PLOTS_DIR = EXP_DIR / "plots"
EXP_TABLES_DIR = EXP_DIR / "tables"
EXP_MANIFESTS_DIR = EXP_DIR / "manifests"

RESULTS_TABLES_DIR = cfg.BENCH_DIR / "results" / "tables"
RESULTS_FIGURES_DIR = cfg.BENCH_DIR / "results" / "figures"
RESULTS_RAW_DIR = cfg.BENCH_DIR / "results" / "raw"


def ensure_experiment_dirs() -> None:
    for d in (
        EXP_DATASETS_DIR,
        EXP_CONFIGS_DIR,
        EXP_RAW_PM_DIR,
        EXP_RAW_WARMR_DIR,
        EXP_LOGS_PM_DIR,
        EXP_LOGS_WARMR_DIR,
        EXP_NORM_DIR,
        EXP_METRICS_DIR,
        EXP_PLOTS_DIR,
        EXP_TABLES_DIR,
        EXP_MANIFESTS_DIR,
        RESULTS_TABLES_DIR,
        RESULTS_FIGURES_DIR,
        RESULTS_RAW_DIR,
    ):
        d.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> Optional[str]:
    if not path.exists():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_time_v(text: str) -> Dict[str, Optional[float]]:
    user_s: Optional[float] = None
    sys_s: Optional[float] = None
    rss_kb: Optional[int] = None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("User time (seconds):"):
            user_s = float(s.split(":", 1)[1].strip())
        elif s.startswith("System time (seconds):"):
            sys_s = float(s.split(":", 1)[1].strip())
        elif s.startswith("Maximum resident set size (kbytes):"):
            rss_kb = int(s.split(":", 1)[1].strip())
    cpu_s = (user_s + sys_s) if (user_s is not None and sys_s is not None) else None
    rss_mib = (rss_kb / 1024.0) if rss_kb is not None else None
    return {
        "user_cpu_s": user_s,
        "sys_cpu_s": sys_s,
        "cpu_time_s": cpu_s,
        "max_rss_kb": rss_kb,
        "max_rss_mib": rss_mib,
    }


def run_timed_command(
    cmd: List[str],
    stdout_path: Path,
    stderr_path: Path,
    time_v_path: Path,
    timeout_s: Optional[int] = 120,
    env_overrides: Optional[Dict[str, str]] = None,
    cwd: Optional[Path] = None,
) -> Dict[str, Any]:
    """Execute a native command with /usr/bin/time -v and isolated TMPDIR."""
    stdout_path.parent.mkdir(parents=True, exist_ok=True)
    stderr_path.parent.mkdir(parents=True, exist_ok=True)
    time_v_path.parent.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    if env_overrides:
        env.update(env_overrides)

    with tempfile.TemporaryDirectory(prefix="bench_exp_") as iso_tmp:
        env["TMPDIR"] = iso_tmp
        wrapped_cmd = ["/usr/bin/time", "-v", "-o", str(time_v_path)] + cmd
        t0 = time.perf_counter()
        timed_out = False
        err_msg: Optional[str] = None
        rc = -1
        try:
            with open(stdout_path, "w", encoding="utf-8") as out_f, open(stderr_path, "w", encoding="utf-8") as err_f:
                proc = subprocess.run(
                    wrapped_cmd,
                    stdout=out_f,
                    stderr=err_f,
                    env=env,
                    cwd=str(cwd) if cwd else None,
                    timeout=timeout_s,
                    start_new_session=True,
                )
                rc = proc.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
            err_msg = f"Timeout after {timeout_s}s"
        except Exception as ex:
            err_msg = str(ex)
        wall_ms = (time.perf_counter() - t0) * 1000.0

    time_txt = time_v_path.read_text(encoding="utf-8", errors="replace") if time_v_path.exists() else ""
    tv = parse_time_v(time_txt)
    status = "Timeout" if timed_out else ("Completed" if rc == 0 else "Failed")
    return {
        "status": status,
        "returncode": rc,
        "error_message": err_msg,
        "wall_time_ms": wall_ms,
        "wall_time_s": wall_ms / 1000.0,
        **tv,
    }


def _comma_body_to_list(expr: Any) -> List[Any]:
    """Convert `(, A B C)` or single atom `(P x y)` into a list of literal atoms."""
    if isinstance(expr, list) and len(expr) >= 1 and expr[0] == ",":
        return list(expr[1:])
    if isinstance(expr, list) and len(expr) >= 1 and isinstance(expr[0], list):
        return list(expr)
    return [expr]


def _named_vars_to_indexed(literals: Sequence[Any]) -> List[Any]:
    """Convert `$x`, `$a`, ... variables in full Pattern-miner output into `(var k)`."""
    mapping: Dict[str, int] = {}

    def convert(node: Any) -> Any:
        vid = vp.is_var_term(node)
        if vid is not None:
            return ["var", str(vid)]
        if isinstance(node, str) and node.startswith("$"):
            if node not in mapping:
                mapping[node] = len(mapping)
            return ["var", str(mapping[node])]
        if isinstance(node, list):
            return [convert(x) for x in node]
        return node

    return [convert(lit) for lit in literals]


def count_vars_and_rels(literals: Sequence[Any]) -> Tuple[int, int]:
    vids: Set[int] = set()

    def walk(node: Any) -> None:
        vid = vp.is_var_term(node)
        if vid is not None:
            vids.add(vid)
            return
        if isinstance(node, list):
            for x in node:
                walk(x)

    for lit in literals:
        walk(lit)
    return len(vids), len(literals)


@dataclass
class FullPMPattern:
    output_kind: str  # "frequent-pattern" | "frequent-with-surprisingness" | "expanded-conjunct"
    surp_mode: str
    raw_line: str
    raw_body: List[Any]
    canonical_body: List[Any]
    canonical_str: str
    size: int
    support: int
    score: Optional[float]
    num_variables: int
    num_relations: int
    has_internal_duplicate_literals: bool


def parse_full_pm_output(stdout_text: str, surp_mode: str) -> List[FullPMPattern]:
    """
    Parse outputs of native Pattern-miner-mm2 `src/miner/pattern-miner.metta`:
      - `(frequent-pattern $pattern $support)` when SURP-MODE = none
      - `(frequent-with-surprisingness $pattern-id $pattern $support $score)` when SURP-MODE != none
      - Fallback/component `(expanded-conjunct $size $indexed $support)` if present
    """
    results: List[FullPMPattern] = []
    for line in stdout_text.splitlines():
        s = line.strip()
        if s.startswith("(frequent-pattern "):
            exprs = vp.parse_sexprs(s)
            if not exprs:
                continue
            rec = exprs[0]
            if not isinstance(rec, list) or len(rec) != 3 or rec[0] != "frequent-pattern":
                continue
            raw_lits = _comma_body_to_list(rec[1])
            indexed_lits = _named_vars_to_indexed(raw_lits)
            canon = vp.canonicalize_conjunction(indexed_lits)
            n_vars, n_rels = count_vars_and_rels(canon["canonical_body"])
            results.append(
                FullPMPattern(
                    output_kind="frequent-pattern",
                    surp_mode=surp_mode,
                    raw_line=s,
                    raw_body=indexed_lits,
                    canonical_body=canon["canonical_body"],
                    canonical_str=canon["canonical_str"],
                    size=len(indexed_lits),
                    support=int(rec[2]),
                    score=None,
                    num_variables=n_vars,
                    num_relations=n_rels,
                    has_internal_duplicate_literals=canon["has_internal_duplicate_literals"],
                )
            )
        elif s.startswith("(frequent-with-surprisingness "):
            exprs = vp.parse_sexprs(s)
            if not exprs:
                continue
            rec = exprs[0]
            if not isinstance(rec, list) or len(rec) != 5 or rec[0] != "frequent-with-surprisingness":
                continue
            pid_lits = rec[1] if isinstance(rec[1], list) else _named_vars_to_indexed(_comma_body_to_list(rec[2]))
            canon = vp.canonicalize_conjunction(pid_lits)
            n_vars, n_rels = count_vars_and_rels(canon["canonical_body"])
            results.append(
                FullPMPattern(
                    output_kind="frequent-with-surprisingness",
                    surp_mode=surp_mode,
                    raw_line=s,
                    raw_body=pid_lits,
                    canonical_body=canon["canonical_body"],
                    canonical_str=canon["canonical_str"],
                    size=len(pid_lits),
                    support=int(rec[3]),
                    score=float(rec[4]),
                    num_variables=n_vars,
                    num_relations=n_rels,
                    has_internal_duplicate_literals=canon["has_internal_duplicate_literals"],
                )
            )
    return results


def build_pm_full_runner(
    runner_path: Path,
    dataset_path: Path,
    root_patterns: List[str],
    min_support: int,
    max_size: int,
    db_size: int,
    surp_mode: str = "none",
    support_mode: str = "cached",
    normalization: str = "TRUE",
    steps: int = 500000,
) -> List[str]:
    """Create a runner .metta invoking native Pattern-miner-mm2 src/miner/pattern-miner.metta."""
    pm_dir = cfg.PM_DIR
    aux = [
        pm_dir / "src/common-utils/utils.metta",
        pm_dir / "src/freq/components/candidate-patterns.metta",
        pm_dir / "src/freq/components/iterative-miner.metta",
        pm_dir / "src/freq/components/conjunction-expansion-triplet.metta",
        pm_dir / "src/freq/frequent-pattern-miner.metta",
        pm_dir / "src/miner/pattern-miner.metta",
        pm_dir / "src/surp/surp.metta",
        dataset_path,
    ]
    if surp_mode in ("isurp", "jsd"):
        aux += [
            pm_dir / "src/surp/isurp/components/bootstrap-partitions.metta",
            pm_dir / "src/surp/isurp/components/block-support.metta",
            pm_dir / "src/surp/isurp/components/abstractness-sort.metta",
            pm_dir / "src/surp/isurp/components/eq-prob.metta",
            pm_dir / "src/surp/isurp/components/pro-prob-wout-joint.metta",
            pm_dir / "src/surp/isurp/components/ji-prob-est.metta",
            pm_dir / "src/surp/isurp/components/do-ji-prob.metta",
            pm_dir / "src/surp/isurp/components/emp-prob-pbs.metta",
            pm_dir / "src/surp/isurp/isurp.metta",
        ]
    elif surp_mode == "isurp-old":
        aux += [pm_dir / "src/surp/isurp-old.metta"]
    if surp_mode == "jsd":
        aux += [
            pm_dir / "src/surp/truth-values/est/truth-value-defs.metta",
            pm_dir / "src/surp/truth-values/est/beta-distribution.metta",
            pm_dir / "src/surp/truth-values/est/average-tv.metta",
            pm_dir / "src/surp/truth-values/emp/emp-tv.metta",
            pm_dir / "src/surp/truth-values/emp/block-tv.metta",
            pm_dir / "src/surp/truth-values/est/pro-tv-wout-joint.metta",
            pm_dir / "src/surp/truth-values/est/ji-tv-est.metta",
            pm_dir / "src/surp/truth-values/est/do-ji-tv-est.metta",
            pm_dir / "src/surp/truth-values/est/est-tv.metta",
            pm_dir / "src/surp/jsd/beta-cdf.metta",
            pm_dir / "src/surp/jsd/average-cdf.metta",
            pm_dir / "src/surp/jsd/kld.metta",
            pm_dir / "src/surp/jsd/do-jsd.metta",
            pm_dir / "src/surp/jsd/jsd-surprisingness.metta",
        ]

    runner_path.parent.mkdir(parents=True, exist_ok=True)
    with open(runner_path, "w", encoding="utf-8") as f:
        for a in aux:
            f.write(f";; TEST-AUX {a}\n")
        f.write(f";; TEST-STEPS {steps}\n\n")
        f.write("(INPUT DB db)\n")
        f.write(f"(INPUT DB-SIZE {db_size})\n")
        f.write(f"(INPUT NORMALIZATION {normalization})\n")
        f.write(f"(INPUT MIN-SUPPORT {min_support})\n")
        f.write(f"(INPUT MAX-SIZE {max_size})\n")
        f.write(f"(INPUT SUPPORT-MODE {support_mode})\n")
        f.write(f"(INPUT SURP-MODE {surp_mode})\n\n")
        for rp in root_patterns:
            f.write(f"(run-pattern-miner {rp})\n")
        f.write(
            "(exec (freq f000 call-pattern-miner)\n"
            "  (, (run-pattern-miner $rp)\n"
            "     (DEF pattern-miner-fn $pm-p $pm-t))\n"
            "  (O (+ (exec (freq f001 run-pattern-miner) $pm-p $pm-t))))\n"
        )

    cmd = [str(cfg.MORK_BIN), "run", str(runner_path)]
    for a in aux:
        cmd += ["--aux-path", str(a)]
    cmd += ["--steps", str(steps), "--instrumentation", "0"]
    return cmd


def get_pm_root_patterns(ds: cfg.DatasetSpec) -> List[str]:
    if ds.dataset_id == "parent":
        return ["(parent $x $y)"]
    if ds.dataset_id == "ugly_soda_drinker":
        return ["(Inheritance $x $y)"]
    if ds.dataset_id == "small":
        return ["(HasSkill $x $y)", "(LivesIn $x $y)", "(MemberOf $x $y)"]
    return [
        "(Parent $x $y)",
        "(Friend $x $y)",
        "(WorksWith $x $y)",
        "(MemberOf $x $y)",
        "(LivesIn $x $y)",
        "(HasSkill $x $y)",
    ]


def compute_independent_isurp(
    canonical_body: Sequence[Any],
    reported_support: int,
    fact_index: vp.FactIndex,
    db_size: int,
    normalized: bool = True,
) -> Optional[float]:
    """
    Independently compute Pattern-miner-mm2 modular ISurp formula from pattern + DB:
      - k = len(canonical_body) >= 2
      - partitions = non-trivial set partitions (Bell(k) - 1)
      - p_emp = supp(C) / db_size^k
      - for each partition pi: p_wout = prod_{B in pi} supp(B) / db_size^|B|,
        p_eq = db_size^{-sum_{v in joint(pi)} (blocks_containing(v) - 1)},
        e(pi) = p_wout * p_eq
      - dist = max(emin - p_emp, p_emp - emax, 0.0)
      - score = min(dist / max(emax, p_emp), 1.0) if normalized else min(dist, 1.0)
    Returns None for k < 2.
    """
    k = len(canonical_body)
    if k < 2 or db_size <= 0:
        return None

    def all_partitions(items: List[int]) -> List[List[List[int]]]:
        if len(items) == 1:
            return [[[items[0]]]]
        first = items[0]
        rest_parts = all_partitions(items[1:])
        out: List[List[List[int]]] = []
        for p in rest_parts:
            for i in range(len(p)):
                np = [list(b) for b in p]
                np[i].append(first)
                out.append(np)
            out.append([[first]] + [list(b) for b in p])
        return out

    nontrivial = [p for p in all_partitions(list(range(k))) if len(p) > 1]
    if not nontrivial:
        return None

    def vars_in_clause(cl: Any) -> Set[int]:
        s: Set[int] = set()
        def walk(n: Any) -> None:
            v = vp.is_var_term(n)
            if v is not None:
                s.add(v)
            elif isinstance(n, list):
                for ch in n:
                    walk(ch)
        walk(cl)
        return s

    p_emp = reported_support / (db_size ** k)
    estimates: List[float] = []
    block_cache: Dict[Tuple[int, ...], int] = {}
    for part in nontrivial:
        p_wout = 1.0
        var_block_counts: Dict[int, int] = {}
        for block_idx in part:
            bkey = tuple(sorted(block_idx))
            if bkey not in block_cache:
                blits = [canonical_body[idx] for idx in bkey]
                block_cache[bkey] = vp.count_complete_valuations(blits, fact_index)
            b_supp = block_cache[bkey]
            p_wout *= b_supp / (db_size ** len(block_idx))
            bvars: Set[int] = set()
            for idx in block_idx:
                bvars |= vars_in_clause(canonical_body[idx])
            for v in bvars:
                var_block_counts[v] = var_block_counts.get(v, 0) + 1
        joint_exp = sum(cnt - 1 for cnt in var_block_counts.values() if cnt >= 2)
        p_eq = 1.0 / (db_size ** joint_exp)
        estimates.append(p_wout * p_eq)

    emin = min(estimates)
    emax = max(estimates)
    dist = max(emin - p_emp, p_emp - emax, 0.0)
    if normalized:
        denom = max(emax, p_emp)
        return min(dist / denom, 1.0) if denom > 0 else 0.0
    return min(dist, 1.0)

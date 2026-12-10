#!/usr/bin/env python3
"""
scripts/compare_manual.py

Compare saved WARMR and Pattern-miner-mm2 stdout files manually.
Prints MORK timing lines (ms), pattern counts, Jaccard similarity,
shared patterns, WARMR-only patterns, and PM-only patterns.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_patterns as vp


def extract_timing(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip().startswith("executing ")]


def main() -> None:
    parser = argparse.ArgumentParser(description="Manually compare WARMR and Pattern-miner-mm2 stdout files.")
    parser.add_argument("--warmr", required=True, help="Path to saved WARMR stdout file.")
    parser.add_argument(
        "--pm",
        required=True,
        nargs="+",
        help="Path(s) to saved Pattern-miner-mm2 stdout file(s). Pass multiple files for cumulative 1..d union.",
    )
    parser.add_argument(
        "--exact-depth",
        type=int,
        default=None,
        help="Filter WARMR patterns to this exact size (e.g. --exact-depth 2) when comparing single exact-depth PM output.",
    )
    parser.add_argument("--show-limit", type=int, default=15, help="Max patterns to print per bucket (default: 15).")
    args = parser.parse_args()

    w_text = Path(args.warmr).read_text(encoding="utf-8", errors="replace")
    w_pats = vp.parse_warmr_output(w_text)
    if args.exact_depth is not None:
        w_pats = [p for p in w_pats if p.size == args.exact_depth]

    pm_pats = []
    pm_timings = []
    for ppath in args.pm:
        ptext = Path(ppath).read_text(encoding="utf-8", errors="replace")
        pm_pats.extend(vp.parse_pattern_miner_output(ptext))
        pm_timings.extend(extract_timing(ptext))

    comp = vp.compare_pattern_sets(w_pats, pm_pats)

    print("=== Timing Lines Reported by MORK ===")
    for t in extract_timing(w_text):
        print(f"  WARMR: {t}")
    for t in pm_timings:
        print(f"  PM:    {t}")
    if not extract_timing(w_text):
        print("  WARMR: (run with raw `mork run` or `time ./scripts/run-warmr.sh` to display ms timing)")

    mode_lbl = f"exact_depth={args.exact_depth}" if args.exact_depth is not None else "cumulative (all WARMR levels vs PM file(s))"
    print(f"\n=== Pattern Similarity Summary ({mode_lbl}) ===")
    print(f"  WARMR raw / unique:      {comp['warmr_raw_count']} / {comp['warmr_unique_count']}")
    print(f"  PM raw / unique (dups):  {comp['pm_raw_count']} / {comp['pm_unique_count']} ({comp['pm_duplicates_removed']})")
    print(f"  Shared (WARMR ∩ PM):     {comp['exact_common_count']}")
    print(f"  WARMR-only:              {comp['warmr_only_count']}")
    print(f"  PM-only:                 {comp['pm_only_count']}")
    print(f"  Union (WARMR ∪ PM):      {comp['union_count']}")
    j = comp["jaccard_similarity"]
    print(f"  Jaccard Similarity:      {f'{j:.4f}' if j is not None else 'undefined (both sets empty)'}")
    print(f"  Classification:          {comp['comparison_classification']}")

    def show_bucket(title: str, items: list[str]) -> None:
        print(f"\n--- {title} ({len(items)}) ---")
        for s in items[: args.show_limit]:
            print(f"  {s}")
        if len(items) > args.show_limit:
            print(f"  ... ({len(items) - args.show_limit} more)")

    show_bucket("Shared Canonical Patterns", comp["exact_common_patterns"])
    show_bucket("WARMR-Only Canonical Patterns", comp["warmr_only_patterns"])
    show_bucket("Pattern-Miner-Only Canonical Patterns", comp["pm_only_patterns"])


if __name__ == "__main__":
    main()

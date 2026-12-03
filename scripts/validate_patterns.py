#!/usr/bin/env python3
"""
scripts/validate_patterns.py

Independent S-expression parser, pattern canonicalizer, pattern-set comparator,
and relational support validator for WARMR and Pattern Miner MM2 outputs.

This utility is strictly independent of both mining implementations and never
modifies original outputs.
"""

from __future__ import annotations

import itertools
import json
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple


# ---------------------------------------------------------------------------
# S-expression tokenizer & parser
# ---------------------------------------------------------------------------

def tokenize_sexpr(text: str) -> List[str]:
    tokens: List[str] = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1
        elif c == ";":
            while i < n and text[i] != "\n":
                i += 1
        elif c in ("(", ")"):
            tokens.append(c)
            i += 1
        elif c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                if text[j] == "\\" and j + 1 < n:
                    j += 2
                else:
                    j += 1
            tokens.append(text[i : j + 1])
            i = j + 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in ("(", ")", ";"):
                j += 1
            tokens.append(text[i:j])
            i = j
    return tokens


def parse_sexprs(text: str) -> List[Any]:
    tokens = tokenize_sexpr(text)
    stack: List[List[Any]] = [[]]
    for tok in tokens:
        if tok == "(":
            stack.append([])
        elif tok == ")":
            if len(stack) == 1:
                raise ValueError("Unmatched closing parenthesis in S-expression")
            finished = stack.pop()
            stack[-1].append(finished)
        else:
            stack[-1].append(tok)
    if len(stack) != 1:
        raise ValueError("Unclosed parenthesis in S-expression")
    return stack[0]


def sexpr_to_str(expr: Any) -> str:
    if isinstance(expr, list):
        return "(" + " ".join(sexpr_to_str(x) for x in expr) + ")"
    return str(expr)


# ---------------------------------------------------------------------------
# Term representation and canonicalization
# ---------------------------------------------------------------------------

def is_var_term(term: Any) -> Optional[int]:
    if isinstance(term, list) and len(term) == 2 and term[0] == "var":
        try:
            return int(term[1])
        except (TypeError, ValueError):
            return None
    return None


def is_const_wrapper(term: Any) -> Optional[Any]:
    if isinstance(term, list) and len(term) == 2 and term[0] == "const":
        return term[1]
    return None


def strip_const_wrappers(term: Any) -> Any:
    """Convert WARMR `(const c)` wrappers to bare constants while preserving structure."""
    c = is_const_wrapper(term)
    if c is not None:
        return strip_const_wrappers(c)
    if is_var_term(term) is not None:
        return ["var", is_var_term(term)]
    if isinstance(term, list):
        return [strip_const_wrappers(t) for t in term]
    return term


def alpha_normalize_sequence(literals: Sequence[Any]) -> List[Any]:
    """
    Sequentially rename `(var k)` in left-to-right order of first occurrence
    starting from `(var 0)`, preserving constants, predicates, positions,
    and variable-sharing relationships.
    """
    mapping: Dict[int, int] = {}

    def norm(node: Any) -> Any:
        vid = is_var_term(node)
        if vid is not None:
            if vid not in mapping:
                mapping[vid] = len(mapping)
            return ["var", str(mapping[vid])]
        if isinstance(node, list):
            return [norm(x) for x in node]
        return node

    return [norm(lit) for lit in literals]


def term_sort_key(node: Any) -> Tuple:
    vid = is_var_term(node)
    if vid is not None:
        return (0, int(vid))
    if isinstance(node, list):
        return (2, len(node), tuple(term_sort_key(x) for x in node))
    return (1, str(node))


def canonicalize_conjunction(raw_literals: Sequence[Any]) -> Dict[str, Any]:
    """
    Canonicalize a conjunction of literals up to atom permutation and
    alpha-renaming (variable bijection).

    Also checks for duplicate literals within the conjunction without silently
    masking them in the raw diagnostics.
    """
    stripped = [strip_const_wrappers(lit) for lit in raw_literals]
    # Check for exact identical literals inside the same conjunction (before permutation)
    lit_strs = [sexpr_to_str(l) for l in stripped]
    has_internal_duplicate_literals = len(set(lit_strs)) < len(lit_strs)

    k = len(stripped)
    if k == 0:
        return {
            "canonical_body": [],
            "canonical_str": "()",
            "has_internal_duplicate_literals": False,
        }

    if k <= 7:
        best_key: Optional[Tuple] = None
        best_seq: Optional[List[Any]] = None
        for perm in itertools.permutations(stripped):
            norm_seq = alpha_normalize_sequence(perm)
            key = tuple(term_sort_key(lit) for lit in norm_seq)
            if best_key is None or key < best_key:
                best_key = key
                best_seq = norm_seq
        assert best_seq is not None
    else:
        # Deterministic fallback for large conjunctions
        sorted_lits = sorted(stripped, key=term_sort_key)
        best_seq = alpha_normalize_sequence(sorted_lits)

    return {
        "canonical_body": best_seq,
        "canonical_str": sexpr_to_str(best_seq),
        "has_internal_duplicate_literals": has_internal_duplicate_literals,
    }


# ---------------------------------------------------------------------------
# Output parsing for WARMR and Pattern Miner MM2
# ---------------------------------------------------------------------------

@dataclass
class ParsedPattern:
    system: str
    raw_line: str
    raw_body: List[Any]
    canonical_body: List[Any]
    canonical_str: str
    size: int
    reported_support: int
    relative_support: Optional[Tuple[int, int]]
    pattern_id: Optional[str]
    has_internal_duplicate_literals: bool


def parse_warmr_output(stdout_text: str) -> List[ParsedPattern]:
    results: List[ParsedPattern] = []
    for line in stdout_text.splitlines():
        s = line.strip()
        if not s.startswith("(warmr_pattern"):
            continue
        exprs = parse_sexprs(s)
        if not exprs:
            continue
        rec = exprs[0]
        if not isinstance(rec, list) or rec[0] != "warmr_pattern":
            continue
        fields: Dict[str, Any] = {}
        for item in rec[1:]:
            if isinstance(item, list) and len(item) >= 2:
                fields[str(item[0])] = item[1:]
        pid = sexpr_to_str(fields["id"][0]) if "id" in fields else None
        length = int(fields["length"][0])
        body = fields["body"][0]
        abs_supp = int(fields["absolute_support"][0])
        rel_supp = None
        if "relative_support" in fields and len(fields["relative_support"]) == 2:
            rel_supp = (int(fields["relative_support"][0]), int(fields["relative_support"][1]))
        canon = canonicalize_conjunction(body)
        results.append(
            ParsedPattern(
                system="WARMR",
                raw_line=s,
                raw_body=body,
                canonical_body=canon["canonical_body"],
                canonical_str=canon["canonical_str"],
                size=length,
                reported_support=abs_supp,
                relative_support=rel_supp,
                pattern_id=pid,
                has_internal_duplicate_literals=canon["has_internal_duplicate_literals"],
            )
        )
    return results


def parse_pattern_miner_output(stdout_text: str) -> List[ParsedPattern]:
    results: List[ParsedPattern] = []
    for line in stdout_text.splitlines():
        s = line.strip()
        if not s.startswith("(expanded-conjunct"):
            continue
        exprs = parse_sexprs(s)
        if not exprs:
            continue
        rec = exprs[0]
        if not isinstance(rec, list) or len(rec) != 4 or rec[0] != "expanded-conjunct":
            continue
        size = int(rec[1])
        body = rec[2]
        support = int(rec[3])
        canon = canonicalize_conjunction(body)
        results.append(
            ParsedPattern(
                system="Pattern-miner-mm2",
                raw_line=s,
                raw_body=body,
                canonical_body=canon["canonical_body"],
                canonical_str=canon["canonical_str"],
                size=size,
                reported_support=support,
                relative_support=None,
                pattern_id=None,
                has_internal_duplicate_literals=canon["has_internal_duplicate_literals"],
            )
        )
    return results


def parse_pattern_miner_iterative_output(stdout_text: str) -> List[ParsedPattern]:
    """Parse `(iterative-candidate-pattern <run-id> <root> <candidate> <support>)`."""
    results: List[ParsedPattern] = []
    for line in stdout_text.splitlines():
        s = line.strip()
        if not s.startswith("(iterative-candidate-pattern"):
            continue
        exprs = parse_sexprs(s)
        if not exprs:
            continue
        rec = exprs[0]
        if not isinstance(rec, list) or len(rec) != 5 or rec[0] != "iterative-candidate-pattern":
            continue
        cand = rec[3]
        support = int(rec[4])
        body = [cand]
        canon = canonicalize_conjunction(body)
        results.append(
            ParsedPattern(
                system="Pattern-miner-mm2-iterative",
                raw_line=s,
                raw_body=body,
                canonical_body=canon["canonical_body"],
                canonical_str=canon["canonical_str"],
                size=1,
                reported_support=support,
                relative_support=None,
                pattern_id=str(rec[1]),
                has_internal_duplicate_literals=canon["has_internal_duplicate_literals"],
            )
        )
    return results


# ---------------------------------------------------------------------------
# Independent relational database evaluator
# ---------------------------------------------------------------------------

def load_facts_metta(path: str) -> List[Any]:
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    return parse_sexprs(text)


def load_warmr_keys_metta(path: str) -> List[Any]:
    exprs = load_facts_metta(path)
    keys: List[Any] = []
    for e in exprs:
        if isinstance(e, list) and len(e) == 2 and e[0] == "positive_example":
            keys.append(e[1])
    return keys


def unify_term(pattern: Any, fact: Any, env: Dict[int, Any]) -> Optional[Dict[int, Any]]:
    vid = is_var_term(pattern)
    if vid is not None:
        if vid in env:
            return env if env[vid] == fact else None
        new_env = dict(env)
        new_env[vid] = fact
        return new_env
    if isinstance(pattern, list) and isinstance(fact, list):
        if len(pattern) != len(fact):
            return None
        cur_env = env
        for p_el, f_el in zip(pattern, fact):
            cur_env = unify_term(p_el, f_el, cur_env)
            if cur_env is None:
                return None
        return cur_env
    if not isinstance(pattern, list) and not isinstance(fact, list):
        return env if pattern == fact else None
    return None


def find_all_valuations(
    conjunction: Sequence[Any],
    facts: Sequence[Any],
    facts_by_head: Optional[Dict[str, List[Any]]] = None,
) -> List[Dict[int, Any]]:
    """
    Find all complete variable assignments (homomorphisms) satisfying all
    literals in `conjunction` against `facts`.
    """
    if facts_by_head is None:
        facts_by_head = {}
        for f in facts:
            if isinstance(f, list) and len(f) > 0 and not isinstance(f[0], list):
                facts_by_head.setdefault(str(f[0]), []).append(f)

    def backtrack(idx: int, env: Dict[int, Any]) -> List[Dict[int, Any]]:
        if idx == len(conjunction):
            return [env]
        lit = conjunction[idx]
        if isinstance(lit, list) and len(lit) > 0 and not isinstance(lit[0], list) and is_var_term(lit[0]) is None:
            candidates = facts_by_head.get(str(lit[0]), [])
        else:
            candidates = facts
        sols: List[Dict[int, Any]] = []
        for fact in candidates:
            nxt = unify_term(lit, fact, env)
            if nxt is not None:
                sols.extend(backtrack(idx + 1, nxt))
        return sols

    return backtrack(0, {})


def evaluate_pattern_support(
    canonical_body: Sequence[Any],
    facts: Sequence[Any],
    warmr_keys: Optional[Sequence[Any]] = None,
    facts_by_head: Optional[Dict[str, List[Any]]] = None,
) -> Dict[str, Any]:
    valuations = find_all_valuations(canonical_body, facts, facts_by_head=facts_by_head)
    # Deduplicate distinct variable-assignment tuples (facts may be a set, so already unique,
    # unless a literal has no variables or duplicate facts exist).
    unique_valuations = {
        tuple(sorted(v.items())) for v in valuations
    }
    res: Dict[str, Any] = {
        "complete_valuations": len(unique_valuations),
        "raw_match_count": len(valuations),
    }
    if warmr_keys is not None:
        key_set = {sexpr_to_str(k) for k in warmr_keys}
        distinct_keys: Set[str] = set()
        for v in valuations:
            if 0 in v:
                k_str = sexpr_to_str(v[0])
                if k_str in key_set:
                    distinct_keys.add(k_str)
        res["expected_warmr_key_support"] = len(distinct_keys)
        res["total_keys"] = len(key_set)
        res["matched_keys_sample"] = sorted(distinct_keys)[:10]
    return res


# ---------------------------------------------------------------------------
# Pattern-set comparison
# ---------------------------------------------------------------------------

def classify_pattern_comparison(
    warmr_unique: int,
    pm_unique: int,
    common: int,
    warmr_only: int,
    pm_only: int,
    comparable: bool = True,
) -> str:
    if not comparable:
        return "NOT COMPARABLE"
    if warmr_unique == 0 and pm_unique == 0:
        return "BOTH EMPTY"
    if warmr_unique > 0 and pm_unique == 0:
        return "WARMR ONLY"
    if warmr_unique == 0 and pm_unique > 0:
        return "PATTERN-MINER-MM2 ONLY"
    if common > 0 and warmr_only == 0 and pm_only == 0:
        return "SAME"
    if common > 0:
        return "PARTIALLY SAME"
    return "DIFFERENT"


def compare_pattern_sets(
    warmr_patterns: Sequence[ParsedPattern],
    pm_patterns: Sequence[ParsedPattern],
    facts: Optional[Sequence[Any]] = None,
    warmr_keys: Optional[Sequence[Any]] = None,
    min_support: Optional[int] = None,
) -> Dict[str, Any]:
    w_by_canon: Dict[str, List[ParsedPattern]] = {}
    for p in warmr_patterns:
        w_by_canon.setdefault(p.canonical_str, []).append(p)

    pm_by_canon: Dict[str, List[ParsedPattern]] = {}
    for p in pm_patterns:
        pm_by_canon.setdefault(p.canonical_str, []).append(p)

    w_dups = {k: [x.raw_line for x in v] for k, v in w_by_canon.items() if len(v) > 1}
    pm_dups = {k: [x.raw_line for x in v] for k, v in pm_by_canon.items() if len(v) > 1}

    w_set = set(w_by_canon.keys())
    pm_set = set(pm_by_canon.keys())

    common = sorted(w_set & pm_set)
    w_only = sorted(w_set - pm_set)
    pm_only = sorted(pm_set - w_set)
    union = sorted(w_set | pm_set)

    jaccard = (len(common) / len(union)) if union else 1.0

    matching_struct_diff_support = []
    matching_struct_same_support = []
    for c in common:
        ws = [x.reported_support for x in w_by_canon[c]]
        pms = [x.reported_support for x in pm_by_canon[c]]
        entry = {
            "canonical_pattern": c,
            "warmr_supports": ws,
            "pm_supports": pms,
        }
        if set(ws) != set(pms):
            matching_struct_diff_support.append(entry)
        else:
            matching_struct_same_support.append(entry)

    # Independent support validation per unique canonical pattern
    facts_by_head = None
    if facts is not None:
        facts_by_head = {}
        for f in facts:
            if isinstance(f, list) and len(f) > 0 and not isinstance(f[0], list):
                facts_by_head.setdefault(str(f[0]), []).append(f)

    support_validations = []
    if facts is not None:
        for c in union:
            sample_pat = (w_by_canon.get(c) or pm_by_canon.get(c))[0]
            truth = evaluate_pattern_support(
                sample_pat.canonical_body,
                facts,
                warmr_keys=warmr_keys,
                facts_by_head=facts_by_head,
            )
            w_reps = [
                {
                    "reported_support": x.reported_support,
                    "relative_support": list(x.relative_support) if x.relative_support else None,
                    "raw_body": sexpr_to_str(x.raw_body),
                    "meets_min_support": (x.reported_support >= min_support) if min_support is not None else None,
                    "matches_expected_warmr": (
                        x.reported_support == truth.get("expected_warmr_key_support")
                        and (
                            x.relative_support is None
                            or (
                                x.relative_support[0] == truth.get("expected_warmr_key_support")
                                and x.relative_support[1] == truth.get("total_keys")
                            )
                        )
                    )
                    if "expected_warmr_key_support" in truth
                    else None,
                }
                for x in w_by_canon.get(c, [])
            ]
            pm_reps = [
                {
                    "reported_support": x.reported_support,
                    "raw_body": sexpr_to_str(x.raw_body),
                    "meets_min_support": (x.reported_support >= min_support) if min_support is not None else None,
                    "matches_expected_valuations": (x.reported_support == truth["complete_valuations"]),
                }
                for x in pm_by_canon.get(c, [])
            ]
            support_validations.append(
                {
                    "canonical_pattern": c,
                    "in_warmr": c in w_set,
                    "in_pm": c in pm_set,
                    "truth": truth,
                    "warmr": w_reps,
                    "pm": pm_reps,
                }
            )

    classification = classify_pattern_comparison(
        len(w_set), len(pm_set), len(common), len(w_only), len(pm_only)
    )

    return {
        "comparison_classification": classification,
        "warmr_raw_count": len(warmr_patterns),
        "pm_raw_count": len(pm_patterns),
        "warmr_unique_count": len(w_set),
        "pm_unique_count": len(pm_set),
        "exact_common_count": len(common),
        "warmr_only_count": len(w_only),
        "pm_only_count": len(pm_only),
        "union_count": len(union),
        "jaccard_similarity": jaccard,
        "warmr_internal_duplicates": w_dups,
        "pm_internal_duplicates": pm_dups,
        "exact_common_patterns": common,
        "warmr_only_patterns": w_only,
        "pm_only_patterns": pm_only,
        "matching_structure_same_support": matching_struct_same_support,
        "matching_structure_different_support": matching_struct_diff_support,
        "support_validations": support_validations,
    }


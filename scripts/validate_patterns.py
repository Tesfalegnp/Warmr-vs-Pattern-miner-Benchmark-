#!/usr/bin/env python3
"""
scripts/validate_patterns.py

Independent S-expression parser, pattern canonicalizer, pattern-set comparator,
and fast exact relational support validator for WARMR and Pattern Miner MM2 outputs.

This utility is strictly independent of both mining implementations and never
modifies original outputs.
"""

from __future__ import annotations

import itertools
from collections import defaultdict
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


def expr_to_hashable(expr: Any) -> Any:
    if isinstance(expr, list):
        return tuple(expr_to_hashable(x) for x in expr)
    return expr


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
    vid = is_var_term(term)
    if vid is not None:
        return ["var", str(vid)]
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
    """
    stripped = [strip_const_wrappers(lit) for lit in raw_literals]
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
    stripped_raw_body: List[Any]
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
        stripped_raw = [strip_const_wrappers(lit) for lit in body]
        canon = canonicalize_conjunction(body)
        results.append(
            ParsedPattern(
                system="WARMR",
                raw_line=s,
                raw_body=body,
                stripped_raw_body=stripped_raw,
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
        stripped_raw = [strip_const_wrappers(lit) for lit in body]
        canon = canonicalize_conjunction(body)
        results.append(
            ParsedPattern(
                system="Pattern-miner-mm2",
                raw_line=s,
                raw_body=body,
                stripped_raw_body=stripped_raw,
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


def parse_pattern_miner_support_cache(stdout_text: str) -> List[Tuple[int, str, int]]:
    """
    Parse `(support-cache <conjunction> <support>)` entries emitted by Pattern-miner-mm2.
    Returns list of (size, canonical_str, support).
    """
    entries: List[Tuple[int, str, int]] = []
    for line in stdout_text.splitlines():
        s = line.strip()
        if not s.startswith("(support-cache "):
            continue
        exprs = parse_sexprs(s)
        if not exprs:
            continue
        rec = exprs[0]
        if isinstance(rec, list) and len(rec) == 3 and rec[0] == "support-cache" and isinstance(rec[1], list):
            body = rec[1]
            supp = int(rec[2])
            canon = canonicalize_conjunction(body)
            entries.append((len(body), canon["canonical_str"], supp))
    return entries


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
        stripped_raw = [strip_const_wrappers(lit) for lit in body]
        canon = canonicalize_conjunction(body)
        results.append(
            ParsedPattern(
                system="Pattern-miner-mm2-iterative",
                raw_line=s,
                raw_body=body,
                stripped_raw_body=stripped_raw,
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
# Fast Independent Relational Database Index & Evaluator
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


class FactIndex:
    """Indexed representation of ground MeTTa facts for fast exact query evaluation."""

    def __init__(self, facts: Sequence[Any]):
        self.facts: List[Any] = list(facts)
        self.fact_tuples: List[Any] = [expr_to_hashable(f) for f in self.facts]
        self.fact_set: Set[Any] = set(self.fact_tuples)
        self.has_duplicate_facts: bool = len(self.fact_set) < len(self.fact_tuples)

        self.by_head: Dict[Any, List[Tuple[Any, ...]]] = defaultdict(list)
        # by_head_pos[(head, arity, pos, val)] -> list of fact tuples
        self.by_head_pos: Dict[Tuple[Any, int, int, Any], List[Tuple[Any, ...]]] = defaultdict(list)

        for ft in self.fact_tuples:
            if isinstance(ft, tuple) and len(ft) > 0:
                head = ft[0]
                arity = len(ft)
                self.by_head[head].append(ft)
                for pos in range(1, arity):
                    self.by_head_pos[(head, arity, pos, ft[pos])].append(ft)


def unify_term_hashable(pattern: Any, fact_t: Any, env: Dict[int, Any]) -> Optional[Dict[int, Any]]:
    vid = is_var_term(pattern)
    if vid is not None:
        if vid in env:
            return env if env[vid] == fact_t else None
        new_env = dict(env)
        new_env[vid] = fact_t
        return new_env
    if isinstance(pattern, list) and isinstance(fact_t, tuple):
        if len(pattern) != len(fact_t):
            return None
        cur_env = env
        for p_el, f_el in zip(pattern, fact_t):
            cur_env = unify_term_hashable(p_el, f_el, cur_env)
            if cur_env is None:
                return None
        return cur_env
    if not isinstance(pattern, list) and not isinstance(fact_t, tuple):
        return env if pattern == fact_t else None
    return None


def _collect_vars(node: Any, out: Set[int]) -> None:
    vid = is_var_term(node)
    if vid is not None:
        out.add(vid)
        return
    if isinstance(node, list):
        for x in node:
            _collect_vars(x, out)


def _select_candidates(lit: Any, env: Dict[int, Any], idx: FactIndex) -> List[Tuple[Any, ...]]:
    if not isinstance(lit, list) or len(lit) == 0:
        return []
    head = lit[0]
    if isinstance(head, list) or is_var_term(head) is not None:
        return [ft for ft in idx.fact_tuples if isinstance(ft, tuple)]
    arity = len(lit)
    best: Optional[List[Tuple[Any, ...]]] = None
    for pos in range(1, arity):
        arg = lit[pos]
        vid = is_var_term(arg)
        if vid is not None:
            if vid in env:
                cand = idx.by_head_pos.get((head, arity, pos, env[vid]), [])
                if best is None or len(cand) < len(best):
                    best = cand
        elif not isinstance(arg, list):
            cand = idx.by_head_pos.get((head, arity, pos, arg), [])
            if best is None or len(cand) < len(best):
                best = cand
    if best is not None:
        return best
    return [ft for ft in idx.by_head.get(head, []) if len(ft) == arity]


def _exists_match(conjunction: Sequence[Any], env: Dict[int, Any], idx: FactIndex) -> bool:
    """Fast existential check with dynamic MRV literal selection."""
    remaining = list(conjunction)

    def solve(rem: List[Any], cur_env: Dict[int, Any]) -> bool:
        if not rem:
            return True
        # Pick literal with fewest candidate matches
        best_i = 0
        best_cands: Optional[List[Tuple[Any, ...]]] = None
        for i, lit in enumerate(rem):
            cands = _select_candidates(lit, cur_env, idx)
            if not cands:
                return False
            if best_cands is None or len(cands) < len(best_cands):
                best_cands = cands
                best_i = i
        lit = rem[best_i]
        rest = rem[:best_i] + rem[best_i + 1 :]
        assert best_cands is not None
        for ft in best_cands:
            nxt = unify_term_hashable(lit, ft, cur_env)
            if nxt is not None:
                if solve(rest, nxt):
                    return True
        return False

    return solve(remaining, env)


def _is_simple_flat_atom(lit: Any) -> bool:
    """True if `lit` is a flat `(pred arg1 ...)` with only vars or atomic constants."""
    if not isinstance(lit, list) or len(lit) == 0:
        return False
    if isinstance(lit[0], list) or is_var_term(lit[0]) is not None:
        return False
    for el in lit[1:]:
        if isinstance(el, list) and is_var_term(el) is None:
            return False
    return True


def _count_component_backtrack(lits: List[Any], idx: FactIndex) -> int:
    """Exact recursive valuation counter with MRV literal ordering."""
    if not lits:
        return 1

    def solve(rem: List[Any], cur_env: Dict[int, Any]) -> int:
        if not rem:
            return 1
        best_i = 0
        best_cands: Optional[List[Tuple[Any, ...]]] = None
        for i, lit in enumerate(rem):
            cands = _select_candidates(lit, cur_env, idx)
            if not cands:
                return 0
            if best_cands is None or len(cands) < len(best_cands):
                best_cands = cands
                best_i = i
        lit = rem[best_i]
        rest = rem[:best_i] + rem[best_i + 1 :]
        total = 0
        assert best_cands is not None
        for ft in best_cands:
            nxt = unify_term_hashable(lit, ft, cur_env)
            if nxt is not None:
                total += solve(rest, nxt)
        return total

    return solve(lits, {})


def _count_tree_component(
    comp_vars: Set[int],
    comp_lits: List[Any],
    idx: FactIndex,
) -> Optional[int]:
    """
    If `comp_lits` forms an acyclic primal graph (tree after folding unary/self-loop
    and parallel 2-var literals), compute the exact homomorphic valuation count in
    O(|facts| * |comp_lits|) using bottom-up Tree DP. Returns None if cyclic or
    non-flat/high-arity (>2 vars in one literal) so caller falls back to backtracking.
    """
    if idx.has_duplicate_facts:
        return None
    if not all(_is_simple_flat_atom(l) for l in comp_lits):
        return None

    unary_lits: Dict[int, List[Any]] = defaultdict(list)
    edge_lits: Dict[Tuple[int, int], List[Any]] = defaultdict(list)

    for lit in comp_lits:
        vset: Set[int] = set()
        _collect_vars(lit, vset)
        if len(vset) == 1:
            u = next(iter(vset))
            unary_lits[u].append(lit)
        elif len(vset) == 2:
            u, v = sorted(vset)
            edge_lits[(u, v)].append(lit)
        else:
            return None

    # Check whether the undirected graph on comp_vars with edges edge_lits.keys() is a tree
    adj: Dict[int, List[int]] = {u: [] for u in comp_vars}
    for u, v in edge_lits.keys():
        adj[u].append(v)
        adj[v].append(u)

    if len(edge_lits) != len(comp_vars) - 1:
        return None  # Has cycle (or disconnected, though caller passes connected comp)

    # Verify single connected tree via BFS
    root = min(comp_vars)
    parent: Dict[int, Optional[int]] = {root: None}
    order: List[int] = [root]
    children: Dict[int, List[int]] = defaultdict(list)
    q_idx = 0
    while q_idx < len(order):
        u = order[q_idx]
        q_idx += 1
        for v in adj[u]:
            if v == parent[u]:
                continue
            if v in parent:
                return None  # Cycle
            parent[v] = u
            children[u].append(v)
            order.append(v)
    if len(order) != len(comp_vars):
        return None

    # Compute valid unary domain per variable (from unary_lits if present)
    unary_valid: Dict[int, Optional[Set[Any]]] = {}
    for u in comp_vars:
        ul = unary_lits.get(u, [])
        if not ul:
            unary_valid[u] = None
        else:
            valid_vals: Optional[Set[Any]] = None
            for lit in ul:
                cands = _select_candidates(lit, {}, idx)
                vals = set()
                for ft in cands:
                    env = unify_term_hashable(lit, ft, {})
                    if env is not None and u in env:
                        vals.add(env[u])
                valid_vals = vals if valid_vals is None else (valid_vals & vals)
            unary_valid[u] = valid_vals
            if not valid_vals:
                return 0

    # Precompute valid (u_val, v_val) pairs for each tree edge (u -> v)
    edge_pairs: Dict[Tuple[int, int], Dict[Any, List[Any]]] = {}
    for u in order:
        for v in children[u]:
            ekey = (min(u, v), max(u, v))
            lits_uv = edge_lits[ekey]
            # Pick most selective literal first
            best_lit = min(lits_uv, key=lambda l: len(_select_candidates(l, {}, idx)))
            other_lits = [l for l in lits_uv if l is not best_lit]
            uv_map: Dict[Any, List[Any]] = defaultdict(list)
            seen_pairs: Set[Tuple[Any, Any]] = set()
            u_dom = unary_valid[u]
            v_dom = unary_valid[v]
            for ft in _select_candidates(best_lit, {}, idx):
                env = unify_term_hashable(best_lit, ft, {})
                if env is None:
                    continue
                u_val = env[u]
                v_val = env[v]
                if u_dom is not None and u_val not in u_dom:
                    continue
                if v_dom is not None and v_val not in v_dom:
                    continue
                if (u_val, v_val) in seen_pairs:
                    continue
                ok = True
                for ol in other_lits:
                    # Check existence of match for ol under env
                    if not _exists_match([ol], env, idx):
                        ok = False
                        break
                if ok:
                    seen_pairs.add((u_val, v_val))
                    uv_map[u_val].append(v_val)
            if not uv_map:
                return 0
            edge_pairs[(u, v)] = uv_map

    # Bottom-up DP
    dp: Dict[int, Dict[Any, int]] = {}
    for u in reversed(order):
        ch = children[u]
        if not ch:
            if unary_valid[u] is not None:
                dp[u] = {val: 1 for val in unary_valid[u]}  # type: ignore[union-attr]
            else:
                p = parent[u]
                assert p is not None
                dp[u] = {vv: 1 for vlist in edge_pairs[(p, u)].values() for vv in vlist}
        else:
            # Build candidate u_vals from first child's edge_pairs
            first_c = ch[0]
            first_map = edge_pairs[(u, first_c)]
            u_counts: Dict[Any, int] = {}
            c0_dp = dp[first_c]
            for u_val, v_vals in first_map.items():
                s = sum(c0_dp.get(vv, 0) for vv in v_vals)
                if s > 0:
                    u_counts[u_val] = s
            for c in ch[1:]:
                c_map = edge_pairs[(u, c)]
                c_dp = dp[c]
                next_counts: Dict[Any, int] = {}
                for u_val, cur_cnt in u_counts.items():
                    v_vals = c_map.get(u_val)
                    if not v_vals:
                        continue
                    s = sum(c_dp.get(vv, 0) for vv in v_vals)
                    if s > 0:
                        next_counts[u_val] = cur_cnt * s
                u_counts = next_counts
                if not u_counts:
                    return 0
            dp[u] = u_counts

    return sum(dp[root].values())


def count_complete_valuations(conjunction: Sequence[Any], idx: FactIndex) -> int:
    """
    Count all distinct complete variable assignments (homomorphisms) satisfying
    `conjunction` against `idx`.
    """
    if not conjunction:
        return 1

    ground_lits: List[Any] = []
    lit_vars: List[Tuple[Any, Set[int]]] = []
    all_vars: Set[int] = set()
    for lit in conjunction:
        vs: Set[int] = set()
        _collect_vars(lit, vs)
        if not vs:
            ground_lits.append(lit)
        else:
            lit_vars.append((lit, vs))
            all_vars.update(vs)

    # Check ground literals first
    for gl in ground_lits:
        if not _exists_match([gl], {}, idx):
            return 0

    if not lit_vars:
        return 1

    # Partition variables into connected components via shared literals
    var_adj: Dict[int, Set[int]] = {v: set() for v in all_vars}
    for _, vs in lit_vars:
        vlist = list(vs)
        for v in vlist[1:]:
            var_adj[vlist[0]].add(v)
            var_adj[v].add(vlist[0])

    visited: Set[int] = set()
    total_product = 1
    for v in sorted(all_vars):
        if v in visited:
            continue
        comp_vars: Set[int] = set()
        stack = [v]
        visited.add(v)
        while stack:
            cur = stack.pop()
            comp_vars.add(cur)
            for nb in var_adj[cur]:
                if nb not in visited:
                    visited.add(nb)
                    stack.append(nb)
        comp_lits = [lit for lit, vs in lit_vars if vs & comp_vars]
        cnt = _count_tree_component(comp_vars, comp_lits, idx)
        if cnt is None:
            cnt = _count_component_backtrack(comp_lits, idx)
        total_product *= cnt
        if total_product == 0:
            return 0

    return total_product


def count_warmr_key_support(
    raw_body_stripped: Sequence[Any],
    idx: FactIndex,
    warmr_keys: Sequence[Any],
) -> Tuple[int, int, List[str]]:
    """
    Count distinct WARMR positive_example keys for which `(var 0) = key`
    has at least one satisfying assignment of `raw_body_stripped`.
    """
    key_hashables = [(sexpr_to_str(k), expr_to_hashable(k)) for k in warmr_keys]
    seen_keys: Set[str] = set()
    matched: List[str] = []
    for k_str, k_val in key_hashables:
        if k_str in seen_keys:
            continue
        seen_keys.add(k_str)
        if _exists_match(raw_body_stripped, {0: k_val}, idx):
            matched.append(k_str)
    return len(matched), len(seen_keys), sorted(matched)[:10]


def evaluate_pattern_support(
    canonical_body: Sequence[Any],
    facts: Sequence[Any],
    warmr_keys: Optional[Sequence[Any]] = None,
    fact_index: Optional[FactIndex] = None,
    warmr_raw_body_stripped: Optional[Sequence[Any]] = None,
) -> Dict[str, Any]:
    idx = fact_index if fact_index is not None else FactIndex(facts)
    valuations = count_complete_valuations(canonical_body, idx)
    res: Dict[str, Any] = {
        "complete_valuations": valuations,
    }
    if warmr_keys is not None:
        key_body = warmr_raw_body_stripped if warmr_raw_body_stripped is not None else canonical_body
        k_supp, tot_keys, sample = count_warmr_key_support(key_body, idx, warmr_keys)
        res["expected_warmr_key_support"] = k_supp
        res["total_keys"] = tot_keys
        res["matched_keys_sample"] = sample
    return res


# ---------------------------------------------------------------------------
# Pattern-set comparison & validation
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
    fact_index: Optional[FactIndex] = None,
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

    # Undefined (None) when both pattern sets are empty
    jaccard: Optional[float] = (len(common) / len(union)) if union else None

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

    idx = fact_index
    if idx is None and facts is not None:
        idx = FactIndex(facts)

    support_validations = []
    warmr_failures = 0
    pm_failures = 0
    warmr_invalid = 0
    pm_invalid = 0

    if idx is not None:
        for c in union:
            sample_pat = (w_by_canon.get(c) or pm_by_canon.get(c))[0]
            valuations = count_complete_valuations(sample_pat.canonical_body, idx)

            w_reps = []
            for x in w_by_canon.get(c, []):
                k_supp_info = None
                matches_w = None
                if warmr_keys is not None:
                    k_supp, tot_keys, sample_keys = count_warmr_key_support(
                        x.stripped_raw_body, idx, warmr_keys
                    )
                    k_supp_info = {
                        "expected_warmr_key_support": k_supp,
                        "total_keys": tot_keys,
                        "matched_keys_sample": sample_keys,
                    }
                    matches_w = (
                        x.reported_support == k_supp
                        and (
                            x.relative_support is None
                            or (
                                x.relative_support[0] == k_supp
                                and x.relative_support[1] == tot_keys
                            )
                        )
                    )
                    if not matches_w:
                        warmr_failures += 1
                meets_min = (x.reported_support >= min_support) if min_support is not None else True
                size_ok = (x.size == len(x.raw_body) and x.size > 0)
                if not meets_min or not size_ok:
                    warmr_invalid += 1
                w_reps.append(
                    {
                        "reported_support": x.reported_support,
                        "relative_support": list(x.relative_support) if x.relative_support else None,
                        "raw_body": sexpr_to_str(x.raw_body),
                        "meets_min_support": meets_min,
                        "size_valid": size_ok,
                        "expected_warmr": k_supp_info,
                        "matches_expected_warmr": matches_w,
                    }
                )

            pm_reps = []
            for x in pm_by_canon.get(c, []):
                matches_pm = (x.reported_support == valuations)
                if not matches_pm:
                    pm_failures += 1
                meets_min = (x.reported_support >= min_support) if min_support is not None else True
                size_ok = (x.size == len(x.raw_body) and x.size > 0)
                if not meets_min or not size_ok:
                    pm_invalid += 1
                pm_reps.append(
                    {
                        "reported_support": x.reported_support,
                        "raw_body": sexpr_to_str(x.raw_body),
                        "meets_min_support": meets_min,
                        "size_valid": size_ok,
                        "expected_valuations": valuations,
                        "matches_expected_valuations": matches_pm,
                    }
                )

            support_validations.append(
                {
                    "canonical_pattern": c,
                    "in_warmr": c in w_set,
                    "in_pm": c in pm_set,
                    "expected_valuations": valuations,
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
        "warmr_duplicates_removed": len(warmr_patterns) - len(w_set),
        "pm_duplicates_removed": len(pm_patterns) - len(pm_set),
        "exact_common_count": len(common),
        "warmr_only_count": len(w_only),
        "pm_only_count": len(pm_only),
        "union_count": len(union),
        "jaccard_similarity": jaccard,
        "warmr_support_validation_failures": warmr_failures,
        "pm_support_validation_failures": pm_failures,
        "warmr_invalid_pattern_count": warmr_invalid,
        "pm_invalid_pattern_count": pm_invalid,
        "warmr_internal_duplicates": w_dups,
        "pm_internal_duplicates": pm_dups,
        "exact_common_patterns": common,
        "warmr_only_patterns": w_only,
        "pm_only_patterns": pm_only,
        "matching_structure_same_support": matching_struct_same_support,
        "matching_structure_different_support": matching_struct_diff_support,
        "support_validations": support_validations,
    }

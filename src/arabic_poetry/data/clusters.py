"""Candidate pairs, confirmation and clusters (04 §6)."""
from __future__ import annotations

import hashlib
from collections import defaultdict
from dataclasses import dataclass, fields
from functools import lru_cache
from pathlib import Path

from ..domain import cluster_id, derive_seed
from . import text

P = 2**31 - 1


class ConfigInvalid(ValueError):
    pass


@dataclass(frozen=True)
class MatchConfig:
    """The matching profile. Values live in configs/data/matching.yaml only (no defaults here, so there is
    one copy to compare with parameters.yaml; check:design-copies does that)."""
    matching: str
    shingle_length: int
    minhash_permutations: int
    minhash_bands: int
    minhash_rows: int
    rare_bayt_max_df: int
    max_candidates_per_record: int
    accept_alternate_edition: float
    accept_excerpt_run: int
    accept_excerpt_share: float
    bayt_match_similarity: float
    review_similarity_floor: float
    bridge_review_component: int

    @classmethod
    def from_dict(cls, values: dict) -> "MatchConfig":
        names = {f.name for f in fields(cls)}
        if set(values) != names:
            raise ConfigInvalid(f"matching config keys differ: missing {sorted(names - set(values))}, "
                                f"unknown {sorted(set(values) - names)}")
        cfg = cls(**values)
        if cfg.matching != "match-v1":
            raise ConfigInvalid(f"only match-v1 is implemented, not {cfg.matching!r}")
        if cfg.minhash_bands * cfg.minhash_rows != cfg.minhash_permutations:
            raise ConfigInvalid("minhash_bands × minhash_rows must equal minhash_permutations")
        return cfg

    @classmethod
    def load(cls, path: Path) -> "MatchConfig":
        import yaml
        return cls.from_dict(yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {})


@dataclass
class Candidates:
    exact: set            # (a, b) with equal poem keys: auto-accepted same_poem edges
    candidates: set       # pairs to confirm (MinHash bands and rare bayts), after the per-record cap
    rare: set             # pairs that share a bayt held by at most rare_bayt_max_df poems
    stock: int            # bayt digests held by more poems: stock evidence only
    skipped: list         # pairs dropped by the cap, logged


def _h(s: str) -> int:
    return int.from_bytes(hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest(), "big") % P


def shingles(key: str, k: int) -> set[str]:
    flat = key.replace(" || ", " ").replace("\n", " ")
    return {flat[i:i + k] for i in range(max(1, len(flat) - k + 1))}


@lru_cache(maxsize=4)
def _coefficients(n: int) -> tuple[list[int], list[int]]:
    return ([derive_seed("split", purpose="minhash_a", i=i) % (P - 1) + 1 for i in range(n)],
            [derive_seed("split", purpose="minhash_b", i=i) % P for i in range(n)])


def signature(key: str, cfg: MatchConfig) -> list[int]:
    A, B = _coefficients(cfg.minhash_permutations)
    hs = [_h(s) for s in shingles(key, cfg.shingle_length)]
    return [min((A[i] * x + B[i]) % P for x in hs) for i in range(cfg.minhash_permutations)]


def band_values(sig: list[int], cfg: MatchConfig):
    return [",".join(map(str, sig[b * cfg.minhash_rows:(b + 1) * cfg.minhash_rows])) for b in range(cfg.minhash_bands)]


def candidate_pairs(poems, cfg: MatchConfig) -> Candidates:
    """Exact edges, rare-bayt pairs and MinHash band pairs (04 §6)."""
    keys = {p["poem_id"]: text.poem_key(p["bayts"]) for p in poems}
    by_digest = defaultdict(list)
    for pid, k in keys.items():
        by_digest[text.key_digest(k)].append(pid)
    exact = {tuple(sorted((a, b))) for ids in by_digest.values() for i, a in enumerate(ids) for b in ids[i + 1:]}
    bayt_df = defaultdict(set)
    for p in poems:
        for b in p["bayts"]:
            bayt_df[text.key_digest(text.bayt_key(b["sadr"], b["ajuz"]))].add(p["poem_id"])
    rare, stock = set(), 0
    for ids in bayt_df.values():
        if len(ids) > cfg.rare_bayt_max_df:
            stock += 1
            continue
        s = sorted(ids)
        rare |= {(a, b) for i, a in enumerate(s) for b in s[i + 1:]}
    cands = set(rare)
    bands = defaultdict(list)
    for pid, k in keys.items():
        for band, value in enumerate(band_values(signature(k, cfg), cfg)):
            bands[(band, value)].append(pid)
    for ids in bands.values():
        s = sorted(ids)
        cands |= {(a, b) for i, a in enumerate(s) for b in s[i + 1:]}
    per, kept, skipped = defaultdict(int), set(), []
    for a, b in sorted(cands - exact):
        if per[a] >= cfg.max_candidates_per_record or per[b] >= cfg.max_candidates_per_record:
            skipped.append((a, b))
            continue
        per[a] += 1
        per[b] += 1
        kept.add((a, b))
    return Candidates(exact, kept, rare - exact, stock, skipped)


def _similarity(a: str, b: str) -> float:
    from rapidfuzz.distance import Levenshtein
    return Levenshtein.normalized_similarity(a, b)


def longest_run(bayts_a, bayts_b, threshold: float) -> int:
    """Longest ordered run of consecutive bayts that match (bayt-key similarity ≥ threshold) in both poems."""
    ka = [text.bayt_key(b["sadr"], b["ajuz"]) for b in bayts_a]
    kb = [text.bayt_key(b["sadr"], b["ajuz"]) for b in bayts_b]
    best, prev = 0, [0] * (len(kb) + 1)
    for i in range(1, len(ka) + 1):
        cur = [0] * (len(kb) + 1)
        for j in range(1, len(kb) + 1):
            if _similarity(ka[i - 1], kb[j - 1]) >= threshold:
                cur[j] = prev[j - 1] + 1
                best = max(best, cur[j])
        prev = cur
    return best


def confirm(pa: dict, pb: dict, shared_rare_bayt: bool, cfg: MatchConfig) -> tuple[str, str | None]:
    """(decision, edge kind): accept / review / reject, following rules A1–A3 and R1 (starting values)."""
    ka, kb = text.poem_key(pa["bayts"]), text.poem_key(pb["bayts"])
    if ka == kb:
        return "accept", "same_poem"                                                       # A1
    sim = _similarity(ka, kb)
    if sim >= cfg.accept_alternate_edition and len(pa["bayts"]) >= 2 and len(pb["bayts"]) >= 2:
        return "accept", "alternate_edition"                                               # A2
    run = longest_run(pa["bayts"], pb["bayts"], cfg.bayt_match_similarity)
    shorter = min(len(pa["bayts"]), len(pb["bayts"]))
    if run >= cfg.accept_excerpt_run or (run >= 2 and run >= cfg.accept_excerpt_share * shorter):
        return "accept", "excerpt"                                                         # A3
    if shared_rare_bayt or cfg.review_similarity_floor <= sim < cfg.accept_alternate_edition:
        return "review", None                                                              # R1
    return "reject", None


def components(poem_ids, edges) -> list[list[str]]:
    """Union-find over accepted edges; each component sorted, components sorted by cluster ID."""
    parent = {p: p for p in poem_ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in edges:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    groups = defaultdict(list)
    for p in poem_ids:
        groups[find(p)].append(p)
    return sorted((sorted(g) for g in groups.values()), key=cluster_id)


def needs_bridge_review(members: list[str], accepted_edges, cfg: MatchConfig) -> bool:
    """A component over the size limit, or one held together by a single excerpt edge between two parts of
    at least 10 poems each."""
    if len(members) > cfg.bridge_review_component:
        return True
    inside = [(a, b, k) for a, b, k in accepted_edges if a in members and b in members]
    for a, b, k in inside:
        if k != "excerpt":
            continue
        rest = [(x, y) for x, y, _ in inside if (x, y) != (a, b)]
        parts = components(members, rest)
        if len(parts) == 2 and min(len(p) for p in parts) >= 10:
            return True
    return False

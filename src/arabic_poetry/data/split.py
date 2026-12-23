"""Clusters, assignment and the disjointness report (04 §6)."""
from __future__ import annotations

import unicodedata
from collections import Counter
from pathlib import Path

from .. import records
from ..domain import canonical_bytes, canonical_jsonl, cluster_id, derive_seed
from . import clusters as cl

PARTITIONS = ("train", "validation", "test")
ORDER = {p: i for i, p in enumerate(PARTITIONS)}


def load_aliases(path: Path) -> dict[str, str]:
    """data/poet_aliases.yaml: canonical poet ID -> the spellings sources use. Returns NFC spelling -> ID."""
    import yaml
    table = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    out = {}
    for canonical, spellings in table.items():
        if not isinstance(canonical, str) or not canonical.replace("-", "").isalnum() or canonical != canonical.lower():
            raise ValueError(f"poet ID {canonical!r} must be lowercase letters, digits and hyphens")
        for s in spellings or []:
            key = unicodedata.normalize("NFC", s)
            if out.setdefault(key, canonical) != canonical:
                raise ValueError(f"{s!r} maps to both {out[key]} and {canonical}")
    return out


def poet_resolver(aliases: dict[str, str]):
    """A record's canonical poet: its label's canonical value, else the alias table's entry for its original."""
    def poet_of(poem) -> str | None:
        label = poem.get("poet") or {}
        if label.get("canonical"):
            return label["canonical"]
        original = label.get("original")
        return aliases.get(unicodedata.normalize("NFC", original)) if isinstance(original, str) else None
    return poet_of


def assign(clusters, split_seed: int, targets: dict, holdout_poets: set, permitted, poet_of) -> dict:
    """clusters: dicts with id and members (poem records). permitted(poem) tells whether a member may enter
    train or validation. Returns cluster_id -> (partition | 'excluded', reason)."""
    out, rest = {}, []
    for c in clusters:
        poets = {poet_of(m) for m in c["members"]}
        if poets & holdout_poets:
            if None in poets:
                out[c["id"]] = ("excluded", "unknown_poet_for_holdout")
            elif poets <= holdout_poets:
                out[c["id"]] = ("poet_holdout", None)
            else:
                out[c["id"]] = ("excluded", "cross_poet_cluster")
        elif any(not permitted(m) for m in c["members"]):
            out[c["id"]] = ("excluded", "unpermissioned")
        else:
            rest.append(c)
    bayts = {c["id"]: sum(len(m["bayts"]) for m in c["members"]) for c in rest}
    meter_of = {c["id"]: dominant_meter(c) for c in rest}
    total = sum(bayts.values()) or 1
    meter_total = Counter()
    for c in rest:
        meter_total[meter_of[c["id"]]] += bayts[c["id"]]
    got, got_m = Counter(), {p: Counter() for p in PARTITIONS}
    for c in sorted(rest, key=lambda c: (-bayts[c["id"]], derive_seed("split", split_seed=split_seed, cluster_id=c["id"]))):
        m = meter_of[c["id"]]
        score = {p: (targets[p] * total - got[p]) / total + (targets[p] * meter_total[m] - got_m[p][m]) / meter_total[m]
                 for p in PARTITIONS}
        best = max(PARTITIONS, key=lambda p: (score[p], -ORDER[p]))       # ties: train, validation, test
        out[c["id"]] = (best, None)
        got[best] += bayts[c["id"]]
        got_m[best][m] += bayts[c["id"]]
    return out


def dominant_meter(cluster) -> str | None:
    counts = Counter()
    for m in cluster["members"]:
        counts[(m.get("meter") or {}).get("canonical")] += len(m["bayts"])
    return max(sorted(counts, key=str), key=lambda k: counts[k]) if counts else None


def disjointness(assignments: dict, clusters, holdout_poets: set, permitted, poet_of) -> dict:
    """One partition per record; no holdout poet outside poet_holdout; nothing unpermissioned in train or
    validation."""
    problems, seen = [], {}
    for c in clusters:
        part = assignments[c["id"]][0]
        for m in c["members"]:
            if seen.setdefault(m["poem_id"], part) != part:
                problems.append(f"{m['poem_id']} in two partitions")
            if poet_of(m) in holdout_poets and part not in ("poet_holdout", "excluded"):
                problems.append(f"{m['poem_id']}: holdout poet in {part}")
            if part in ("train", "validation") and not permitted(m):
                problems.append(f"{m['poem_id']}: unpermissioned in {part}")
    counts = Counter(p for p, _ in assignments.values())
    return {"ok": not problems, "problems": problems, "clusters_per_partition": dict(sorted(counts.items()))}


def build(poems, match: cl.MatchConfig, split_seed: int, targets: dict, holdout_poets: set, permitted, poet_of):
    """The partition package's files and summary. Identical inputs give byte-identical files."""
    by_id = {p["poem_id"]: p for p in poems}
    found = cl.candidate_pairs(poems, match)
    edges = [(a, b, "same_poem") for a, b in sorted(found.exact)]                       # A1, auto-accepted
    reviews = [{"a": a, "b": b, "decision": "skipped_cap"} for a, b in found.skipped]
    for a, b in sorted(found.candidates):
        decision, kind = cl.confirm(by_id[a], by_id[b], (a, b) in found.rare, match)
        if decision == "accept":
            edges.append((a, b, kind))
        else:
            reviews.append({"a": a, "b": b, "decision": decision})
    edges.sort()
    comps = cl.components(sorted(by_id), [(a, b) for a, b, _ in edges])
    clusters = [{"id": cluster_id(c), "members": [by_id[m] for m in c],
                 "bridge_review": cl.needs_bridge_review(c, edges, match)} for c in comps]
    assigned = assign(clusters, split_seed, targets, holdout_poets, permitted, poet_of)
    rows = sorted(({"schema_version": 1, "poem_id": m["poem_id"], "record_version": m["record_version"],
                    "cluster_id": c["id"], "partition": assigned[c["id"]][0], "reason": assigned[c["id"]][1]}
                   for c in clusters for m in c["members"]), key=lambda r: (r["poem_id"], r["record_version"]))
    for r in rows:
        records.validate(r, "split-assignment")
    report = disjointness(assigned, clusters, holdout_poets, permitted, poet_of)
    report.update({"stock_bayts": found.stock, "skipped_candidates": len(found.skipped),
                   "bridge_reviews": sum(c["bridge_review"] for c in clusters)})
    files = {"edges.jsonl": canonical_jsonl([{"a": a, "b": b, "kind": k} for a, b, k in edges]),
             "pair_reviews.jsonl": canonical_jsonl(sorted(reviews, key=lambda r: (r["a"], r["b"]))),
             "clusters.jsonl": canonical_jsonl([{"cluster_id": c["id"], "members": [m["poem_id"] for m in c["members"]],
                                                 "bridge_review": c["bridge_review"]} for c in clusters]),
             "split_assignments.jsonl": canonical_jsonl(rows),
             "disjointness.json": canonical_bytes(report)}
    summary = {"poems": len(poems), "clusters": len(clusters), "edges": len(edges), "pair_reviews": len(reviews),
               "partitions": dict(sorted(Counter(r["partition"] for r in rows).items()))}
    return files, summary, report

"""Training and external reference indexes (04 §7): SQLite, built in staging, probed, opened read-only."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from . import clusters as cl
from . import text

ROLES = ("training", "external_reference")

# The known-distinct probe: two bayts written for this check (not from any source), so no index may hit them.
DISTINCT_PROBE = [{"sadr": "تجربة فحص الفهرس الأولى", "ajuz": "سطر لا يوجد في أي ديوان"},
                  {"sadr": "تجربة فحص الفهرس الثانية", "ajuz": "كلمات كتبت لهذا الاختبار"}]


def build(path: Path, poems, role: str, profile: dict, cfg: cl.MatchConfig) -> None:
    if role not in ROLES:
        raise ValueError(role)
    con = sqlite3.connect(path)
    with con:
        con.execute("CREATE TABLE exact_keys(kind TEXT, digest TEXT, poem_id TEXT, record_version INTEGER, "
                    "bayt_index INTEGER, char_start INTEGER, char_end INTEGER)")
        con.execute("CREATE TABLE postings(band INTEGER, value TEXT, poem_id TEXT)")
        con.execute("CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT)")
        for p in sorted(poems, key=lambda p: p["poem_id"]):
            key = text.poem_key(p["bayts"])
            con.execute("INSERT INTO exact_keys VALUES ('poem', ?, ?, ?, NULL, 0, ?)",
                        (text.key_digest(key), p["poem_id"], p["record_version"], len(key)))
            pos = 0
            for i, b in enumerate(p["bayts"]):
                bk = text.bayt_key(b["sadr"], b["ajuz"])
                con.execute("INSERT INTO exact_keys VALUES ('bayt', ?, ?, ?, ?, ?, ?)",
                            (text.key_digest(bk), p["poem_id"], p["record_version"], i, pos, pos + len(bk)))
                pos += len(bk) + 1
            for band, value in enumerate(cl.band_values(cl.signature(key, cfg), cfg)):
                con.execute("INSERT INTO postings VALUES (?, ?, ?)", (band, value, p["poem_id"]))
        for k, v in sorted({"role": role, **{k: str(v) for k, v in profile.items()}}.items()):
            con.execute("INSERT INTO meta VALUES (?, ?)", (k, v))
    con.close()


def open_read_only(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True)


def lookup(con: sqlite3.Connection, bayts, cfg: cl.MatchConfig) -> dict:
    """Exact poem and bayt hits and MinHash band hits for a candidate. Hits carry IDs and spans, never text."""
    key = text.poem_key(bayts)
    poem_hits = [r[0] for r in con.execute("SELECT poem_id FROM exact_keys WHERE kind='poem' AND digest=?",
                                           (text.key_digest(key),))]
    bayt_hits = []
    for i, b in enumerate(bayts):
        d = text.key_digest(text.bayt_key(b["sadr"], b["ajuz"]))
        bayt_hits += [{"bayt": i, "poem_id": r[0], "bayt_index": r[1]} for r in
                      con.execute("SELECT poem_id, bayt_index FROM exact_keys WHERE kind='bayt' AND digest=?", (d,))]
    band_hits = set()
    for band, value in enumerate(cl.band_values(cl.signature(key, cfg), cfg)):
        band_hits |= {r[0] for r in con.execute("SELECT poem_id FROM postings WHERE band=? AND value=?", (band, value))}
    return {"poem": sorted(poem_hits), "bayts": bayt_hits, "bands": sorted(band_hits)}


def probes(con: sqlite3.Connection, known_copy, known_distinct, cfg: cl.MatchConfig) -> dict:
    """Before publishing: a known copy must hit and a known distinct poem must not."""
    copy_hit = bool(lookup(con, known_copy, cfg)["poem"])
    distinct = lookup(con, known_distinct, cfg)
    distinct_hit = bool(distinct["poem"] or distinct["bayts"])
    return {"known_copy_hit": copy_hit, "known_distinct_hit": distinct_hit, "passed": copy_hit and not distinct_hit}


def exclusions(reference, training, cfg: cl.MatchConfig):
    """External reference clusters linked to training by an accepted edge are dropped (04 §7). Returns the
    reference poems to index and one exclusion row per dropped cluster, with the edge evidence."""
    from ..domain import cluster_id
    ref_ids = {p["poem_id"] for p in reference}
    train_ids = {p["poem_id"] for p in training}
    if ref_ids & train_ids:
        raise ValueError("a poem ID is in both the reference and the training set")
    by_id = {p["poem_id"]: p for p in [*reference, *training]}
    found = cl.candidate_pairs([*reference, *training], cfg)
    ref_edges, cross = [], []
    for a, b in sorted(found.exact | found.candidates):
        kind = "same_poem" if (a, b) in found.exact else cl.confirm(by_id[a], by_id[b], (a, b) in found.rare, cfg)[1]
        if kind is None:
            continue
        if a in ref_ids and b in ref_ids:
            ref_edges.append((a, b))
        elif (a in ref_ids) != (b in ref_ids):
            r, t = (a, b) if a in ref_ids else (b, a)
            cross.append({"reference": r, "training": t, "kind": kind})
    dropped, rows = set(), []
    for members in cl.components(sorted(ref_ids), ref_edges):
        evidence = [e for e in cross if e["reference"] in members]
        if evidence:
            dropped |= set(members)
            rows.append({"cluster_id": cluster_id(members), "members": members, "evidence": evidence})
    return [p for p in reference if p["poem_id"] not in dropped], rows

"""The verifier on real verse from many poets (the Wikisource pages, 23 Dec): ṭawīl and kāmil recall, and passes in
the wrong meter, with the readings of the personal profile, with and without CATT (D-0040). Counts only.

Labels come from the verifier itself, so they are split from what is measured: a poem's meter is decided from its
even bayts (1st, 3rd, ...) as the poet marked them, under D-0036's rule with CAMeL Tools alone, and every measure is
taken on its odd bayts. A poem is ṭawīl when at least half of its even bayts pass ṭawīl and at most 5% pass kāmil;
kāmil the other way round; "neither" when at most 5% pass either; otherwise unclear. Kāmil passes in "neither"
poems are reported apart: a rajaz bayt is also an all-muḍmar kāmil bayt, so they are not all false.

Odd bayts are measured as the poet marked them and with the marks removed, each with CAMeL Tools alone and, with
--catt, with CATT beside it (the studio's readings). `--labels=<report.json>[,<report.json>...]` takes each poem's
label from an earlier report instead, so that two versions of the verifier are measured on the same poems. The
report lists every pass in the wrong meter by page id and bayt number (no text), for checking by hand.

`--profile=<verifier yaml>` measures another profile than the personal one, `--bare-only` skips the marked text,
and `--catt-alternatives=N` takes up to N readings from CATT, for trying settings on the studio's kind of input.

Usage (an environment with camel_tools and its data; --catt needs onnxruntime and catt-tashkeel):
    PYTHONPATH=src python tools/measurements/verify_wikisource.py <bayts.jsonl> <out.json> [--catt] [--shard=i/n]
        [--labels=<report.json>,...] [--profile=<yaml>] [--bare-only] [--catt-alternatives=N]
"""
import json
import sys
import time
import unicodedata
from collections import Counter
from pathlib import Path

import yaml

from arabic_poetry.verification import camel, meter as M, readings as R

REPO = Path(__file__).resolve().parents[2]
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
CATT = "--catt" in sys.argv[1:]
SHARD = next((tuple(map(int, a.split("=")[1].split("/"))) for a in sys.argv[1:] if a.startswith("--shard=")), (0, 1))
LABELS = next(([Path(x) for x in a.split("=", 1)[1].split(",")] for a in sys.argv[1:] if a.startswith("--labels=")), [])
PROFILE = next((Path(a.split("=", 1)[1]) for a in sys.argv[1:] if a.startswith("--profile=")),
               REPO / "configs" / "verification" / "personal-two-meter.yaml")
BARE_ONLY = "--bare-only" in sys.argv[1:]
CATT_K = next((int(a.split("=", 1)[1]) for a in sys.argv[1:] if a.startswith("--catt-alternatives=")), 1)
MIN_SHARE, MIN_BAYTS = 0.3, 4
METERS = ("taweel", "kamil")


def verdict(g, meter_id, pair, first: bool) -> str:
    """A bayt alone; only the poem's first bayt may have taṣrīʿ (P-0056)."""
    if any(h.reasons and not h.patterns for h in pair):
        return M.UNCERTAIN
    return M.check_meter_existential(g, meter_id, [pair], starts_poem=first).outcome


def halves(s, a, provider, profile):
    return (R.half_patterns(s, R.propose_readings(s, provider, profile), "sadr", profile),
            R.half_patterns(a, R.propose_readings(a, provider, profile), "ajuz", profile))


def label(passes: dict, n: int) -> str:
    t, k = passes["taweel"] / n, passes["kamil"] / n
    if t >= 0.5 and k <= 0.05:
        return "taweel"
    if k >= 0.5 and t <= 0.05:
        return "kamil"
    if t <= 0.05 and k <= 0.05:
        return "neither"
    return "unclear"


def main():
    src, out = Path(ARGS[0]), Path(ARGS[1])
    t0 = time.perf_counter()
    cfg = yaml.safe_load(PROFILE.read_text(encoding="utf-8"))
    base = camel.CamelMLE(top=cfg["search"]["retrieval_bound"])
    profile = R.profile_from(cfg, base.profile)
    measured = {"camel": base}
    if CATT:
        from arabic_poetry.verification import diacritizer as D
        dcfg = yaml.safe_load((REPO / cfg["diacritizer"]).read_text(encoding="utf-8"))
        measured["camel+catt"] = D.WithDiacritizer(base, D.CattEO(dcfg), dcfg["name"], alternatives=CATT_K)
    g = M.load()
    poems = [json.loads(x) for x in src.read_text(encoding="utf-8").splitlines()]
    poems = [p for p in poems if p["marked_share"] >= MIN_SHARE and len(p["bayts"]) >= MIN_BAYTS]
    poems = [p for i, p in enumerate(poems) if i % SHARD[1] == SHARD[0]]
    labels, rows = Counter(), {k: Counter() for k in measured}
    marked_rows, by_poet, by_poem, wrong = {k: Counter() for k in measured}, {}, {}, []
    given = {}
    if LABELS:
        for path in LABELS:                                            # one report per shard, comma-separated
            given.update(json.loads(path.read_text(encoding="utf-8"))["labels by poem"])
    for p in poems:
        even = [b for i, b in enumerate(p["bayts"]) if i % 2 == 0]
        odd = [b for i, b in enumerate(p["bayts"]) if i % 2 == 1]
        if LABELS:
            lab = given[str(p["pageid"])]
        else:
            passes = Counter()
            for j, (s, a) in enumerate(even):
                pair = halves(unicodedata.normalize("NFC", s), unicodedata.normalize("NFC", a), base, profile)
                for m in METERS:
                    passes[m] += verdict(g, m, pair, j == 0) == M.PASS
            lab = label(passes, len(even))
        by_poem[str(p["pageid"])] = lab
        labels[lab] += 1
        labels[f"{lab} bayts measured"] += len(odd)
        if lab == "unclear":
            continue
        by_poet.setdefault(p["poet"], Counter())[lab] += 1
        for j, (s, a) in enumerate(odd):
            s, a = unicodedata.normalize("NFC", s), unicodedata.normalize("NFC", a)
            n = 2 * j + 2                                              # the bayt's number in the poem, from 1
            for name, provider in ({} if BARE_ONLY else measured).items():  # the odd bayt as the poet marked it
                pair = halves(s, a, provider, profile)
                for m in METERS:
                    v = verdict(g, m, pair, False)                     # an odd bayt is never the first
                    marked_rows[name][f"{lab} poems, {m}: {v}"] += 1
                    if v == M.PASS and m != lab:
                        wrong.append([p["pageid"], n, "marked " + name, m])
            bs, ba = R.strip_marks(s), R.strip_marks(a)
            for name, provider in measured.items():
                pair = halves(bs, ba, provider, profile)
                for m in METERS:
                    v = verdict(g, m, pair, False)
                    rows[name][f"{lab} poems, {m}: {v}"] += 1
                    if v == M.PASS and m != lab:
                        wrong.append([p["pageid"], n, name, m])
    report = {"source": src.name, "shard": f"{SHARD[0]}/{SHARD[1]}", "profile file": PROFILE.name, "min_marked_share": MIN_SHARE,
              "min_bayts": MIN_BAYTS, "profile": profile.__dict__, "poems": len(poems), "labels": dict(sorted(labels.items())),
              "marked odd bayts": {k: dict(sorted(v.items())) for k, v in marked_rows.items()},
              "bare odd bayts": {k: dict(sorted(v.items())) for k, v in rows.items()},
              "labels by poet": {k: dict(v) for k, v in sorted(by_poet.items())},
              "labels by poem": by_poem, "labels from": [x.name for x in LABELS] or "even bayts",
              "wrong-meter passes (page id, bayt number, readings, meter)": wrong,
              "seconds": round(time.perf_counter() - t0, 1)}
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(out, report["seconds"])


if __name__ == "__main__":
    main()

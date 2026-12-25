"""The friend's marks on the fourth page, scored by the rules D-0049 and D-0050 wrote down before he marked it.

    python tools/measurements/compare_ab_marks.py <page key.json> <marks.json> <reading surprise.json> <out.json> <out.md>
        [--judge=<judge.json>]

marks.json is the text the page's copy button gives, word for word. The key says which poem of a pair Claude wrote and
whose tashkīl each bayt showed; the surprise file (reading_plausibility.py on the third page's run) holds CATT's
surprise at the checker's reading of Fanar's bayts. With --judge (claude_judge.py assess), the judge model's verdicts
are set beside his.

The rules:
- D-0049, the rewrite: taken up if he names Claude's poem closer to the subject in more pairs than Fanar's, and marks at
  most one more of Claude's bayts broken than of Fanar's.
- D-0049, the reader: among the bayts whose tashkīl was drawn between two readings, the share he marks right, Claude's
  against the checker's; the studio shows Claude's only if its share is higher.
- P-0066: a checker reading above 36 nats of surprise may be rejected; scored on Fanar's bayts the checker passes.
- D-0050, the judge: it may choose among poems if it names his better poem in at least six pairs, and in more pairs
  than a judge that always named Claude's would.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

NATS = 36.0
WRITERS = ("claude", "fanar")


def choices(key: dict, marks: dict, question: str) -> dict:
    """{request: writer, "same" or None}: his a or b turned into who wrote that poem."""
    out = {}
    for req, labels in sorted(key["pairs"].items()):
        v = (marks.get(f"pair.{req}") or {}).get(question)
        out[req] = labels.get(v, v if v == "same" else None)
    return out


def share(n: int, of: int) -> str:
    return f"{n} of {of}" + (f" ({n / of:.0%})" if of else "")


def score(key: dict, sent: dict, surprise: dict, judge: dict | None = None) -> dict:
    if sent.get("page") != key["page"]:
        raise SystemExit(f"these marks are for {sent.get('page')}, not {key['page']}")
    marks = sent["marks"]
    picks = {q: choices(key, marks, q) for q in ("subject", "poetry")}
    tally = {q: {w: sum(v == w for v in p.values()) for w in (*WRITERS, "same", None)} for q, p in picks.items()}
    tally = {q: {("no answer" if w is None else w): n for w, n in t.items()} for q, t in tally.items()}
    meter = {w: Counter() for w in WRITERS}
    readers = {s: Counter() for s in ("claude", "checker")}
    every = Counter()
    flagged = {"above": Counter(), "at or below": Counter()}
    nats = {r["key"]: r["surprise"] for r in surprise["rows"] if r.get("surprise") is not None}
    for k, b in key["bayts"].items():
        m = marks.get(k) or {}
        met = {"ok": "scans", "broken": "broken", "unsure": "unsure"}.get(m.get("meter"), "not marked")
        tash = {"ok": "right", "wrong": "wrong"}.get(m.get("tashkil"), "not marked")
        meter[b["poem"]][met] += 1
        every[(b["poem"], b["source"], tash)] += 1
        if b["drawn"]:
            readers[b["source"]][tash] += 1
        if b["poem"] == "fanar":
            s = nats.get(f"{k.split('.')[0]}.{key['draw']}.{b['position']}")     # the bayts the checker passes have one
            if s is not None:
                flagged["above" if s > NATS else "at or below"][met] += 1
    rate = {s: (c["right"] / (c["right"] + c["wrong"]) if c["right"] + c["wrong"] else None) for s, c in readers.items()}
    closer = tally["subject"]["claude"] > tally["subject"]["fanar"]
    safe = meter["claude"]["broken"] <= meter["fanar"]["broken"] + 1
    out = {"page": key["page"], "judge of these marks": "one friend who knows ʿarūḍ, informally (D-0034)",
           "closer to the subject": tally["subject"], "better poetry": tally["poetry"],
           "meter": {w: dict(meter[w]) for w in WRITERS},
           "tashkīl, the bayts drawn between two readings": {s: dict(c) for s, c in readers.items()},
           "tashkīl, every bayt": {" / ".join(k): n for k, n in sorted(every.items())},
           "surprise of the checker's reading, Fanar's bayts it passes": {k: dict(v) for k, v in flagged.items()},
           "decisions": {
               "the studio takes up Claude's rewrite (D-0049)": closer and safe,
               "Claude's poem closer to the subject in more pairs": closer,
               "at most one more of its bayts broken": safe,
               "the studio shows Claude's tashkīl (D-0049)":
                   None if None in rate.values() else rate["claude"] > rate["checker"]},
           "pairs": {r: {q: picks[q][r] for q in picks} for r in picks["subject"]},
           "notes": {k: v for k, v in sent.get("notes", {}).items() if v}}
    if judge:
        if judge["page"] != key["page"]:
            raise SystemExit("the judge saw another page")
        rows, agree = {}, {}
        for r in picks["poetry"]:
            rows[r] = {q: judge["pairs"][r][q]["verdict"] for q in ("subject", "poetry", "image", "language")}
        for his, hers in (("subject", "subject"), ("poetry", "poetry"), ("poetry", "image"), ("poetry", "language")):
            named = [r for r, w in picks[his].items() if w in WRITERS]
            agree[f"his {his}, its {hers}"] = {
                "pairs he decides": len(named), "it names the same poem": sum(rows[r][hers] == picks[his][r] for r in named),
                "a judge always naming Claude's would": sum(picks[his][r] == "claude" for r in named)}
        a = agree["his poetry, its poetry"]
        lopsided = min(tally["poetry"][w] for w in WRITERS) <= 1
        out["judge model"] = {"model": judge["model"], "verdicts": rows, "agreement": agree}
        out["decisions"]["the judge may choose among poems (D-0050)"] = (
            a["it names the same poem"] >= 6 and a["it names the same poem"] > a["a judge always naming Claude's would"])
        out["decisions"]["his choices leave the judge untested (one writer in nearly every pair)"] = lopsided
    return out


def page(out: dict, name: str) -> str:
    row = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"
    s, p, m = out["closer to the subject"], out["better poetry"], out["meter"]
    cols = ("claude", "fanar", "same", "no answer")
    read = out["tashkīl, the bayts drawn between two readings"]
    flag = out["surprise of the checker's reading, Fanar's bayts it passes"]
    word = lambda v: {True: "yes", False: "no", None: "not enough marks"}[v]
    lines = [f"""# The friend's marks on the fourth page, by the rules written before them

The judge is one friend of Yahia's who knows ʿarūḍ, marking informally (D-0034), on eight pairs and 48 bayts. The rules are
D-0049's and D-0050's, scored by `tools/measurements/compare_ab_marks.py`; every number is counted from `{name}`.

## Which poem

| He names | Claude's | Fanar's | same | no answer |
| --- | ---: | ---: | ---: | ---: |
{row('closer to the subject', *(s[c] for c in cols))}
{row('better poetry', *(p[c] for c in cols))}

## Meter

| Bayts by | scans | broken | unsure | not marked |
| --- | ---: | ---: | ---: | ---: |""",
             *(row(w.capitalize(), *(m[w].get(c, 0) for c in ("scans", "broken", "unsure", "not marked"))) for w in WRITERS),
             """
## Tashkīl

Where Claude's reading and the checker's both scan and differ, the page showed one of the two, drawn by the salt:

| Shown | right | wrong | not marked | right, of those marked |
| --- | ---: | ---: | ---: | ---: |""",
             *(row({"claude": "Claude's", "checker": "the checker's"}[w], *(c.get(x, 0) for x in ("right", "wrong", "not marked")),
                   share(c.get("right", 0), c.get("right", 0) + c.get("wrong", 0))) for w, c in read.items()),
             f"""
## Strained readings (P-0066)

Fanar's bayts that the checker passes, by CATT's surprise at the reading it scanned them with:

| Surprise | scans | broken | unsure | not marked |
| --- | ---: | ---: | ---: | ---: |""",
             *(row(f"{k} {NATS:.0f} nats", *(c.get(x, 0) for x in ("scans", "broken", "unsure", "not marked"))) for k, c in flag.items())]
    if "judge model" in out:
        j = out["judge model"]
        lines += [f"""
## The judge model ({j['model']})

| Question | Pairs he decides | it names the same poem | always naming Claude's would |
| --- | ---: | ---: | ---: |""",
                  *(row(q, *a.values()) for q, a in j["agreement"].items())]
    lines += ["\n## Decisions\n", *(f"- {k}: {word(v)}" for k, v in out["decisions"].items())]
    if out["notes"]:
        lines += ["\n## His notes\n", *(f"- {k}: {v}" for k, v in out["notes"].items())]
    return "\n".join(lines) + "\n"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    pos = [a for a in argv if not a.startswith("--")]
    opt = dict(a[2:].split("=", 1) for a in argv if a.startswith("--") and "=" in a)
    load = lambda q: json.loads(Path(q).read_text(encoding="utf-8"))
    out = score(load(pos[0]), load(pos[1]), load(pos[2]), load(opt["judge"]) if "judge" in opt else None)
    Path(pos[3]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    Path(pos[4]).write_text(page(out, Path(pos[3]).name), encoding="utf-8", newline="\n")
    print(json.dumps(out["decisions"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

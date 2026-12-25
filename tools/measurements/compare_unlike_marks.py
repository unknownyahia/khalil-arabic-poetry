"""The friend's marks on the fifth page, scored by the rules D-0051 wrote down before the page existed.

    python tools/measurements/compare_unlike_marks.py <page key.json> <marks.json> <out.json> <out.md> [--judge=<judge.json>]

marks.json is the text the page's copy button gives, word for word. The key (tools/handoffs/unlike_review_page.py) says
which poem of a pair is today's rewrite (D-0049) and which is one of five unlike poems. With --judge (claude_judge.py
assess), the judge model's verdicts are set beside his.

The rules:
- The studio asks for five poems, unless he names today's rewrite the better poetry in more pairs than the other, or the
  closer to the subject in at least two more.
- The judge may choose among poems if it names his better poem in at least six pairs, and in more pairs than a judge that
  always named the same way of asking.
- The poems he would publish as they are, are counted and reported, with no pass mark.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from compare_ab_marks import choices

WAYS = ("unlike", "rewrite")
QUESTIONS = {"subject": "closer to the subject", "image": "better image", "language": "better language", "poetry": "better poetry"}


def score(key: dict, sent: dict, judge: dict | None = None) -> dict:
    if sent.get("page") != key["page"]:
        raise SystemExit(f"these marks are for {sent.get('page')}, not {key['page']}")
    marks = sent["marks"]
    picks = {q: choices(key, marks, q) for q in QUESTIONS}
    tally = {q: {**{w: sum(v == w for v in p.values()) for w in (*WAYS, "same")}, "no answer": sum(v is None for v in p.values())}
             for q, p in picks.items()}
    publish = {w: {"yes": 0, "no": 0, "no answer": 0} for w in WAYS}
    for req, labels in key["pairs"].items():
        for label, way in labels.items():
            said = (marks.get(f"poem.{req}.{label}") or {}).get("publish")
            publish[way][{"ok": "yes", "wrong": "no"}.get(said, "no answer")] += 1
    flagged = {w: [k for k, b in key["bayts"].items() if b["poem"] == w and (marks.get(k) or {}).get("flag") == "wrong"] for w in WAYS}
    bayts = {w: sum(b["poem"] == w for b in key["bayts"].values()) for w in WAYS}
    poetry, subject = tally["poetry"], tally["subject"]
    out = {"page": key["page"], "judge of these marks": "one friend who knows ʿarūḍ, informally (D-0034)",
           "he names": {QUESTIONS[q]: t for q, t in tally.items()},
           "he would publish as it is": publish,
           "bayts with a mistake": {w: {"marked": flagged[w], "of": bayts[w]} for w in WAYS},
           "decisions": {"the studio asks for five unlike poems (D-0051)":
                         poetry["unlike"] >= poetry["rewrite"] and subject["rewrite"] - subject["unlike"] < 2},
           "pairs": {r: {q: picks[q][r] for q in picks} for r in picks["poetry"]},
           "notes": {k: v for k, v in sent.get("notes", {}).items() if v}}
    if judge:
        if judge["page"] != key["page"]:
            raise SystemExit("the judge saw another page")
        agree = {}
        for q in QUESTIONS:
            named = [r for r, w in picks[q].items() if w in WAYS]
            agree[q] = {"pairs he decides": len(named),
                        "it names the same poem": sum(judge["pairs"][r][q]["verdict"] == picks[q][r] for r in named),
                        "always naming one way would, at best": max(sum(picks[q][r] == w for r in named) for w in WAYS)}
        a = agree["poetry"]
        out["judge model"] = {"model": judge["model"], "agreement": agree,
                              "verdicts": {r: {q: judge["pairs"][r][q]["verdict"] for q in QUESTIONS} for r in key["pairs"]}}
        out["decisions"]["the judge may choose among poems (D-0050)"] = (
            a["it names the same poem"] >= 6 and a["it names the same poem"] > a["always naming one way would, at best"])
    return out


def page(out: dict, name: str) -> str:
    row = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"
    label = {"unlike": "One of five unlike poems", "rewrite": "Today's rewrite"}
    lines = [f"""# The friend's marks on the fifth page, by the rules written before it

The judge is one friend of Yahia's who knows ʿarūḍ, marking informally (D-0034), on eight pairs of poems that Claude wrote.
The rules are D-0051's and D-0050's, scored by `tools/measurements/compare_unlike_marks.py`; every number is counted from
`{name}`.

## Which poem

| He names | One of the five | Today's rewrite | same | no answer |
| --- | ---: | ---: | ---: | ---: |""",
             *(row(q, t["unlike"], t["rewrite"], t["same"], t["no answer"]) for q, t in out["he names"].items()),
             """
## Would he publish it as it is?

| | yes | no | no answer | bayts he marked wrong |
| --- | ---: | ---: | ---: | ---: |""",
             *(row(label[w], *(out["he would publish as it is"][w][k] for k in ("yes", "no", "no answer")),
                   f"{len(out['bayts with a mistake'][w]['marked'])} of {out['bayts with a mistake'][w]['of']}") for w in WAYS)]
    if "judge model" in out:
        lines += [f"""
## The judge model ({out['judge model']['model']})

| Question | Pairs he decides | it names the same poem | always naming one way would, at best |
| --- | ---: | ---: | ---: |""",
                  *(row(QUESTIONS[q], *a.values()) for q, a in out["judge model"]["agreement"].items())]
    lines += ["\n## Decisions\n", *(f"- {k}: {'yes' if v else 'no'}" for k, v in out["decisions"].items())]
    if out["notes"]:
        lines += ["\n## His notes\n", *(f"- {k}: {v}" for k, v in out["notes"].items())]
    return "\n".join(lines) + "\n"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    pos = [a for a in argv if not a.startswith("--")]
    opt = dict(a[2:].split("=", 1) for a in argv if a.startswith("--") and "=" in a)
    load = lambda q: json.loads(Path(q).read_text(encoding="utf-8"))
    out = score(load(pos[0]), load(pos[1]), load(opt["judge"]) if "judge" in opt else None)
    Path(pos[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    Path(pos[3]).write_text(page(out, Path(pos[2]).name), encoding="utf-8", newline="\n")
    print(json.dumps(out["decisions"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

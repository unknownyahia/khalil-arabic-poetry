"""A judge model on the pairs of the friend's page, to see which of its judgements can be trusted (D-0050).

    python tools/llm/claude_judge.py prepare <page key.json> <rewrite.json> <requests.jsonl> [--runs=3]
    python ask_claude.py <requests.jsonl> <responses.jsonl>               # on the computer that holds the key
    python tools/llm/claude_judge.py assess <requests.jsonl> <responses.jsonl> <page key.json> <out.json>

Claude Sonnet 5.6, which wrote none of the poems, sees each pair of the page (tools/handoffs/ab_review_page.py) as the
friend sees it, tashkīl included, and answers his two questions, and the second again in its two parts, image and
language. The page's key says who wrote what; it is used here and in `assess`, never sent. Each pair goes in both
orders, `runs` times each, because models favour a place. `assess` turns every answer back into the poem's writer: the
verdict is the writer named in at least four of the six, else none. The friend's marks are set beside it by
tools/measurements/compare_ab_marks.py.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "src"), str(Path(__file__).resolve().parent)]

import claude_trial as T  # noqa: E402

PROMPT_VERSION = 1
QUESTIONS = ("subject", "poetry", "image", "language")
NEEDED = 2 / 3                               # of a pair's answers: four of six

SYSTEM = """You judge pairs of short poems in classical Arabic, as a well-read reader of Arabic verse would. Both poems of a
pair were written for the same request: a subject, a meter and a rhyme letter. You are not told who wrote them.

Another tool checks the meter, so do not weigh it. The vowel marks were added by different readers and can be wrong:
judge the words, not the marks. Do not reward length, rare words or the number of figures of speech.

Answer four questions, each with a, b or same:
- subject (أقرب إلى الموضوع): which poem is closer to the requested subject.
- poetry (أجود شعرًا، الصورة واللغة): which is the better poetry, its image and its language together.
- image (الصورة الشعرية): which has the fresher and clearer poetic image.
- language (اللغة): whose Arabic is sounder and more eloquent.

why: one short sentence in Arabic on what decided it. Answer with the JSON object only."""

SCHEMA = {
    "type": "object",
    "properties": {**{q: {"type": "string", "enum": ["a", "b", "same"]} for q in QUESTIONS}, "why": {"type": "string"}},
    "required": [*QUESTIONS, "why"],
    "additionalProperties": False}


def poem_text(key: dict, req: str, label: str) -> str:
    bayts = sorted((b["position"], b["reading"]) for k, b in key["bayts"].items() if k.startswith(f"{req}.{label}."))
    return "\n".join(f"{i}. {s} ⁂ {a}" for i, (s, a) in bayts)


def prepare(key: dict, rewrite: dict, out: Path, runs: int, source: dict) -> dict:
    requests = {r["id"]: r["request"] for r in rewrite["rows"]}
    settings = T.settings_line("judge", SYSTEM, SCHEMA, PROMPT_VERSION, {**source, "runs": runs, "task": "judge the page's pairs (D-0050)"})
    items = []
    for req in sorted(key["pairs"]):
        rq = requests[f"{req}.{key['draw']}"]
        for order in ("ab", "ba"):
            shown = "\n\n".join(f"Poem {name}:\n{poem_text(key, req, label)}" for name, label in zip("ab", order))
            for n in range(1, runs + 1):
                items.append({"id": f"{req}.{order}.{n}",
                              "user": f"Requested subject: «{rq['subject']}». Meter: {T.METERS[rq['meter_id']]}. Rhyme letter: "
                                      f"{rq['rawi']}.\n\n{shown}"})
    out.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in [settings, *items]) + "\n", encoding="utf-8", newline="\n")
    return {"requests": len(items)}


def assess(requests: list, answers: dict, key: dict) -> dict:
    settings, items = requests[0], requests[1:]
    votes = {req: {q: Counter() for q in QUESTIONS} for req in sorted(key["pairs"])}
    first, whys, unusable = {q: Counter() for q in QUESTIONS}, {req: [] for req in votes}, []
    for item in items:
        a = answers.get(item["id"])
        try:
            got = json.loads(a["text"]) if a and a["stop_reason"] == "end_turn" else None
        except json.JSONDecodeError:
            got = None
        if got is None:
            unusable.append(item["id"])
            continue
        req, order, _ = item["id"].split(".")
        for q in QUESTIONS:                                          # poem "a" of the prompt is the page's order[0]
            v = got[q]
            votes[req][q]["same" if v == "same" else key["pairs"][req][order["ab".index(v)]]] += 1
            first[q][{"a": "first", "b": "second"}.get(v, "same")] += 1
        whys[req].append(got["why"])
    rows = {}
    for req, by_q in votes.items():
        rows[req] = {q: {"votes": dict(c), "verdict": next((w for w, n in c.items() if n >= NEEDED * sum(c.values()) and
                                                            sum(c.values()) >= 4), None)} for q, c in by_q.items()}
        rows[req]["why"] = whys[req]
    return {"model": settings["model"], "prompt_version": settings["prompt_version"], "source": settings["source"],
            "page": key["page"], "requests": len(items), "unusable": unusable,
            "usd": round(sum(answers[x["id"]].get("usd", 0.0) for x in items if x["id"] in answers), 4),
            "verdicts": {q: dict(Counter(str(rows[r][q]["verdict"]) for r in rows)) for q in QUESTIONS},
            "poem named, by its place in the prompt": {q: dict(first[q]) for q in QUESTIONS}, "pairs": rows}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    pos = [a for a in argv if not a.startswith("--")]
    opt = dict(a[2:].split("=", 1) for a in argv if a.startswith("--") and "=" in a)
    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    if pos[0] == "prepare":
        print(json.dumps(prepare(load(pos[1]), load(pos[2]), Path(pos[3]), int(opt.get("runs", 3)),
                                 {"key": Path(pos[1]).name, "sha256": sha(pos[1])})))
    elif pos[0] == "assess":
        requests = [json.loads(x) for x in Path(pos[1]).read_text(encoding="utf-8").splitlines() if x.strip()]
        if requests[0]["source"]["sha256"] != sha(pos[3]):
            raise SystemExit("the requests were made from another key")
        out = assess(requests, T.last_answers(Path(pos[2])), load(pos[3]))
        Path(pos[4]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps({k: v for k, v in out.items() if k != "pairs"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

"""Five unlike poems for one request, each with the model's own likelihood, kept only if every bayt passes (D-0050).

    python tools/llm/claude_variety.py prepare <poems.jsonl> <requests.jsonl> [--draws=2] [--alone] [--seen=<variety.json>]
    python ask_claude.py <requests.jsonl> <responses.jsonl>               # on the computer that holds the key
    python tools/llm/claude_variety.py assess <requests.jsonl> <responses.jsonl> <poems.jsonl> <bank.json>
        <rewrite.json> <out.json>
    python tools/llm/claude_variety.py report <out.json> <responses.jsonl> <out.md> [--images=<repeats.json>]

Claude's two rewrites for one request open on the same word in 5 of 8 requests (tools/measurements/predictability.py).
`prepare` sends the requests of claude_edit.py (D-0049) with one change, the asking: five whole poems, unlike one
another, from the unlikely end of what the model would write (verbalized sampling, arXiv 2510.01171). `assess` puts
each poem to the studio's chooser bayt by bayt, in Claude's marks; a poem passes when every bayt does. It then counts
sameness as D-0050 wrote it down: over every pair of passing poems from the two requests on one subject, the share
that open on the same word and the halves they share, beside the same counts for <rewrite.json>, today's rewrites.
`picked` is the passing poem the salt draws for each request, for the friend's next page.

--alone asks from the subject alone, without Fanar's draft, and --seen names, in each subject's second request, the
images that an earlier report of `assess` holds for that subject, so that they are not used again (D-0051).
"""
from __future__ import annotations

import hashlib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "src"), str(REPO / "tools" / "measurements"), str(Path(__file__).resolve().parent)]

import claude_edit as E  # noqa: E402
import claude_trial as T  # noqa: E402

PROMPT_VERSION = 1
POEMS = 5
SALT = "khalil-variety-1"

TEXT = """You are a master poet and prosodist of classical Arabic: ʿarūḍ, grammar and rhetoric. {opening}

Asked for a single poem, you would give the most expected one. Do not give it here. Give five that a reader would never
take for the same poem: each built on another image, seen from another angle and opening on another word. Take them
from the tails of what you could write: give each poem its likelihood, the probability from 0 to 1 that you would have
written it if you had been asked for a single poem, and keep every likelihood below 0.10. Unlike does not mean obscure:
each poem is plainly about the requested subject, and a reader of classical verse can picture its images.

For each poem: image, its central image in a few Arabic words; likelihood; and its bayts in order. For each bayt:
- sadr and ajuz: the two halves with full tashkīl on every letter, case endings included, exactly as the bayt is read
  in the meter. A prosody checker scans your marks as written, so a mark that breaks the meter fails the bayt. Write
  the rhyme word's final vowel as its short vowel mark, and add no letter for its lengthening.
- feet: the bayt's feet (tafʿīlāt) as you scan it, the two halves separated by ⁂.

Every bayt must scan in the requested meter, and the bayts of one poem share one ending (ʿarūḍ and ḍarb). Each ends on
the rawī, on a rhyme word that no other bayt of its poem ends on. Write fresh verse: never copy or closely echo a known
poem.{keep}

Answer with the JSON object only."""
SYSTEM = TEXT.format(opening="""Another model wrote a
short poem for a request, in the requested meter and rhyme letter (rawī), but it was never told the subject. Write
five different poems on the requested subject, each of them a rewrite of that poem in the same meter and rawī, with
the same number of bayts.""", keep=" Keep from the draft whatever serves the subject (words, images, rhyme words) and change the rest.")

# The same text from the subject alone (D-0051)
SYSTEM_ALONE = TEXT.format(opening="""Write five different poems on
the requested subject, each in the requested meter and rhyme letter (rawī), with the requested number of bayts.""", keep="")

SCHEMA = {
    "type": "object",
    "properties": {"poems": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "image": {"type": "string"}, "likelihood": {"type": "number"},
            "bayts": {"type": "array", "items": {
                "type": "object",
                "properties": {"sadr": {"type": "string"}, "ajuz": {"type": "string"}, "feet": {"type": "string"}},
                "required": ["sadr", "ajuz", "feet"], "additionalProperties": False}}},
        "required": ["image", "likelihood", "bayts"], "additionalProperties": False}}},
    "required": ["poems"],
    "additionalProperties": False}


def prompt(p: dict, alone: bool = False, seen: list = ()) -> str:
    draft = "\n".join(f"{i}. {s} ⁂ {a}" for i, (s, a) in enumerate(p["lines"], 1))
    parts = [E.head(p["request"])] + ([] if alone else [f"The draft, by a model that was not told the subject:\n{draft}"])
    if seen:
        parts.append("This subject already has poems on the images below. Build none of the five on one of them or on a near "
                     "relative of one:\n" + "\n".join(f"- {x}" for x in seen))
    return "\n\n".join([*parts, f"Write {POEMS} poems of {len(p['lines'])} bayts each."])


def prepare(poems_path: Path, out: Path, draws: int, model_key: str = "primary", alone: bool = False,
            seen: Path | None = None) -> dict:
    raw = poems_path.read_bytes()
    source = {"poems": poems_path.name, "sha256": hashlib.sha256(raw).hexdigest(), "draws": draws,
              "task": "five unlike poems with likelihoods (D-0050)"}
    images = {}
    if alone:
        source.update(task="five unlike poems from the subject alone (D-0051)", draft=False)
    if seen:
        source["images already used, named in each subject's second request"] = seen.name
        for r in json.loads(seen.read_text(encoding="utf-8"))["rows"]:
            images.setdefault(r["id"].split(".")[0], []).extend(x["image"] for x in r["poems"])
    settings = T.settings_line(model_key, SYSTEM_ALONE if alone else SYSTEM, SCHEMA, PROMPT_VERSION, source, request="variety_request")
    items = [{"id": E.poem_id(p), "user": prompt(p, alone, images.get(p["request_id"][-2:], []) if p["draw"] else [])}
             for p in map(json.loads, raw.decode("utf-8").splitlines())
             if p["draw"] < draws and p["lines"] and all(s and a for s, a in p["lines"])]
    out.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in [settings, *items]) + "\n", encoding="utf-8")
    return {"requests": len(items)}


def check_poem(studio, rq: dict, bayts: list, wanted: int) -> dict:
    """The poem's bayts put to the studio's chooser in order, each after the ones before it, in Claude's marks."""
    lines = [[b.get("sadr", ""), b.get("ajuz", "")] for b in bayts]
    out = {"lines": lines, "failed": []}
    if len(lines) != wanted:
        out["failed"].append({"position": None, "why": f"{len(lines)} bayts instead of {wanted}"})
    choose = studio.chooser(rq["meter_id"], rq["rawi"])
    for i, pair in enumerate(lines):
        c = choose(i, pair, 0.0, lines[:i])
        if not c["done"]:
            out["failed"].append({"position": i + 1, "why": E.why(studio, rq, i, pair, c) if all(pair) else "an empty half"})
    out["passes"] = not out["failed"]
    return out


def opening(lines: list) -> str:
    from predictability import bare
    return (bare(lines[0][0]).split() or [""])[0]


def shared_halves(a: list, b: list) -> int:
    """The halves of poem a that repeat a half of poem b, folded and within two letters, as the baseline counts them."""
    from arabic_poetry.generation.copies import key, near
    return sum(any(near(key(x), key(y)) for q in b for y in q) for p in a for x in p)


def sameness(poems_by_request: dict) -> dict:
    """Over every pair of poems from two different requests on one subject. poems_by_request: {"01.0": [lines, ...]}"""
    rows = {}
    for req in sorted({r.split(".")[0] for r in poems_by_request}):
        a, b = (poems_by_request.get(f"{req}.{d}", []) for d in (0, 1))
        pairs = [(x, y) for x in a for y in b]
        rows[req] = {"pairs": len(pairs), "same opening word": sum(opening(x) == opening(y) for x, y in pairs),
                     "halves shared": sum(shared_halves(x, y) for x, y in pairs)}
    n = sum(r["pairs"] for r in rows.values())
    return {"pairs of poems": n, **{k: sum(r[k] for r in rows.values()) for k in ("same opening word", "halves shared")},
            "share opening on the same word": round(sum(r["same opening word"] for r in rows.values()) / n, 4) if n else None,
            "halves shared per pair": round(sum(r["halves shared"] for r in rows.values()) / n, 4) if n else None,
            "by subject": rows}


def draw(key: str, n: int) -> int:
    """Which of n poems the salt draws for a request."""
    return int.from_bytes(hashlib.sha256(f"{SALT}:{key}".encode("utf-8")).digest()[:4], "big") % n


def assess(requests: list, answers: dict, poems: dict, rewrite: dict, studio, log=lambda s: None) -> dict:
    settings, items = requests[0], requests[1:]
    rows, tally = [], Counter()
    for item in items:
        req, d = item["id"].split(".")
        p = poems[(f"dev-readiness-{req}", int(d))]
        a = answers.get(item["id"])
        row = {"id": item["id"], "request": p["request"], "poems": []}
        got = None
        if a and a.get("stop_reason") == "end_turn":
            try:
                got = json.loads(a["text"])["poems"]
            except (json.JSONDecodeError, KeyError):
                pass
        if got is None:
            row["problem"] = "not answered" if not a else f"unusable answer ({a.get('stop_reason')})"
        for n, poem in enumerate((got or [])[:POEMS], 1):
            res = check_poem(studio, p["request"], poem["bayts"], len(p["lines"]))
            row["poems"].append({"poem": n, "image": poem["image"], "likelihood": poem["likelihood"], **res})
            tally["poems"] += 1
            tally["poems passing whole"] += res["passes"]
            tally["bayts"] += len(res["lines"])
            tally["bayts failing"] += sum(f["position"] is not None for f in res["failed"])
            tally["likelihoods below 0.10"] += poem["likelihood"] < 0.10
        ok = [x["poem"] for x in row["poems"] if x["passes"]]
        row["passing"], row["picked"] = ok, ok[draw(item["id"], len(ok))] if ok else None
        row["different opening words"] = len({opening(x["lines"]) for x in row["poems"]})
        rows.append(row)
        log(f"{item['id']}: {len(ok)} of {len(row['poems'])} poems pass")
    passing = {r["id"]: [x["lines"] for x in r["poems"] if x["passes"]] for r in rows}
    today = {r["id"]: [[b["pair"] for b in r["bayts"]]] for r in rewrite["rows"]}
    fewest = min(len(r["passing"]) for r in rows)
    now, base = sameness(passing), sameness(today)
    return {"model": settings["model"], "prompt_version": settings["prompt_version"], "source": settings["source"],
            "requests": len(items), "usd": round(sum(answers[x["id"]].get("usd", 0.0) for x in items if x["id"] in answers), 4),
            "counts": dict(tally), "fewest passing poems for a request": fewest,
            "sameness, five unlike poems": now, "sameness, today's rewrites": base,
            "D-0050's tests": {
                "at least two passing poems for every request": fewest >= 2,
                "at most 30% of pairs open on the same word": now["pairs of poems"] > 0 and now["share opening on the same word"] <= 0.30,
                "fewer halves shared per pair than today": now["pairs of poems"] > 0
                and now["halves shared per pair"] < base["halves shared per pair"]},
            "opening words of the passing poems": dict(Counter(opening(x) for xs in passing.values() for x in xs).most_common()),
            "rows": rows}


def images(out: dict, repeats: dict, name: str) -> str:
    """The images of a subject's second request that repeat an earlier one, as read by hand into repeats.json."""
    text = {f"{r['id']}#{x['poem']}": x["image"] for r in out["rows"] for x in r["poems"]}
    lines = ["", "## Images", "", repeats["what"] + ".", ""]
    for title, by_subject in repeats.items():
        if title.partition(":")[0] not in name or not isinstance(by_subject, dict):
            continue
        found = [p for v in by_subject.values() for p in v]
        lines.append(f"- {title.partition(': ')[2]}: {len(found)} of {sum(k.split('#')[0].endswith('.1') for k in text)}")
        lines += [f"  - {a} «{text[a]}» repeats {b} «{text[b]}»" for a, b in found]
    return "\n".join(lines) + "\n"


def report(out: dict, responses: list, name: str) -> str:
    c, now, base = out["counts"], out["sameness, five unlike poems"], out["sameness, today's rewrites"]
    secs = [x["seconds"] for x in responses]
    tokens = [sum(x["usage"][k] for x in responses) for k in ("input_tokens", "output_tokens")]
    why = Counter(w.split(",")[0] if w.startswith("the ") else w.split("«")[0].strip() for r in out["rows"] for x in r["poems"]
                  for f in x["failed"] for w in f["why"].split("; "))
    pct = lambda v: "—" if v is None else f"{v:.1%}"
    line = lambda n, s: (f"| {n} | {s['pairs of poems']} | {s['same opening word']} ({pct(s['share opening on the same word'])}) | "
                         f"{s['halves shared']} ({s['halves shared per pair']}) |")
    top = ", ".join(f"«{w}» {n}" for w, n in list(out["opening words of the passing poems"].items())[:6])
    alone = out["source"].get("draft") is False
    head = f"""# Five unlike poems for each request{' from the subject alone (D-0051)' if alone else ' (D-0050)'}

{out['model']}, prompt version {out['prompt_version']}, on the {'requests' if alone else 'drafts'} of `{out['source']['poems']}` (sha256
{out['source']['sha256'][:12]}, draws below {out['source']['draws']}): the requests of today's rewrite (D-0049), asked for five poems
unlike one another with their likelihoods."""
    if alone:
        head += """ Claude is not shown Fanar's draft, and each subject's second request names the
ten images that D-0050's answers used for it."""
    return head + f""" Every bayt was put to the studio's chooser in Claude's marks; a poem passes
when all its bayts do. Counted from `{name}` by `tools/llm/claude_variety.py report`.

- Requests: {out['requests']}; poems: {c.get('poems', 0)}, passing whole: {c.get('poems passing whole', 0)}; bayts: {c.get('bayts', 0)}, failing: {c.get('bayts failing', 0)}.
- Fewest passing poems for a request: {out['fewest passing poems for a request']}.
- Likelihoods below 0.10, as asked: {c.get('likelihoods below 0.10', 0)} of {c.get('poems', 0)}.
- Cost: ${out['usd']:.2f} ({tokens[0]} input and {tokens[1]} output tokens); seconds per answer, median {statistics.median(secs):.1f}, longest {max(secs):.1f}.

## Sameness

Over every pair of poems from the two requests on one subject:

| | Pairs of poems | Open on the same word | Halves shared (per pair) |
| --- | ---: | ---: | ---: |
{line("Today's rewrites", base)}
{line("Five unlike poems, those that pass", now)}

The most common opening words of the passing poems: {top}.

## The tests written before the answers

{chr(10).join(f"- {k}: {'yes' if v else 'no'}" for k, v in out["D-0050's tests"].items())}

## Why bayts failed

{chr(10).join(f"- {w}: {n}" for w, n in why.most_common()) or "- none failed"}
"""


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    pos = [a for a in argv if not a.startswith("--")]
    opt = dict(a[2:].split("=", 1) for a in argv if a.startswith("--") and "=" in a)
    read = lambda path: [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    if pos[0] == "prepare":
        print(json.dumps(prepare(Path(pos[1]), Path(pos[2]), int(opt.get("draws", 2)), opt.get("model", "primary"),
                                 "--alone" in argv, Path(opt["seen"]) if "seen" in opt else None)))
    elif pos[0] == "assess":
        poems = {(p["request_id"], p["draw"]): p for p in read(pos[3])}
        bank = Path(pos[4])
        out = assess(read(pos[1]), T.last_answers(Path(pos[2])), poems, json.loads(Path(pos[5]).read_text(encoding="utf-8")),
                     E.provider_and_studio(bank), lambda s: print(s, flush=True))
        out["bank"] = {"file": bank.name, "sha256": hashlib.sha256(bank.read_bytes()).hexdigest()}
        Path(pos[6]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(json.dumps({k: v for k, v in out.items() if k != "rows"}, ensure_ascii=False, indent=1))
    elif pos[0] == "report":
        out = json.loads(Path(pos[1]).read_text(encoding="utf-8"))
        text = report(out, [r for r in read(pos[2]) if r.get("final", True)], Path(pos[1]).name)
        if "images" in opt:
            text += images(out, json.loads(Path(opt["images"]).read_text(encoding="utf-8")), Path(pos[1]).name)
        Path(pos[3]).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()

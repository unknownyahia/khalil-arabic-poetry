"""Claude rewrites Fanar-2-Diwan's poems on the requested subject, and the studio's own chooser keeps a bayt only if
it passes in Claude's marks (D-0049).

    python tools/llm/claude_edit.py prepare <poems.jsonl> <requests.jsonl> [--draws=2]
    python ask_claude.py <requests.jsonl> <responses.jsonl>               # on the computer that holds the key
    python tools/llm/claude_edit.py assess <requests.jsonl> <responses.jsonl> <poems.jsonl> <bank.json> <out.json>
    python tools/llm/claude_edit.py report <out.json> <responses.jsonl> <out.md>

Fanar is never told a request's subject, only one of its model card's topics (configs/external/fanar-2-diwan.yaml),
and choosing among its attempts cannot bring the subject in (docs/measurements/2026-12-24-claude-trial-3.md). So
`prepare` gives Claude, for each poem of a run (draws below --draws), the request and the poem Fanar wrote, and asks
for it rewritten (`SCHEMA`): one to three versions of each bayt, best first, each with full tashkīl and its feet.

`assess` runs the studio's chooser (D-0041) on the versions in Claude's order and keeps, for each bayt, the first it
would stop on: meter passed in the family of the bayts kept before it, rawī passed, a rhyme word not used before,
and no half of the bank's real verse (P-0060). Claude's marks bind (D-0027), so a pass rests on Claude's own reading.
Each poem is then checked whole as the studio checks a poem, in Claude's marks and in the bare letters, where the
checker finds its own reading (P-0067). When no version of a bayt passes, `assess` appends to the requests file a
second-round request for that poem (id `<poem>.r2`): the bayts kept, the versions that failed and what the checker
found in each, so the same ask command, run again, sends only those. A bayt that fails both rounds keeps Fanar's
bayt, and the output says so.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import claude_trial as T  # noqa: E402
from arabic_poetry.verification import readings as R  # noqa: E402

PROMPT_VERSION = 1
METERS = T.METERS
MAX_VERSIONS = 3

SYSTEM = """You are a master poet and prosodist of classical Arabic: ʿarūḍ, grammar and rhetoric. Another model wrote a
short poem for a request, in the requested meter and rhyme letter (rawī), but it was never told the subject. Rewrite
the poem into a good poem on the requested subject, in the same meter and rawī, with the same number of bayts.

For each bayt asked for, in order, give one to three versions, best first:
- sadr and ajuz: the two halves with full tashkīl on every letter, case endings included, exactly as the bayt is read
  in the meter. A prosody checker scans your marks as written, so a mark that breaks the meter fails the bayt. Write
  the rhyme word's final vowel as its short vowel mark, and add no letter for its lengthening.
- feet: the bayt's feet (tafʿīlāt) as you scan it, the two halves separated by ⁂.
And for the bayt: from_draft, whether your first version keeps the draft's bayt as it was (kept), changes some of its
words (edited), or is new (replaced).

Every version must scan in the requested meter, with the same ending (ʿarūḍ and ḍarb) as the bayts before it; end on
the rawī; and end on a rhyme word that no other bayt of the poem ends on. Write fresh verse: never copy or closely
echo a known poem. Keep from the draft whatever serves the subject (words, images, rhyme words) and change the rest.
Each bayt's versions follow the first version of the bayts before it, unless you are told which bayts are kept.

note: one sentence in Arabic on what the poem says. Answer with the JSON object only."""

SCHEMA = {
    "type": "object",
    "properties": {
        "bayts": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "position": {"type": "integer"},
                "from_draft": {"type": "string", "enum": ["kept", "edited", "replaced"]},
                "versions": {"type": "array", "items": {
                    "type": "object",
                    "properties": {"sadr": {"type": "string"}, "ajuz": {"type": "string"}, "feet": {"type": "string"}},
                    "required": ["sadr", "ajuz", "feet"], "additionalProperties": False}}},
            "required": ["position", "from_draft", "versions"], "additionalProperties": False}},
        "note": {"type": "string"}},
    "required": ["bayts", "note"],
    "additionalProperties": False}


def poem_id(p: dict) -> str:
    return f"{p['request_id'][-2:]}.{p['draw']}"


def head(rq: dict) -> str:
    return (f"Request: meter {METERS[rq['meter_id']]}, rawī {rq['rawi']}, subject «{rq['subject']}», "
            f"{rq['bayt_count']} bayts.")


def first_prompt(p: dict) -> str:
    draft = "\n".join(f"{i}. {s} ⁂ {a}" for i, (s, a) in enumerate(p["lines"], 1))
    return (f"{head(p['request'])}\n\nThe draft, by a model that was not told the subject:\n{draft}\n\n"
            f"Rewrite all {len(p['lines'])} bayts.")


def prepare(poems_path: Path, out: Path, draws: int, model_key: str = "primary") -> dict:
    raw = poems_path.read_bytes()
    settings = T.settings_line(model_key, SYSTEM, SCHEMA, PROMPT_VERSION,
                               {"poems": poems_path.name, "sha256": hashlib.sha256(raw).hexdigest(), "draws": draws,
                                "task": "rewrite on the subject (D-0049)"})
    items = []
    for line in raw.decode("utf-8").splitlines():
        p = json.loads(line)
        if p["draw"] < draws and p["lines"] and all(s and a for s, a in p["lines"]):
            items.append({"id": poem_id(p), "user": first_prompt(p)})
    out.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in [settings, *items]) + "\n", encoding="utf-8", newline="\n")
    return {"requests": len(items)}


def parsed(answer: dict | None) -> dict | None:
    """{position: {"from_draft", "versions"}, "note": ...} from an answer that ended normally and parses, else None."""
    if not answer or answer.get("stop_reason") != "end_turn":
        return None
    try:
        d = json.loads(answer["text"])
    except json.JSONDecodeError:
        return None
    out = {"note": d.get("note", "")}
    for b in d.get("bayts", []):
        if isinstance(b.get("position"), int) and b["position"] not in out:
            out[b["position"]] = {"from_draft": b.get("from_draft"),
                                  "versions": [v for v in b.get("versions", []) if v.get("sadr") and v.get("ajuz")]}
    return out


def syllables(pattern: str) -> str:
    from arabic_poetry.studio.app import marks
    return marks(pattern)


def why(studio, rq: dict, i: int, pair, c: dict) -> str:
    """What the checker found in a version it did not stop on, in words Claude can act on."""
    from arabic_poetry.studio.app import ending
    from arabic_poetry.verification import meter as M
    from arabic_poetry.verification import verifier as V
    if c.get("copy"):
        return "a half repeats a half of known verse"
    found = []
    if c["meter"] == "pass" and not c["in_family"]:
        found.append("it scans, but not with the same ending (ʿarūḍ and ḍarb) as the bayts kept before it")
    elif c["meter"] != "pass":
        ev = V.verify([tuple(pair)], rq["meter_id"], rq["rawi"], studio.provider, studio.profile, studio.grammar,
                      starts_poem=i == 0)["bayts"][0]
        for h, name in (("sadr", "ṣadr"), ("ajuz", "ʿajuz")):
            pats = [x["pattern"] for x in ev[h]["patterns"]]
            if not pats:
                found.append(f"the checker could not read the {name} with these marks")
            elif not any(M.feet_of(studio.grammar, rq["meter_id"], x, h, i == 0) for x in pats):
                found.append(f"the {name}, as marked, reads {syllables(pats[0])}, which is no form of "
                             f"{METERS[rq['meter_id']]}'s {name}")
        if not found:
            found.append("each half scans, but the two halves do not make one form of the meter together")
    if c["rawi"] != "pass":
        found.append(f"it does not end on the rawī {rq['rawi']}")
    if not c["new_rhyme_word"]:
        found.append(f"its rhyme word «{ending(pair[1])}» ends another bayt")
    return "; ".join(found) or "it did not pass"


def retry_prompt(p: dict, kept: dict, failed: dict) -> str:
    """kept: {position: marked pair}; failed: {position: [(pair, why)]}."""
    keep = "\n".join(f"{k}. {s} ⁂ {a}" for k, (s, a) in sorted(kept.items())) or "(none)"
    tried = "\n".join(f"Bayt {k}:\n" + "\n".join(f"- {s} ⁂ {a}: {w}" for (s, a), w in rows)
                      for k, rows in sorted(failed.items()))
    which = ", ".join(str(k) for k in sorted(failed))
    return (f"{head(p['request'])}\n\nYour rewrite. These bayts passed the checker and are kept:\n{keep}\n\n"
            f"Every version of these bayts failed the checker, for the reason given:\n{tried}\n\n"
            f"Write bayt {which} again: one to three new versions of each, best first, to fit with the kept bayts. "
            f"Answer for bayt {which} only.")


def assess(requests: list, answers: dict, poems: dict, studio) -> tuple[dict, list]:
    """(the assessment, the second-round requests to add)."""
    settings, items = requests[0], requests[1:]
    asked = {x["id"] for x in items}
    rows, more, tally = [], [], Counter()
    for item in (x for x in items if not x["id"].endswith(".r2")):
        req, draw = item["id"].split(".")
        p = poems[(f"dev-readiness-{req}", int(draw))]
        rq = p["request"]
        first, second = parsed(answers.get(item["id"])), parsed(answers.get(item["id"] + ".r2"))
        row = {"id": item["id"], "request": rq, "draft": p["lines"], "note": (first or {}).get("note"), "bayts": []}
        if first is None:
            row["problem"] = "no usable answer" if item["id"] in answers else "not answered"
            rows.append(row)
            tally["poems without an answer"] += 1
            continue
        choose = studio.chooser(rq["meter_id"], rq["rawi"])
        chosen, failed = [], {}
        for k in range(1, len(p["lines"]) + 1):
            tried = [{"round": rnd, "version": n, "pair": [v["sadr"], v["ajuz"]], "feet": v["feet"],
                      "from_draft": got[k]["from_draft"]}
                     for rnd, got in ((1, first), (2, second)) if got and k in got
                     for n, v in enumerate(got[k]["versions"][:MAX_VERSIONS], 1)]
            before = [b["pair"] for b in chosen]
            pick = None
            for t in tried:
                c = choose(k - 1, t["pair"], 0.0, before)
                t["verdict"] = {x: c[x] for x in ("meter", "rawi", "in_family", "new_rhyme_word", "copy") if x in c}
                if c["done"] and pick is None:
                    pick = t
                elif not c["done"]:
                    t["why"] = why(studio, rq, k - 1, t["pair"], c)
                tally[f"round {t['round']} versions"] += 1
                tally[f"round {t['round']} versions passing"] += bool(c["done"])
            if pick:
                bayt = {"position": k, "source": f"claude round {pick['round']} version {pick['version']}",
                        "from_draft": pick["from_draft"], "pair": pick["pair"]}
            else:
                bayt = {"position": k, "source": "fanar", "from_draft": None, "pair": list(p["lines"][k - 1])}
                if tried and not any(t["round"] == 2 for t in tried):
                    failed[k] = [(t["pair"], t["why"]) for t in tried if t["round"] == 1]
            bayt["tried"] = tried
            chosen.append(bayt)
            tally[f"bayts from {bayt['source'].rsplit(' version', 1)[0]}"] += 1
            if pick:
                tally[f"kept Claude bayts {pick['from_draft']}"] += 1
        row["bayts"] = chosen
        lines = [b["pair"] for b in chosen]
        marked = studio.check(lines, rq["meter_id"], rq["rawi"])
        bare = studio.check([[T.letters(h) for h in pair] for pair in lines], rq["meter_id"], rq["rawi"])
        row["whole_in_marks"] = {"meter": marked["meter"], "rawi": marked["rawi"]}
        row["checker_on_letters"] = {"meter": bare["meter"], "rawi": bare["rawi"],
                                     "bayts": [{"meter": b["meter"], "rawi": b["rawi"], "reading": b.get("reading")}
                                               for b in bare["bayts"]]}
        tally[f"poems whole in Claude's marks: meter {marked['meter']}, rawī {marked['rawi']}"] += 1
        for b in bare["bayts"]:
            tally[f"bayts, the checker on the bare letters: meter {b['meter']}"] += 1
        if failed and item["id"] + ".r2" not in asked:
            kept = {b["position"]: b["pair"] for b in chosen if b["source"].startswith("claude")}
            more.append({"id": item["id"] + ".r2", "user": retry_prompt(p, kept, failed)})
        rows.append(row)
    usd = sum(answers[x["id"]].get("usd", 0.0) for x in items if x["id"] in answers)
    return ({"model": settings["model"], "prompt_version": settings["prompt_version"], "source": settings["source"],
             "poems": sum(not x["id"].endswith(".r2") for x in items), "usd": round(usd, 4),
             "counts": dict(sorted(tally.items())), "second_round_requests_added": len(more), "rows": rows}, more)


def provider_and_studio(bank_path: Path):
    import yaml
    from arabic_poetry.studio.app import Studio
    from arabic_poetry.verification import camel
    from arabic_poetry.verification import diacritizer as D
    cfg = yaml.safe_load((REPO / "configs" / "external" / "fanar-2-diwan.yaml").read_text(encoding="utf-8"))
    profile_cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    catt_cfg = yaml.safe_load((REPO / "configs" / "external" / "catt-eo.yaml").read_text(encoding="utf-8"))
    provider = D.WithDiacritizer(camel.CamelMLE(top=profile_cfg["search"]["retrieval_bound"]), D.CattEO(catt_cfg),
                                 catt_cfg["name"])
    bank = json.loads(bank_path.read_text(encoding="utf-8"))
    return Studio(cfg, profile_cfg, None, provider, "cpu", bank)


def report(out: dict, responses: list, name: str) -> str:
    """The assessment as a page, every number counted from `out` and the responses (CLAUDE.md, rule 15)."""
    import statistics
    c = out["counts"]
    bayts = [b for r in out["rows"] for b in r.get("bayts", [])]
    first = [b for b in bayts if b["source"] == "claude round 1 version 1"]
    secs = [x["seconds"] for x in responses]
    tokens = [sum(x["usage"][k] for x in responses) for k in ("input_tokens", "output_tokens")]
    rounds = "\n".join(f"| {n} | {c.get(f'round {n} versions', 0)} | {c.get(f'round {n} versions passing', 0)} | "
                       f"{c.get(f'bayts from claude round {n}', 0)} |" for n in (1, 2))
    checker = ", ".join(f"{k.rsplit(' ', 1)[-1]} {v}" for k, v in c.items() if k.startswith("bayts, the checker"))
    whole = ", ".join(f"{k.split(': ', 1)[1]}: {v}" for k, v in c.items() if k.startswith("poems whole"))
    kept = ", ".join(f"{k.rsplit(' ', 1)[-1]} {v}" for k, v in c.items() if k.startswith("kept Claude bayts"))
    return f"""# Claude's rewrite of the third page's poems on their subjects (D-0049)

{out['model']}, prompt version {out['prompt_version']}, on the poems of `{out['source']['poems']}` (sha256
{out['source']['sha256'][:12]}, draws below {out['source']['draws']}). Every version was put to the studio's chooser in
Claude's marks (meter in the poem's family, rawī, a new rhyme word, no half of the bank's real verse; bank
`{out['bank']['file']}`, sha256 {out['bank']['sha256'][:12]}). Counted from `{name}` by `tools/llm/claude_edit.py report`.

- Poems: {out['poems']}; bayts: {len(bayts)}; answers: {len(responses)} in all rounds.
- Cost: ${out['usd']:.2f} ({tokens[0]} input and {tokens[1]} output tokens); seconds per answer, median
  {statistics.median(secs)}, longest {max(secs)}.

| Round | Versions | Passing the chooser | Bayts kept from it |
| --- | ---: | ---: | ---: |
{rounds}

- Bayts kept from Fanar, every version having failed: {c.get('bayts from fanar', 0)}.
- Bayts kept from Claude's first version in the first round: {len(first)}.
- Claude's own account of the kept bayts against the draft: {kept}.
- Whole poems, checked as the studio checks a poem, in Claude's marks: {whole}.
- The checker on the same bayts' bare letters, finding its own reading (P-0067): meter {checker}.

Why a version failed is in each row's `tried`, as the second round's requests told Claude. The failures of the first
round's last versions led to P-0071.
"""


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    pos = [a for a in argv if not a.startswith("--")]
    opt = dict(a[2:].split("=", 1) for a in argv if a.startswith("--") and "=" in a)
    if pos[0] == "report":
        out = json.loads(Path(pos[1]).read_text(encoding="utf-8"))
        responses = [json.loads(x) for x in Path(pos[2]).read_text(encoding="utf-8").splitlines() if x.strip()]
        Path(pos[3]).write_text(report(out, [r for r in responses if r.get("final", True)], Path(pos[1]).name),
                                encoding="utf-8", newline="\n")
        return
    if pos[0] == "prepare":
        print(json.dumps(prepare(Path(pos[1]), Path(pos[2]), int(opt.get("draws", 2)), opt.get("model", "primary"))))
        return
    if pos[0] == "assess":
        requests_path = Path(pos[1])
        requests = [json.loads(x) for x in requests_path.read_text(encoding="utf-8").splitlines() if x.strip()]
        poems = {(p["request_id"], p["draw"]): p
                 for p in map(json.loads, Path(pos[3]).read_text(encoding="utf-8").splitlines())}
        bank = Path(pos[4])
        out, more = assess(requests, T.last_answers(Path(pos[2])), poems, provider_and_studio(bank))
        out["bank"] = {"file": bank.name, "sha256": hashlib.sha256(bank.read_bytes()).hexdigest()}
        Path(pos[5]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        if more:
            with requests_path.open("a", encoding="utf-8", newline="\n") as f:
                f.write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in more))
        print(json.dumps({k: out[k] for k in ("poems", "usd", "counts", "second_round_requests_added")},
                         ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

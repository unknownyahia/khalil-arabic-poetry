"""Claude as reader and judge of Fanar-2-Diwan's attempts, measured before the studio uses it (D-0048).

    python tools/llm/claude_trial.py prepare <poems.jsonl> <requests.jsonl> [--draws=2] [--model=primary|stronger]
    python tools/llm/ask_claude.py <requests.jsonl> <responses.jsonl>          # on the computer that has the key
    python tools/llm/claude_trial.py assess <requests.jsonl> <responses.jsonl> <poems.jsonl> <out.json>
        [--marks=<friend's marks.json>]
    python tools/llm/claude_trial.py report <out.json> <responses.jsonl> <out.md>

`prepare` makes one request per bayt of a run's poems (draws below --draws, the review page's poems): the request
(meter, rawī, subject, number of bayts), the bayts the chooser kept before it, and the attempts the chooser weighed
for it, as Fanar wrote them. Attempts that repeat real verse (P-0060) are left out, so no Wikisource text goes into
the requests. Claude answers in JSON (`SCHEMA`), for each attempt: its reading with full tashkīl, whether it scans
in that reading, four scores from 1 to 5, a note; and the attempt it would keep.

`assess` checks each reading with Khalīl's verifier under the studio's profile, the marks binding (D-0027), so a pass
rests on Claude's reading and not on any reading of the letters (P-0066). With the friend's marks for the same page,
it sets his meter marks beside the checker's verdicts, the verifier's verdicts on Claude's readings and Claude's own.
"""
from __future__ import annotations

import hashlib
import json
import sys
import unicodedata
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from arabic_poetry.verification import readings as R  # noqa: E402

METERS = {"taweel": "الطويل", "kamil": "الكامل"}
PROMPT_VERSION = 1
SCORES = ("fits_request", "coherence", "imagery", "language")

SYSTEM = """You are an expert reader and critic of classical Arabic poetry: its prosody (ʿarūḍ), grammar and rhetoric.
A poem is being written one bayt at a time for a request. For one bayt, you get the request, the bayts already kept,
and up to four candidate bayts (attempts) written by another model. For each attempt:

1. reading_sadr and reading_ajuz: the two halves with full tashkīl on every letter, case endings included, as a
   competent reader of classical verse would read them. Do not add, remove or change any letter, word or space; only
   add marks. Read naturally and grammatically. Where two readings are both natural, prefer the one that fits the
   requested meter. Never choose an unnatural word or an ungrammatical ending only to make the meter work.
2. scans: whether, read that way, the bayt scans in the requested meter: true, false, or null if you are unsure.
3. Scores from 1 (poor) to 5 (excellent): fits_request, how well it expresses the requested subject; coherence, how
   well it follows from the bayts already kept; imagery, whether it holds a real poetic image; language, whether its
   Arabic is sound and eloquent.
4. note: one short sentence in Arabic on its main strength or weakness.

Then give best: the number of the attempt you would keep, weighing all of the above; when any attempt scans in your
reading, choose among those that do. Answer with the JSON object only."""

SCHEMA = {
    "type": "object",
    "properties": {
        "attempts": {"type": "array", "items": {
            "type": "object",
            "properties": {"attempt": {"type": "integer"}, "reading_sadr": {"type": "string"},
                           "reading_ajuz": {"type": "string"},
                           "scans": {"anyOf": [{"type": "boolean"}, {"type": "null"}]},
                           **{k: {"type": "integer"} for k in SCORES}, "note": {"type": "string"}},
            "required": ["attempt", "reading_sadr", "reading_ajuz", "scans", *SCORES, "note"],
            "additionalProperties": False}},
        "best": {"type": "integer"}},
    "required": ["attempts", "best"],
    "additionalProperties": False}


def letters(text: str) -> str:
    """The letters alone, as the verifier compares them: marks and tatweel out, the waṣla alif as a plain alif."""
    return " ".join(R.strip_marks(unicodedata.normalize("NFC", text)).replace("ٱ", "ا").split())


def key(p: dict, k: int) -> str:
    return f"{p['request_id'][-2:]}.{p['draw']}.{k}"


def user_prompt(p: dict, k: int, attempts: list) -> str:
    rq = p["request"]
    kept = "\n".join(f"{i}. {s} ⁂ {a}" for i, (s, a) in enumerate(p["lines"][:k - 1], 1)) or "(none yet)"
    tried = "\n".join(f"{n}. {s} ⁂ {a}" for n, (s, a) in enumerate(attempts, 1))
    return (f"Request: meter {METERS[rq['meter_id']]}, rawī {rq['rawi']}, subject «{rq['subject']}», "
            f"{rq['bayt_count']} bayts.\n\nBayts already kept:\n{kept}\n\nBayt {k} of {rq['bayt_count']}, "
            f"the attempts:\n{tried}")


def settings_line(model_key: str, system: str, schema: dict, prompt_version: int, source: dict,
                  request: str | None = None) -> dict:
    """The requests file's first line: the model, its prices, the limits and the prompt, from configs/external/claude.yaml.
    request: a section of that file whose limits replace the usual ones (variety_request, D-0050)."""
    import yaml
    cfg = yaml.safe_load((REPO / "configs" / "external" / "claude.yaml").read_text(encoding="utf-8"))
    model = cfg["models"][model_key]
    return {"kind": "settings", "prompt_version": prompt_version, "model": model["id"], "model_key": model_key,
            "prices": {k: model[k] for k in ("input_usd_per_mtok", "output_usd_per_mtok")},
            **{**cfg["request"], **(cfg[request] if request else {})}, "key_env": cfg["key_env"], "spend_cap_usd": cfg["spend_cap_usd"],
            "sdk_install": cfg["sdk"]["install"], "system": system, "schema": schema, "source": source}


def prepare(poems_path: Path, out: Path, draws: int, model_key: str) -> dict:
    raw = poems_path.read_bytes()
    settings = settings_line(model_key, SYSTEM, SCHEMA, PROMPT_VERSION,
                             {"poems": poems_path.name, "sha256": hashlib.sha256(raw).hexdigest(), "draws": draws})
    items = []
    for line in raw.decode("utf-8").splitlines():
        p = json.loads(line)
        if p["draw"] >= draws:
            continue
        for k, rec in enumerate(p["bayt_attempts"], 1):
            sent = [(j, x["pair"]) for j, x in enumerate(rec["attempts"], 1) if not x.get("copy") and all(x["pair"])]
            if not sent:
                continue
            items.append({"id": key(p, k), "attempts_sent": [j for j, _ in sent],
                          "user": user_prompt(p, k, [pair for _, pair in sent])})
    out.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in [settings, *items]) + "\n", encoding="utf-8", newline="\n")
    return {"requests": len(items), "attempts": sum(len(x["attempts_sent"]) for x in items)}


def last_answers(path: Path) -> dict:
    """The final answer to each request (a reply that missed the schema and was asked again is superseded)."""
    out = {}
    for x in path.read_text(encoding="utf-8").splitlines():
        if x.strip():
            r = json.loads(x)
            if r.get("final", True):
                out[r["id"]] = r
    return out


def assess(requests: list, answers: dict, poems: dict, marks: dict | None, provider, profile, grammar) -> dict:
    """Every attempt's reading checked by the verifier; the kept bayts set beside the friend's marks when given."""
    from arabic_poetry.verification import verifier as V
    settings, items = requests[0], requests[1:]
    rows, tally = [], {k: Counter() for k in ("claude_reading", "kept", "choice", "friend")}
    usd = sum(a.get("usd", 0.0) for a in answers.values())
    for item in items:
        req, draw, k = item["id"].split(".")
        p = poems[(f"dev-readiness-{req}", int(draw))]
        rec = p["bayt_attempts"][int(k) - 1]
        a = answers.get(item["id"])
        row = {"id": item["id"], "answered": bool(a), "attempts": []}
        parsed = None
        if a and a.get("stop_reason") == "end_turn":
            try:
                parsed = json.loads(a["text"])
            except json.JSONDecodeError:
                parsed = None
        if not parsed:
            row["problem"] = "no answer" if not a else f"unusable answer ({a.get('stop_reason')})"
            rows.append(row)
            continue
        by_n = {x.get("attempt"): x for x in parsed.get("attempts", [])}
        for n, j in enumerate(item["attempts_sent"], 1):
            written = rec["attempts"][j - 1]
            x = by_n.get(n)
            out = {"attempt": j, "kept": j == rec["chosen"], "checker_meter": written["meter"], "checker_rawi": written["rawi"]}
            if not x:
                out["problem"] = "not answered"
            else:
                reading = [x["reading_sadr"], x["reading_ajuz"]]
                same = [letters(r) == letters(w) for r, w in zip(reading, written["pair"])]
                scores = {s: x[s] for s in SCORES if isinstance(x[s], int) and 1 <= x[s] <= 5}
                out.update({"reading": reading, "letters_kept": all(same), "claude_scans": x["scans"],
                            "scores": scores, "note": x["note"]})
                if all(same):
                    v = V.verify([tuple(reading)], p["request"]["meter_id"], p["request"]["rawi"], provider, profile,
                                 grammar, starts_poem=k == "1")
                    out["verifier_on_claude_reading"] = {"meter": v["meter"]["outcome"], "rawi": v["rawi"]["outcome"]}
                    tally["claude_reading"][(written["meter"], v["meter"]["outcome"])] += 1
                else:
                    tally["claude_reading"][(written["meter"], "letters changed")] += 1
            row["attempts"].append(out)
        best = parsed.get("best")
        row["claude_best"] = item["attempts_sent"][best - 1] if isinstance(best, int) and 1 <= best <= len(item["attempts_sent"]) else None
        row["chooser_kept"] = rec["chosen"]
        tally["choice"]["same" if row["claude_best"] == rec["chosen"] else "different"] += 1
        kept = next((x for x in row["attempts"] if x["kept"]), None)
        if kept and "verifier_on_claude_reading" in kept:
            tally["kept"][(kept["checker_meter"], kept["verifier_on_claude_reading"]["meter"])] += 1
            m = (marks or {}).get(item["id"], {})
            if marks is not None:
                friend = {"ok": "scans", "broken": "broken", "unsure": "unsure"}.get(m.get("meter"), "not marked")
                row["friend"] = {"meter": friend, "reading": {"ok": "right", "wrong": "wrong"}.get(m.get("reading"))}
                tally["friend"][(friend, kept["checker_meter"], kept["verifier_on_claude_reading"]["meter"],
                                 str(kept["claude_scans"]).lower())] += 1
        rows.append(row)
    flat = lambda c: {" / ".join(k) if isinstance(k, tuple) else k: n for k, n in sorted(c.items(), key=str)}
    kept_scores = [x["scores"] for r in rows for x in r["attempts"] if x.get("kept") and x.get("scores")]
    return {"model": settings["model"], "prompt_version": settings["prompt_version"], "source": settings["source"],
            "requests": len(items), "answered": sum(r["answered"] for r in rows), "usd": round(usd, 4),
            "checker_vs_claude_reading": flat(tally["claude_reading"]),
            "kept_bayts_checker_vs_claude_reading": flat(tally["kept"]),
            "claude_best_vs_chooser": flat(tally["choice"]),
            "friend_meter / checker / verifier_on_claude_reading / claude_scans": flat(tally["friend"]),
            "kept_mean_scores": {s: round(sum(x[s] for x in kept_scores if s in x) / max(1, sum(s in x for x in kept_scores)), 2)
                                 for s in SCORES},
            "rows": rows}


def report(out: dict, responses: list, name: str) -> str:
    """The assessment as a page, every number counted from `out` and the responses (CLAUDE.md, rule 15)."""
    att = [a for r in out["rows"] for a in r.get("attempts", [])]
    kept = [a for a in att if a.get("kept")]
    dist = lambda key, xs: ", ".join(f"{v}: {n}" for v, n in sorted(Counter(a["scores"].get(key) for a in xs
                                                                          if a.get("scores")).items(), key=str))
    own = Counter((str(a["claude_scans"]).lower(), a["verifier_on_claude_reading"]["meter"])
                  for a in att if "verifier_on_claude_reading" in a)
    slots = Counter(sum(a["checker_meter"] == "pass" and a["checker_rawi"] == "pass" for a in r.get("attempts", []))
                    for r in out["rows"])
    best_fit = Counter(max(a["scores"]["fits_request"] for a in r["attempts"]
                           if a["checker_meter"] == "pass" and a["checker_rawi"] == "pass")
                       for r in out["rows"] if any(a["checker_meter"] == "pass" and a["checker_rawi"] == "pass"
                                                   for a in r.get("attempts", [])))
    tokens = [sum(x["usage"][k] for x in responses) for k in ("input_tokens", "output_tokens")]
    secs = sorted(x["seconds"] for x in responses)
    import statistics
    table = lambda d: "\n".join(f"| {k} | {n} |" for k, n in d.items())
    return f"""# Claude as reader and judge of the third page's attempts (D-0048)

{out['model']}, prompt version {out['prompt_version']}, on the attempts the studio's chooser weighed for the third
page's poems (`{out['source']['poems']}`, sha256 {out['source']['sha256'][:12]}, draws below {out['source']['draws']}),
copies of real verse left out. Counted from `{name}` by `tools/llm/claude_trial.py report`.

- Requests: {out['requests']}, answered {out['answered']}; attempts {len(att)}, readings that kept every letter
  {sum(a.get('letters_kept') is True for a in att)}.
- Cost: ${out['usd']:.2f} ({tokens[0]} input and {tokens[1]} output tokens); seconds per answer, median
  {statistics.median(secs)}, longest {secs[-1]}.

## Readings: the verifier on Claude's tashkīl, the marks binding

The checker's own verdict on the attempt (CAMeL Tools and CATT, D-0040) / the verifier's verdict on Claude's
reading.

| All attempts | Count |
| --- | ---: |
{table(out['checker_vs_claude_reading'])}

| The kept bayts | Count |
| --- | ---: |
{table(out['kept_bayts_checker_vs_claude_reading'])}

Claude's own answer to "does it scan in your reading" / the verifier's verdict on that reading:

| Claude / verifier | Count |
| --- | ---: |
{table({f"{a} / {b}": n for (a, b), n in sorted(own.items())})}

## Meaning: Claude's scores, 1 (poor) to 5 (excellent)

- Fits the request, all attempts: {dist('fits_request', att)}; the kept bayts: {dist('fits_request', kept)}.
- Imagery, all attempts: {dist('imagery', att)}.
- Mean scores of the kept bayts: {', '.join(f"{k} {v}" for k, v in out['kept_mean_scores'].items())}.

## Could choosing fix the meaning?

- Attempts passing the checker (meter and rawī) per bayt: {', '.join(f"{k} passing in {n}" for k, n in sorted(slots.items()))} of {len(out['rows'])}.
- Per bayt, the best fit to the request among the attempts that pass: {', '.join(f"{k} in {n}" for k, n in sorted(best_fit.items()))}.
- Claude's choice against the chooser's: {', '.join(f"{k} {n}" for k, n in out['claude_best_vs_chooser'].items())}.

Fanar is given one of its model card's topics, never the subject (`configs/external/fanar-2-diwan.yaml`), so the
attempts miss the subject together and no choice among them can bring it in. What follows is D-0049.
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
        import yaml
        from arabic_poetry.verification import camel
        from arabic_poetry.verification import diacritizer as D
        from arabic_poetry.verification import meter as M
        requests = [json.loads(x) for x in Path(pos[1]).read_text(encoding="utf-8").splitlines() if x.strip()]
        poems = {(p["request_id"], p["draw"]): p
                 for p in map(json.loads, Path(pos[3]).read_text(encoding="utf-8").splitlines())}
        marks = json.loads(Path(opt["marks"]).read_text(encoding="utf-8"))["marks"] if "marks" in opt else None
        cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
        catt_cfg = yaml.safe_load((REPO / "configs" / "external" / "catt-eo.yaml").read_text(encoding="utf-8"))
        provider = D.WithDiacritizer(camel.CamelMLE(top=cfg["search"]["retrieval_bound"]), D.CattEO(catt_cfg),
                                     catt_cfg["name"])
        out = assess(requests, last_answers(Path(pos[2])), poems, marks, provider,
                     R.profile_from(cfg, provider.profile), M.load())
        Path(pos[4]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps({k: v for k, v in out.items() if k != "rows"}, ensure_ascii=False, indent=1))
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()

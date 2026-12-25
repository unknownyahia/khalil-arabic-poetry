"""Claude in the meters the studio does not write in yet (D-0055): one request for each, five unlike poems in every answer.

    python tools/llm/claude_meters.py prepare <requests.jsonl>
    python ask_claude.py <requests.jsonl> <responses.jsonl>               # on the computer that holds the key
    python tools/llm/claude_meters.py assess <requests.jsonl> <responses.jsonl> <out.json> [<out.md>]

The system text and the schema are the studio's own (arabic_poetry.generation.poet, D-0052). The request names the meter as
the studio does, and adds the feet and the endings the verifier's rules allow, taken from those rules. `assess` puts every
poem to the studio's chooser bayt by bayt, in Claude's marks, with the rules of all the classical meters (D-0054), and asks
the verifier, without telling it the meter, which one the poem is in. What the counts will decide is in OFFERED, and was
written in D-0055 before there was an answer.
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "src"), str(Path(__file__).resolve().parent)]

import claude_trial as T  # noqa: E402
from arabic_poetry.generation import poet as C  # noqa: E402

PROMPT_VERSION = 1
BAYTS = 3
OFFERED = 4                              # of a meter's five poems, passing whole, for the studio to offer the meter
# a subject of its own and a rawī for each; the names are the rules'
ASKED = {
    "basit": ("وصية الجد لحفيده", "ل"), "basit_mukhalla": ("نافذة تطل على الشتاء", "ر"),
    "wafir": ("عودة الصيادين عند الفجر", "م"), "wafir_majzu": ("ضحكة الطفل الأولى", "ب"),
    "kamil_majzu": ("رسالة لم تصل", "د"), "hazaj": ("أغنية المهد", "ن"),
    "rajaz": ("يوم في السوق القديم", "ع"), "rajaz_majzu": ("النمل في موسم الحصاد", "ل"),
    "ramal": ("ليلة على شاطئ البحر", "س"), "ramal_majzu": ("فراشة حول المصباح", "ر"),
    "sari": ("القطار الأخير", "د"), "munsarih": ("كتاب قديم في مكتبة", "ب"),
    "khafif": ("زيارة بيت مهجور", "م"), "khafif_majzu": ("قهوة الصباح", "ن"),
    "mujtathth": ("عصفور في قفص", "ر"), "mutaqarib": ("صعود الجبل", "ل"),
    "mutaqarib_majzu": ("أول المطر", "م"), "mutadarik": ("خيول السباق", "س"),
    "madid": ("وداع صديق", "ب"), "mudari": ("نجمة الصبح", "د"), "muqtadab": ("عود في يد عازف", "ع")}


def prepare(out: Path, model_key: str = "primary") -> dict:
    settings = T.settings_line(model_key, C.SYSTEM, C.SCHEMA, PROMPT_VERSION,
                               {"task": "five unlike poems in each of the other classical meters (D-0055)"}, request="variety_request")
    items = [{"id": m, "user": C.request_text(m, rawi, subject, BAYTS)} for m, (subject, rawi) in ASKED.items()]
    out.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in [settings, *items]) + "\n", encoding="utf-8", newline="\n")
    return {"requests": len(items)}


def studio():
    """The studio's check, from the marks alone, as where Claude writes."""
    import yaml
    from arabic_poetry.studio.app import Studio
    from arabic_poetry.verification import readings as R
    profile, any_meter = (yaml.safe_load((REPO / "configs/verification" / f).read_text(encoding="utf-8")) for f in ("personal-two-meter.yaml", "any-meter.yaml"))
    return Studio(None, profile, None, R.MarksOnly(), any_cfg=any_meter)


def check_poem(s, meter: str, rawi: str, lines: list) -> dict:
    """Bayt by bayt as the studio's chooser takes them, each after the ones before it."""
    out, choose = {"lines": lines, "failed": []}, s.chooser(meter, rawi)
    if len(lines) != BAYTS:
        out["failed"].append({"position": None, "why": f"{len(lines)} bayts instead of {BAYTS}"})
    seen = s.check(lines, meter, rawi)["bayts"]
    for i, (pair, b) in enumerate(zip(lines, seen), 1):
        c = choose(i - 1, pair, 0.0, lines[:i - 1])
        if c["done"]:
            continue
        at = (b.get("breaks") or {}).get("text")
        why = [] if c["meter"] == "pass" else [{"fail": "does not scan", "uncertain": "cannot be read"}[c["meter"]] + (f", breaks at «{at}»" if at else "")]
        why += ["scans with another ending than the bayts before it"] if c["meter"] == "pass" and not c["in_family"] else []
        why += [f"does not end on {rawi}"] if c["rawi"] != "pass" else []
        why += ["repeats a rhyme word"] if not c["new_rhyme_word"] else []
        out["failed"].append({"position": i, "why": "; ".join(why) or "not taken"})
    out["passes"] = not out["failed"]
    named = s.weigh({"text": "\n".join(" ... ".join(p) for p in lines)}) if all(all(p) for p in lines) and lines else None
    out["named"] = named["meter"]["id"] if named and named["fits"] else None                 # by the verifier, not told the meter
    return out


def assess(requests: list, answers: dict, s=None) -> dict:
    settings, items, s = requests[0], requests[1:], s or studio()
    rules, rows, tally = s.grammar.rules["meters"], [], Counter()
    for item in items:
        subject, rawi = ASKED[item["id"]]
        a = answers.get(item["id"])
        row = {"id": item["id"], "meter": rules[item["id"]]["arabic"], "subject": subject, "rawi": rawi, "poems": [],
               "request": {"subject": subject, "meter_id": item["id"], "rawi": rawi, "bayt_count": BAYTS}}
        try:
            poems = C.parse(a["text"]) if a and a.get("stop_reason") == "end_turn" else []
        except ValueError:
            poems = []
        if not poems:
            row["problem"] = "not answered" if not a else f"unusable answer ({a.get('stop_reason')})"
        for n, p in enumerate(poems, 1):
            row["poems"].append({"poem": n, "image": p["image"], "likelihood": p["likelihood"], **check_poem(s, item["id"], rawi, p["lines"])})
        row["passing"] = sum(x["passes"] for x in row["poems"])
        row["named its meter"] = sum(x["named"] == item["id"] for x in row["poems"])
        row["offered"] = row["passing"] >= OFFERED
        tally.update({"poems": len(row["poems"]), "poems passing whole": row["passing"], "bayts": sum(len(x["lines"]) for x in row["poems"]),
                      "bayts failing": sum(f["position"] is not None for x in row["poems"] for f in x["failed"]), "meters offered": row["offered"]})
        rows.append(row)
    return {"model": settings["model"], "prompt_version": settings["prompt_version"], "source": settings["source"], "requests": len(items),
            "usd": round(sum(answers[x["id"]].get("usd", 0.0) for x in items if x["id"] in answers), 4),
            "seconds, median": round(statistics.median([a["seconds"] for a in answers.values()]), 1) if answers else None,
            "counts": dict(tally), "rows": rows}


def report(out: dict, name: str) -> str:
    c = out["counts"]
    lines = [f"| {r['meter']} | {r['subject']} | {r['rawi']} | {r['passing']} of {len(r['poems'])} | {r['named its meter']} | "
             f"{'; '.join(dict.fromkeys(f['why'] for x in r['poems'] for f in x['failed'])) or '—'} | {'yes' if r['offered'] else 'not yet'} |" for r in out["rows"]]
    return f"""# Claude in the other classical meters (D-0055)

{out['model']}, prompt version {out['prompt_version']}: one request for each of the {out['requests']} meters and short forms that the studio did not
write in, five poems of {BAYTS} bayts in every answer, in Claude's own marks. Counted from `{name}` by
`tools/llm/claude_meters.py`. A meter joins the studio when {OFFERED} of its five poems pass whole, a rule written before
there was an answer. "Named" is how many of them the verifier gives that very name when it is not told the meter.

- Poems: {c.get('poems', 0)}, passing whole: {c.get('poems passing whole', 0)}; bayts: {c.get('bayts', 0)}, failing: {c.get('bayts failing', 0)}. Meters that join: {c.get('meters offered', 0)} of {out['requests']}.
- Cost: ${out['usd']:.2f}; median time for an answer: {out['seconds, median']} s.

| Meter | Subject | Rawī | Poems that pass | Named | What fails | Joins |
| --- | --- | --- | ---: | ---: | --- | --- |
""" + "\n".join(lines) + "\n"


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[0] == "prepare":
        print(prepare(Path(argv[1])))
        return 0
    rows = lambda p: [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines()]
    out = assess(rows(argv[1]), {a["id"]: a for a in rows(argv[2])})
    Path(argv[3]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    if len(argv) > 4:
        Path(argv[4]).write_text(report(out, Path(argv[3]).name), encoding="utf-8", newline="\n")
    print({k: out[k] for k in ("counts", "usd")})
    return 0


if __name__ == "__main__":
    sys.exit(main())

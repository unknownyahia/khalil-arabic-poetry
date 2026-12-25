"""How well does another model keep the meters? (D-0058) It is asked for poems as the studio asks, and the verifier counts.

    python tools/llm/try_model.py ollama/qwen3:4b                      # four meters, five poems of two bayts in each
    python tools/llm/try_model.py openrouter/<name> --requests 23 --out mine.json

A trial is of one model, by its service's own name for it, since what it finds is true of that one alone (D-0060). A key is asked for as the
studio asks for it. The subjects are the project's own trials', the same for every model: al-ṭawīl, al-kāmil, then the other meters
and short forms (D-0055). Claude Opus 5.6 is the yardstick: 265 of its 265 poems passed whole. A poem passes whole when every bayt
keeps the meter and the rawī as its marks are written, on a new rhyme word, and is no copy of a real verse the studio knows. A run
that was stopped goes on from its --out file: what the model has answered is not asked again.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "src"), str(Path(__file__).resolve().parent)]

from claude_meters import ASKED, studio  # noqa: E402

from arabic_poetry.generation import models  # noqa: E402
from arabic_poetry.generation.doors import WriterError  # noqa: E402
from arabic_poetry.generation.poet import Poet, Session  # noqa: E402
from arabic_poetry.studio import keys  # noqa: E402

REQUESTS = [{"meter_id": m, "rawi": rawi, "subject": subject} for m, (subject, rawi) in
            {"taweel": ("رحلة القافلة عبر الصحراء", "ب"), "kamil": ("فرحة العيد في الحي", "س"), **ASKED}.items()]
ENDS = ("key", "credit", "off", "model", "cap")                         # what the next request would meet again


def row(s, request: dict) -> dict:
    """One request, its poems as the studio weighs them, or why there are none."""
    try:
        r = s.write_five(request)
    except WriterError as e:
        return {"request": request, "error": e.kind, "detail": str(e)}
    return {"request": request, "usd": r["usd"], "tokens": r["tokens"], "seconds": r["seconds"]["write"],
            "poems": [{"image": p["image"], "passes": p["passes"], "lines": [b["shown"] for b in p["poem"]["bayts"]],
                       "meter": [b["meter"] for b in p["poem"]["bayts"]], "rawi": [b["rawi"] for b in p["poem"]["bayts"]]} for p in r["poems"]]}


def totals(rows: list) -> dict:
    poems = [p for r in rows for p in r.get("poems", [])]
    count = {k: {o: sum(p[k].count(o) for p in poems) for o in ("pass", "fail", "uncertain")} for k in ("meter", "rawi")}
    return {"requests": len(rows), "answered": sum("poems" in r for r in rows), "poems": len(poems), "whole": sum(p["passes"] for p in poems),
            "bayts": sum(len(p["lines"]) for p in poems), **count, "usd": round(sum(r.get("usd") or 0 for r in rows), 4),
            "seconds": round(sum(r.get("seconds", 0) for r in rows), 1)}


def kept(out: Path | None, model: dict, bayts: int) -> list | None:
    """What this file already has from an earlier run; None when it holds another trial, which is not written over."""
    if not out or not out.is_file():
        return []
    old, one = json.loads(out.read_text(encoding="utf-8")), lambda m: (m.get("model"), m["service"])
    return [r for r in old["rows"] if "poems" in r] if (one(old["model"]), old["bayts_asked"]) == (one(model), bayts) else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("model")
    ap.add_argument("--requests", type=int, default=4, help=f"how many of the {len(REQUESTS)} meters (default 4)")
    ap.add_argument("--bayts", type=int, default=2)
    ap.add_argument("--out", type=Path, help="keep the poems and their verdicts as JSON")
    args = ap.parse_args(argv)
    cfg = models.load(REPO / models.CONFIG)
    try:
        named = models.find(args.model, cfg)
    except models.Unknown as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    s = named.service
    if named.only is None:
        print(f"refused: a trial is of one model, and {named.name} is many. Name one as {s.id if s.id in cfg['services'] else args.model + '#'}"
              f"{'/' if s.id in cfg['services'] else ''}<name>, by {s.name}'s own name for it; the studio's page lists them", file=sys.stderr)
        return 2
    m = models.model(named.only, s, cfg)
    poet = Poet(named.id, m.name, [m], lambda m: models.open_door(s, key), Session(cfg["session"]), m.id)
    rows = kept(args.out, poet.credit(m), args.bayts)
    if rows is None:
        print(f"refused: {args.out} holds a trial of another model or length. Give --out another name", file=sys.stderr)
        return 2
    if models.missing(s):
        print(f"refused: {m.name} needs the {models.missing(s)} package: pip install -r tools/studio/requirements-claude.txt", file=sys.stderr)
        return 2
    ok, key = keys.get_key(keys.keychain(), s, cfg["services"])
    if not ok:
        return 2
    weigher, done = studio(), {r["request"]["meter_id"] for r in rows}
    weigher.poets = {poet.id: poet}
    for q in [q for q in REQUESTS[:args.requests] if q["meter_id"] not in done]:
        rows.append(row(weigher, {**q, "bayt_count": args.bayts}))
        r = rows[-1]
        if "error" in r:
            print(f"{q['meter_id']}: no poems ({r['error']}: {r['detail']})", flush=True)
            if r["error"] in ENDS:
                break
        else:
            t = totals([r])
            print(f"{q['meter_id']}: {t['whole']} of {t['poems']} poems whole, {t['meter']['pass']} of {t['bayts']} bayts in the meter, "
                  f"{t['rawi']['pass']} on the rawī, {t['seconds']:.0f} s, {'price not known' if r['usd'] is None else '$' + format(r['usd'], '.2f')}", flush=True)
        if args.out:                                                         # after each, so a run that is stopped keeps what it has
            args.out.write_text(json.dumps({"model": poet.credit(m), "date": date.today().isoformat(), "bayts_asked": args.bayts,
                                            "totals": totals(rows), "rows": rows}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    t = totals(rows)
    print(f"in all: {t['whole']} of {t['poems']} poems whole, {t['meter']['pass']} of {t['bayts']} bayts in the meter ({t['meter']['uncertain']} not marked enough to tell), "
          f"{t['rawi']['pass']} on the rawī")
    return 0 if t["answered"] else 1


if __name__ == "__main__":
    sys.exit(main())

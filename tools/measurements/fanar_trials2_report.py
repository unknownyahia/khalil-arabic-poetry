"""The second round of Fanar trials (23 Dec, after the literature review): temperature and the studio's choice of
bayts (D-0041), each run assessed as the studio checks bayts, with CATT (D-0040). Writes a JSON of counts and a short
Markdown table, both from the assessments and the runs, nothing typed.

Usage:
    python tools/measurements/fanar_trials2_report.py <out.json> <out.md> <name>=<run.jsonl>:<assessment.json>[:<copies.json>]
        [...] [--title=<heading>]
The first name is the baseline: each run is also compared with it poem by poem. A third path, copy_check.py's output
for the run, adds the halves that repeat a Wikisource half (P-0060).
"""
import json
import sys
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--title=")]
TITLE = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--title=")),
             "Fanar-2-Diwan trials, second round (23 December 2026, D-0041, D-0042)")
OUT_JSON, OUT_MD, PAIRS = Path(ARGS[0]), Path(ARGS[1]), ARGS[2:]
FINAL_RUN = Path(__file__).resolve().parents[2] / "docs" / "measurements" / "2026-12-23-fanar-poems.jsonl"


def load(pair: str):
    name, rest = pair.split("=", 1)
    run, assessment, *copies = rest.split(":")
    poems = [json.loads(x) for x in Path(run).read_text(encoding="utf-8").splitlines() if x.strip()]
    found = json.loads(Path(copies[0]).read_text(encoding="utf-8"))["counts"] if copies else None
    return name, poems, json.loads(Path(assessment).read_text(encoding="utf-8")), found


def text_stats(poems) -> dict:
    """Signs of the repetition a lower temperature can bring: words used again within a poem, bayts ending on the same
    word (īṭāʾ), and the share of distinct words in the run."""
    words, reused, same_end, bayts = [], 0, 0, 0
    for p in poems:
        seen, ends = set(), []
        for s, a in p["lines"]:
            ws = (s + " " + a).split()
            reused += sum(w in seen for w in ws)
            seen.update(ws)
            words += ws
            ends.append(a.split()[-1] if a.split() else "")
            bayts += 1
        same_end += len(ends) - len(set(ends))
    return {"words": len(words), "distinct_words": len(set(words)), "words_reused_within_a_poem": reused,
            "bayts_ending_on_a_word_already_ending_a_bayt": same_end, "bayts": bayts}


def main():
    rows, base = [], None
    for pair in PAIRS:
        name, poems, a, found = load(pair)
        c = a["counts"]
        row = {"run": name, "poems": len(poems), "bayts": c["bayts"].get("total", 0),
               "meter": c["bayt meter"], "rawi": c["bayt rawi"],
               "wrong_meter": c.get("bayt meter, checked against the other meter", {}),
               "poem_meter": c["poem meter"], "poem_rawi": c["poem rawi"],
               "cut_at_limit": c["bayts"].get("halves cut at the token limit", 0),
               "copied": c["bayts"].get("a half found in the Shawqi files", 0),
               "seconds": round(sum(p["seconds"] for p in poems), 1),
               "settings": poems[0].get("settings") if poems else None, "text": text_stats(poems)}
        if found is not None:
            row["halves_repeating_wikisource"] = {"exact": found.get("repeats a Wikisource half", 0),
                                                  "within two letters": found.get("within two letters of a Wikisource half", 0),
                                                  "of": found.get("halves", 0)}
        primed = sum(bool(p.get("prime")) for p in poems)
        if primed:
            row["primed_poems"] = primed
        tries = [a2["tries"] for p in poems for a2 in p.get("bayt_attempts", [])]
        if tries:
            row["tries"] = {"bayts": len(tries), "total": sum(tries), "stopped_early": sum(t < max(tries) for t in tries)}
        if base is None:
            base = {(p["request_id"], p["draw"]): p["lines"] for p in poems}
            if FINAL_RUN.is_file():                     # the rerun at temperature 1.0 against the committed final run
                final = {(p["request_id"], p["draw"]): p["lines"] for p in
                         (json.loads(x) for x in FINAL_RUN.read_text(encoding="utf-8").splitlines() if x.strip())}
                row["same_poems_as_final_run"] = sum(final.get(k) == v for k, v in base.items())
        else:
            row["same_poems_as_" + PAIRS[0].split("=")[0]] = sum(base.get((p["request_id"], p["draw"])) == p["lines"]
                                                                 for p in poems)
        rows.append(row)
    OUT_JSON.write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    g = lambda d, k: d.get(k, 0)                                                       # noqa: E731
    lines = ["# " + TITLE, "",
             "The eight readiness requests, four draws each (32 poems, 96 bayts), with the final run's seeds, on this "
             "workspace's two CPU cores (`tools/measurements/fanar_trials.py`). Every bayt is assessed as the studio "
             "checks it: `verifier.verify` under `configs/verification/personal-two-meter.yaml`, with CATT's reading "
             "(D-0040), by `tools/measurements/assess_fanar.py --profile=... --catt`. \"Wrong-meter passes\" checks each "
             "bayt against the meter it was not asked for. Counts from `" + OUT_JSON.name + "`, written by "
             "`tools/measurements/fanar_trials2_report.py`.", "",
             *(["- **" + rows[0]["run"] + "**: D-0038's settings (temperature 1.0); it wrote the same poems as the final "
                "run, " + str(rows[0].get("same_poems_as_final_run", "?")) + " of " + str(rows[0]["poems"])]
               if (rows[0]["settings"] or {}).get("temperature", 1.0) == 1.0 else []),
             *[f"- **{r['run']}**: {', '.join(f'{k} {v}' for k, v in sorted((r['settings'] or {}).items()) if k in ('temperature', 'bayt_tries'))}"
               + (f"; a real first bayt as a hidden prime in {r['primed_poems']} of {r['poems']} poems" if r.get("primed_poems") else "")
               + (f"; {r['tries']['total']} attempts for {r['tries']['bayts']} bayts, {r['tries']['stopped_early']} stopped "
                  "early on a bayt that passed both checks in the poem's family" if r.get("tries") else "")
               for r in (rows[1:] if (rows[0]["settings"] or {}).get("temperature", 1.0) == 1.0 else rows)], "",
             "| Run | Bayts | Meter pass | fail | uncertain | Rawī pass | fail | uncertain | Wrong-meter passes | Seconds |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        lines.append(f"| {r['run']} | {r['bayts']} | {g(r['meter'], 'pass')} | {g(r['meter'], 'fail')} | "
                     f"{g(r['meter'], 'uncertain')} | {g(r['rawi'], 'pass')} | {g(r['rawi'], 'fail')} | "
                     f"{g(r['rawi'], 'uncertain')} | {g(r['wrong_meter'], 'pass')} of {sum(r['wrong_meter'].values())} | "
                     f"{r['seconds']} |")
    if all("halves_repeating_wikisource" in r for r in rows):
        lines += ["", "| Run | Halves repeating a Wikisource half exactly | within two letters | Halves |", "| --- | ---: | ---: | ---: |"]
        for r in rows:
            h = r["halves_repeating_wikisource"]
            lines.append(f"| {r['run']} | {h['exact']} | {h['within two letters']} | {h['of']} |")
    lines += ["", "| Run | Words | Distinct | Reused within a poem | Bayts ending on a word already used as an ending |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for r in rows:
        t = r["text"]
        lines.append(f"| {r['run']} | {t['words']} | {t['distinct_words']} | {t['words_reused_within_a_poem']} | "
                     f"{t['bayts_ending_on_a_word_already_ending_a_bayt']} |")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(OUT_JSON, OUT_MD)


if __name__ == "__main__":
    main()

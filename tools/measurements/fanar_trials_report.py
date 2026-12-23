"""Combine assess_fanar.py outputs into one counts file and a markdown table (D-0038). Counts only: no poem text.

Usage: python tools/measurements/fanar_trials_report.py <out.json> <out.md> <name>=<assessment.json> [...]
"""
import json
import sys
from pathlib import Path

OUT_JSON, OUT_MD = Path(sys.argv[1]), Path(sys.argv[2])
RUNS = dict(a.split("=", 1) for a in sys.argv[3:])
NOTES = {
    "card": "the card's settings (repetition penalty 3.0 on every token), sampled; the notebook's first run",
    "spare": "the same, with the tags, line breaks and end of text spared from the penalty",
    "spare-newline": "spare, with a line break before the first line in place of the end-of-text token",
    "spare-1.2": "spare, repetition penalty 1.2",
    "spare-1.0": "spare, no repetition penalty",
    "final": "spare-1.0, with the first ajuz resampled up to 8 times until it can end on the rawī (D-0038)",
    "card-samples": "the model card's own two sample poems (beam search; the first bayt given by a person), 21 bayts",
}


def main():
    runs = {}
    for name, path in RUNS.items():
        r = json.loads(Path(path).read_text(encoding="utf-8"))
        runs[name] = {"what": NOTES.get(name, ""), "poems": r["poems"], "rule": r["rule"], "counts": r["counts"],
                      "shawqi_halves_compared": r["shawqi_halves_compared"],
                      "bayt meter by requested meter": r["bayt meter by requested meter"]}
    OUT_JSON.write_text(json.dumps(runs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    rows = ["| Run | Bayts | Meter pass | Meter fail | Meter uncertain | Rawī pass | Rawī fail | First-bayt rawī pass "
            "| Halves cut at the limit | Split article | Empty halves |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, r in runs.items():
        c, b = r["counts"], r["counts"]["bayts"]
        m, w = c["bayt meter"], c["bayt rawi"]
        total = b.get("total", 0) + b.get("an empty half", 0)
        rows.append(f"| {name} | {total} | {m.get('pass', 0)} | {m.get('fail', 0)} | {m.get('uncertain', 0)} "
                    f"| {w.get('pass', 0)} | {w.get('fail', 0)} | {c['first bayt rawi'].get('pass', 0)} of "
                    f"{sum(c['first bayt rawi'].values())} | {b.get('halves cut at the token limit', 0)} "
                    f"| {b.get('first half ends in a bare article (a word split across the halves)', 0)} "
                    f"| {b.get('an empty half', 0)} |")
    legend = "\n".join(f"- **{n}**: {r['what']}" for n, r in runs.items())
    halves = max(r["shawqi_halves_compared"] for r in runs.values())
    copied = sum(r["counts"]["bayts"].get("a half found in the Shawqi files", 0) for r in runs.values())
    OUT_MD.write_text(TEMPLATE.format(table="\n".join(rows), legend=legend, halves=f"{halves:,}", copied=copied),
                      encoding="utf-8")
    print(OUT_JSON, OUT_MD, list(runs))


TEMPLATE = """# Fanar-2-Diwan decoding trials, 23 December 2026 (D-0038)

The eight readiness requests, four draws each (32 poems, 96 bayts), with the same seeds in every run, on this
workspace's CPU (two cores). Every run forces the request's meter, era (الحديث), topic and poet (Ahmed Shawqi,
`poet_1154`) tags after each first half and its rawī tag after each second half. Checked with
`tools/measurements/assess_fanar.py`: the meter under D-0036's lenient rule, the rawī under the verifier's rules.
Counts from `2026-12-23-fanar-trials.json`, written by `tools/measurements/fanar_trials_report.py`.

{table}

{legend}

How to read it:

- The text is bare (the model writes no marks), and the verifier abstains on bare text whenever a word has no
  reading in CAMeL Tools or the readings outgrow the search: most "uncertain" verdicts are that, not the model.
  On Shawqi's own ṭawīl bayts, marks removed, the same rule passes 88 of 260 (D-0036).
- A "fail" means no reading of the bayt scans in the requested meter. Claude scanned the four fails in the card's
  own ṭawīl sample by hand, and all four are broken bayts.
- Halves of these runs that match a half of the local Shawqi files exactly: {copied} ({halves} halves compared).
- Yahia's friend's marks, when they come, are the human check (D-0034); none of these numbers replace them.
"""

if __name__ == "__main__":
    main()

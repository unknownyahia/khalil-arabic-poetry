"""Combine assess_fanar.py outputs into one counts file and a markdown table (D-0038). Counts only: no poem text.
The guidance under the table gives the verdicts' measured error rates, read from their measurement files (P-0040).

Usage: python tools/measurements/fanar_trials_report.py <out.json> <out.md> <name>=<assessment.json> [...]
       python tools/measurements/fanar_trials_report.py --rebuild <trials.json> <out.md>   (the table from the counts file)
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MEASURED = REPO / "docs" / "measurements"
NOTES = {
    "card": "the card's settings (repetition penalty 3.0 on every token), sampled; the notebook's first run",
    "spare": "the same, with the tags, line breaks and end of text spared from the penalty",
    "spare-newline": "spare, with a line break before the first line in place of the end-of-text token",
    "spare-1.2": "spare, repetition penalty 1.2",
    "spare-1.0": "spare, no repetition penalty",
    "final": "spare-1.0, with the first ajuz resampled up to 8 times until it can end on the rawī (D-0038)",
    "card-samples": "the model card's own two sample poems (beam search; the first bayt given by a person), 21 bayts",
}


def rates() -> dict:
    """D-0036's rule on Shawqi's ṭawīl poem without marks: every bayt is real verse, so every fail is a false one."""
    d = json.loads((MEASURED / "2026-12-23-reading-rules-shawqi.json").read_text(encoding="utf-8"))
    r = d["bare, paths 256, window 8"]["files"]["Ahmed02 بسيفك يعلو.txt"]["E2 existential taweel"]
    return {**r, "total": sum(r.values())}


def friend() -> dict:
    d = json.loads((MEASURED / "2026-12-23-friend-vs-verifier.json").read_text(encoding="utf-8"))
    m = d["meter"]
    return {"marked": sum(v for k, v in m.items() if not k.startswith("friend not marked")),
            "scans": sum(v for k, v in m.items() if k.startswith("friend scans")),
            "broken": sum(v for k, v in m.items() if k.startswith("friend broken")),
            "both_pass": m.get("friend scans / verifier pass", 0),
            "false_pass": m.get("friend broken / verifier pass", 0)}


def explains_fail_with_rates(text: str, r: dict) -> bool:
    """The guard of P-0040: a report that explains a fail also gives the measured false-rejection count."""
    return "fail" in text and f"fails {r['fail']}" in text and "weak evidence" in text


def render(runs: dict) -> str:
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
    r, f = rates(), friend()
    text = TEMPLATE.format(table="\n".join(rows), legend=legend, halves=f"{halves:,}", copied=copied, **r,
                           **{f"f_{k}": v for k, v in f.items()})
    assert explains_fail_with_rates(text, r)
    return text


def main():
    if sys.argv[1] == "--rebuild":
        runs = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        Path(sys.argv[3]).write_text(render(runs), encoding="utf-8", newline="\n")
        print(sys.argv[3])
        return
    out_json, out_md = Path(sys.argv[1]), Path(sys.argv[2])
    runs = {}
    for name, path in (a.split("=", 1) for a in sys.argv[3:]):
        r = json.loads(Path(path).read_text(encoding="utf-8"))
        runs[name] = {"what": NOTES.get(name, ""), "poems": r["poems"], "rule": r["rule"], "counts": r["counts"],
                      "shawqi_halves_compared": r["shawqi_halves_compared"],
                      "bayt meter by requested meter": r["bayt meter by requested meter"]}
    out_json.write_text(json.dumps(runs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    out_md.write_text(render(runs), encoding="utf-8", newline="\n")
    print(out_json, out_md, list(runs))


TEMPLATE = """# Fanar-2-Diwan decoding trials, 23 December 2026 (D-0038)

The eight readiness requests, four draws each (32 poems, 96 bayts), with the same seeds in every run, on this
workspace's CPU (two cores). Every run forces the request's meter, era (الحديث), topic and poet (Ahmed Shawqi,
`poet_1154`) tags after each first half and its rawī tag after each second half. Checked with
`tools/measurements/assess_fanar.py`: the meter under D-0036's lenient rule, the rawī under the verifier's rules.
Counts from `2026-12-23-fanar-trials.json`, written by `tools/measurements/fanar_trials_report.py`.

{table}

{legend}

How to read it:

- The text is bare: the model writes no marks. The verifier abstains on bare text whenever a word has no reading in
  CAMeL Tools, or the readings outgrow the search. Most "uncertain" verdicts are that, not the model.
- A pass is strong evidence: the same rule passed 0 of 1,154 checks in the wrong meter (D-0036).
- A fail is weak evidence: it means that no reading CAMeL Tools proposed scans, not that none does. On Shawqi's ṭawīl
  poem without marks, all of it real verse, the rule passes {pass}, fails {fail} and abstains on {uncertain} of
  {total} bayts (`2026-12-23-reading-rules-shawqi.json`, bare, paths 256, window 8; P-0040).
- Yahia's friend checked the first two draws of each request in the final run (D-0034, H-006). He marked {f_marked}
  bayts for meter: {f_scans} scan (some only in their first half, by his notes) and {f_broken} are broken. He scans
  {f_both_pass} of the verifier's passes and calls {f_false_pass} of them broken
  (`2026-12-23-friend-vs-verifier.md`).
- Halves of these runs that match a half of the local Shawqi files exactly: {copied} ({halves} halves compared).
"""

if __name__ == "__main__":
    main()

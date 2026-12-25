"""Compare Yahia's friend's marks (H-006, D-0034) with the verifier's verdicts on the same bayts: the verdicts the
marking page held, from the final run's assessment (D-0036's rule). Writes a counts file and a short report; the
friend's notes are kept as he wrote them, without his name (D-0030).

Usage: python tools/measurements/compare_friend_marks.py <marks.json> <assessment.json> <out.json> <out.md> [--verdicts=...]
        [--title=...] [--about=...]

--verdicts says in words which verdicts are compared (default: the ones the marking page held). The report's text
about the first page and its notes is written for 2026-12-23-friend-marks.json only, and kept so that the committed
reports can be made again; for any other marks file the report holds only the counts, with --title for its heading
and --about for the poems the page held (on 24 December the first page's facts went into the second page's report
before this option existed; caught before commit).

From the third page on (P-0066), the page also asks, for each bayt the checker passed, whether the reading it scanned
the bayt with is right. When the marks hold any such answer, each row records the reading and his answer, and the
report adds a table of his answers against his meter marks.
"""
import difflib
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

MARKS, ASSESSMENT, OUT_JSON, OUT_MD = map(Path, [a for a in sys.argv[1:] if not a.startswith("--")][:4])
VERDICTS = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--verdicts=")),
                "the ones the page held, from the final run's assessment under D-0036's rule")
TITLE = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--title=")), "Yahia's friend's marks against the verifier")
ABOUT = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--about=")), "the poems on the marking page")
HUMAN = {"meter": {"ok": "scans", "broken": "broken", "unsure": "unsure"}, "rawi": {"ok": "right", "wrong": "wrong"},
         "reading": {"ok": "right", "wrong": "wrong"}}
FIRST_PAGE = "2026-12-23-friend-marks.json"


def bare(text: str) -> str:
    return " ".join(re.sub("[\u064B-\u0652\u0670\u0640]", "", unicodedata.normalize("NFC", text)).split())


def note_halves(notes: dict, poems: dict) -> dict:
    """Each line of his notes that is a half of that poem, as written (quoted) or changed (rewritten: at least 0.6
    similar to one of its halves, letters only), apart from his comments (P-0042). Decided by comparing with the
    poem's halves, never by reading."""
    out = {"quoted": [], "rewritten": []}
    for key, note in sorted(notes.items()):
        req, draw = key.split(".")
        halves = {bare(h) for pair in poems[(f"dev-readiness-{req}", int(draw))]["lines"] for h in pair}
        for line in note.split("\n"):
            text = bare(line)
            if not text:
                continue
            if text in halves:
                out["quoted"].append((key, line.strip()))
            elif max(difflib.SequenceMatcher(None, text, h).ratio() for h in halves) >= 0.6:
                out["rewritten"].append((key, line.strip()))
    return out


def main():
    given = json.loads(MARKS.read_text(encoding="utf-8"))
    poems = {(p["request_id"], p["draw"]): p for p in json.loads(ASSESSMENT.read_text(encoding="utf-8"))["poems_detail"]}
    rows, table = [], {k: Counter() for k in ("meter", "rawi", "reading")}
    asked = any("reading" in m for m in given["marks"].values())     # the page asked about the checker's readings
    for key in sorted(given["marks"], key=lambda k: tuple(int(x) for x in k.split("."))):
        req, draw, bayt = key.split(".")
        p = poems[(f"dev-readiness-{req}", int(draw))]
        b, mark = p["bayts"][int(bayt) - 1], given["marks"][key]
        row = {"key": key, "meter_id": p["meter_id"], "rawi_requested": p["rawi"], "sadr": p["lines"][int(bayt) - 1][0],
               "ajuz": p["lines"][int(bayt) - 1][1]}
        for k in ("meter", "rawi"):
            human = HUMAN[k].get(mark.get(k), "not marked")
            row[f"{k}_friend"], row[f"{k}_verifier"] = human, b[k]
            table[k][(human, b[k])] += 1
        if asked and b.get("reading"):
            row["reading"] = b["reading"]
            row["reading_friend"] = HUMAN["reading"].get(mark.get("reading"), "not marked")
            table["reading"][(row["reading_friend"], row["meter_friend"])] += 1
        rows.append(row)
    shown = sum(1 for p in poems.values() if p["draw"] < 2 for _ in p["bayts"])
    out = {"page": given["page"], "bayts_on_page": shown, "bayts_marked": len(rows),
           "meter": {f"friend {h} / verifier {v}": n for (h, v), n in sorted(table["meter"].items())},
           "rawi": {f"friend {h} / verifier {v}": n for (h, v), n in sorted(table["rawi"].items())},
           "notes": given["notes"], "note_halves": note_halves(given["notes"], poems), "rows": rows}
    if asked:
        out["reading"] = {f"reading {r} / meter {h}": n for (r, h), n in sorted(table["reading"].items())}
    OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

    def grid(k, humans, verdicts=("pass", "fail", "uncertain")):
        lines = ["| Friend \\ verifier | " + " | ".join(verdicts) + " |", "| --- |" + " --- |" * len(verdicts)]
        for h in humans:
            lines.append(f"| {h} | " + " | ".join(str(table[k][(h, v)]) for v in verdicts) + " |")
        return "\n".join(lines)

    m, r = table["meter"], table["rawi"]
    halves = note_halves(given["notes"], poems)
    said = lambda kind: " and ".join(f"«{t}» ({k})" for k, t in halves[kind]) or "none"
    OUT_MD.write_text((TEMPLATE if MARKS.name == FIRST_PAGE else GENERIC).format(
        rewritten=said("rewritten"), quoted=said("quoted"), title=TITLE, about=ABOUT, marks_file=MARKS.name,
        marked=len(rows), shown=shown, verdicts=VERDICTS, out_json=OUT_JSON.name, scans_uncertain=m[("scans", "uncertain")],
        meter=grid("meter", ("scans", "broken", "not marked")), rawi=grid("rawi", ("right", "wrong", "not marked")),
        false_pass=m[("broken", "pass")], passes=sum(m[(h, "pass")] for h in ("scans", "broken", "not marked")),
        true_pass=m[("scans", "pass")], scans=sum(m[("scans", v)] for v in ("pass", "fail", "uncertain")),
        scans_failed=m[("scans", "fail")], broken=sum(m[("broken", v)] for v in ("pass", "fail", "uncertain")),
        broken_failed=m[("broken", "fail")],
        rawi_right_pass=r[("right", "pass")], rawi_wrong_pass=r[("wrong", "pass")],
        rawi_right_fail=r[("right", "fail")], rawi_wrong_fail=r[("wrong", "fail")]) + (readings_md(table["reading"])
                                                                                       if asked else ""),
        encoding="utf-8", newline="\n")
    print(OUT_JSON, OUT_MD)


def readings_md(t: Counter) -> str:
    """His answers on the checker's readings (P-0066), against his own meter marks."""
    marks = ("scans", "broken", "unsure", "not marked")
    lines = ["| His answer on the reading \\ his meter mark | " + " | ".join(marks) + " |", "| --- |" + " --- |" * len(marks)]
    for r in ("right", "wrong", "not marked"):
        lines.append(f"| {r} | " + " | ".join(str(t[(r, h)]) for h in marks) + " |")
    total = sum(t.values())
    right = sum(t[("right", h)] for h in marks)
    wrong = sum(t[("wrong", h)] for h in marks)
    return ("\n## The checker's readings\n\nOf the bayts he marked, the checker passed {total}. For each, the page showed "
            "the reading it scanned the bayt with and asked whether that reading is right (P-0066). He called {right} "
            "right and {wrong} wrong, and left {rest} unmarked.\n\n{grid}\n").format(total=total, right=right, wrong=wrong,
                                                                        rest=total - right - wrong, grid="\n".join(lines))


TEMPLATE = """# Yahia's friend's marks against the verifier, 23 December 2026 (H-006)

Yahia's friend, who knows ʿarūḍ, marked {marked} of the {shown} bayts on the marking page: the first two draws of each
request in the final Fanar run. The checks are informal (D-0034). He saw the verifier's verdicts only if he chose to
reveal them. The verdicts compared are {verdicts}.
The counts come from `{out_json}`, written by `tools/measurements/compare_friend_marks.py`
from `2026-12-23-friend-marks.json`, which is his text as Yahia pasted it.

## Meter

{meter}

- **Verifier passes:** {passes}, of which {false_pass} he marked broken and {true_pass} he marked as scanning.
- **Bayts he marked as scanning:** {scans}. The verifier passed {true_pass}, failed {scans_failed} and abstained on {scans_uncertain}.
- **Bayts he marked broken:** {broken}. The verifier failed {broken_failed} of them.

His notes show that "scans" sometimes meant the first half only. For example: «(his words, kept private)» (06.0),
«(his words, kept private)» (07.1), «(his words, kept private)» (02.1). So a "scans" mark is not always
a whole bayt.

## Rawī

{rawi}

- **Rawī passes:** he agreed with {rawi_right_pass} and disagreed with {rawi_wrong_pass}.
- **Rawī fails:** he agreed with {rawi_wrong_fail} and disagreed with {rawi_right_fail}.

## His notes

They are kept word for word in the JSON. Among them:
- Halves he rewrote so that they scan: {rewritten}.
- Halves he quoted as the model wrote them, as the part that scans: {quoted}.
- The second bayt of 01.0 is "close to المتقارب but broken, very far from الطويل".
- The rhymes in 01.1 depend on reading «الحمامهْ / البسامهْ».
"""

GENERIC = """# {title}

Yahia's friend, who knows ʿarūḍ, marked {marked} of the {shown} bayts on the marking page: {about}. The checks are
informal (D-0034). He saw the verifier's verdicts only if he chose to reveal them. The verdicts compared are {verdicts}.
The counts come from `{out_json}`, written by `tools/measurements/compare_friend_marks.py` from `{marks_file}`, which is
his text as Yahia pasted it.

## Meter

{meter}

- **Verifier passes:** {passes}, of which {false_pass} he marked broken and {true_pass} he marked as scanning.
- **Bayts he marked as scanning:** {scans}. The verifier passed {true_pass}, failed {scans_failed} and abstained on {scans_uncertain}.
- **Bayts he marked broken:** {broken}. The verifier failed {broken_failed} of them.

## Rawī

{rawi}

- **Rawī passes:** he agreed with {rawi_right_pass} and disagreed with {rawi_wrong_pass}.
- **Rawī fails:** he agreed with {rawi_wrong_fail} and disagreed with {rawi_right_fail}.

## His notes

They are kept word for word in the JSON. Halves he rewrote so that they scan: {rewritten}. Halves he quoted as the
model wrote them: {quoted}.
"""

if __name__ == "__main__":
    main()

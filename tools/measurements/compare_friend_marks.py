"""Compare Yahia's friend's marks (H-006, D-0034) with the verifier's verdicts on the same bayts: the verdicts the
marking page held, from the final run's assessment (D-0036's rule). Writes a counts file and a short report; the
friend's notes are kept as he wrote them, without his name (D-0030).

Usage: python tools/measurements/compare_friend_marks.py <marks.json> <assessment.json> <out.json> <out.md>
"""
import json
import sys
from collections import Counter
from pathlib import Path

MARKS, ASSESSMENT, OUT_JSON, OUT_MD = map(Path, sys.argv[1:5])
HUMAN = {"meter": {"ok": "scans", "broken": "broken", "unsure": "unsure"}, "rawi": {"ok": "right", "wrong": "wrong"}}


def main():
    given = json.loads(MARKS.read_text(encoding="utf-8"))
    poems = {(p["request_id"], p["draw"]): p for p in json.loads(ASSESSMENT.read_text(encoding="utf-8"))["poems_detail"]}
    rows, table = [], {k: Counter() for k in ("meter", "rawi")}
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
        rows.append(row)
    shown = sum(1 for p in poems.values() if p["draw"] < 2 for _ in p["bayts"])
    out = {"page": given["page"], "bayts_on_page": shown, "bayts_marked": len(rows),
           "meter": {f"friend {h} / verifier {v}": n for (h, v), n in sorted(table["meter"].items())},
           "rawi": {f"friend {h} / verifier {v}": n for (h, v), n in sorted(table["rawi"].items())},
           "notes": given["notes"], "rows": rows}
    OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def grid(k, humans, verdicts=("pass", "fail", "uncertain")):
        lines = ["| Friend \\ verifier | " + " | ".join(verdicts) + " |", "| --- |" + " --- |" * len(verdicts)]
        for h in humans:
            lines.append(f"| {h} | " + " | ".join(str(table[k][(h, v)]) for v in verdicts) + " |")
        return "\n".join(lines)

    m, r = table["meter"], table["rawi"]
    OUT_MD.write_text(TEMPLATE.format(
        marked=len(rows), shown=shown,
        meter=grid("meter", ("scans", "broken", "not marked")), rawi=grid("rawi", ("right", "wrong", "not marked")),
        false_pass=m[("broken", "pass")], passes=sum(m[(h, "pass")] for h in ("scans", "broken", "not marked")),
        true_pass=m[("scans", "pass")], scans=sum(m[("scans", v)] for v in ("pass", "fail", "uncertain")),
        scans_failed=m[("scans", "fail")], broken=sum(m[("broken", v)] for v in ("pass", "fail", "uncertain")),
        broken_failed=m[("broken", "fail")],
        rawi_right_pass=r[("right", "pass")], rawi_wrong_pass=r[("wrong", "pass")],
        rawi_right_fail=r[("right", "fail")], rawi_wrong_fail=r[("wrong", "fail")]), encoding="utf-8")
    print(OUT_JSON, OUT_MD)


TEMPLATE = """# Yahia's friend's marks against the verifier, 23 December 2026 (H-006)

Yahia's friend, who knows ʿarūḍ, marked {marked} of the {shown} bayts on the marking page: the first two draws of each
request in the final Fanar run. The checks are informal (D-0034). He saw the verifier's verdicts only if he chose to
reveal them. The verdicts compared are the ones the page held, from the final run's assessment under D-0036's rule.
The counts come from `2026-12-23-friend-vs-verifier.json`, written by `tools/measurements/compare_friend_marks.py`
from `2026-12-23-friend-marks.json`, which is his text as Yahia pasted it.

## Meter

{meter}

- **Verifier passes:** {passes}, of which {false_pass} he marked broken and {true_pass} he marked as scanning.
- **Bayts he marked as scanning:** {scans}. The verifier failed {scans_failed} of them and abstained on the rest.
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
- He corrected some first halves so that they scan. For example: «(his words, kept private)» (05.1), «ما مثله إن كان حظي نافعي» (06.0) and «(his words, kept private)» (08.1).
- The second bayt of 01.0 is "close to المتقارب but broken, very far from الطويل".
- The rhymes in 01.1 depend on reading «الحمامهْ / البسامهْ».
"""

if __name__ == "__main__":
    main()

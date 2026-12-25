"""Build the fifth page for Yahia's friend (D-0051): on each of the eight subjects, today's rewrite by Claude (D-0049) and
one poem of the five it wrote for the subject alone, labelled أ and ب in an order drawn from the salt, without saying which
is which. For each pair he answers four questions, the judge model's own (closer to the subject, better image, better
language, better poetry), and for each poem whether he would publish it as it is. A bayt gets a mark only when something in
it is wrong. The key goes into its own file in the repository, never into the page. The look, and the way his marks stay in
his browser until he copies them out, are the fourth page's (`ab_review_page.py`).

    python tools/handoffs/unlike_review_page.py <rewrite.json> <unlike.json> <out.html> <key.json>
        [--rewrite-draw=1] [--unlike-draw=0]

rewrite.json: `claude_edit.py assess`; its first draw was on the fourth page, so the second is used. unlike.json:
`claude_variety.py assess`, whose `picked` names the passing poem that its salt drew for each request. Both poems are shown
in Claude's marks. The salt that orders a pair: the first byte of sha256("khalil-page-5:" + the request number) is even
when the rewrite goes first.
"""
from __future__ import annotations

import hashlib
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ab_review_page import LABELS, METER, TEMPLATE, ar  # noqa: E402

SALT = "khalil-page-5"
QUESTIONS = (("subject", "أقرب إلى الموضوع"), ("image", "أجمل صورة"), ("language", "أحسن لغة"), ("poetry", "أجود شعرًا"))

INTRO = """    <p>لكل طلبٍ قصيدتان كُتبتا بطريقتين مختلفتين، ولا نقول أيّهما كُتبت بأيّ طريقة.</p>
    <ol>
      <li>إن وجدت في بيتٍ خطأً في الوزن أو التشكيل أو اللغة فاضغط «فيه خطأ» تحته، وإن كان سليمًا فاتركه.</li>
      <li>لكل قصيدة: هل تنشرها كما هي؟</li>
      <li>لكل طلب: أيّ القصيدتين أقرب إلى الموضوع؟ وأيّهما أجمل صورة، وأحسن لغة، وأجود شعرًا في المجمل؟</li>
      <li>في آخر الصفحة اضغط «انسخ إجاباتي» وأرسل النص.</li>
    </ol>
"""
COUNT = """if (!/^p(air|oem)\\./.test(k)) return;
      Object.keys(state.marks[k]).forEach(function (f) { if (state.marks[k][f]) n++; });"""


def even(key: str) -> bool:
    return hashlib.sha256(f"{SALT}:{key}".encode("utf-8")).digest()[0] % 2 == 0


def rewritten(row: dict) -> list:
    if any(b["source"] == "fanar" for b in row["bayts"]):
        raise SystemExit(f"{row['id']} keeps a bayt of Fanar's, which has no marks of Claude's")
    return [b["pair"] for b in row["bayts"]]


def build(rewrite: dict, unlike: dict, digest: str, rewrite_draw: int = 1, unlike_draw: int = 0) -> tuple[str, dict]:
    old = {r["id"]: r for r in rewrite["rows"]}
    new = {r["id"]: r for r in unlike["rows"]}
    sections, bayts, pairs, sources = [], {}, {}, {}
    for req in sorted({i.split(".")[0] for i in old}):
        a, b = old[f"{req}.{rewrite_draw}"], new[f"{req}.{unlike_draw}"]
        if a["request"] != b["request"] or not b["picked"]:
            raise SystemExit(f"request {req}: the two answers do not match, or no poem of the five passed")
        poems = {"rewrite": rewritten(a), "unlike": b["poems"][b["picked"] - 1]["lines"]}
        order = ["rewrite", "unlike"] if even(req) else ["unlike", "rewrite"]
        pairs[req] = dict(zip("ab", order))
        sources[req] = {"rewrite": a["id"], "unlike": f"{b['id']}, poem {b['picked']}"}
        blocks = []
        for label, way in zip("ab", order):
            rows = []
            for k, (s, j) in enumerate(poems[way], 1):
                key = f"{req}.{label}.{k}"
                bayts[key] = {"poem": way, "position": k, "reading": [s, j]}
                rows.append(f"""
        <div class="bayt" data-key="{key}">
          <div class="verse"><span class="half">{html.escape(s)}</span><span class="half">{html.escape(j)}</span></div>
          <div class="marks"><div class="group" data-field="flag"><button data-value="wrong">فيه خطأ</button></div></div>
        </div>""")
            blocks.append(f"""
      <div class="poem-body">
        <h3>القصيدة {LABELS[label]}</h3>{''.join(rows)}
        <div class="marks" data-key="poem.{req}.{label}"><div class="group" data-field="publish"><span class="label">هل تنشرها كما هي؟</span>
          <button data-value="ok">نعم</button><button data-value="wrong">لا</button></div></div>
      </div>""")
        rq = a["request"]
        asks = "".join(f"""
        <div class="group" data-field="{field}"><span class="label">{words}</span>
          <button data-value="a">أ</button><button data-value="b">ب</button><button data-value="same">سواء</button></div>"""
                       for field, words in QUESTIONS)
        sections.append(f"""
    <section class="poem" data-pair="{req}">
      <h2>الطلب {ar(len(sections) + 1)}</h2>
      <p class="request">البحر: <b>{METER[rq['meter_id']]}</b> · الرويّ: <b>{rq['rawi']}</b> · الموضوع المطلوب: <b>{html.escape(rq['subject'])}</b></p>
      {''.join(blocks)}
      <div class="choice" data-key="pair.{req}">{asks}
      </div>
      <textarea placeholder="ملاحظة على القصيدتين (اختياري)" data-note="{req}"></textarea>
    </section>""")
    total = len(pairs) * (len(QUESTIONS) + 2)
    page_key = f"khalil-review-5-{digest[:12]}"
    page = TEMPLATE
    for name, value in (("SECTIONS", "".join(sections)), ("TOTAL", str(total)), ("TOTAL_AR", ar(total)), ("PAGE_KEY", page_key),
                        ("DIGEST", digest[:12]), ("INTRO", INTRO), ("COUNT", COUNT)):
        page = page.replace("{{" + name + "}}", value)
    old_words = "For each request two poems are shown side by side, unlabelled as to author; a reader who knows Arabic prosody " \
                "marks each verse's meter and whether its vowel marks are right, then picks which poem better fits the subject and " \
                "which is better poetry, and copies the marks as text to send back."
    new_words = "For each request two poems are shown side by side, unlabelled as to how they were written; a reader who knows " \
                "Arabic prosody marks verses with a mistake, says of each poem whether he would publish it, picks the poem closer to " \
                "the subject, with the better image, the better language and the better poetry, and copies the marks as text to send back."
    credits = "Fanar-2-Diwan (QCRI, Apache-2.0) · Claude (Anthropic)"
    if page.count(old_words) != 1 or page.count(credits) != 1:
        raise SystemExit("the fourth page's template has changed: look at both pages before building")
    page = page.replace(old_words, new_words).replace(credits, "Claude (Anthropic)")
    return page, {"page": page_key, "salt": SALT, "draw": rewrite_draw, "pairs": pairs, "poems": sources, "bayts": bayts}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    pos = [a for a in argv if not a.startswith("--")]
    opt = dict(a[2:].split("=", 1) for a in argv if a.startswith("--") and "=" in a)
    paths = [Path(x) for x in pos[:2]]
    page, key = build(*(json.loads(x.read_text(encoding="utf-8")) for x in paths),
                      hashlib.sha256(b"".join(x.read_bytes() for x in paths)).hexdigest(),
                      int(opt.get("rewrite-draw", 1)), int(opt.get("unlike-draw", 0)))
    key["inputs"] = {x.name: hashlib.sha256(x.read_bytes()).hexdigest() for x in paths}
    Path(pos[2]).write_text(page, encoding="utf-8", newline="\n")
    Path(pos[3]).write_text(json.dumps(key, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(pos[2], len(key["pairs"]), "pairs,", len(key["bayts"]), "bayts")


if __name__ == "__main__":
    main()

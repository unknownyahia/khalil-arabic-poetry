"""Build the review packet for the prosodist's sign-off (03 §1) from the rule sources, so that what the reviewer
signs is exactly what the code reads. Rules, tables and instructions are copied from the files in SOURCES and their
SHA-256 digests are printed on the sign-off sheet; none of them is typed here (P-0001).

    python tools/handoffs/prosodist_packet.py              write docs/handoffs/prosodist-review-packet.html
    python tools/handoffs/prosodist_packet.py OUT.html     write it elsewhere (tests/test_handoffs.py compares bytes)
    python tools/handoffs/prosodist_packet.py --sources    print each English item with the digest its rendering needs

The English text is the reference. The Arabic beside it is an aid written for the reader (ar.py). Each rendering
stores the digest of the English it was written from, so a changed rule cannot keep a stale rendering, and an item
with no rendering stops the build (P-0020).
"""
from __future__ import annotations

import hashlib
import html
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ar import AR, COVER_AR, COVER_EN, EXTRA_QUESTIONS, GLOSS  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
DESIGN = REPO / "docs" / "design"
RULES = DESIGN / "rules" / "meters.draft.yaml"
VERIFIER = DESIGN / "03-verifier.md"
EVALUATION = DESIGN / "05-evaluation-and-statistics.md"
SOURCES = (RULES, VERIFIER, EVALUATION)
OUT = REPO / "docs" / "handoffs" / "prosodist-review-packet.html"
# (key, file, section number, heading shown in the packet)
SECTIONS = (
    ("03§1", VERIFIER, "1", "What the sign-off covers", "ما الذي يُعتمد", "03 §1"),
    ("03§4", VERIFIER, "4", "Prosodic writing, PW01–PW12", "الكتابة العروضية", "03 §4"),
    ("03§9", VERIFIER, "9", "Rawī, RW01–RW09", "حرف الرويّ", "03 §9"),
    ("05§2", EVALUATION, "2", "Prosody reader instructions", "تعليمات القرّاء", "05 §2"),
)


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def section(path: Path, number: str) -> str:
    text = path.read_text(encoding="utf-8")
    found = re.search(rf"^## {re.escape(number)}\. [^\n]*\n(.*?)(?=^## |\Z)", text, flags=re.M | re.S)
    if not found:
        raise SystemExit(f"refused: {path.name} has no section {number}")
    return found.group(1)


def cells(row: str) -> list[str]:
    return [c.strip() for c in row.strip().strip("|").split("|")]


def blocks(md: str):
    """Paragraphs, numbered lists and tables of a section, in order. Code blocks are for programmers and are left out."""
    lines, i = md.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                i += 1
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(cells(lines[i]))
                i += 1
            yield "table", (rows[0], rows[2:])
        elif re.match(r"\d+\. ", line):
            items = []
            while i < len(lines) and re.match(r"\d+\. ", lines[i]):
                items.append(re.sub(r"^\d+\. ", "", lines[i]))
                i += 1
            yield "list", items
        elif not line.strip() or line.startswith("#"):
            i += 1
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("|", "```")) \
                    and not re.match(r"\d+\. ", lines[i]):
                para.append(lines[i])
                i += 1
            yield "paragraph", " ".join(para)


def items(key: str, md: str):
    """Every translatable item of a section: (item key, English text). Table rows are keyed by their first cell."""
    n_para = 0
    for kind, body in blocks(md):
        if kind == "paragraph":
            n_para += 1
            yield f"{key}.p{n_para}", body
        elif kind == "list":
            for n, text in enumerate(body, 1):
                yield f"{key}.{n}", text
        else:
            head, rows = body
            keep = [j for j, h in enumerate(head) if j > 0 and not h.startswith("Example")]
            for row in rows:
                yield f"{key}.{row[0].strip('`')}", " | ".join(row[j] for j in keep)


def rendering(key: str, english: str) -> str:
    if key not in AR:
        raise SystemExit(f"refused: no Arabic rendering for {key}; run --sources and add it to tools/handoffs/ar.py")
    want, text = AR[key]
    if want != digest(english):
        raise SystemExit(f"refused: the English of {key} changed (digest {digest(english)}, rendering written for "
                         f"{want}); review the rendering in tools/handoffs/ar.py")
    return text


def confirms(node, path=()):
    """Every `confirm` item of the rule file, in file order, with where it sits."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "confirm":
                for n, text in enumerate(v if isinstance(v, list) else [v], 1):
                    yield ".".join(path), n, text
            else:
                yield from confirms(v, path + (str(k),))


def questions(rules: dict):
    """Every decision the sign-off needs: the rule file's confirm items, each rule marked **Confirm**, then the open
    questions that measurements raised (ar.EXTRA_QUESTIONS)."""
    out = [(f"rules/meters.draft.yaml: {where}", text, f"Q:{where}:{n}") for where, n, text in confirms(rules)]
    for key, md_key in (("03§4", "03 §4"), ("03§9", "03 §9")):
        for item, english in items(key, section(VERIFIER, key[-1])):
            if "**Confirm" in english:
                rule_id = item.split(".", 1)[1]
                out.append((f"{md_key}, {rule_id}", english, f"Q:{rule_id}"))
    out += [(source, english, key) for key, source, english in EXTRA_QUESTIONS]
    return [(source, english, rendering(key, english)) for source, english, key in out]


ARABIC = "\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF"
# An Arabic phrase inside left-to-right text: Arabic letters and marks, with the spaces, digits and connectors
# (→ + / =) between them. It is shown right to left as one unit, its arrows turned to point the way it is read,
# and its digit groups kept left to right, so «الْحَقُّ → حَقْقُ» reads from source to result for an Arabic reader.
ARABIC_RUN = re.compile(rf"[{ARABIC}](?:[{ARABIC}\s→+/=0-9]*[{ARABIC}0-9])?")
# A Latin, digit or code run inside right-to-left text, kept left to right: «(03 §1)», «PW01–PW12», «signed_off».
LATIN_RUN = re.compile(r"[A-Za-z0-9§_](?:[A-Za-z0-9§_.:/–\- ]*[A-Za-z0-9§_])?")


def isolate(text: str, rtl: bool, turn_arrows: bool = True) -> str:
    """Escape text, isolating embedded runs of the other direction so that the Unicode bidi algorithm cannot reorder
    the neutral characters around them (P-0020 follow-up: the first rendering showed «(03 §1)» as «(1§ 03)» and
    pointed the example arrows backwards)."""
    out, last = [], 0
    for m in (LATIN_RUN if rtl else ARABIC_RUN).finditer(text):
        out.append(html.escape(text[last:m.start()], quote=False))
        run = html.escape(m.group(0), quote=False)
        if rtl:
            out.append(f'<bdi dir="ltr">{run}</bdi>')
        else:
            run = run.replace("→", "←") if turn_arrows else run
            run = re.sub(r"[0-9]+(?: [0-9]+)*", lambda d: f'<bdi dir="ltr">{d.group(0)}</bdi>', run)
            out.append(f'<bdi dir="rtl" lang="ar">{run}</bdi>')
        last = m.end()
    out.append(html.escape(text[last:], quote=False))
    return "".join(out)


def inline(text: str, rtl: bool = False) -> str:
    text = isolate(text, rtl)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)


def ar(text: str) -> str:
    """A short Arabic label inside left-to-right text."""
    return f'<bdi class="ar" dir="rtl" lang="ar">{html.escape(text, quote=False)}</bdi>'


def ar_block(text: str, tag: str = "p") -> str:
    return f'<{tag} class="ar" dir="rtl" lang="ar">{inline(text, rtl=True)}</{tag}>'


def gloss(term) -> str:
    terms = term if isinstance(term, list) else [term]
    missing = [t for t in terms if t not in GLOSS]
    if missing:
        raise SystemExit(f"refused: no Arabic gloss for {missing} in tools/handoffs/ar.py")
    return " + ".join(f"{html.escape(t)} ({ar(GLOSS[t])})" for t in terms)


def foot(rules: dict, name: str) -> str:
    f = rules["feet"][name]
    return f'{ar(f["arabic"])} <code>{f["pattern"]}</code>'


def meters_html(rules: dict, raw: str) -> str:
    out = ['<p>Notation: <code>1</code> is a mutaḥarrik letter and <code>0</code> a sākin letter in prosodic writing; '
           'the leftmost digit is the first letter of the foot.</p>',
           ar_block("الأنماط: ١ للحرف المتحرّك و٠ للساكن في الكتابة العروضية، وأول رقمٍ من اليسار هو أول حرفٍ في "
                    "التفعيلة؛ فـ«فعولن» = 11010."),
           f'<p>Rule set <code>{rules["ruleset_id"]}</code>, revision <code>{rules["ruleset_revision"]}</code>, status '
           f'<code>{rules["status"]}</code>, taḍwīr supported: <code>{str(rules["supports_tadwir"]).lower()}</code>.</p>',
           "<h3>Feet <bdi class=\"ar\" dir=\"rtl\" lang=\"ar\">التفاعيل</bdi></h3>",
           "<table><tr><th>ID</th><th>Foot</th><th>Pattern</th><th>Derived from</th><th>Variation</th></tr>"]
    for name, f in rules["feet"].items():
        derived = foot(rules, f["of"]) if "of" in f else "—"
        variation = gloss(f["variation"]) if "variation" in f else "—"
        out.append(f'<tr><td><code>{name}</code></td><td class="ar" dir="rtl" lang="ar">{html.escape(f["arabic"])}</td>'
                   f'<td><code>{f["pattern"]}</code></td><td>{derived}</td><td>{variation}</td></tr>')
    out.append("</table>")
    for key, m in rules["meters"].items():
        out.append(f'<h3>{html.escape(key)} {ar(m["arabic"])} '
                   f'— form {gloss(m["form"])}</h3>')
        out.append("<table><tr><th>Ḥashw position (each half)</th><th>Allowed feet</th></tr>")
        for n, allowed in enumerate(m["hashw"], 1):
            out.append(f"<tr><td>{n}</td><td>{' · '.join(foot(rules, a) for a in allowed)}</td></tr>")
        out.append("</table>")
        for part, title in (("arud", "ʿArūḍ (last foot of the ṣadr) العروض"), ("darb", "Ḍarb (last foot of the ʿajuz) الضرب")):
            out.append(f"<table><tr><th>{title}</th><th>Name</th><th>Feet</th></tr>")
            for code, form in m[part].items():
                note = f'<br><strong>Confirm:</strong> {inline(form["confirm"])}' if "confirm" in form else ""
                out.append(f'<tr><td><code>{code}</code></td><td class="ar" dir="rtl" lang="ar">{html.escape(form["arabic"])}</td>'
                           f"<td>{' · '.join(foot(rules, x) for x in form['feet'])}{note}</td></tr>")
            out.append("</table>")
        fams = ", ".join(f'<code>{k}</code> = {v["arud"]} + {v["darb"]}' for k, v in m["families"].items())
        out.append(f"<p>Families (ʿarūḍ + ḍarb): {fams}.</p>")
        out.append(f"<p>Not allowed: {', '.join(gloss(x) for x in m['excluded_variations'])}.</p>")
        for text in m.get("confirm", []):
            out.append(f"<p><strong>Confirm:</strong> {inline(text)}</p>")
    comment = re.search(r"((?:^#[^\n]*\n)+)tasri:", raw, flags=re.M)
    out.append("<h3>Taṣrīʿ <bdi class=\"ar\" dir=\"rtl\" lang=\"ar\">التصريع</bdi></h3>")
    if comment:
        out.append(f"<p>{inline(' '.join(ln.lstrip('# ').strip() for ln in comment.group(1).splitlines()))}</p>")
    out.append(f"<p><code>first_bayt_arud_may_follow_darb: {str(rules['tasri']['first_bayt_arud_may_follow_darb']).lower()}"
               f"</code>. <strong>Confirm:</strong> {inline(rules['tasri']['confirm'])}</p>")
    out.append(f"<p>One family per poem: <code>{str(rules['consistency']['one_family_per_poem']).lower()}</code> "
               "(the reachable family sets of all bayts must intersect).</p>")
    return "\n".join(out)


def section_html(key: str, path: Path, number: str) -> str:
    out, n_para = [], 0
    for kind, body in blocks(section(path, number)):
        if kind == "paragraph":
            n_para += 1
            out.append(f"<p>{inline(body)}</p>" + ar_block(rendering(f"{key}.p{n_para}", body)))
        elif kind == "list":
            out.append('<table class="pairs"><tr><th></th><th>English (reference)</th><th>بالعربية (للتيسير)</th></tr>')
            for n, text in enumerate(body, 1):
                out.append(f'<tr><td>{n}</td><td>{inline(text)}</td>'
                           f'<td class="ar" dir="rtl" lang="ar">{inline(rendering(f"{key}.{n}", text))}</td></tr>')
            out.append("</table>")
        else:
            head, rows = body
            keep = [j for j, h in enumerate(head) if j > 0 and not h.startswith("Example")]
            out.append("<table><tr>" + "".join(f"<th>{inline(h)}</th>" for h in head) + "<th>بالعربية (للتيسير)</th></tr>")
            for row in rows:
                english = " | ".join(row[j] for j in keep)
                out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + '<td class="ar" dir="rtl" lang="ar">'
                           f'{inline(rendering(f"{key}.{row[0].strip(chr(96))}", english))}</td></tr>')
            out.append("</table>")
    return "\n".join(out)


CSS = """
@page { size: A4; margin: 16mm 15mm; }
body { font-family: "Amiri", "Noto Naskh Arabic", "Geeza Pro", "Traditional Arabic", "Times New Roman", serif;
       font-size: 11.5pt; line-height: 1.45; color: #111; max-width: 190mm; margin: 0 auto; }
h1 { font-size: 20pt; margin: 0 0 4pt; } h2 { font-size: 15pt; margin: 18pt 0 6pt; border-bottom: 1px solid #999; }
h3 { font-size: 12.5pt; margin: 12pt 0 4pt; }
.ar { font-family: "Amiri", "Noto Naskh Arabic", "Geeza Pro", "Traditional Arabic", serif; font-size: 12.5pt; }
p.ar, li.ar, div.ar { text-align: right; background: #f6f6f2; padding: 2pt 6pt; margin: 2pt 0 8pt; }
code { font-family: "DejaVu Sans Mono", Menlo, Consolas, monospace; font-size: 9.5pt; }
table { border-collapse: collapse; width: 100%; margin: 4pt 0 10pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th, td { border: 1px solid #aaa; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #eee; } td.ar { text-align: right; }
.page { break-before: page; }
pre { font-family: "DejaVu Sans Mono", Menlo, Consolas, monospace; font-size: 8.5pt; white-space: pre-wrap;
      border: 1px solid #ccc; padding: 6pt; direction: ltr; }
.box { display: inline-block; width: 9pt; height: 9pt; border: 1px solid #333; margin: 0 4pt; vertical-align: middle; }
.line { display: inline-block; min-width: 120mm; border-bottom: 1px solid #333; }
.sums code { word-break: break-all; font-size: 8pt; }
"""


def build() -> str:
    raw = RULES.read_text(encoding="utf-8")
    rules = yaml.safe_load(raw)
    qs = questions(rules)
    sums = [(p.relative_to(REPO).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest()) for p in SOURCES]
    parts = ['<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">',
             "<title>Khalīl — prosody rules for review and sign-off</title>", f"<style>{CSS}</style></head><body>",
             '<h1>Khalīl — prosody rules for review and sign-off</h1>',
             '<h1 class="ar" dir="rtl" lang="ar">خليل — مراجعة قواعد العَروض واعتمادها</h1>']
    parts += [ar_block(p, "div") for p in COVER_AR.format(questions=len(qs)).strip().split("\n\n")]
    parts += [f"<p>{inline(p)}</p>" for p in COVER_EN.format(questions=len(qs)).strip().split("\n\n")]
    parts.append("<h2>Contents</h2><ol>" + "".join(f"<li>{h[3]} — <bdi class=\"ar\" dir=\"rtl\" lang=\"ar\">{h[4]}</bdi> ({h[5]})</li>"
                                                     for h in SECTIONS[:1]) +
                 '<li>The two meters — <bdi class="ar" dir="rtl" lang="ar">البحران</bdi> (rules/meters.draft.yaml)</li>' +
                 "".join(f"<li>{h[3]} — <bdi class=\"ar\" dir=\"rtl\" lang=\"ar\">{h[4]}</bdi> ({h[5]})</li>" for h in SECTIONS[1:]) +
                 '<li>Questions that need your decision — <bdi class="ar" dir="rtl" lang="ar">أسئلة تحتاج قرارك</bdi></li>'
                 '<li>Sign-off sheet — <bdi class="ar" dir="rtl" lang="ar">ورقة الاعتماد</bdi></li>'
                 '<li>Appendix: the rule file as the code reads it — <bdi class="ar" dir="rtl" lang="ar">ملحق: ملف القواعد</bdi></li></ol>')
    numbered = [SECTIONS[0], ("meters",), *SECTIONS[1:]]
    for n, sec in enumerate(numbered, 1):
        if sec[0] == "meters":
            parts.append(f'<h2 class="page">{n}. The two meters <bdi class="ar" dir="rtl" lang="ar">البحران: التفاعيل والأعاريض '
                         "والأضرب</bdi> <small>(rules/meters.draft.yaml)</small></h2>")
            parts.append(meters_html(rules, raw))
        else:
            key, path, number, title, title_ar, ref = sec
            page = ' class="page"' if n > 1 else ""
            parts.append(f'<h2{page}>{n}. {title} <bdi class="ar" dir="rtl" lang="ar">{title_ar}</bdi> <small>({ref})</small></h2>')
            parts.append(section_html(key, path, number))
    n = len(numbered) + 1
    parts.append(f'<h2 class="page">{n}. Questions that need your decision <bdi class="ar" dir="rtl" lang="ar">أسئلة تحتاج قرارك'
                 "</bdi></h2>")
    parts.append('<table><tr><th></th><th>Question (reference)</th><th>السؤال</th><th>Where</th></tr>')
    for q, (source, english, arabic) in enumerate(qs, 1):
        parts.append(f'<tr><td>Q{q}</td><td>{inline(english)}</td><td class="ar" dir="rtl" lang="ar">{inline(arabic)}</td>'
                     f"<td>{inline(source)}</td></tr>")
    parts.append("</table>")
    parts.append(f'<h2 class="page">{n + 1}. Sign-off sheet <bdi class="ar" dir="rtl" lang="ar">ورقة الاعتماد</bdi></h2>')
    parts.append(ar_block("اختر لكل أمرٍ واحدًا من الثلاثة، واكتب قرارك في كل سؤال. التعديلات تُكتب على هذه الورقة أو "
                          "في ورقةٍ مرفقة."))
    parts.append(f'<p>Rule set <code>{rules["ruleset_id"]}</code>, revision <code>{rules["ruleset_revision"]}</code>. '
                 "This sheet signs the files below, identified by their SHA-256 digests:</p><table class=\"sums\">"
                 "<tr><th>File</th><th>SHA-256</th></tr>" +
                 "".join(f"<tr><td><code>{p}</code></td><td><code>{s}</code></td></tr>" for p, s in sums) + "</table>")
    choices = ('<span class="box"></span>Approved <bdi class="ar" dir="rtl" lang="ar">معتمد</bdi><br>'
               '<span class="box"></span>Approved with the attached changes <bdi class="ar" dir="rtl" lang="ar">معتمد مع '
               'التعديلات المرفقة</bdi><br><span class="box"></span>Not approved <bdi class="ar" dir="rtl" lang="ar">غير معتمد</bdi>')
    parts.append("<table><tr><th>Item</th><th>Decision</th></tr>")
    for key, text in items("03§1", section(VERIFIER, "1")):
        number = key.split(".", 1)[1]
        if number.isdigit():                 # the numbered items of 03 §1; its paragraphs are not items to sign
            parts.append(f"<tr><td>{number}. {inline(text)}</td><td>{choices}</td></tr>")
    parts.append("</table><table><tr><th>Question</th><th>Decision <bdi class=\"ar\" dir=\"rtl\" lang=\"ar\">القرار</bdi></th></tr>")
    parts += [f'<tr><td>Q{q}</td><td><span class="line">&nbsp;</span></td></tr>' for q in range(1, len(qs) + 1)]
    parts.append("</table>")
    parts.append(ar_block("أُقرّ بأنني لن أكون من قرّاء التأهيل ولا الحَكَم بينهم."))
    parts.append("<p>I will not be a qualification reader or adjudicator.</p>")
    for label in ("Name (kept by the coordinator, never in the repository) — الاسم",
                  "Reviewer ID (given by the coordinator) — رمز المراجع", "Signature — التوقيع", "Date — التاريخ"):
        parts.append(f'<p>{inline(label)}: <span class="line">&nbsp;</span></p>')
    parts.append(f'<h2 class="page">Appendix <bdi class="ar" dir="rtl" lang="ar">ملحق</bdi>: <code>{sums[0][0]}</code> as the '
                 f"code reads it</h2><pre>{isolate(raw, rtl=False, turn_arrows=False)}</pre>")
    parts.append("</body></html>\n")
    return "\n".join(parts)


def main(argv: list[str]) -> None:
    if argv[1:2] == ["--sources"]:
        for key, path, number, *_ in SECTIONS:
            for item, english in items(key, section(path, number)):
                print(f"{item}\t{digest(english)}\t{english}")
        rules = yaml.safe_load(RULES.read_text(encoding="utf-8"))
        for where, n, text in confirms(rules):
            print(f"Q:{where}:{n}\t{digest(text)}\t{text}")
        for key, md_key in (("03§4", "03 §4"), ("03§9", "03 §9")):
            for item, english in items(key, section(VERIFIER, key[-1])):
                if "**Confirm" in english:
                    print(f"Q:{item.split('.', 1)[1]}\t{digest(english)}\t{english}")
        for key, _, english in EXTRA_QUESTIONS:
            print(f"{key}\t{digest(english)}\t{english}")
        return
    out = Path(argv[1]) if len(argv) > 1 else OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(build())
    print(f"wrote {out}")


if __name__ == "__main__":
    main(sys.argv)

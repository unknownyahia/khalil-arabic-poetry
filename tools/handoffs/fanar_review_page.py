"""Build the page Yahia's friend uses to mark the Fanar-2-Diwan poems (D-0034, D-0037): for each bayt, whether it
is in the requested meter and ends on the requested rawī, in his own judgement. The verifier's verdicts are on the
page but hidden until he chooses to see them, so they do not lead his marks. His marks stay in his browser and are
copied out as one block of text to send back. One self-contained file; it works offline on a phone.

Usage: python tools/handoffs/fanar_review_page.py <poems.jsonl> <assessment.json> <out.html> [draws per request]
        [--tashkil] [--checker-reading]
(assessment.json: the output of tools/measurements/assess_fanar.py --poems for the same poems.)
--checker-reading puts, with the hidden verdicts of each bayt the checker passes, the reading it scanned the bayt with
(the assessment's `reading`), and asks whether that reading is right (P-0066): the second page showed that a pass can
rest on a reading no reader would choose.
"""
import hashlib
import html
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
POEMS, ASSESSMENT, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
DRAWS = int(sys.argv[4]) if len(sys.argv) > 4 and not sys.argv[4].startswith("--") else 2
TASHKIL = "--tashkil" in sys.argv[1:]          # each half shown with CATT's marks (D-0040): the friend asked for them
READING = "--checker-reading" in sys.argv[1:]  # P-0066
METER = {"taweel": "الطويل", "kamil": "الكامل"}
SIGN = {"pass": ("✓", "يوافق"), "fail": ("✗", "لا يوافق"), "uncertain": ("؟", "لم يقطع")}
AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def ar(n) -> str:
    return str(n).translate(AR_DIGITS)


_CATT = []


def marked(text: str) -> str:
    """The half as the model wrote it, or with CATT's marks when --tashkil is given (the same reading for every bayt,
    whatever the verifier found, so the marks do not lead his judgement)."""
    if not TASHKIL or not text:
        return text
    if not _CATT:
        import yaml
        sys.path.insert(0, str(REPO / "src"))
        from arabic_poetry.verification import diacritizer as D
        cfg = yaml.safe_load((REPO / "configs" / "external" / "catt-eo.yaml").read_text(encoding="utf-8"))
        _CATT.append(D.CattEO(cfg))
    return _CATT[0]([text])[0]


def reading(b: dict) -> str:
    """The checker's scanning reading of a bayt it passed, and the question whether that reading is right."""
    if not READING or not b.get("reading"):
        return ""
    s, a = (html.escape(x) for x in b["reading"])
    return (f'<div class="reading">قرأه المدقّق هكذا فاستقام له الوزن: <span class="half">{s}</span> ⁂ '
            f'<span class="half">{a}</span></div>'
            '<div class="group" data-field="reading"><span class="label">هذه القراءة</span>'
            '<button data-value="ok">تصحّ</button><button data-value="wrong">لا تصحّ</button></div>')


def main():
    raw = POEMS.read_bytes()
    poems = [json.loads(x) for x in raw.decode("utf-8").splitlines()]
    verdicts = {(p["request_id"], p["draw"]): p for p in json.loads(ASSESSMENT.read_text(encoding="utf-8"))["poems_detail"]}
    import yaml
    topics = yaml.safe_load((REPO / "configs" / "external" / "fanar-2-diwan.yaml").read_text(encoding="utf-8"))["tags"]["topics"]
    chosen = [p for p in poems if p["draw"] < DRAWS]
    cards, total = [], 0
    for n, p in enumerate(chosen, 1):
        rq, v = p["request"], verdicts[(p["request_id"], p["draw"])]
        assert v["lines"] == p["lines"], "the assessment is of other poems"
        rows = []
        for i, ((s, a), b) in enumerate(zip(p["lines"], v["bayts"]), 1):
            key = f"{p['request_id'][-2:]}.{p['draw']}.{i}"
            total += 1
            ms, rs = SIGN[b["meter"]], SIGN[b["rawi"]]
            rows.append(f"""
      <div class="bayt" data-key="{key}">
        <div class="verse"><span class="half">{html.escape(marked(s)) or '—'}</span><span class="half">{html.escape(marked(a)) or '—'}</span></div>
        <div class="marks">
          <div class="group" data-field="meter"><span class="label">الوزن</span>
            <button data-value="ok">موزون</button><button data-value="broken">مكسور</button><button data-value="unsure">لا أدري</button></div>
          <div class="group" data-field="rawi"><span class="label">الرويّ</span>
            <button data-value="ok">صحيح</button><button data-value="wrong">خطأ</button></div>
          <div class="machine" hidden>المدقّق: الوزن {ms[0]} {ms[1]} · الرويّ {rs[0]} {rs[1]}{reading(b)}</div>
        </div>
      </div>""")
        cards.append(f"""
    <section class="poem" data-poem="{p['request_id'][-2:]}.{p['draw']}">
      <h2>القصيدة {ar(n)}</h2>
      <p class="request">البحر: <b>{METER[rq['meter_id']]}</b> · الرويّ: <b>{rq['rawi']}</b> · الموضوع المطلوب: {html.escape(rq['subject'])}
        <span class="aside">(النموذج لا يقرأ الموضوع، أعطيناه تصنيفه «{topics[p['request_id']]}»)</span></p>
      {''.join(rows)}
      <textarea placeholder="ملاحظة على القصيدة (اختياري)" data-note="{p['request_id'][-2:]}.{p['draw']}"></textarea>
    </section>""")
    digest = hashlib.sha256(raw).hexdigest()
    page = TEMPLATE.replace("{{CARDS}}", "".join(cards)).replace("{{TOTAL}}", str(total)).replace("{{TOTAL_AR}}", ar(total)) \
        .replace("{{DIGEST}}", digest[:12]) \
        .replace("{{READING_CSS}}", "\n  .reading { margin-top: 6px; color: var(--ink); font-size: 1.05em; }" if READING else "") \
        .replace("{{NOTE}}", ("\n    <p>التشكيل آليّ وقد يخطئ، فاحكم على أحسن قراءةٍ تراها للبيت.</p>" if TASHKIL else "")
                 + ("\n    <p>بعد أن تحكم على الأبيات كلها، اضغط «أظهر حكم المدقّق»: تحت كل بيتٍ قبِل المدقّقُ وزنَه تجد القراءة "
                    "التي وزنه بها. قل لنا هل تصحّ هذه القراءة لغةً ومعنى.</p>" if READING else ""))
    OUT.write_text(page, encoding="utf-8", newline="\n")
    print(OUT, len(chosen), "poems,", total, "bayts; poems file", digest[:12])


TEMPLATE = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>خليل</title>
<meta name="claude:search" content="A marking sheet for short Arabic poems. A reader who knows Arabic prosody marks each verse as metrical or broken and its rhyme letter as right or wrong, then copies the marks as text to send back. A right-to-left page with one card per poem, the two half-lines of each verse side by side, and pill buttons. Also a review form, verse checklist or prosody worksheet.">
<style>
  :root { color-scheme: light dark; --ink: #1f2328; --muted: #5d6670; --line: #d9dee3; --paper: #fbfaf7; --card: #fff;
          --accent: #8a5a19; --ok: #1d7a46; --no: #a33a2c; }
  @media (prefers-color-scheme: dark) { :root:not([data-theme=light]) { --ink: #e8e6e1; --muted: #a5acb4; --line: #3a4048;
          --paper: #14171b; --card: #1d2127; --accent: #d9a55b; --ok: #2f9e66; --no: #c8543f; } }
  :root[data-theme=dark] { color-scheme: dark; --ink: #e8e6e1; --muted: #a5acb4; --line: #3a4048; --paper: #14171b;
          --card: #1d2127; --accent: #d9a55b; --ok: #2f9e66; --no: #c8543f; }
  :root[data-theme=light] { color-scheme: light; }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--paper); color: var(--ink);
         font: 17px/1.7 "Amiri", "Noto Naskh Arabic", "Geeza Pro", "Traditional Arabic", serif; }
  main { max-width: 860px; margin: 0 auto; padding: 24px 16px 120px; }
  h1 { font-size: 1.6em; margin: 0 0 8px; color: var(--accent); }
  h2 { font-size: 1.15em; margin: 0 0 4px; }
  .intro p { margin: 0 0 10px; }
  .poem { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 16px; margin: 18px 0; }
  .request { margin: 0 0 12px; color: var(--muted); }
  .request b { color: var(--ink); }
  .aside { font-size: .85em; }
  .bayt { border-top: 1px dashed var(--line); padding: 12px 0; }
  .verse { display: grid; grid-template-columns: 1fr 1fr; gap: 8px 32px; font-size: 1.15em; }
  .half:first-child { text-align: right; } .half:last-child { text-align: left; }
  @media (max-width: 560px) { .verse { grid-template-columns: 1fr; } .half:last-child { text-align: right; padding-right: 2em; } }
  .marks { display: flex; flex-wrap: wrap; gap: 8px 18px; margin-top: 8px; align-items: center; }
  .group { display: flex; gap: 6px; align-items: center; }
  .label { color: var(--muted); font-size: .9em; margin-left: 4px; }
  button { font: inherit; font-size: .9em; padding: 2px 12px; border: 1px solid var(--line); border-radius: 999px;
           background: var(--card); color: var(--ink); cursor: pointer; min-height: 36px; }
  button.on[data-value="ok"] { background: var(--ok); border-color: var(--ok); color: #fff; }
  button.on[data-value="broken"], button.on[data-value="wrong"] { background: var(--no); border-color: var(--no); color: #fff; }
  button.on[data-value="unsure"] { background: var(--muted); border-color: var(--muted); color: #fff; }
  .machine { width: 100%; color: var(--muted); font-size: .9em; }{{READING_CSS}}
  textarea { width: 100%; min-height: 3em; margin-top: 10px; font: inherit; font-size: .95em; padding: 6px 8px;
             border: 1px solid var(--line); border-radius: 8px; background: var(--card); color: var(--ink); }
  footer { position: fixed; bottom: 0; left: 0; right: 0; background: var(--card); border-top: 1px solid var(--line);
           padding: 10px 16px; display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: center; }
  footer button { padding: 6px 16px; }
  #copy { background: var(--accent); border-color: var(--accent); color: #fff; }
  #out { width: 100%; max-width: 860px; min-height: 6em; direction: ltr; font: 13px/1.4 monospace; display: none; }
  button:focus-visible, textarea:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .provenance { color: var(--muted); font-size: .8em; }
</style>
</head>
<body>
<main>
  <div class="intro">
    <h1>خليل</h1>{{NOTE}}
  </div>
  {{CARDS}}
  <p class="provenance">Fanar-2-Diwan (QCRI, Apache-2.0) · Khalīl · poems file {{DIGEST}}</p>
</main>
<footer>
  <span id="count">٠ من {{TOTAL_AR}}</span>
  <button id="copy">انسخ إجاباتي</button>
  <button id="reveal">أظهر حكم المدقّق</button>
  <textarea id="out" readonly></textarea>
</footer>
<script>
(function () {
  var KEY = "khalil-fanar-review-{{DIGEST}}", TOTAL = {{TOTAL}};
  var hot = window.claude && window.claude.hot;   // on claude.ai: keeps the marks across a new version of the page
  var state = { marks: {}, notes: {} };
  try { var saved = JSON.parse(localStorage.getItem(KEY) || "null"); if (saved && saved.marks) state = saved; } catch (e) {}
  if (hot && hot.data && hot.data.marks) state = hot.data;
  if (hot && hot.snapshot) hot.snapshot(function () { return state; });
  function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} }
  function digits(n) { return String(n).replace(/[0-9]/g, function (d) { return "٠١٢٣٤٥٦٧٨٩"[d]; }); }
  function count() {
    var n = 0;
    Object.keys(state.marks).forEach(function (k) { if (state.marks[k].meter) n++; });
    document.getElementById("count").textContent = digits(n) + " من " + digits(TOTAL);
  }
  document.querySelectorAll(".bayt").forEach(function (b) {
    var key = b.dataset.key;
    b.querySelectorAll(".group").forEach(function (g) {
      var field = g.dataset.field;
      function paint() {
        var v = (state.marks[key] || {})[field];
        g.querySelectorAll("button").forEach(function (x) { x.classList.toggle("on", x.dataset.value === v); });
      }
      g.querySelectorAll("button").forEach(function (x) {
        x.addEventListener("click", function () {
          state.marks[key] = state.marks[key] || {};
          state.marks[key][field] = state.marks[key][field] === x.dataset.value ? undefined : x.dataset.value;
          save(); paint(); count();
        });
      });
      paint();
    });
  });
  document.querySelectorAll("textarea[data-note]").forEach(function (t) {
    t.value = state.notes[t.dataset.note] || "";
    t.addEventListener("input", function () { state.notes[t.dataset.note] = t.value; save(); });
  });
  document.getElementById("copy").addEventListener("click", function () {
    var text = JSON.stringify({ page: KEY, marks: state.marks, notes: state.notes });
    var out = document.getElementById("out"), btn = this;
    out.style.display = "block"; out.value = text; out.select();
    function manual() { btn.textContent = "انسخ النص الظاهر يدويًّا"; }
    try { navigator.clipboard.writeText(text).then(function () { btn.textContent = "نُسخت ✓"; }, manual); } catch (e) { manual(); }
  });
  document.getElementById("reveal").addEventListener("click", function () {
    var show = this.dataset.on !== "1";
    this.dataset.on = show ? "1" : "0";
    this.textContent = show ? "أخفِ حكم المدقّق" : "أظهر حكم المدقّق";
    document.querySelectorAll(".machine").forEach(function (m) { m.hidden = !show; });
  });
  count();
})();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()

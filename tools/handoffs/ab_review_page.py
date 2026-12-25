"""Build the fourth page for Yahia's friend (D-0049): for one draw of each request, Fanar-2-Diwan's poem and Claude's
rewrite of it, labelled أ and ب in an order drawn from the salt, without saying which is which. For each bayt he marks
the meter and whether the tashkīl shown is right; for each pair, which poem is closer to the subject and which is the
better poetry. The key (who wrote which poem, where each bayt's tashkīl came from) goes into its own file in the
repository, never into the page. One self-contained file that works offline on a phone; his marks stay in his browser
until he copies them out, as on the earlier pages (`fanar_review_page.py`, whose look this page keeps).

    python tools/handoffs/ab_review_page.py <poems.jsonl> <trial.json> <shown-reading.json> <rewrite.json>
        <out.html> <key.json> [--draw=0]

poems.jsonl: the run Fanar's poems come from; trial.json: `claude_trial.py assess` on its attempts (Claude's reading
of each); shown-reading.json: `tools/measurements/studio_shown_reading.py` on it (the checker's plainest reading,
P-0067); rewrite.json: `claude_edit.py assess` (Claude's rewrite, and the checker's own reading of it).

The salt (D-0049): an item goes first, or takes Claude's reading, when the first byte of sha256("khalil-page-4:" + its
key) is even. A pair's key is its request number ("01"); a bayt's key is its letters, the halves joined by " ⁂ ", so a
bayt that is in both poems shows one reading in both. The tashkīl shown: Claude's reading where the verifier passes
it in its marks, the checker's plainest where it scans; where both scan and differ, one of the two by the salt; where
neither, CATT's (D-0040).
"""
from __future__ import annotations

import hashlib
import html
import json
import sys
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "tools" / "llm"))

SALT = "khalil-page-4"
METER = {"taweel": "الطويل", "kamil": "الكامل"}
AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
LABELS = {"a": "أ", "b": "ب"}


def ar(n) -> str:
    return str(n).translate(AR_DIGITS)


def even(key: str) -> bool:
    return hashlib.sha256(f"{SALT}:{key}".encode("utf-8")).digest()[0] % 2 == 0


def letters_key(pair) -> str:
    from claude_trial import letters
    return " ⁂ ".join(letters(h) for h in pair)


def same(a, b) -> bool:
    return [unicodedata.normalize("NFC", x) for x in a] == [unicodedata.normalize("NFC", x) for x in b]


class Readings:
    """The tashkīl each bayt is shown with, decided once per bayt's letters."""

    def __init__(self, catt=None):
        self.done, self.catt = {}, catt

    def shown(self, pair, claude, checker) -> dict:
        k = letters_key(pair)
        if k not in self.done:
            if claude and checker and not same(claude, checker):
                src = "claude" if even(k) else "checker"
                self.done[k] = {"reading": claude if src == "claude" else checker, "source": src, "drawn": True}
            elif claude or checker:
                src = "both" if claude and checker else ("claude" if claude else "checker")
                self.done[k] = {"reading": claude or checker, "source": src, "drawn": False}
            else:
                self.done[k] = {"reading": self.catt([*pair]) if self.catt else list(pair), "source": "catt",
                                "drawn": False}
            self.done[k].update({"claude_scans": bool(claude), "checker_scans": bool(checker)})
        return self.done[k]


def fanar_poem(p: dict, trial: dict, plain: dict) -> list:
    """[(pair as written, Claude's reading if it scans, the checker's plainest if it scans, origin)]."""
    out = []
    for k, pair in enumerate(p["lines"], 1):
        key = f"{p['request_id'][-2:]}.{p['draw']}.{k}"
        kept = next((a for a in trial.get(key, {}).get("attempts", []) if a.get("kept")), None)
        claude = kept["reading"] if kept and kept.get("verifier_on_claude_reading", {}).get("meter") == "pass" else None
        checker = ((plain.get(key) or {}).get("least") or {}).get("reading")
        out.append((pair, claude, checker, "fanar"))
    return out


def claude_poem(row: dict, fanar: list) -> list:
    out = []
    for b, mine in zip(row["bayts"], row["checker_on_letters"]["bayts"]):
        if b["source"] == "fanar":                       # both rounds failed: Fanar's bayt, read as in Fanar's poem
            out.append(fanar[b["position"] - 1])
        else:
            out.append((b["pair"], b["pair"], mine["reading"] if mine["meter"] == "pass" else None, b["source"]))
    return out


def build(poems: list, trial: dict, plain: dict, rewrite: dict, draw: int, catt=None, digest: str = "") -> tuple[str, dict]:
    readings, sections, keys, pairs, total = Readings(catt), [], {}, {}, 0
    rows = {r["id"]: r for r in rewrite["rows"]}
    for p in sorted((p for p in poems if p["draw"] == draw), key=lambda p: p["request_id"]):
        req, rq = p["request_id"][-2:], p["request"]
        row = rows.get(f"{req}.{draw}")
        if not row or "problem" in row:
            continue
        fanar = fanar_poem(p, trial, plain)
        poems_here = {"claude": claude_poem(row, fanar), "fanar": fanar}
        order = ["claude", "fanar"] if even(req) else ["fanar", "claude"]
        pairs[req] = {"a": order[0], "b": order[1]}
        blocks = []
        for label, who in zip("ab", order):
            rows_html = []
            for k, (pair, claude, checker, origin) in enumerate(poems_here[who], 1):
                shown = readings.shown(pair, claude, checker)
                key = f"{req}.{label}.{k}"
                keys[key] = {"poem": who, "position": k, "origin": origin, "letters": letters_key(pair), **shown}
                total += 1
                s, a = (html.escape(x) for x in shown["reading"])
                rows_html.append(f"""
        <div class="bayt" data-key="{key}">
          <div class="verse"><span class="half">{s}</span><span class="half">{a}</span></div>
          <div class="marks">
            <div class="group" data-field="meter"><span class="label">الوزن</span>
              <button data-value="ok">موزون</button><button data-value="broken">مكسور</button><button data-value="unsure">لا أدري</button></div>
            <div class="group" data-field="tashkil"><span class="label">التشكيل</span>
              <button data-value="ok">يصحّ</button><button data-value="wrong">لا يصحّ</button></div>
          </div>
        </div>""")
            blocks.append(f"""
      <div class="poem-body">
        <h3>القصيدة {LABELS[label]}</h3>{''.join(rows_html)}
      </div>""")
        n = len(sections) + 1
        sections.append(f"""
    <section class="poem" data-pair="{req}">
      <h2>الطلب {ar(n)}</h2>
      <p class="request">البحر: <b>{METER[rq['meter_id']]}</b> · الرويّ: <b>{rq['rawi']}</b> · الموضوع المطلوب: <b>{html.escape(rq['subject'])}</b></p>
      {''.join(blocks)}
      <div class="choice" data-key="pair.{req}">
        <div class="group" data-field="subject"><span class="label">أقرب إلى الموضوع</span>
          <button data-value="a">أ</button><button data-value="b">ب</button><button data-value="same">سواء</button></div>
        <div class="group" data-field="poetry"><span class="label">أجود شعرًا (الصورة واللغة)</span>
          <button data-value="a">أ</button><button data-value="b">ب</button><button data-value="same">سواء</button></div>
      </div>
      <textarea placeholder="ملاحظة على القصيدتين (اختياري)" data-note="{req}"></textarea>
    </section>""")
    page_key = f"khalil-review-4-{digest[:12]}"
    page = (TEMPLATE.replace("{{SECTIONS}}", "".join(sections)).replace("{{TOTAL}}", str(total))
            .replace("{{TOTAL_AR}}", ar(total)).replace("{{PAGE_KEY}}", page_key).replace("{{DIGEST}}", digest[:12])
            .replace("{{INTRO}}", INTRO).replace("{{COUNT}}", "if (state.marks[k].meter) n++;"))
    return page, {"page": page_key, "salt": SALT, "draw": draw, "pairs": pairs, "bayts": keys}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    pos = [a for a in argv if not a.startswith("--")]
    draw = int(next((a.split("=")[1] for a in argv if a.startswith("--draw=")), 0))
    paths = [Path(x) for x in pos[:4]]
    raw = b"".join(x.read_bytes() for x in paths)
    poems = [json.loads(x) for x in paths[0].read_text(encoding="utf-8").splitlines() if x.strip()]
    trial = {r["id"]: r for r in json.loads(paths[1].read_text(encoding="utf-8"))["rows"]}
    plain = {r["key"]: r for r in json.loads(paths[2].read_text(encoding="utf-8"))["rows"]}
    rewrite = json.loads(paths[3].read_text(encoding="utf-8"))
    import yaml
    from arabic_poetry.verification import diacritizer as D
    catt = D.CattEO(yaml.safe_load((REPO / "configs" / "external" / "catt-eo.yaml").read_text(encoding="utf-8")))
    page, key = build(poems, trial, plain, rewrite, draw, catt, hashlib.sha256(raw).hexdigest())
    key["inputs"] = {x.name: hashlib.sha256(x.read_bytes()).hexdigest() for x in paths}
    Path(pos[4]).write_text(page, encoding="utf-8", newline="\n")
    Path(pos[5]).write_text(json.dumps(key, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    shown = {}
    for b in key["bayts"].values():
        shown[b["source"]] = shown.get(b["source"], 0) + 1
    print(pos[4], len(key["pairs"]), "pairs,", len(key["bayts"]), "bayts; tashkīl shown from", shown)


INTRO = """    <p>لكل طلبٍ قصيدتان كُتبتا بطريقتين مختلفتين، ولا نقول أيّهما كُتبت بأيّ طريقة.</p>
    <ol>
      <li>لكل بيت: هل هو موزونٌ على البحر المطلوب؟ وهل التشكيل المعروض صحيحٌ لغةً ومعنى؟ قد يكون البيت موزونًا وتشكيله خطأ.</li>
      <li>لكل طلب: أيّ القصيدتين أقرب إلى الموضوع المطلوب؟ وأيّهما أجود شعرًا؟</li>
      <li>في آخر الصفحة اضغط «انسخ إجاباتي» وأرسل النص.</li>
    </ol>
    <p>قد يتكرّر بيتٌ في القصيدتين، فاحكم عليه في الموضعين.</p>
"""

# Shared with the fifth page (unlike_review_page.py), which fills in its own introduction and count
TEMPLATE = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>خليل</title>
<meta name="claude:search" content="A marking sheet comparing pairs of short Arabic poems. For each request two poems are shown side by side, unlabelled as to author; a reader who knows Arabic prosody marks each verse's meter and whether its vowel marks are right, then picks which poem better fits the subject and which is better poetry, and copies the marks as text to send back.">
<style>
  :root { color-scheme: light dark; --ink: #1f2328; --muted: #5d6670; --line: #d9dee3; --paper: #fbfaf7; --card: #fff;
          --accent: #8a5a19; --ok: #1d7a46; --no: #a33a2c; }
  @media (prefers-color-scheme: dark) { :root:not([data-theme=light]) { --ink: #e8e6e1; --muted: #a5acb4; --line: #3a4048;
          --paper: #14171b; --card: #1d2127; --accent: #d9a55b; --ok: #2f9e66; --no: #c8543f; } }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--paper); color: var(--ink);
         font: 17px/1.7 "Amiri", "Noto Naskh Arabic", "Geeza Pro", "Traditional Arabic", serif; }
  main { max-width: 860px; margin: 0 auto; padding: 24px 16px 120px; }
  h1 { font-size: 1.6em; margin: 0 0 8px; color: var(--accent); }
  h2 { font-size: 1.15em; margin: 0 0 4px; }
  h3 { font-size: 1.05em; margin: 14px 0 0; color: var(--accent); }
  .intro p, .intro ol { margin: 0 0 10px; }
  .poem { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 16px; margin: 18px 0; }
  .poem-body { border-top: 2px solid var(--line); margin-top: 10px; }
  .request { margin: 0 0 6px; color: var(--muted); }
  .request b { color: var(--ink); }
  .bayt { border-top: 1px dashed var(--line); padding: 12px 0; }
  .poem-body h3 + .bayt { border-top: 0; }
  .verse { display: grid; grid-template-columns: 1fr 1fr; gap: 8px 32px; font-size: 1.15em; }
  .half:first-child { text-align: right; } .half:last-child { text-align: left; }
  @media (max-width: 560px) { .verse { grid-template-columns: 1fr; } .half:last-child { text-align: right; padding-right: 2em; } }
  .marks, .choice { display: flex; flex-wrap: wrap; gap: 8px 18px; margin-top: 8px; align-items: center; }
  .choice { border-top: 2px solid var(--line); padding-top: 12px; margin-top: 12px; }
  .group { display: flex; gap: 6px; align-items: center; }
  .label { color: var(--muted); font-size: .9em; margin-left: 4px; }
  button { font: inherit; font-size: .9em; padding: 2px 12px; border: 1px solid var(--line); border-radius: 999px;
           background: var(--card); color: var(--ink); cursor: pointer; min-height: 36px; }
  button.on[data-value="ok"] { background: var(--ok); border-color: var(--ok); color: #fff; }
  button.on[data-value="broken"], button.on[data-value="wrong"] { background: var(--no); border-color: var(--no); color: #fff; }
  button.on[data-value="unsure"] { background: var(--muted); border-color: var(--muted); color: #fff; }
  button.on[data-value="a"], button.on[data-value="b"], button.on[data-value="same"] { background: var(--accent);
           border-color: var(--accent); color: #fff; }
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
    <h1>خليل</h1>
{{INTRO}}  </div>
  {{SECTIONS}}
  <p class="provenance">Fanar-2-Diwan (QCRI, Apache-2.0) · Claude (Anthropic) · Khalīl · page {{DIGEST}}</p>
</main>
<footer>
  <span id="count">٠ من {{TOTAL_AR}}</span>
  <button id="copy">انسخ إجاباتي</button>
  <textarea id="out" readonly></textarea>
</footer>
<script>
(function () {
  var KEY = "{{PAGE_KEY}}", TOTAL = {{TOTAL}};
  var hot = window.claude && window.claude.hot;   // on claude.ai: keeps the marks across a new version of the page
  var state = { marks: {}, notes: {} };
  try { var saved = JSON.parse(localStorage.getItem(KEY) || "null"); if (saved && saved.marks) state = saved; } catch (e) {}
  if (hot && hot.data && hot.data.marks) state = hot.data;
  if (hot && hot.snapshot) hot.snapshot(function () { return state; });
  function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} }
  function digits(n) { return String(n).replace(/[0-9]/g, function (d) { return "٠١٢٣٤٥٦٧٨٩"[d]; }); }
  function count() {
    var n = 0;
    Object.keys(state.marks).forEach(function (k) { {{COUNT}} });
    document.getElementById("count").textContent = digits(n) + " من " + digits(TOTAL);
  }
  document.querySelectorAll("[data-key]").forEach(function (b) {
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
  count();
})();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()

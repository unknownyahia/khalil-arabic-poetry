// Khalīl studio page: the request form, the poem with each bayt's verdicts, and the selected bayt's scansion.
// Everything from the server is set with textContent, never as markup.
"use strict";
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var KEY = "khalil-studio-history-v1";
  var AR = "٠١٢٣٤٥٦٧٨٩";
  var ORD = ["الأول", "الثاني", "الثالث", "الرابع", "الخامس", "السادس", "السابع", "الثامن"];
  var FEET = { taweel: "فعولن مفاعيلن فعولن مفاعلن", kamil: "متفاعلن متفاعلن متفاعلن" };
  var state = { options: null, meter: "taweel", rawi: "ب", topic: "عام", count: 2, current: null, sel: 0, history: [], busy: false };

  function ar(n) { return String(n).replace(/[0-9]/g, function (d) { return AR[+d]; }); }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function secs(s) { return s < 1 ? "أقل من ثانية" : ar(Math.round(s)) + " ث"; }
  function baytsWord(n) { return n === 2 ? "بيتان" : ar(n) + " أبيات"; }
  function meterName(id) { var m = (state.options && state.options.meters || []).filter(function (x) { return x.id === id; })[0]; return m ? m.name : id; }

  try { var saved = JSON.parse(localStorage.getItem(KEY) || "[]"); if (Array.isArray(saved)) state.history = saved; } catch (e) { /* storage may be off */ }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(state.history.slice(0, 12))); } catch (e) { /* fine */ } }

  function api(path, body) {
    var init = body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
    return fetch(path, init).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (data) {
        if (!r.ok) { var e = new Error(data.detail || data.error || String(r.status)); e.status = r.status; throw e; }
        return data;
      });
    });
  }

  // --- the form --------------------------------------------------------------------------------------------
  function renderForm() {
    var o = state.options, meters = $("meters"), letters = $("letters"), topic = $("topic");
    clear(meters); clear(letters); clear(topic);
    o.meters.forEach(function (m) {
      var b = el("button"); b.type = "button"; b.setAttribute("aria-pressed", String(state.meter === m.id));
      b.appendChild(el("span", "name", m.name)); b.appendChild(el("span", "feet-line", FEET[m.id] || ""));
      b.addEventListener("click", function () { state.meter = m.id; renderForm(); });
      meters.appendChild(b);
    });
    o.rawi.forEach(function (c) {
      var b = el("button", null, c); b.type = "button"; b.setAttribute("aria-pressed", String(state.rawi === c));
      b.setAttribute("aria-label", "رويّ " + c);
      b.addEventListener("click", function () { state.rawi = c; renderForm(); });
      letters.appendChild(b);
    });
    o.topics.forEach(function (t) { var op = el("option", null, t); op.value = t; op.selected = t === state.topic; topic.appendChild(op); });
    $("count").textContent = ar(state.count);
  }
  $("topic").addEventListener("change", function (e) { state.topic = e.target.value; });
  $("less").addEventListener("click", function () { state.count = Math.max(state.options ? state.options.bayts[0] : 2, state.count - 1); $("count").textContent = ar(state.count); });
  $("more").addEventListener("click", function () { state.count = Math.min(state.options ? state.options.bayts[1] : 8, state.count + 1); $("count").textContent = ar(state.count); });

  // --- the model's status ----------------------------------------------------------------------------------
  function poll() {
    api("/api/health").then(function (h) {
      var s = $("status");
      if (h.error) { s.className = "status failed"; s.textContent = "تعذّر تحميل النموذج"; s.title = h.error; return; }
      if (h.ready) { s.className = "status ready"; s.textContent = "جاهز"; return; }
      s.className = "status loading"; s.textContent = "يحمّل النموذج…"; setTimeout(poll, 2000);
    }).catch(function () { setTimeout(poll, 4000); });
  }

  // --- writing ---------------------------------------------------------------------------------------------
  $("request").addEventListener("submit", function (e) {
    e.preventDefault();
    if (state.busy || !state.options) return;
    state.busy = true; $("write").disabled = true;
    var started = Date.now(), st = $("state");
    st.className = "state"; st.hidden = false; clear($("bayts")); $("mizan").hidden = true; $("scores").hidden = true;
    var tick = function () { st.textContent = "يكتب فنار ديوان كل بيتٍ حتى أربع مرات، ويزنها خليل ليختار أفضلها… " + ar(Math.round((Date.now() - started) / 1000)) + " ث"; };
    tick(); var timer = setInterval(tick, 1000);
    var title = $("title").value.trim();
    api("/api/poem", { meter_id: state.meter, rawi: state.rawi, topic: state.topic, bayt_count: state.count }).then(function (r) {
      var entry = { title: title, at: new Date().toISOString(), result: r };
      state.history.unshift(entry); state.history = state.history.slice(0, 12); save();
      show(entry);
      if (window.innerWidth < 760) {                   // on a phone the poem is below the form
        var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        $("poem").scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
      }
    }).catch(function (err) {
      st.className = "state error";
      st.textContent = err.status === 429 ? "خليل مشغول بقصيدةٍ أخرى، حاول بعد لحظة."
        : err.status === 503 ? "النموذج غير جاهز بعد: " + err.message
        : err.status === 422 ? "الطلب غير صالح: " + err.message : "تعذّرت الكتابة: " + err.message;
    }).then(function () { clearInterval(timer); state.busy = false; $("write").disabled = false; renderHistory(); });
  });

  // --- the poem --------------------------------------------------------------------------------------------
  function show(entry) {
    state.current = entry; state.sel = 0;
    var r = entry.result, q = r.request, p = r.poem, n = p.bayts.length;
    $("state").hidden = true;
    $("meta").textContent = meterName(q.meter_id) + " · رويّ " + q.rawi + " · تصنيف «" + q.topic + "» · " + baytsWord(n);
    $("poem-title").textContent = entry.title || "قصيدة في " + q.topic;
    $("score-meter").textContent = "الوزن " + ar(p.passed.meter) + " من " + ar(n);
    $("score-rawi").textContent = "الرويّ " + ar(p.passed.rawi) + " من " + ar(n);
    $("scores").hidden = false;
    $("credits").textContent = "الشعر من Fanar‑2‑Diwan (معهد قطر لبحوث الحوسبة، رخصة Apache‑2.0)، والوزن والرويّ من ميزان خليل. البذرة "
      + q.seed + "، الكتابة " + secs(r.seconds.write) + " والوزن " + secs(r.seconds.check) + ". «لم يقطع» تعني أن خليل لم يجد قراءةً يحكم بها."
      + (r.prime ? " بدأ النموذج بعد بيتٍ حقيقي لـ" + r.prime.poet + " على البحر والرويّ نفسيهما (ويكي مصدر، الصفحة " + r.prime.pageid
        + ")، لا يدخل في القصيدة: «" + r.prime.bayt[0] + " ... " + r.prime.bayt[1] + "»." : "");   // D-0044
    renderBayts(); renderMizan(); renderHistory();
  }

  var SIGN = { pass: "✓", fail: "✗", uncertain: "؟" };
  function chip(label, outcome) { return el("span", "chip " + outcome, label + " " + SIGN[outcome]); }

  function renderBayts() {
    var list = $("bayts"), bayts = state.current.result.poem.bayts;
    clear(list);
    bayts.forEach(function (b, i) {
      var li = el("li"), btn = el("button", "bayt"); btn.type = "button";
      btn.setAttribute("aria-pressed", String(i === state.sel));
      var verse = el("span", "verse"), shown = b.shown || [b.sadr, b.ajuz];   // with tashkīl when the server gives it
      verse.appendChild(el("span", "sadr", shown[0] || "—"));
      verse.insertAdjacentHTML("beforeend", '<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1l2.6 6.4L21 4.9l-2.5 6.5L23 12l-6.4 2.6 2.5 6.5-6.5-2.5L12 23l-2.6-6.4-6.5 2.5 2.5-6.5L1 12l6.4-2.6L4.9 3 11.4 5.5z" fill="#D98E1F" opacity=".75"></path></svg>');
      verse.appendChild(el("span", "ajuz", shown[1] || "—"));
      var chips = el("span", "chips");
      chips.appendChild(chip("الوزن", b.meter)); chips.appendChild(chip("الرويّ", b.rawi));
      btn.appendChild(verse); btn.appendChild(chips);
      btn.addEventListener("click", function () { state.sel = i; renderBayts(); renderMizan(); });
      li.appendChild(btn); list.appendChild(li);
    });
  }

  function words(list) { return (list || []).map(function (w) { return "«" + w + "»"; }).join("، "); }
  function explain(b, meter) {
    var r = (b.meter_reasons || [])[0];
    if (b.meter === "pass") return "وجد خليل قراءةً يستقيم بها البيت على " + meter + "، تفعيلةً تفعيلة:";
    if (r === "meter.no_allowed_pattern") return "جرّب خليل قراءات الكلمات، فلم تستقم واحدةٌ منها لأحد الشطرين على تفاعيل " + meter + ".";
    if (r === "meter.ending_pair") return "استقام الشطران، لكن عروض البيت وضربه لا يجتمعان في " + meter + ".";
    if (r === "meter.inconsistent_family") return "استقام البيت على صورةٍ من " + meter + " تخالف صورة القصيدة.";
    if (r === "meter.tadwir_unsupported") return "في البيت كلمةٌ موزّعة بين الشطرين، ولا يزن خليل التدوير بعد.";
    if (r === "meter.boundary_uncertain") return "قد تتمّ كلمةٌ من آخر الصدر في أول العجز، فلم يقطع خليل.";
    if (r === "vocalization.no_analysis") return "لم يجد خليل قراءةً لبعض كلمات البيت" + (b.unread && b.unread.length ? ": " + words(b.unread) : "") + "، فلم يقطع بحكم.";
    if (r === "vocalization.conflicting_marks") return "تعارضت قراءات كلمةٍ مع ما كُتب عليها" + (b.unread && b.unread.length ? ": " + words(b.unread) : "") + "، فلم يقطع خليل.";
    if (r === "vocalization.search_limit" && b.guessed && b.guessed.length) return "لم يجد خليل في معجمه قراءةً لبعض الكلمات فقرأها بالمشكِّل الآلي قراءةً واحدة: " + words(b.guessed) + "، ولم يستقم بها البيت، فلم يقطع بكسره.";
    if (r === "vocalization.search_limit") return "كثرت القراءات الممكنة حتى تجاوزت حدّ البحث، فلم يقطع خليل.";
    if (r === "parse.empty_half") return "أحد الشطرين فارغ.";
    return b.meter === "fail" ? "لم تستقم أيّ قراءةٍ على " + meter + "." : "لم يقطع خليل بحكم.";
  }

  function renderMizan() {
    var r = state.current.result, q = r.request, b = r.poem.bayts[state.sel], meter = meterName(q.meter_id);
    $("mizan").hidden = false;
    $("mizan-title").textContent = "ميزان البيت " + (ORD[state.sel] || ar(state.sel + 1));
    var v = $("verdict");
    v.className = "chip " + b.meter;
    v.textContent = { pass: "يستقيم وزنه", fail: "مكسور", uncertain: "لم يقطع" }[b.meter];
    $("explain").textContent = explain(b, meter);
    var has = !!(b.reading && b.feet);
    $("scansion").hidden = !has;
    if (has) {
      $("reading").textContent = b.reading[0] + "  ۞  " + b.reading[1];
      [["feet-sadr", 0], ["feet-ajuz", 1]].forEach(function (pair) {
        var box = $(pair[0]); clear(box);
        b.feet[pair[1]].forEach(function (f) {
          var foot = el("span", "foot"); foot.title = f.id;
          foot.appendChild(el("span", "fname", f.name)); foot.appendChild(el("span", "fmarks", f.marks));
          box.appendChild(foot);
        });
      });
    }
    var endings = (b.endings || []).join(" أو ");
    $("rawi-line").textContent = b.rawi === "pass" ? "الرويّ: ينتهي البيت على «" + q.rawi + "» كما طُلب."
      : b.rawi === "fail" ? "الرويّ: ينتهي البيت على «" + (endings || "؟") + "»، والمطلوب «" + q.rawi + "»."
      : "الرويّ: لم يقطع خليل في حرف الرويّ لهذا البيت.";
    var a = b.attempts, tl = $("tries-line");             // D-0041: how many times the bayt was written
    tl.hidden = !(a && a.tries > 1);
    if (a && a.tries > 1) {
      var passed = a.verdicts.filter(function (v) { return v.meter === "pass"; }).length;
      tl.textContent = "كُتب هذا البيت " + (a.tries === 2 ? "مرتين" : ar(a.tries) + " مرات") + " واختار خليل المحاولة " + ar(a.chosen)
        + (passed === 1 ? "؛ استقام الوزن في واحدةٍ منها." : passed === 2 ? "؛ استقام الوزن في اثنتين منها."
           : passed ? "؛ استقام الوزن في " + ar(passed) + " منها." : "؛ لم يستقم الوزن في أيٍّ منها، فاختار أقربها.");
    }
    var skipped = a ? a.verdicts.filter(function (v) { return v.copy; }).length : 0, cl = $("copy-line");   // P-0060
    cl.hidden = !(b.copied || skipped);
    cl.textContent = b.copied ? "تنبيه: في هذا البيت شطرٌ منقولٌ من شعرٍ حقيقيٍّ يعرفه خليل، ولم تكن هناك محاولةٌ غيرُ منقولة."
      : skipped === 1 ? "تُركت محاولةٌ منها لأنها نقلت شعرًا حقيقيًّا يعرفه خليل."
      : skipped === 2 ? "تُركت محاولتان منها لأنهما نقلتا شعرًا حقيقيًّا يعرفه خليل."
      : skipped ? "تُركت " + ar(skipped) + " محاولات منها لأنها نقلت شعرًا حقيقيًّا يعرفه خليل." : "";
  }

  function renderHistory() {
    var list = $("history"); clear(list);
    $("history-empty").hidden = state.history.length > 0;
    state.history.forEach(function (entry) {
      var r = entry.result, q = r.request, p = r.poem, n = p.bayts.length;
      var li = el("li"), btn = el("button"); btn.type = "button";
      btn.setAttribute("aria-current", String(entry === state.current));
      var l1 = el("span", "line1");
      l1.appendChild(el("span", null, entry.title || "قصيدة في " + q.topic));
      l1.appendChild(el("span", "score-small", "وزن " + ar(p.passed.meter) + "/" + ar(n) + " · رويّ " + ar(p.passed.rawi) + "/" + ar(n)));
      btn.appendChild(l1);
      btn.appendChild(el("span", "line2", meterName(q.meter_id) + " · رويّ " + q.rawi + " · " + baytsWord(n)));
      btn.addEventListener("click", function () { show(entry); });
      li.appendChild(btn); list.appendChild(li);
    });
  }

  api("/api/options").then(function (o) {
    state.options = o;
    if (o.topics.indexOf(state.topic) < 0) state.topic = o.topics[0];
    renderForm(); renderHistory(); poll();
  }).catch(function () { $("state").textContent = "تعذّر الاتصال بالخادم."; $("state").className = "state error"; });
})();

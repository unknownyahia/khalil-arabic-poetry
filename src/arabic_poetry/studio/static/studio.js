// Khalīl studio page: the request form, a model's five poems on a subject (D-0052, D-0058) or Fanar's poem on a topic, each
// bayt's verdicts, and the selected bayt's scansion.
// Everything from the server is set with textContent, never as markup.
"use strict";
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var KEY = "khalil-studio-history-v2";
  var AR = "٠١٢٣٤٥٦٧٨٩";
  var ORD = ["الأول", "الثاني", "الثالث", "الرابع", "الخامس", "السادس", "السابع", "الثامن"];
  var ORDF = ["الأولى", "الثانية", "الثالثة", "الرابعة", "الخامسة"];
  var EXAMPLES = ["حنين الغريب إلى بيته", "مطر الربيع على الحقول", "شكر المعلم الأول"];
  var VERSE = [["للمتنبي", "الْخَيْلُ وَاللَّيْلُ وَالْبَيْدَاءُ تَعْرِفُنِي ... وَالسَّيْفُ وَالرُّمْحُ وَالْقِرْطَاسُ وَالْقَلَمُ"],
    ["للمعرّي", "غَيْرُ مُجْدٍ فِي مِلَّتِي وَاعْتِقَادِي ... نَوْحُ بَاكٍ وَلَا تَرَنُّمُ شَادِي\nوَشَبِيهٌ صَوْتُ النَّعِيِّ إِذَا قِيسَ بِصَوْتِ الْبَشِيرِ فِي كُلِّ نَادِي"],
    ["فيه كسر", "إِذَا غَامَرْتَ فِي شَرَفٍ مَرُومٍ ... فَلَا تَقْنَعْ بِمَا دُونَ النُّجُومِ\nفَطَعْمُ الْحَيَاةِ فِي أَمْرٍ حَقِيرٍ ... كَطَعْمِ الْمَوْتِ فِي أَمْرٍ عَظِيمِ"]];
  var state = { options: null, mode: "write", writer: null, picked: {}, meter: "taweel", rawi: "ب", topic: "عام", count: 2, saved: null, current: null, sel: 0, history: [], busy: false };

  function ar(n) { return String(n).replace(/[0-9]/g, function (d) { return AR[+d]; }); }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function secs(s) { var m = Math.round(s / 60); return s < 1 ? "أقل من ثانية" : s < 180 ? ar(Math.round(s)) + " ث" : ar(m) + (m <= 10 ? " دقائق" : " دقيقة"); }
  function iso(s) { return "\u2068" + s + "\u2069"; }                       // a name in another script keeps its own direction
  function baytsWord(n) { return n === 2 ? "بيتان" : ar(n) + " أبيات"; }
  function day(s) { return ar(s.split("-").reverse().join("/")); }          // 2026-12-24 as ٢٤/١٢/٢٠٢٦
  function dollars(x) { return x > 0 && x < 0.01 ? "أقل من سنت" : ar(x.toFixed(2)).replace(".", "٫") + " دولار"; }
  function oneLine(s) { return String(s || "").replace(/\s+/g, " ").trim(); }
  function onTopic(t) { return t === "عام" ? "قصيدة عامة" : t === "رومانسية" ? "قصيدة رومانسية" : "قصيدة في ال" + t; }
  function isFive(entry) { return !!entry.result.poems; }
  function isWeighed(entry) { return !!entry.weighed; }                      // verse the person pasted (D-0054)
  function poemOf(entry) { return isWeighed(entry) ? entry.result : isFive(entry) ? entry.result.poems[entry.pick || 0].poem : entry.result.poem; }
  function meterName(id) { var m = (state.options && state.options.meters || []).filter(function (x) { return x.id === id; })[0]; return m ? m.name : id; }

  try { var saved = JSON.parse(localStorage.getItem(KEY) || "[]"); if (Array.isArray(saved)) state.history = saved; } catch (e) { /* storage may be off */ }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(state.history.slice(0, 12))); } catch (e) { /* fine */ } }

  // Writing takes a minute or two, so no request waits for it in silence: the server answers 202 with the job's name, and
  // the page asks for the job until the answer is there (P-0079).
  function api(path, body) {
    var init = body ? { method: "POST", headers: { "Content-Type": "application/json", "Prefer": "respond-async" }, body: JSON.stringify(body) } : {};
    return fetch(path, init).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (data) {
        if (r.status === 202) { if (body && !body.text) remember(data.job, body); return follow(data.job, 0); }   // weighing is quick and free
        if (!r.ok) { var e = new Error(data.detail || data.error || String(r.status)); e.status = r.status; e.kind = data.kind; throw e; }
        return data;
      });
    });
  }

  function follow(job, lost) {                      // a dropped connection is tried again: the answer is kept, and paid for
    return api("/api/jobs/" + job).catch(function (err) {
      if (err.status || lost >= 5) throw err;
      return new Promise(function (go) { setTimeout(go, 3000); }).then(function () { return follow(job, lost + 1); });
    });
  }
  // the request being written, so a page that was closed or reloaded picks its answer up
  var PENDING = "khalil-studio-pending";
  function remember(job, request) { try { localStorage.setItem(PENDING, JSON.stringify({ job: job, request: request, at: Date.now() })); } catch (e) { /* fine */ } }
  function forget() { try { localStorage.removeItem(PENDING); } catch (e) { /* fine */ } }
  function pending() { try { return JSON.parse(localStorage.getItem(PENDING) || "null"); } catch (e) { return null; } }

  // --- who writes ------------------------------------------------------------------------------------------
  // A poet is a name on the page; its models are its service's own list of the day the studio started (D-0060).
  function writerById(id) { return state.options.writers.filter(function (w) { return w.id === id; })[0] || null; }
  function modelOf(w, id) { return w.models.filter(function (m) { return m.id === id; })[0] || null; }
  function chosen(w) { return modelOf(w, state.picked[w.id] || w.first); }    // null where the person has still to pick
  function writerOf(r) {                                                    // who wrote an answer; those kept from before D-0058 are Claude's
    if (r.writer && r.writer.name) return r.writer;
    return { id: r.model, kind: r.writer === "saved" ? "saved" : "model", name: r.model === "claude-opus-5-6" ? "Claude Opus 5.6" : r.model,
      service: "Anthropic", local: false, measured: true };
  }
  function whoAgain(by) {                                                   // the poet and the model of an answer, where they are still here
    var here = state.options.writers.filter(function (w) { return w.kind !== "fanar"; }), id = by.model || by.id;    // before D-0060 the model's name was the poet's
    var w = here.filter(function (x) { return x.id === by.id && modelOf(x, id); })[0] || here.filter(function (x) { return modelOf(x, id); })[0];
    if (w) return { writer: w, model: modelOf(w, id) };
    w = state.writer.kind !== "fanar" ? state.writer : here[0];
    return w ? { writer: w, model: chosen(w) } : null;
  }

  // --- the form --------------------------------------------------------------------------------------------
  function limits() { return state.writer.kind === "fanar" ? state.options.bayts : state.options.asks.bayts; }
  function demo() { return state.writer.kind === "saved"; }
  function pickSaved(q) { state.saved = q; state.meter = q.meter_id; state.rawi = q.rawi; state.count = q.bayt_count; }
  function renderWriter() {
    var o = state.options, box = $("writers"), fixed = demo(), one = state.writer, fanar = one.kind === "fanar", model = chosen(one);
    clear(box);
    $("writer-field").hidden = o.writers.length < 2 && one.models.length < 2;
    box.hidden = o.writers.length < 2;
    o.writers.forEach(function (w) {
      var b = el("button"); b.type = "button"; b.setAttribute("aria-pressed", String(one === w));
      b.appendChild(el("span", "name", w.name));
      b.appendChild(el("span", "feet-line", w.kind === "fanar" ? "على جهازك، بلا مفتاح" : w.name !== w.service ? (w.local ? "على جهازك، " : "") + iso(w.service)
        : w.local ? "على جهازك" : w.id === "openrouter" ? "نماذج شركاتٍ كثيرة" : "خادمك"));
      b.addEventListener("click", function () { state.writer = w; renderForm(); });
      box.appendChild(b);
    });
    document.querySelectorAll("[data-for]").forEach(function (e) {
      e.hidden = e.dataset.for !== one.kind;
    });
    renderModels(one, model);
    var untried = !!model && !model.measured, alone = $("writer-field").hidden;
    $("untried").hidden = !untried || alone;
    var unpriced = !!model && !model.priced;                                // said before it is asked: a price nobody knows here can be a high one
    $("unpriced").hidden = !unpriced || alone;
    $("unpriced").textContent = "لا يعرف خليلٌ سعر هذا النموذج، فانظره عند " + iso(one.service) + " قبل أن تطلب.";
    $("meter-field").disabled = $("rawi-field").disabled = fixed;           // a saved poem keeps the request it was written for
    $("write-label").textContent = fanar ? "اكتب القصيدة" : fixed ? "اعرض خمس قصائد" : "اكتب خمس قصائد";
    $("note").textContent = fanar ? "يكتبها نموذج فنار ديوان، ويزن خليلٌ كلَّ بيت"
      : !model ? "يزن خليلٌ كلَّ بيت"
      : (fixed ? "كتبها " : "يكتبها ") + iso(model.name) + " بتشكيلها، ويزن خليلٌ كلَّ بيت"
        + (alone ? (untried ? ". " + $("untried").textContent : "") + (unpriced ? " " + $("unpriced").textContent : "") : "");
    if (fixed) {
      var list = $("saved"), top = list.scrollTop; clear(list);
      if (!state.saved) pickSaved(o.asks.saved[0]);
      o.asks.saved.forEach(function (q) {
        var b = el("button", null, q.subject); b.type = "button"; b.setAttribute("aria-pressed", String(state.saved === q));
        b.appendChild(el("span", "in-meter", meterName(q.meter_id)));
        b.addEventListener("click", function () { pickSaved(q); renderForm(); });
        list.appendChild(b);
      });
      list.scrollTop = top;                                                 // the list stays where it was scrolled to
    }
  }
  // The poet's models, new and old. A list of many makers' models, as OpenRouter's, is in groups by the maker's part of the name.
  function renderModels(w, now) {
    var menu = $("model"), many = w.models.length > 1, groups = {}, all = many && w.models.every(function (m) { return m.id.indexOf("/") > 0; });
    menu.hidden = !many; $("whose-list").hidden = !many || w.local;
    clear(menu);
    if (!many) return;
    if (!now) { var ask = el("option", null, "اختر النموذج…"); ask.value = ""; ask.disabled = ask.selected = true; menu.appendChild(ask); }
    w.models.forEach(function (m) {
      var op = el("option", null, iso(m.name) + (m.measured ? "، جُرِّب في خليل" : "") + (m.until === "soon" ? "، يُسحب قريبًا" : m.until ? "، حتى " + day(m.until) : ""));
      op.value = m.id; op.selected = m === now;
      if (!all) { menu.appendChild(op); return; }
      var maker = m.id.replace(/^~/, "").split("/")[0];                     // ~maker/name-latest: OpenRouter's name for the newest of a line
      if (!groups[maker]) { groups[maker] = el("optgroup"); groups[maker].label = maker; }
      groups[maker].appendChild(op);
    });
    Object.keys(groups).sort().forEach(function (maker) { menu.appendChild(groups[maker]); });
    $("whose-list").textContent = w.now ? "من قائمة " + iso(w.service) + " اليوم، جديدها وقديمها."
      : "تعذّر جلب قائمة " + iso(w.service) + "، فهذه نماذج عرفها خليلٌ من قبل، وقد يكون بعضها سُحب.";
  }
  $("model").addEventListener("change", function (e) {
    state.picked[state.writer.id] = e.target.value;
    if ($("state").className === "state error") $("state").hidden = true;   // «pick a model first», or what another model met
    renderForm(); $("model").focus();
  });
  function renderCount() {
    var l = limits();
    state.count = Math.max(l[0], Math.min(l[1], state.count));
    $("count").textContent = ar(state.count);
    $("less").disabled = demo() || state.count <= l[0]; $("more").disabled = demo() || state.count >= l[1];
  }
  EXAMPLES.forEach(function (s) {
    var b = el("button", null, s); b.type = "button";
    b.addEventListener("click", function () { $("subject").value = s; $("subject").focus(); });
    $("examples").appendChild(b);
  });
  function renderMeters(list) {                                             // two buttons, or a list when there are more (D-0055)
    var box = $("meters"), menu = $("meter"), long = list.length > 3;
    var now = list.filter(function (m) { return m.id === state.meter; })[0] || list[0];
    state.meter = now.id; box.hidden = long; menu.hidden = $("meter-line").hidden = !long;
    clear(box); clear(menu);
    var groups = [["البحور", false], ["صورها القصيرة", true]].map(function (g) {
      var o = el("optgroup"); o.label = g[0];
      if (long && list.some(function (m) { return m.short === g[1]; })) menu.appendChild(o);
      return o;
    });
    list.forEach(function (m) {
      if (long) { var op = el("option", null, m.name); op.value = m.id; op.selected = m === now; groups[+m.short].appendChild(op); return; }
      var b = el("button"); b.type = "button"; b.setAttribute("aria-pressed", String(m === now));
      b.appendChild(el("span", "name", m.name)); b.appendChild(el("span", "feet-line", m.line));
      b.addEventListener("click", function () { state.meter = m.id; renderForm(); });
      box.appendChild(b);
    });
    $("meter-line").textContent = now.line;
  }
  $("meter").addEventListener("change", function (e) { state.meter = e.target.value; renderForm(); $("meter").focus(); });
  function renderForm() {
    renderWriter();
    var o = state.options, letters = $("letters"), topic = $("topic");
    clear(letters); clear(topic);
    renderMeters(o.meters.filter(function (m) { return m.writers.indexOf(state.writer.kind === "fanar" ? "fanar" : "model") >= 0; }));
    o.rawi.forEach(function (c) {
      var b = el("button", null, c); b.type = "button"; b.setAttribute("aria-pressed", String(state.rawi === c));
      b.setAttribute("aria-label", "رويّ " + c);
      b.addEventListener("click", function () { state.rawi = c; renderForm(); });
      letters.appendChild(b);
    });
    (o.topics || []).forEach(function (t) { var op = el("option", null, t); op.value = t; op.selected = t === state.topic; topic.appendChild(op); });
    renderCount();
  }
  $("topic").addEventListener("change", function (e) { state.topic = e.target.value; });
  $("less").addEventListener("click", function () { if (state.options) { state.count -= 1; renderCount(); } });
  $("more").addEventListener("click", function () { if (state.options) { state.count += 1; renderCount(); } });

  function setMode(mode) {
    state.mode = mode;
    $("mode-write").setAttribute("aria-pressed", String(mode === "write")); $("mode-weigh").setAttribute("aria-pressed", String(mode === "weigh"));
    $("request").hidden = mode !== "write"; $("weigh").hidden = mode !== "weigh";
  }
  VERSE.forEach(function (v) {                                              // an example is weighed at once: it costs nothing
    var b = el("button", null, v[0]); b.type = "button";
    b.addEventListener("click", function () { if (!$("weigh-go").disabled) { $("verse").value = v[1]; $("weigh-go").click(); } });
    $("verses").appendChild(b);
  });
  $("mode-write").addEventListener("click", function () { setMode("write"); });
  $("mode-weigh").addEventListener("click", function () { setMode("weigh"); $("verse").focus(); });

  // --- the model's status ----------------------------------------------------------------------------------
  function poll() {
    api("/api/health").then(function (h) {
      var s = $("status");
      state.fanarReady = !!(h.fanar && h.fanar.ready);
      if (h.error) { s.className = "status failed"; s.textContent = "تعذّر تحميل النموذج"; s.title = h.error; return; }
      if (h.ready) { s.className = "status ready"; s.textContent = "جاهز"; return; }
      s.className = "status loading"; s.textContent = "يحمّل النموذج…"; setTimeout(poll, 2000);
    }).catch(function () { setTimeout(poll, 4000); });
  }

  // --- writing ---------------------------------------------------------------------------------------------
  var WRITER_ERRORS = {                                                     // M: the model, S: its service
    key: "رفضت خدمة S المفتاح: حُذف، أو نُسخ ناقصًا، أو لا يشمل هذا النموذج. أوقف الاستوديو، وشغّله من جديد، وألصق مفتاحًا صحيحًا.",
    credit: "لا يكفي رصيد حسابك في S لهذا الطلب.",
    limit: "خدمة S مشغولةٌ الآن، أو بلغ حسابك فيها حدَّ طلباته. حاول بعد دقيقة.",
    network: "تعذّر الوصول إلى خدمة S، أو طال جوابها. تأكد من الإنترنت ثم حاول من جديد.",
    off: "لا يجيب S على هذا الجهاز. شغّله ثم حاول من جديد.",
    model: "ليس عند S نموذجٌ باسم M لهذا المفتاح، وقد يكون سُحب. اختر غيره، وإن كان على جهازك فنزّله أولًا.",
    way: "يُسأل M عند S بصيغةٍ أخرى لا يتكلّمها خليل. اختر غيره، أو اطلبه من OpenRouter.",
    memory: "لا تكفي ذاكرة هذا الجهاز لتشغيل M. جرّب نموذجًا أصغر.",
    refused: "لم يكتب M على هذا الموضوع. جرّب موضوعًا آخر.",
    cut: "انقطع جواب M قبل تمامه. اطلب أبياتًا أقل، أو حاول من جديد.",
    answer: "لم يأتِ جواب M على صورة قصائد. حاول من جديد.",
    cap: "بلغت هذه الجلسة حدّها من الإنفاق أو الطلبات. أوقف الاستوديو وشغّله من جديد لتبدأ جلسةً أخرى.",
    service: "في خدمة S عطلٌ الآن. حاول بعد قليل." };
  function explainError(err, who) {
    var said = who && WRITER_ERRORS[err.kind];
    if (said) return said.replace(/[MS]/g, function (x) { return iso(x === "M" ? who.name : who.service); });
    if (!err.status) return "لا يجيب الاستوديو. تأكد أنه ما زال يعمل في نافذة الطرفية، ثم حاول من جديد.";
    if (err.message === "no_job") return "توقّف الاستوديو قبل تمام الطلب السابق. أرسله من جديد.";
    return err.status === 429 ? "خليل مشغول بطلبٍ آخر، حاول بعد لحظة."
      : err.status === 503 ? "النموذج غير جاهز بعد: " + err.message
      : err.status === 422 ? "الطلب غير صالح: " + err.message : "تعذّرت الكتابة: " + err.message;
  }
  // the images already shown for a subject, which a new request stays away from (D-0051)
  function shownImages(subject) {
    var seen = [];
    state.history.forEach(function (e) {
      if (isFive(e) && e.result.request.subject === subject) e.result.poems.forEach(function (p) { if (seen.indexOf(p.image) < 0) seen.push(p.image); });
    });
    return seen.slice(0, state.options.asks.seen);
  }

  function toPoem() {                                   // on a phone the poem is below the form
    if (window.innerWidth >= 760) return;
    var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    $("poem").scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
  }

  function send(request) {
    if (state.busy || !state.options) return;
    track(request, api(request.subject ? "/api/poems" : "/api/poem", request), Date.now());
  }
  function track(request, answer, started) {
    var five = !!request.subject, loading = !five && !state.fanarReady, st = $("state");
    var w = five ? writerById(request.writer) || state.options.writers[0] : null, m = five ? modelOf(w, request.model) || chosen(w) || { name: w.name } : null;
    var who = five ? { name: m.name, measured: m.measured, service: w.service, local: w.local } : null;
    state.busy = true; $("write").disabled = true; $("again").disabled = true;
    st.className = "state"; st.hidden = false; clear($("bayts")); $("mizan").hidden = true; $("scores").hidden = true;
    $("five").hidden = true; $("poem-actions").hidden = true;
    $("meta").textContent = meterName(request.meter_id) + " · رويّ " + request.rawi + " · " + baytsWord(request.bayt_count);
    $("poem-title").textContent = request.subject || onTopic(request.topic);
    var tick = function () {
      st.textContent = (five ? "يكتب " + iso(who.name) + " خمس قصائد لا تتشابه، بتشكيلها، ثم يزن خليلٌ كلَّ بيت. "
        + (who.local ? "وهو على جهازك، فقد يأخذ دقائق كثيرة… " : who.measured ? "يأخذ ذلك عادةً من دقيقةٍ إلى دقيقتين… " : "قد يأخذ ذلك دقائق… ")
        : (loading ? "يحمّل الاستوديو فنار ديوان أولًا، وينزّله إن كانت هذه أول مرة، ثم " : "") + "يكتب فنار ديوان كل بيتٍ حتى أربع مرات، ويزنها خليل ليختار أفضلها… ")
        + ar(Math.round((Date.now() - started) / 1000)) + " ث";
    };
    tick(); var timer = setInterval(tick, 1000);
    var own = five ? "" : $("title").value.trim();                        // a title for the person alone
    answer.then(function (r) {
      if (!five) state.fanarReady = true;
      var entry = { title: own, at: new Date().toISOString(), result: r, pick: 0 };
      state.history.unshift(entry); state.history = state.history.slice(0, 12); save();
      show(entry); toPoem();
    }).catch(function (err) {
      st.className = "state error"; st.textContent = explainError(err, who);
    }).then(function () { clearInterval(timer); forget(); state.busy = false; $("write").disabled = false; $("again").disabled = false; renderHistory(); });
  }
  $("weigh").addEventListener("submit", function (e) {                     // verse of the person's own, in any meter (D-0054)
    e.preventDefault();
    var text = $("verse").value, st = $("state"), go = $("weigh-go");
    if (go.disabled || !state.options) return;
    if (!text.trim()) { $("verse").focus(); return; }
    go.disabled = true; st.className = "state"; st.hidden = false; st.textContent = "يزن خليلٌ الأبيات على البحور كلها…";
    clear($("bayts")); $("mizan").hidden = true; $("scores").hidden = true; $("five").hidden = true; $("poem-actions").hidden = true;
    $("meta").textContent = "شعرٌ من عندك"; $("poem-title").textContent = "…";
    api("/api/weigh", { text: text }).then(function (r) { show({ weighed: true, result: r }); toPoem(); }).catch(function (err) {
      $("poem-title").textContent = "شعرٌ من عندك"; st.className = "state error";
      st.textContent = err.status === 422 ? "لم يجد خليلٌ أبياتًا في النصّ، أو زادت على " + ar(state.options.weighs.bayts) + ". ضع كلَّ بيتٍ في سطر وبين شطريه ثلاث نقاط." : explainError(err);
    }).then(function () { go.disabled = false; });
  });

  function needs(field, said) { field.focus(); $("state").className = "state error"; $("state").hidden = false; $("state").textContent = said; }
  function ask(subject, q, writer, model) {
    if (!model) return needs($("model"), "اختر النموذج أولًا.");
    send({ writer: writer.id, model: model.id, meter_id: q.meter_id, rawi: q.rawi, subject: subject, bayt_count: q.bayt_count, seen: shownImages(subject) });
  }
  $("request").addEventListener("submit", function (e) {
    e.preventDefault();
    if (state.busy || !state.options) return;
    if (state.writer.kind === "fanar") return send({ meter_id: state.meter, rawi: state.rawi, topic: state.topic, bayt_count: state.count });
    var subject = demo() ? state.saved.subject : oneLine($("subject").value);
    if (!subject) return needs($("subject"), "اكتب الموضوع أولًا.");
    ask(subject, { meter_id: state.meter, rawi: state.rawi, bayt_count: state.count }, state.writer, chosen(state.writer));
  });
  $("again").addEventListener("click", function () {                        // five more on the shown request, on other images, by the same model
    if (!state.current || !isFive(state.current)) return;
    var r = state.current.result, who = whoAgain(writerOf(r));
    if (who) ask(r.request.subject, r.request, who.writer, who.model);
  });
  $("copy").addEventListener("click", function () {
    var btn = this, text = poemOf(state.current).bayts.map(function (b) { var s = b.shown || [b.sadr, b.ajuz]; return s[0] + "\n      " + s[1]; }).join("\n");
    var done = function (t) { btn.textContent = t; setTimeout(function () { btn.textContent = "انسخ القصيدة"; }, 2000); };
    try { navigator.clipboard.writeText(text).then(function () { done("نُسخت ✓"); }, function () { done("تعذّر النسخ"); }); } catch (e) { done("تعذّر النسخ"); }
  });
  $("edit").addEventListener("click", function () {                         // the poem in the weighing box: change a word there and weigh it again
    $("verse").value = poemOf(state.current).bayts.map(function (b) { return (b.shown || [b.sadr, b.ajuz]).join(" ... "); }).join("\n");
    setMode("weigh"); $("verse").focus();
  });

  // --- the poem --------------------------------------------------------------------------------------------
  function title(entry) { return isFive(entry) ? entry.result.request.subject : entry.title || onTopic(entry.result.request.topic); }
  function several() { return state.options.writers.length > 1 || state.options.writers[0].models.length > 1; }

  function renderFive() {
    var entry = state.current, five = isFive(entry), list = $("ideas");
    $("five").hidden = !five; clear(list);
    if (!five) return;
    var q = entry.result.request, poems = entry.result.poems;
    $("five-meta").textContent = meterName(q.meter_id) + " · رويّ " + q.rawi + " · " + baytsWord(q.bayt_count) + (several() ? " · " + iso(writerOf(entry.result).name) : "");
    $("five-title").textContent = (poems.length === 5 ? "خمس قصائد" : ar(poems.length) + " قصائد") + " في «" + q.subject + "»";
    poems.forEach(function (p, i) {
      var li = el("li"), b = el("button", "idea"); b.type = "button"; b.setAttribute("aria-pressed", String(i === (entry.pick || 0)));
      b.appendChild(el("span", "n", ar(i + 1)));
      var words = el("span"); words.appendChild(el("span", "image", p.image)); words.appendChild(el("span", "opening", p.poem.bayts.length ? p.poem.bayts[0].shown[0] : "—"));
      b.appendChild(words);
      b.appendChild(el("span", "chip " + (p.passes ? "pass" : "fail"), p.passes ? "موزونة ✓" : "فيها خلل ✗"));
      b.addEventListener("click", function () { entry.pick = i; save(); show(entry); });
      li.appendChild(b); list.appendChild(li);
    });
  }

  function showWeighed(entry) {
    var r = entry.result, n = r.bayts.length, name = r.meter && r.meter.name, unread = r.bayts.every(function (b) { return b.meter === "uncertain"; });
    state.current = entry;                                                  // the bayt to look at first is the one that does not scan
    state.sel = Math.max(0, r.bayts.map(function (b) { return b.meter; }).indexOf("fail"));
    $("state").hidden = true; $("poem-actions").hidden = !r.passed; $("edit").hidden = true; $("five").hidden = true;
    $("meta").textContent = "شعرٌ من عندك · " + (n === 1 ? "بيتٌ واحد" : baytsWord(n));
    $("poem-title").textContent = r.fits ? (/^مجزوء|^مخلّع/.test(name) ? "" : "بحر ") + name
      : name ? "أقرب البحور: " + name : unread ? "لم يُوزن بعد" : "لا يستقيم على بحر";
    $("score-meter").textContent = "يستقيم " + ar(r.passed) + " من " + ar(n);
    $("score-rawi").textContent = r.also.length ? "ويصلح أيضًا " + r.also.join("، ") : "";
    $("scores").hidden = false; $("score-rawi").hidden = !r.also.length;
    $("credits").textContent = "يجرّب خليلٌ قراءات الكلمات على البحور الستة عشر، ويسمّي البحر الذي تستقيم عليه الأبيات بأقرب قراءة. "
      + (r.marks_only ? "يقرأ هنا التشكيل المكتوب وحده." : "وحيث لا تشكيل فالقراءة المعروضة تقريبية: تستقيم بها الأبيات، وقد لا تكون إعرابها.");
    renderBayts(); renderMizan(); renderHistory();
  }

  function show(entry) {
    if (isWeighed(entry)) return showWeighed(entry);
    state.current = entry; state.sel = 0; $("score-rawi").hidden = false;
    var r = entry.result, q = r.request, p = poemOf(entry), n = p.bayts.length, five = isFive(entry);
    var who = five ? writerOf(r) : null, by = five ? iso(who.name) + (who.service ? " (" + iso(who.service) + ")" : "") : "";
    $("state").hidden = true; $("poem-actions").hidden = false; $("edit").hidden = !state.options.weighs;
    renderFive();
    $("meta").textContent = five ? "القصيدة " + (ORDF[entry.pick || 0] || ar(entry.pick + 1)) + " · على موضوع «" + q.subject + "»"
      : meterName(q.meter_id) + " · رويّ " + q.rawi + " · تصنيف «" + q.topic + "» · " + baytsWord(n);
    if (n !== q.bayt_count) $("meta").textContent += " · جاءت في " + (n === 1 ? "بيتٍ واحد" : n === 2 ? "بيتين" : ar(n) + " أبيات") + "، والمطلوب " + baytsWord(q.bayt_count);
    $("poem-title").textContent = five ? r.poems[entry.pick || 0].image : title(entry);
    $("score-meter").textContent = "الوزن " + ar(p.passed.meter) + " من " + ar(n);
    $("score-rawi").textContent = "الرويّ " + ar(p.passed.rawi) + " من " + ar(n);
    $("scores").hidden = false;
    if (five) $("credits").textContent = who.kind === "saved"
      ? "قصائد محفوظة كتبها " + by + " بتشكيلها في تجارب المشروع، والوزن والرويّ من ميزان خليل: يقرأ التشكيل كما كُتب، ويزنه الآن."
      : "الشعر والتشكيل من " + by + "، والوزن والرويّ من ميزان خليل، يقرأ التشكيل كما كُتب. الكتابة " + secs(r.seconds.write)
        + (who.local ? "، على جهازك وبلا كلفة." : r.usd == null ? "، في " + ar(r.tokens[0] + r.tokens[1]) + " من الرموز (" + iso("tokens") + ")، ولا يعرف خليلٌ سعر هذا النموذج."
          : "، وكلفتها " + dollars(r.usd) + (who.price_day ? " بأسعار " + day(who.price_day) : "") + "، وفي هذه الجلسة " + dollars(r.session_usd) + ".");
    else $("credits").textContent = "الشعر من Fanar‑2‑Diwan (معهد قطر لبحوث الحوسبة، رخصة Apache‑2.0)، والوزن والرويّ من ميزان خليل. البذرة "
      + q.seed + "، الكتابة " + secs(r.seconds.write) + " والوزن " + secs(r.seconds.check) + ". «لم يقطع» تعني أن خليل لم يجد قراءةً يحكم بها."
      + (r.prime ? " بدأ النموذج بعد بيتٍ حقيقي على البحر والرويّ نفسيهما (" + r.prime.poet + "، ويكي مصدر، الصفحة " + r.prime.pageid
        + ")، لا يدخل في القصيدة: «" + r.prime.bayt[0] + " ... " + r.prime.bayt[1] + "»." : "");   // D-0044
    renderBayts(); renderMizan(); renderHistory();
  }

  function half(name, text, b) {                                            // with the word it breaks at marked, in weighed verse
    var span = el("span", name), at = (b.breaks instanceof Array ? b.breaks : []).filter(function (x) { return x.half === name; })[0];
    var list = (text || "—").split(/\s+/), k = at ? list.findIndex(function (w, i) { return i >= at.word && w.indexOf(at.text) >= 0; }) : -1;
    if (k < 0) { span.textContent = text || "—"; return span; }
    span.appendChild(document.createTextNode(list.slice(0, k).join(" ") + (k ? " " : "")));
    span.appendChild(el("mark", "break", list[k]));
    span.appendChild(document.createTextNode((k < list.length - 1 ? " " : "") + list.slice(k + 1).join(" ")));
    return span;
  }

  var SIGN = { pass: "✓", fail: "✗", uncertain: "؟" };
  function chip(label, outcome) { return el("span", "chip " + outcome, label + " " + SIGN[outcome]); }

  function renderBayts() {
    var list = $("bayts"), bayts = poemOf(state.current).bayts;
    clear(list);
    bayts.forEach(function (b, i) {
      var li = el("li"), btn = el("button", "bayt"); btn.type = "button";
      btn.setAttribute("aria-pressed", String(i === state.sel));
      var verse = el("span", "verse"), shown = b.shown || [b.sadr, b.ajuz];   // with tashkīl when the server gives it
      verse.appendChild(half("sadr", shown[0], b));
      verse.insertAdjacentHTML("beforeend", '<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1l2.6 6.4L21 4.9l-2.5 6.5L23 12l-6.4 2.6 2.5 6.5-6.5-2.5L12 23l-2.6-6.4-6.5 2.5 2.5-6.5L1 12l6.4-2.6L4.9 3 11.4 5.5z" fill="#D98E1F" opacity=".75"></path></svg>');
      verse.appendChild(half("ajuz", shown[1], b));
      var chips = el("span", "chips");
      chips.appendChild(b.strained ? el("span", "chip strained", "الوزن بقراءةٍ بعيدة") : chip("الوزن", b.meter));
      if (b.rawi) chips.appendChild(chip("الرويّ", b.rawi));
      btn.appendChild(verse); btn.appendChild(chips);
      btn.addEventListener("click", function () { state.sel = i; renderBayts(); renderMizan(); });
      li.appendChild(btn); list.appendChild(li);
    });
  }

  function broken(b) {                                                     // the words that keep a bayt from its meter
    return b.breaks.map(function (x) { return "«" + x.text + "» في " + (x.half === "sadr" ? "الصدر" : "العجز"); }).join(" و");
  }
  function explainWeighed(b, r) {
    var meter = r.meter ? r.meter.name : "";
    if (b.undivided) return "لم يجد خليلٌ أين ينقسم السطر شطرين. اكتب بينهما ثلاث نقاط.";
    if (b.unread) return "لم يجد خليلٌ قراءةً لهذه الكلمات: " + words(b.unread.filter(function (w, i, all) { return all.indexOf(w) === i; })) + (r.marks_only ? ". شكِّلها ثم زِن البيت من جديد." : ".");
    if (b.meter === "pass") return (b.strained ? "لا يستقيم البيت على " + meter + " إلا بقراءةٍ بعيدة، فقد يكون فيه خلل" : "يستقيم البيت على " + meter)
      + (b.crossing ? "، وفيه كلمةٌ يشترك فيها الشطران (تدوير)" : "")
      + (b.moved ? "، إذا انقسم شطراه بعد «" + b.shown[0].split(" ").pop() + "»" : "") + (b.strained ? ":" : "، تفعيلةً تفعيلة:");
    if (b.other) return "لا يستقيم هذا البيت على " + meter + " كبقية الأبيات، وإنما على " + b.other + ".";
    if (b.breaks && b.breaks.length) return "لا يستقيم البيت على " + meter + ". يستقيم كلُّه إلا عند " + broken(b) + ": فلعل فيها خطأً في النقل أو التشكيل، أو كسرًا في الوزن.";
    return meter ? "لا يستقيم البيت على " + meter + "، وليس الخلل في كلمةٍ واحدة." : "لا يستقيم البيت على بحرٍ من البحور الستة عشر، ولا يقرب من أحدها.";
  }

  function words(list) { return (list || []).map(function (w) { return "«" + w + "»"; }).join("، "); }
  function explain(b, meter) {
    var r = (b.meter_reasons || [])[0];
    if (b.meter === "pass" && b.other_family) return "استقام البيت على " + meter + "، لكن عروضه أو ضربه يخالف ما قبله من القصيدة:";
    if (b.strained) return "لا يستقيم البيت على " + meter + " إلا بقراءةٍ بعيدة، فالأرجح أنها ليست قراءته، وقد يراه قارئٌ مكسورًا:";   // P-0066
    if (b.meter === "pass" && isFive(state.current)) return "يستقيم البيت كما شُكِّل على " + meter + "، تفعيلةً تفعيلة:";
    if (b.meter === "pass") return "وجد خليل قراءةً يستقيم بها البيت على " + meter + "، تفعيلةً تفعيلة:";
    if (r === "meter.no_allowed_pattern" && isFive(state.current)) return "لا يستقيم البيت كما شُكِّل على تفاعيل " + meter
      + (b.breaks ? ": ينكسر " + (b.breaks.half === "sadr" ? "الصدر" : "العجز") + " عند «" + b.breaks.text + "»." : ".");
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
    var weighed = isWeighed(state.current), r = state.current.result, q = r.request, b = poemOf(state.current).bayts[state.sel];
    var meter = weighed ? "" : meterName(q.meter_id);
    $("mizan").hidden = false;
    $("mizan-title").textContent = "ميزان البيت " + (ORD[state.sel] || ar(state.sel + 1));
    var v = $("verdict");
    v.className = "chip " + (b.strained ? "strained" : b.meter);
    v.textContent = b.strained ? "يستقيم بقراءةٍ بعيدة" : { pass: "يستقيم وزنه", fail: "مكسور", uncertain: "لم يقطع" }[b.meter];
    $("explain").textContent = weighed ? explainWeighed(b, r) : explain(b, meter);
    var has = !!(b.reading && b.feet);
    $("scansion").hidden = !has;
    if (has) {
      $("reading").textContent = b.reading[0] + "  ۞  " + b.reading[1];
      [["feet-sadr", 0], ["feet-ajuz", 1]].forEach(function (pair) {
        var box = $(pair[0]); clear(box);
        b.feet[pair[1]].forEach(function (f) {
          var foot = el("span", "foot"); foot.title = f.id;
          if (f.heard) foot.appendChild(el("span", "fheard", f.heard));          // the letters as they are heard (taqṭīʿ)
          foot.appendChild(el("span", "fname", f.name)); foot.appendChild(el("span", "fmarks", f.marks));
          box.appendChild(foot);
        });
      });
    }
    $("rawi-line").hidden = weighed;
    if (weighed) { $("tries-line").hidden = $("copy-line").hidden = true; return; }
    var endings = (b.endings || []).join(" أو ");
    $("rawi-line").textContent = b.rawi === "pass" ? "الرويّ: ينتهي البيت على «" + q.rawi + "» كما طُلب."
      : b.rawi === "fail" ? "الرويّ: ينتهي البيت على «" + (endings || "؟") + "»، والمطلوب «" + q.rawi + "»."
      : "الرويّ: لم يقطع خليل في حرف الرويّ لهذا البيت.";
    if (b.repeated_rhyme) $("rawi-line").textContent += " وكلمة القافية تكرّرت من بيتٍ قبله.";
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
    cl.textContent = b.copied && isFive(state.current) ? "تنبيه: في هذا البيت شطرٌ منقولٌ من شعرٍ حقيقيٍّ يعرفه خليل."
      : b.copied ? "تنبيه: في هذا البيت شطرٌ منقولٌ من شعرٍ حقيقيٍّ يعرفه خليل، ولم تكن هناك محاولةٌ غيرُ منقولة."
      : skipped === 1 ? "تُركت محاولةٌ منها لأنها نقلت شعرًا حقيقيًّا يعرفه خليل."
      : skipped === 2 ? "تُركت محاولتان منها لأنهما نقلتا شعرًا حقيقيًّا يعرفه خليل."
      : skipped ? "تُركت " + ar(skipped) + " محاولات منها لأنها نقلت شعرًا حقيقيًّا يعرفه خليل." : "";
  }

  function renderHistory() {
    var list = $("history"); clear(list);
    $("history-empty").hidden = state.history.length > 0;
    state.history.forEach(function (entry) {
      var r = entry.result, q = r.request, p = poemOf(entry), n = p.bayts.length;
      var li = el("li"), btn = el("button"); btn.type = "button";
      btn.setAttribute("aria-current", String(entry === state.current));
      var l1 = el("span", "line1");
      l1.appendChild(el("span", null, title(entry)));
      l1.appendChild(el("span", "score-small", isFive(entry) ? ar(r.poems.filter(function (x) { return x.passes; }).length) + " من " + ar(r.poems.length) + " موزونة"
        : "وزن " + ar(p.passed.meter) + "/" + ar(n) + " · رويّ " + ar(p.passed.rawi) + "/" + ar(n)));
      btn.appendChild(l1);
      btn.appendChild(el("span", "line2", meterName(q.meter_id) + " · رويّ " + q.rawi + " · " + baytsWord(n)
        + (several() ? " · " + (isFive(entry) ? iso(writerOf(r).name) : "فنار ديوان") : "")));
      btn.addEventListener("click", function () { show(entry); });
      li.appendChild(btn); list.appendChild(li);
    });
  }

  api("/api/options").then(function (o) {
    state.options = o; state.writer = o.writers[0];
    if (o.topics && o.topics.indexOf(state.topic) < 0) state.topic = o.topics[0];
    renderForm(); renderHistory(); poll();
    if (o.weighs) { $("modes").hidden = false; $("most").textContent = ar(o.weighs.bayts); $("marks-hint").hidden = !o.weighs.marks_only; }
    var p = pending();                              // left by a page that was closed or reloaded while it waited
    if (p && p.request) track(p.request, follow(p.job, 0), p.at);
  }).catch(function () { $("state").textContent = "تعذّر الاتصال بالخادم."; $("state").className = "state error"; });
})();

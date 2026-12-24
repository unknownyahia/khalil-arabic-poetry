"""The studio's work and its HTTP API (D-0039, D-0052).

`Studio` writes poems for a request and checks them. `serve()` puts it behind a standard-library HTTP server:

- `GET /` and its static files: the poem-studio page, ported from the approved design;
- `GET /api/options`: who writes here (Claude, Fanar or both), and the meters, rawī letters, topics and lengths a request
  may use;
- `GET /api/health`: whether the studio is ready to write;
- `POST /api/poems`: `{"meter_id", "rawi", "subject", "bayt_count", "seen"?}` to five poems by Claude on the subject
  (D-0052), those that pass every check first. Each has its image, its verdicts and its bayts in Claude's own marks,
  which bind the check (D-0027). `seen` lists the images already shown for the subject, which the five avoid (D-0051);
- `POST /api/weigh`: `{"text"}`, verse a person pasted, to the meter it is in and each bayt cut into its feet (D-0054). Every
  classical meter is tried; a bayt that fits none, or not the others' meter, names the word that keeps it from the nearest;
- `POST /api/poem`: `{"meter_id", "rawi", "topic", "bayt_count", "seed"?, "tries"?}` to a poem and its verdicts.
  Each bayt is written up to `tries` times (default 4) and the best attempt kept: meter and rawī passed, in a family
  the poem's earlier bayts share, then a reading that is not strained (P-0066), then a rhyme word not used before, then
  the model's own likelihood (D-0041). When the studio has a prime bank, the poem is written after a real bayt in its
  meter and rawī, which the answer names and which is not part of the poem (D-0044). An attempt that repeats real verse
  the bank knows is never kept while another is left, and a kept one is flagged `copied` (P-0060). A bayt that scans only
  by a strained reading is flagged `strained`.

A poem request that carries `Prefer: respond-async`, as the page's do, is not waited on (P-0079): when it is not done within
a second the answer is 202 with `{"job": id}`, and `GET /api/jobs/<id>` holds for up to 20 seconds and gives the same answer
the request would have had, or 202 again.

One poem at a time: a second request while one is being written gets 429; verse is weighed meanwhile. Bodies over 4 KB (32 KB
for /api/poems, which carries `seen`, and for /api/weigh) get 413. The server binds 127.0.0.1 unless told otherwise, and every response says `Cache-Control: no-store`.
"""
from __future__ import annotations

import json
import secrets
import threading
import time
import traceback
import unicodedata
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources

from ..generation import copies
from ..generation import claude as C
from ..generation.claude import WriterError
from ..verification import identify as I
from ..verification import meter as M
from ..verification import pasted
from ..verification import readings as R
from ..verification import scansion
from ..verification import verifier as V

METERS = {"taweel": "الطويل", "kamil": "الكامل"}      # Fanar's; Claude's are generation.claude.offered() (D-0055)
RAWI = ["ب", "د", "ر", "س", "ع", "ل", "م", "ن"]       # the rawī letters of the study's scope (rawi.PILOT_INVENTORY)
BAYTS = (2, 8)
CLAUDE_BAYTS = (2, 6)                                # the trials asked for 2 and 4 (D-0052)
SUBJECT, SEEN, IMAGE = (2, 120), 60, 200             # a subject's length, and the images a request may name
TRIES, DEFAULT_TRIES = (1, 8), 4                     # attempts per bayt (D-0041)
OUTCOME_SCORE = {"pass": 2, "uncertain": 1, "fail": 0}
STRAINED = 36.0                                      # nats: a reading more surprising than this is seldom the poem's (P-0066)
WEIGHED = 20                                         # bayts of pasted verse weighed at once
MAX_BODY = {"/api/poem": 4096, "/api/poems": 32768, "/api/weigh": 32768}
FIRST_HOLD, HOLD, JOBS_KEPT = 1.0, 20.0, 8           # seconds a page's request may stay silent, and the answers kept (P-0079)
STATIC = {"/": ("index.html", "text/html; charset=utf-8"), "/studio.css": ("studio.css", "text/css; charset=utf-8"),
          "/studio.js": ("studio.js", "text/javascript; charset=utf-8")}
CSP = ("default-src 'self'; style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
       "img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


class Invalid(Exception):
    """A request the studio refuses (422)."""


def ending(half: str) -> str:
    """A half's last word without marks, tatweel or a final alif of prolongation: the rhyme word, for īṭāʾ."""
    words = R.strip_marks(half).replace("\u0640", "").split()
    return words[-1].rstrip("ا") if words else ""


def marks(pattern: str) -> str:
    """A foot's ʿarūḍ pattern (1 a moving letter, 0 a still one) as syllables: – long, ∪ short."""
    out, i = [], 0
    while i < len(pattern):
        if pattern[i] == "1" and pattern[i + 1:i + 2] == "0":
            out.append("–")
            i += 2
        else:
            out.append("∪")
            i += 1
    return " ".join(out)


class Studio:
    """writer: a callable that loads Fanar on first use and returns (model, tokenizer, report), with cfg its settings;
    both None for a studio without it. provider: the reading provider (CAMeL Tools for Fanar's bare text; the written
    marks alone are enough for Claude's; a fixed table in tests). claude: generation.claude's Writer or Saved, or None.
    any_cfg: the profile verse that people wrote is weighed under (D-0054), or None for a studio that does not. reader: what
    reads that verse, where it is not the provider."""

    def __init__(self, cfg: dict | None, profile_cfg: dict, writer, provider, device="cpu", prime_bank: dict | None = None, claude=None,
                 any_cfg: dict | None = None, reader=None):
        self.cfg, self.device, self.bank, self.claude, self.fanar = cfg, device, prime_bank, claude, None
        if cfg is not None:
            from ..generation import fanar
            self.fanar = fanar
        self.known = frozenset((prime_bank or {}).get("known_halves", ()))     # real verse, folded (P-0060)
        self.profile = R.profile_from(profile_cfg, getattr(provider, "profile", "fixture"))
        self.provider, self.grammar = provider, M.load_all()                    # the study's two among them, unchanged (D-0054)
        self.reader = reader or provider
        self.any = R.profile_from(any_cfg, getattr(self.reader, "profile", "fixture")) if any_cfg else None
        self._weighing = threading.Lock()
        self.feet = self.grammar.rules["feet"]
        self.settings = self.fanar.Settings.from_dict(cfg["decoding"]) if self.fanar else None
        self._writer, self._loaded, self._error = writer, None, None
        self._load_lock, self._busy = threading.Lock(), threading.Lock()

    # --- the model -------------------------------------------------------------------------------------------
    def load(self):
        if self.fanar is None:
            raise RuntimeError("this studio was started without Fanar")
        with self._load_lock:
            if self._loaded is None and self._error is None:
                try:
                    model, tok, report = self._writer()
                    st, t = self.fanar.Structure.of(tok), self.cfg["tags"]
                    missing = [n for n in [t["era"], t["poet"], *METERS.values(), *RAWI, *self.cfg["vocabulary"]["topics"]]
                               if f"[{n}]" not in st.tags]
                    if missing:
                        raise RuntimeError(f"the model has no tag for {missing}")
                    self._loaded = (model, tok, st, report)
                except Exception as e:  # noqa: BLE001 - reported by /api/health and every request
                    self._error = f"{type(e).__name__}: {e}"
        if self._error:
            raise RuntimeError(self._error)
        return self._loaded

    def health(self) -> dict:
        fanar = {"ready": self._loaded is not None, "error": self._error, "model": self._loaded[3] if self._loaded else None}
        return {"ready": self.claude is not None or fanar["ready"], "error": None if self.claude is not None else self._error,
                "busy": self._busy.locked(), "fanar": fanar if self.fanar else None, "model": fanar["model"],
                "decision_rule": self.profile.decision_rule}

    def options(self) -> dict:
        offered = {"claude": C.offered() if self.claude is not None else {}, "fanar": METERS if self.fanar else {}}
        out = {"meters": [{"id": k, "name": v, "line": C.line(k), "writers": [w for w in offered if k in offered[w]]}
                          for k, v in {**offered["claude"], **offered["fanar"]}.items()], "rawi": RAWI, "writers": [],
               "weighs": {"bayts": WEIGHED, "marks_only": isinstance(self.reader, R.MarksOnly)} if self.any else None}
        if self.claude is not None:
            out["writers"].append("claude")
            out["claude"] = {"bayts": list(CLAUDE_BAYTS), "subject": list(SUBJECT), "seen": SEEN,
                             "saved": self.claude.requests() if self.claude.name == "saved" else None}
        if self.fanar:
            t = self.cfg["tags"]
            out["writers"].append("fanar")
            out.update(topics=self.cfg["vocabulary"]["topics"], bayts=list(BAYTS), era=t["era"], poet=t["poet"],
                       model={"repo": self.cfg["model"]["hf_repo"], "revision": self.cfg["model"]["revision"],
                              "license": self.cfg["model"]["license"]})
        return out

    # --- a poem -----------------------------------------------------------------------------------------------
    @staticmethod
    def form(req: dict, bayts: tuple, meters: dict) -> dict:
        """The part of a request both writers share. meters: the writer's."""
        if not isinstance(req, dict):
            raise Invalid("the request is a JSON object")
        meter, rawi, count = req.get("meter_id"), req.get("rawi"), req.get("bayt_count")
        if meter not in meters:
            raise Invalid(f"meter_id is one of {sorted(meters)}")
        if rawi not in RAWI:
            raise Invalid("rawi is one of " + " ".join(RAWI))
        if not isinstance(count, int) or isinstance(count, bool) or not bayts[0] <= count <= bayts[1]:
            raise Invalid(f"bayt_count is a whole number from {bayts[0]} to {bayts[1]}")
        return {"meter_id": meter, "rawi": rawi, "bayt_count": count}

    @staticmethod
    def one_line(text, limits: tuple, what: str) -> str:
        """Text a person typed, on one line: no control character or line break reaches the request."""
        if not isinstance(text, str):
            raise Invalid(f"{what} is text")
        text = " ".join("".join(" " if unicodedata.category(c).startswith("C") else c for c in text).split())
        if not limits[0] <= len(text) <= limits[1] or not any(c.isalpha() for c in text):
            raise Invalid(f"{what} is {limits[0]} to {limits[1]} characters, with letters among them")
        return text

    def validate_subject(self, req: dict) -> dict:
        """A request to Claude."""
        out = {**self.form(req, CLAUDE_BAYTS, C.offered()), "subject": self.one_line(req.get("subject"), SUBJECT, "subject")}
        seen = req.get("seen") or []
        if not isinstance(seen, list) or len(seen) > SEEN:
            raise Invalid(f"seen is a list of at most {SEEN} images")
        return {**out, "seen": list(dict.fromkeys(self.one_line(x, (1, IMAGE), "an image in seen") for x in seen))}

    def validate(self, req: dict) -> dict:
        """A request to Fanar."""
        form = self.form(req, BAYTS, METERS)
        meter, rawi, count, topic, seed = form["meter_id"], form["rawi"], form["bayt_count"], req.get("topic"), req.get("seed")
        if topic not in self.cfg["vocabulary"]["topics"]:
            raise Invalid("topic is one of the model's topics (GET /api/options)")
        if seed is None:
            seed = secrets.randbelow(2 ** 31)
        if not isinstance(seed, int) or isinstance(seed, bool) or not 0 <= seed < 2 ** 31:
            raise Invalid("seed is a whole number from 0 to 2^31 - 1")
        tries = req.get("tries", DEFAULT_TRIES)
        if not isinstance(tries, int) or isinstance(tries, bool) or not TRIES[0] <= tries <= TRIES[1]:
            raise Invalid(f"tries is a whole number from {TRIES[0]} to {TRIES[1]}")
        return {"meter_id": meter, "rawi": rawi, "topic": topic, "bayt_count": count, "seed": seed, "tries": tries}

    def plan(self, meter_id: str, rawi: str, seed: int, tries: int):
        """What a request is written with, here and in the trials (P-0060): the bank's bayt for this seed (D-0044),
        and with more than one try the chooser. Returns (bank entry or None, prime or None, choose or None)."""
        from ..generation import primes
        entry = primes.pick(self.bank, meter_id, rawi, seed)
        prime = [entry["bayt"]] if entry else None
        poem = tuple(entry.get("poem", ())) if entry else ()
        return entry, prime, (self.chooser(meter_id, rawi, prime, poem) if tries > 1 else None)

    def plainest(self, ev: dict, pair):
        """(match, reading, nats) of the plainest reading a bayt scans by, which is the one shown (P-0067), or None. nats
        says how far that reading is from what the diacritizer expects (P-0066). It is None where nothing can say so:
        without a diacritizer, and for a bayt whose every mark the poet wrote, which is read as written (D-0027)."""
        scorer = getattr(getattr(self.provider, "diacritize", None), "surprise", None)
        if all(R.fully_marked(w) for h in pair for w in h.split()):
            scorer = None
        return V.plainest_scored(ev, scorer)

    def copied(self, pair, poem: tuple = ()) -> bool:
        """Whether either half repeats real verse: a half of the pages the bank was built from, or within two letters
        a half of the poem the prime came from (P-0060)."""
        return any(copies.copied(h, self.known, poem) for h in pair)

    def chooser(self, meter_id: str, rawi: str, prime: list | None = None, poem: tuple = ()):
        """The studio's choice among a bayt's attempts (D-0041), as fanar.write_poem's `choose`. Its key, highest
        first: the meter passed in a family every earlier passing bayt shares (3), passed in another family (2),
        uncertain (1), failed (0); then the rawī (passed 2, uncertain 1, failed 0); then a pass that does not rest on a
        strained reading (P-0066); then a rhyme word that no earlier bayt, nor the prime, ended on (īṭāʾ avoided,
        D-0044); then the model's mean log-probability of the bayt. A bayt that repeats real verse ranks below every
        other and never stops the tries (P-0060). A bayt that passes both in the poem's family, by a plain reading and
        on a new rhyme word, stops them."""
        cache = {}
        primed_ends = {ending(a) for _, a in (prime or [])}

        def judged(i: int, pair) -> tuple:
            k = (i == 0, tuple(pair))
            if k not in cache:
                # the bayt's place decides whether taṣrīʿ counts (P-0056)
                v = V.verify([tuple(pair)], meter_id, rawi, self.provider, self.profile, self.grammar, starts_poem=i == 0)
                fams = set()
                for m in v["bayts"][0]["matches"]:
                    fams |= M.bayt_families(self.grammar, meter_id, m["sadr_pattern"], m["ajuz_pattern"], i == 0)
                meter = "pass" if fams else ("fail" if v["meter"]["outcome"] == "fail" else "uncertain")
                shown = self.plainest(v["bayts"][0], pair) if fams else None
                cache[k] = (meter, v["rawi"]["outcome"], frozenset(fams), shown[2] if shown else None)
            return cache[k]

        def choose(i: int, pair, logprob: float, before) -> dict:
            if not pair[0] or not pair[1]:
                return {"key": (-1, -1, -1, -1, logprob), "done": False, "meter": "uncertain", "rawi": "uncertain"}
            shared = None
            for j, b in enumerate(before):
                f = judged(j, b)[2]
                if f:
                    shared = f if shared is None else (shared & f or shared)
            meter, rawi_out, fams, nats = judged(i, pair)
            in_family = meter == "pass" and (shared is None or bool(fams & shared))
            m = 3 if in_family else (2 if meter == "pass" else OUTCOME_SCORE[meter])
            new_end = ending(pair[1]) not in primed_ends | {ending(b[1]) for b in before}
            copy, plain = self.copied(pair, poem), nats is None or nats <= STRAINED
            return {"key": (-2, -2, -2, -2, logprob) if copy else (m, OUTCOME_SCORE[rawi_out], int(plain), int(new_end), logprob),
                    "done": in_family and rawi_out == "pass" and plain and new_end and not copy,
                    "meter": meter, "rawi": rawi_out, "in_family": in_family, "new_rhyme_word": new_end,
                    "surprise": nats, "copy": copy, "logprob": round(logprob, 3)}

        return choose

    def write_five(self, req: dict) -> dict:
        """Claude's five poems on the subject, each weighed by the chooser's rule, as the trials counted them (D-0050):
        every bayt passes in the poem's family, on the rawī and a new rhyme word, and repeats no real verse the studio
        knows. Those that pass come first, in Claude's order."""
        if self.claude is None:
            raise Unavailable("this studio was started without Claude")
        req = self.validate_subject(req)
        if not self._busy.acquire(blocking=False):
            raise BusyError()
        try:
            answer, t0, poems = self.claude.write(**req), time.time(), []
            for p in answer["poems"]:
                lines, choose = p["lines"], self.chooser(req["meter_id"], req["rawi"])
                said = [choose(i, pair, 0.0, lines[:i]) for i, pair in enumerate(lines)]
                checked = self.check(lines, req["meter_id"], req["rawi"])
                for b, pair, c in zip(checked["bayts"], lines, said):
                    b["shown"] = list(pair)                               # Claude's marks, whatever the verdict
                    b["copied"] = c.get("copy", False)
                    b["other_family"] = c["meter"] == "pass" and not c["in_family"]
                    b["repeated_rhyme"] = c.get("new_rhyme_word") is False
                poems.append({"image": p["image"], "poem": checked,
                              "passes": len(lines) == req["bayt_count"] and all(c["done"] for c in said)})
            poems.sort(key=lambda p: not p["passes"])
            return {"writer": self.claude.name, "request": {k: v for k, v in req.items() if k != "seen"}, "poems": poems,
                    "model": answer["model"], "usd": answer["usd"], "session_usd": round(self.claude.spent, 4),
                    "seconds": {"write": answer["seconds"], "check": round(time.time() - t0, 2)}}
        finally:
            self._busy.release()

    def weigh(self, req: dict) -> dict:
        """The meter of verse a person pasted, and every bayt of it cut into its feet (D-0054). A bayt that does not fit the
        meter of the rest, or fits none, says which of its words keep it from it."""
        if self.any is None:
            raise Unavailable("this studio was started without the other meters")
        text = req.get("text") if isinstance(req, dict) else None
        if not isinstance(text, str):
            raise Invalid("text is the verse to weigh")
        lines = pasted.bayts(text)
        if not lines or len(lines) > WEIGHED:
            raise Invalid(f"text holds 1 to {WEIGHED} bayts, each on a line with something between its halves, or each half on a line")
        with self._weighing:
            pairs = [(s, a) if a is not None else I.divide(s, self.reader, self.any) or (s, "") for s, a in lines]
            weighed = [I.weigh(s, a, self.reader, self.any) if a else {"entries": {}, "unread": []} for s, a in pairs]
            named = I.meter_of(weighed)
            near = [None if w["entries"] or w["unread"] or not a else I.nearest(s, a, self.reader, self.any)
                    for w, (s, a) in zip(weighed, pairs)] if not named else []
            meter = named[0][0] if named else self._nearest_of(near)
            bayts = [self._weighed(w, *pair, meter, bool(named)) for w, pair in zip(weighed, pairs)]
        rules = I.tables().grammar.rules["meters"]
        return {"request": {"text": text}, "bayts": bayts, "fits": bool(named), "marks_only": isinstance(self.reader, R.MarksOnly),
                "meter": {"id": meter, "of": I.base(meter), "name": rules[meter]["arabic"]} if meter else None,
                "also": [rules[e]["arabic"] for e, nats, n in named[1:] if n == named[0][2] and round(nats - named[0][1], 6) == 0],
                "passed": sum(b["meter"] == "pass" for b in bayts)}

    @staticmethod
    def _nearest_of(near: list) -> str | None:
        """The entry most of the bayts come nearest to, where none of them fits any; the plainest of those that tie."""
        votes: dict = {}
        for n in near:
            if n:
                k, nats = votes.get(n.entry, (0, 0.0))
                votes[n.entry] = (k + 1, nats + n.nats)
        return min(votes, key=lambda e: (-votes[e][0], votes[e][1]), default=None)

    def _weighed(self, w: dict, sadr: str, ajuz: str, meter: str | None, fits: bool) -> dict:
        b = {"sadr": sadr, "ajuz": ajuz, "meter": "uncertain", "shown": [sadr, ajuz]}
        rules = I.tables().grammar.rules
        if not ajuz:
            return {**b, "undivided": True}
        if w["unread"]:
            return {**b, "unread": w["unread"]}
        m = w["entries"].get(meter)
        if m is None:
            near = I.nearest(sadr, ajuz, self.reader, self.any, I.base(meter)) if meter else None
            other = next((e for e in w["entries"] if I.base(e) != I.base(meter)), None) if fits else None
            return {**b, "meter": "fail", "other": rules["meters"][other]["arabic"] if other else None,
                    "breaks": [{"half": h, "word": k, "text": t} for h, k, t in near.breaks] if near else []}
        cut = [scansion.taqti(heard, [rules["feet"][f]["pattern"] for f in feet]) for heard, feet in zip(m.heard, I.feet(m))]
        return {**b, "meter": "pass", "shown": list(m.readings), "reading": list(m.readings), "crossing": m.crossing,
                "surprise": round(m.nats, 1), "strained": m.nats > STRAINED,
                "feet": [[{"id": f, "name": rules["feet"][f]["arabic"], "marks": marks(rules["feet"][f]["pattern"]), "heard": x}
                          for f, x in zip(feet, halves)] for feet, halves in zip(I.feet(m), cut)]}

    def write(self, req: dict) -> dict:
        if self.fanar is None:
            raise Unavailable("this studio was started without Fanar")
        req = self.validate(req)
        model, tok, st, _ = self.load()
        if not self._busy.acquire(blocking=False):
            raise BusyError()
        try:
            t, t0 = self.cfg["tags"], time.time()
            tags = {"meter": f"[{METERS[req['meter_id']]}]", "era": f"[{t['era']}]", "topic": f"[{req['topic']}]",
                    "poet": f"[{t['poet']}]"}
            head = [st.id(tags[k]) for k in t["default_order"]]
            entry, prime, choose = self.plan(req["meter_id"], req["rawi"], req["seed"], req["tries"])
            poem = self.fanar.write_poem(model, tok, st, self.settings, head, st.id(f"[{req['rawi']}]"),
                                         req["bayt_count"], req["seed"], self.device, choose, req["tries"], prime=prime)
            t_write = time.time() - t0
            checked = self.check(poem["lines"], req["meter_id"], req["rawi"])
            source = tuple(entry.get("poem", ())) if entry else ()
            for b, pair in zip(checked["bayts"], poem["lines"]):
                b["copied"] = self.copied(pair, source)
            for b, a in zip(checked["bayts"], poem.get("bayt_attempts", [])):
                b["attempts"] = {"tries": a["tries"], "chosen": a["chosen"],
                                 "verdicts": [{"meter": x["meter"], "rawi": x["rawi"], "copy": x.get("copy", False),
                                               "surprise": x.get("surprise")} for x in a["attempts"]]}
            return {"request": req, "poem": checked, "tries": poem.get("first_rawi_tries"),
                    "prime": {k: entry[k] for k in ("poet", "pageid", "bayt")} if entry else None,
                    "seconds": {"write": round(t_write, 2), "check": round(time.time() - t0 - t_write, 2)}}
        finally:
            self._busy.release()

    def check(self, lines: list, meter_id: str, rawi: str) -> dict:
        """Every bayt alone, then the poem as a whole, under the studio's profile. Each bayt also gets `shown`: the
        halves with tashkīl, from the reading that scans when there is one, the one the diacritizer finds least
        surprising (P-0067), else from the diacritizer (D-0040), since a reader, like Yahia's friend (H-009), needs
        the marks to weigh a bayt."""
        diacritize = getattr(self.provider, "diacritize", None)
        bayts = []
        for i, (s, a) in enumerate(lines):
            if not s or not a:
                bayts.append({"sadr": s, "ajuz": a, "meter": "uncertain", "meter_reasons": ["parse.empty_half"],
                              "rawi": "uncertain", "rawi_reasons": ["parse.empty_half"]})
                continue
            # a later bayt is not the poem's first, so its ṣadr may not end like the ḍarb (P-0056)
            v = V.verify([(s, a)], meter_id, rawi, self.provider, self.profile, self.grammar, starts_poem=i == 0)
            ev = v["bayts"][0]
            b = {"sadr": s, "ajuz": a, "meter": v["meter"]["outcome"], "meter_reasons": v["meter"]["reasons"],
                 "rawi": v["rawi"]["outcome"], "rawi_reasons": v["rawi"]["reasons"],
                 "endings": sorted({c["letter"] for c in ev["rawi_candidates"]})}
            shown = self.plainest(ev, (s, a))
            if shown:
                m, b["reading"], b["surprise"] = shown
                b["strained"] = b["surprise"] is not None and b["surprise"] > STRAINED
                b["feet"] = []
                for h in ("sadr", "ajuz"):                 # taqṭīʿ: each foot with the letters heard in it
                    heard = next(p["prosodic_writing"] for p in ev[h]["patterns"] if p["pattern"] == m[f"{h}_pattern"])
                    cuts = scansion.taqti(heard, [self.feet[f]["pattern"] for f in m[f"{h}_feet"]])
                    b["feet"].append([{"id": f, "name": self.feet[f]["arabic"], "marks": marks(self.feet[f]["pattern"]), "heard": x}
                                      for f, x in zip(m[f"{h}_feet"], cuts)])
                b["families"] = m["families"]
            elif b["meter"] == "uncertain":
                words = [w for h in (s, a) for w in R.propose_readings(h, self.provider, self.profile)]
                b["unread"] = [w.text for w in words if w.reason]
                b["guessed"] = [w.text for w in words if w.only_diacritizer]     # read only by the diacritizer
            elif all(len(ev[h]["patterns"]) == 1 for h in ("sadr", "ajuz")):      # read in one way: the word it breaks at
                broken = [scansion.breaks_at(self.grammar, meter_id, h, p["reading"], p["pattern"], i == 0)
                          for h in ("sadr", "ajuz") for p in ev[h]["patterns"]]
                b["breaks"] = next((x for x in broken if x), None)
            if "reading" in b:
                b["shown"] = list(b["reading"])
            elif diacritize is not None:
                b["shown"] = [diacritize([R.strip_marks(h)])[0] for h in (s, a)]
            bayts.append(b)
        full = [(b["sadr"], b["ajuz"]) for b in bayts if b["sadr"] and b["ajuz"]]
        whole = V.verify(full, meter_id, rawi, self.provider, self.profile, self.grammar) if len(full) == len(bayts) \
            else {"meter": {"outcome": "uncertain"}, "rawi": {"outcome": "uncertain"}}
        return {"bayts": bayts, "meter": whole["meter"]["outcome"], "rawi": whole["rawi"]["outcome"],
                "passed": {k: sum(b[k] == "pass" for b in bayts) for k in ("meter", "rawi")}}


class BusyError(Exception):
    """Another poem is being written (429)."""


class Unavailable(Exception):
    """A writer this studio was started without (404)."""


def answer(work) -> tuple:
    """(status, object) for a poem request, whatever way its work ends."""
    try:
        return HTTPStatus.OK, work()
    except Invalid as e:
        return HTTPStatus.UNPROCESSABLE_ENTITY, {"error": "invalid", "detail": str(e)}
    except Unavailable as e:
        return HTTPStatus.NOT_FOUND, {"error": "no_writer", "detail": str(e)}
    except WriterError as e:
        return HTTPStatus.BAD_GATEWAY, {"error": "writer", "kind": e.kind, "detail": str(e)}
    except BusyError:
        return HTTPStatus.TOO_MANY_REQUESTS, {"error": "busy"}
    except RuntimeError as e:
        return HTTPStatus.SERVICE_UNAVAILABLE, {"error": "model_unavailable", "detail": str(e)}
    except Exception as e:  # noqa: BLE001 - a mistake of the studio's own: shown in the terminal, and the page is told
        traceback.print_exc()
        return HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "internal", "detail": type(e).__name__}


class Jobs:
    """Requests that are written while the page asks for them again and again (P-0079). Five poems take one to two
    minutes, and a browser may close a request that stays silent that long: the answer, already paid for, would be lost.
    The last answers are kept, so a page that was closed or reloaded still gets its own."""

    def __init__(self):
        self.lock, self.jobs = threading.Lock(), {}

    def start(self, work) -> str:
        job, name = {"done": threading.Event(), "answer": None}, secrets.token_urlsafe(9)

        def run():
            job["answer"] = answer(work)
            job["done"].set()
        with self.lock:
            self.jobs[name] = job
            for old in [k for k, v in self.jobs.items() if v["done"].is_set()][:max(0, len(self.jobs) - JOBS_KEPT)]:
                del self.jobs[old]
        threading.Thread(target=run, daemon=True).start()
        return name

    def wait(self, name: str, seconds: float) -> tuple:
        """The job's answer, or 202 when it is still being written after so many seconds."""
        job = self.jobs.get(name)
        if job is None:
            return HTTPStatus.NOT_FOUND, {"error": "no_job"}
        return job["answer"] if job["done"].wait(seconds) else (HTTPStatus.ACCEPTED, {"job": name})


def handler(studio: Studio):
    jobs = Jobs()

    class Handler(BaseHTTPRequestHandler):
        server_version = "KhalilStudio"
        sys_version = ""

        def log_message(self, fmt, *args):                    # one quiet line per request, no bodies
            print(f"{self.address_string()} {self.command} {self.path} {args[1] if len(args) > 1 else ''}")

        def _send(self, status, body: bytes, ctype="application/json; charset=utf-8", extra=None):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            try:
                self.end_headers()
                self.wfile.write(body)
            except ConnectionError:                           # the page was closed or reloaded: its next request gets it
                self.close_connection = True

        def _json(self, status, obj):
            self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

        def do_GET(self):  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path in STATIC:
                name, ctype = STATIC[path]
                body = resources.files(__package__).joinpath("static", name).read_bytes()
                return self._send(HTTPStatus.OK, body, ctype, {"Content-Security-Policy": CSP})
            if path == "/api/options":
                return self._json(HTTPStatus.OK, studio.options())
            if path == "/api/health":
                return self._json(HTTPStatus.OK, studio.health())
            if path.startswith("/api/jobs/"):
                return self._json(*jobs.wait(path[len("/api/jobs/"):], HOLD))
            return self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})

        def do_POST(self):  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path not in MAX_BODY:
                return self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY[path]:
                return self._json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "too_large"})
            if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                return self._json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "json_only"})
            try:
                req = json.loads(self.rfile.read(length) or b"null")
            except ValueError:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": "bad_json"})
            do = {"/api/poem": studio.write, "/api/poems": studio.write_five, "/api/weigh": studio.weigh}[path]
            work = lambda: do(req)  # noqa: E731
            if "respond-async" in (self.headers.get("Prefer") or ""):
                return self._json(*jobs.wait(jobs.start(work), FIRST_HOLD))
            return self._json(*answer(work))

        def do_PUT(self):  # noqa: N802
            self._json(HTTPStatus.METHOD_NOT_ALLOWED, {"error": "method"})

        do_DELETE = do_PATCH = do_PUT

    return Handler


def serve(studio: Studio, host="127.0.0.1", port=8765, preload=True):
    """The server, already listening; the caller runs serve_forever(). preload starts loading the model at once."""
    server = ThreadingHTTPServer((host, port), handler(studio))
    server.daemon_threads = True
    if preload and studio.fanar and studio.claude is None:    # beside Claude, Fanar loads on its first request
        threading.Thread(target=lambda: _quiet(studio.load), daemon=True).start()
    return server


def _quiet(fn):
    try:
        fn()
    except RuntimeError:
        pass                                                  # kept in studio.health() and every request

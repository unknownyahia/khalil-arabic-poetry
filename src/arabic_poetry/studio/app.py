"""The studio's work and its HTTP API (D-0039).

`Studio` writes a poem for a request and checks it. `serve()` puts it behind a standard-library HTTP server:

- `GET /` and its static files: the poem-studio page, ported from the approved design;
- `GET /api/options`: the meters, rawī letters and topics a request may use, with the poet and era tags;
- `GET /api/health`: whether the model has loaded;
- `POST /api/poem`: `{"meter_id", "rawi", "topic", "bayt_count", "seed"?, "tries"?}` to a poem and its verdicts.
  Each bayt is written up to `tries` times (default 4) and the best attempt kept: meter and rawī passed, in a family
  the poem's earlier bayts share, then a rhyme word not used before, then the model's own likelihood (D-0041). When
  the studio has a prime bank, the poem is written after a real bayt in its meter and rawī, which the answer names
  and which is not part of the poem (D-0044). An attempt that repeats real verse the bank knows is never kept while
  another is left, and a kept one is flagged `copied` (P-0060).

One poem at a time: a second request while one is being written gets 429. Bodies over 4 KB get 413. The server binds
127.0.0.1 unless told otherwise, and every response says `Cache-Control: no-store`.
"""
from __future__ import annotations

import json
import secrets
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources

from ..generation import copies
from ..verification import meter as M
from ..verification import readings as R
from ..verification import verifier as V

METERS = {"taweel": "الطويل", "kamil": "الكامل"}      # the two meters the verifier's rules cover
RAWI = ["ب", "د", "ر", "س", "ع", "ل", "م", "ن"]       # the rawī letters of the study's scope (rawi.PILOT_INVENTORY)
BAYTS = (2, 8)
TRIES, DEFAULT_TRIES = (1, 8), 4                     # attempts per bayt (D-0041)
OUTCOME_SCORE = {"pass": 2, "uncertain": 1, "fail": 0}
MAX_BODY = 4096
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
    """writer: a callable that loads the model on first use and returns (model, tokenizer, report);
    provider: the reading provider (CAMeL Tools in use, a fixed table in tests)."""

    def __init__(self, cfg: dict, profile_cfg: dict, writer, provider, device="cpu", prime_bank: dict | None = None):
        from ..generation import fanar
        self.fanar, self.cfg, self.device, self.bank = fanar, cfg, device, prime_bank
        self.known = frozenset((prime_bank or {}).get("known_halves", ()))     # real verse, folded (P-0060)
        self.profile = R.profile_from(profile_cfg, getattr(provider, "profile", "fixture"))
        self.provider, self.grammar = provider, M.load()
        self.feet = self.grammar.rules["feet"]
        self.settings = fanar.Settings.from_dict(cfg["decoding"])
        self._writer, self._loaded, self._error = writer, None, None
        self._load_lock, self._busy = threading.Lock(), threading.Lock()

    # --- the model -------------------------------------------------------------------------------------------
    def load(self):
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
        return {"ready": self._loaded is not None, "error": self._error, "busy": self._busy.locked(),
                "model": self._loaded[3] if self._loaded else None, "decision_rule": self.profile.decision_rule}

    def options(self) -> dict:
        t = self.cfg["tags"]
        return {"meters": [{"id": k, "name": v} for k, v in METERS.items()], "rawi": RAWI,
                "topics": self.cfg["vocabulary"]["topics"], "bayts": list(BAYTS), "era": t["era"], "poet": t["poet"],
                "model": {"repo": self.cfg["model"]["hf_repo"], "revision": self.cfg["model"]["revision"],
                          "license": self.cfg["model"]["license"]}}

    # --- a poem -----------------------------------------------------------------------------------------------
    def validate(self, req: dict) -> dict:
        if not isinstance(req, dict):
            raise Invalid("the request is a JSON object")
        meter, rawi, topic = req.get("meter_id"), req.get("rawi"), req.get("topic")
        count, seed = req.get("bayt_count"), req.get("seed")
        if meter not in METERS:
            raise Invalid(f"meter_id is one of {sorted(METERS)}")
        if rawi not in RAWI:
            raise Invalid("rawi is one of " + " ".join(RAWI))
        if topic not in self.cfg["vocabulary"]["topics"]:
            raise Invalid("topic is one of the model's topics (GET /api/options)")
        if not isinstance(count, int) or isinstance(count, bool) or not BAYTS[0] <= count <= BAYTS[1]:
            raise Invalid(f"bayt_count is a whole number from {BAYTS[0]} to {BAYTS[1]}")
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

    def copied(self, pair, poem: tuple = ()) -> bool:
        """Whether either half repeats real verse: a half of the pages the bank was built from, or within two letters
        a half of the poem the prime came from (P-0060)."""
        return any(copies.copied(h, self.known, poem) for h in pair)

    def chooser(self, meter_id: str, rawi: str, prime: list | None = None, poem: tuple = ()):
        """The studio's choice among a bayt's attempts (D-0041), as fanar.write_poem's `choose`. Its key, highest
        first: the meter passed in a family every earlier passing bayt shares (3), passed in another family (2),
        uncertain (1), failed (0); then the rawī (passed 2, uncertain 1, failed 0); then a rhyme word that no earlier
        bayt, nor the prime, ended on (īṭāʾ avoided, D-0044); then the model's mean log-probability of the bayt. A
        bayt that repeats real verse ranks below every other and never stops the tries (P-0060). A bayt that passes
        both in the poem's family on a new rhyme word stops them."""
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
                cache[k] = (meter, v["rawi"]["outcome"], frozenset(fams))
            return cache[k]

        def choose(i: int, pair, logprob: float, before) -> dict:
            if not pair[0] or not pair[1]:
                return {"key": (-1, -1, -1, logprob), "done": False, "meter": "uncertain", "rawi": "uncertain"}
            shared = None
            for j, b in enumerate(before):
                f = judged(j, b)[2]
                if f:
                    shared = f if shared is None else (shared & f or shared)
            meter, rawi_out, fams = judged(i, pair)
            in_family = meter == "pass" and (shared is None or bool(fams & shared))
            m = 3 if in_family else (2 if meter == "pass" else OUTCOME_SCORE[meter])
            new_end = ending(pair[1]) not in primed_ends | {ending(b[1]) for b in before}
            copy = self.copied(pair, poem)
            return {"key": (-2, -2, -2, logprob) if copy else (m, OUTCOME_SCORE[rawi_out], int(new_end), logprob),
                    "done": in_family and rawi_out == "pass" and new_end and not copy,
                    "meter": meter, "rawi": rawi_out, "in_family": in_family, "new_rhyme_word": new_end,
                    "copy": copy, "logprob": round(logprob, 3)}

        return choose

    def write(self, req: dict) -> dict:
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
                                 "verdicts": [{"meter": x["meter"], "rawi": x["rawi"], "copy": x.get("copy", False)}
                                              for x in a["attempts"]]}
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
        scorer = getattr(diacritize, "surprise", None)      # the plainest reading that scans is shown (P-0067)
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
            shown = V.plainest_match(ev, scorer)
            if shown:
                m, b["reading"] = shown
                b["feet"] = [[{"id": f, "name": self.feet[f]["arabic"], "marks": marks(self.feet[f]["pattern"])}
                              for f in m[f"{h}_feet"]] for h in ("sadr", "ajuz")]
                b["families"] = m["families"]
            elif b["meter"] == "uncertain":
                words = [w for h in (s, a) for w in R.propose_readings(h, self.provider, self.profile)]
                b["unread"] = [w.text for w in words if w.reason]
                b["guessed"] = [w.text for w in words if w.only_diacritizer]     # read only by the diacritizer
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


def handler(studio: Studio):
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
            self.end_headers()
            self.wfile.write(body)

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
            return self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})

        def do_POST(self):  # noqa: N802
            if self.path.split("?", 1)[0] != "/api/poem":
                return self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                return self._json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "too_large"})
            if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                return self._json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "json_only"})
            try:
                req = json.loads(self.rfile.read(length) or b"null")
            except ValueError:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": "bad_json"})
            try:
                return self._json(HTTPStatus.OK, studio.write(req))
            except Invalid as e:
                return self._json(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": "invalid", "detail": str(e)})
            except BusyError:
                return self._json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "busy"})
            except RuntimeError as e:
                return self._json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "model_unavailable", "detail": str(e)})

        def do_PUT(self):  # noqa: N802
            self._json(HTTPStatus.METHOD_NOT_ALLOWED, {"error": "method"})

        do_DELETE = do_PATCH = do_PUT

    return Handler


def serve(studio: Studio, host="127.0.0.1", port=8765, preload=True):
    """The server, already listening; the caller runs serve_forever(). preload starts loading the model at once."""
    server = ThreadingHTTPServer((host, port), handler(studio))
    server.daemon_threads = True
    if preload:
        threading.Thread(target=lambda: _quiet(studio.load), daemon=True).start()
    return server


def _quiet(fn):
    try:
        fn()
    except RuntimeError:
        pass                                                  # kept in studio.health() and every request

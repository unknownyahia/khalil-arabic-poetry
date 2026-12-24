"""Claude as the poet (D-0050 to D-0055): five unlike poems on a subject, in any classical meter, in one answer, each with full tashkīl.

The system text, the schema and the request here are the tested ones: tools/llm/claude_variety.py writes its trials' requests
from them, and the studio sends the same. `Writer` asks through the anthropic package, prices each answer and stops
before a request that could take the session past the cap. `Saved` gives the answers of an earlier run, for a studio
without a key.

Nothing here judges a poem: Claude's marks go to the verifier, which reads them as written (D-0027). The API key is held
by the client alone; it is in no message, answer or exception this module makes.
"""
from __future__ import annotations

import json
import re
import time
from collections import OrderedDict

METERS = {"taweel": "الطويل", "kamil": "الكامل"}         # asked for by name alone, as their trials were (D-0050, D-0051)
# the other meters and short forms, all of whose trials held (D-0055): the meters in the order handbooks give them, then the forms
JOINED = ("madid", "basit", "wafir", "hazaj", "rajaz", "ramal", "sari", "munsarih", "khafif", "mudari", "muqtadab", "mujtathth",
          "mutaqarib", "mutadarik", "kamil_majzu", "basit_mukhalla", "wafir_majzu", "rajaz_majzu", "ramal_majzu", "khafif_majzu",
          "mutaqarib_majzu")
POEMS = 5

TEXT = """You are a master poet and prosodist of classical Arabic: ʿarūḍ, grammar and rhetoric. {opening}

Asked for a single poem, you would give the most expected one. Do not give it here. Give five that a reader would never
take for the same poem: each built on another image, seen from another angle and opening on another word. Take them
from the tails of what you could write: give each poem its likelihood, the probability from 0 to 1 that you would have
written it if you had been asked for a single poem, and keep every likelihood below 0.10. Unlike does not mean obscure:
each poem is plainly about the requested subject, and a reader of classical verse can picture its images.

For each poem: image, its central image in a few Arabic words; likelihood; and its bayts in order. For each bayt:
- sadr and ajuz: the two halves with full tashkīl on every letter, case endings included, exactly as the bayt is read
  in the meter. A prosody checker scans your marks as written, so a mark that breaks the meter fails the bayt. Write
  the rhyme word's final vowel as its short vowel mark, and add no letter for its lengthening.
- feet: the bayt's feet (tafʿīlāt) as you scan it, the two halves separated by ⁂.

Every bayt must scan in the requested meter, and the bayts of one poem share one ending (ʿarūḍ and ḍarb). Each ends on
the rawī, on a rhyme word that no other bayt of its poem ends on. Write fresh verse: never copy or closely echo a known
poem.{keep}

Answer with the JSON object only."""
# From the subject alone (D-0051): what the studio sends
SYSTEM = TEXT.format(opening="""Write five different poems on
the requested subject, each in the requested meter and rhyme letter (rawī), with the requested number of bayts.""", keep="")

SCHEMA = {
    "type": "object",
    "properties": {"poems": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "image": {"type": "string"}, "likelihood": {"type": "number"},
            "bayts": {"type": "array", "items": {
                "type": "object",
                "properties": {"sadr": {"type": "string"}, "ajuz": {"type": "string"}, "feet": {"type": "string"}},
                "required": ["sadr", "ajuz", "feet"], "additionalProperties": False}}},
        "required": ["image", "likelihood", "bayts"], "additionalProperties": False}}},
    "required": ["poems"],
    "additionalProperties": False}


def _foot(rules: dict, foot: str) -> str:
    """The name readers know: فعَلْ of «فعو (فعَلْ)». The study's file writes one foot the other way round."""
    arabic = rules["feet"][foot]["arabic"]
    return "فعولن" if foot == "faulun_h" else (re.search(r"\((.+)\)", arabic) or [None, arabic])[1]


def offered() -> dict:
    """{id: name} of the meters Claude is asked for in the studio."""
    return {**METERS, **{m: meter(m)[0] for m in JOINED}}


def line(meter_id: str) -> str:
    """A meter's line as readers recite it, up to its first ʿarūḍ: «مستفعلن فاعلن مستفعلن فعِلن»."""
    from ..verification import meter as M
    rules = M.load_all().rules
    m = rules["meters"][meter_id]
    ends = m["arud"][next(iter(m["families"].values()))["arud"]]["feet"]
    return " ".join(_foot(rules, f[0]) for f in [*m["hashw"], ends])


def meter(meter_id: str) -> tuple:
    """(its name, its line): how a request names a meter. The line, for every meter but the two whose trials did without it,
    is the feet, the variations and the endings that the verifier's rules take, written out from those rules (D-0055)."""
    if meter_id in METERS:
        return METERS[meter_id], None
    from ..verification import meter as M
    rules = M.load_all().rules
    m, name = rules["meters"][meter_id], lambda f: _foot(rules, f)
    either = lambda ids: " or ".join(dict.fromkeys(map(name, ids)))
    also = dict.fromkeys(f"{name(f[0])} may be {either(f[1:])}" for f in m["hashw"] if len(f) > 1)
    ends = "; ".join(f"{either(m['arud'][x['arud']]['feet'])} ⁂ {either(m['darb'][x['darb']]['feet'])}" for x in m["families"].values())
    return m["arabic"], (f"The line of {m['arabic']}, as the checker has it: {' '.join(name(f[0]) for f in m['hashw'])} and then the ending, in each half. "
                         + (f"Within the line {', and '.join(also)}. " if also else "")
                         + f"Endings (ṣadr ⁂ ʿajuz), one pair for the whole poem: {ends}. The checker takes no other variation, however well "
                         "attested. The first bayt may end its ṣadr as its ʿajuz ends (taṣrīʿ).")


def head(meter_id: str, rawi: str, subject: str, bayt_count: int) -> str:
    return f"Request: meter {meter(meter_id)[0]}, rawī {rawi}, subject «{subject}», {bayt_count} bayts."


def request_text(meter_id: str, rawi: str, subject: str, bayt_count: int, seen: list | tuple = (), draft: str | None = None) -> str:
    """seen: the images this subject has already had, which the five are to stay away from. draft: a poem to rewrite, for
    the trials that gave one (D-0050)."""
    parts = [head(meter_id, rawi, subject, bayt_count)]
    if meter(meter_id)[1]:
        parts.append(meter(meter_id)[1])
    if draft is not None:
        parts.append(f"The draft, by a model that was not told the subject:\n{draft}")
    if seen:
        parts.append("This subject already has poems on the images below. Build none of the five on one of them or on a near "
                     "relative of one:\n" + "\n".join(f"- {x}" for x in seen))
    return "\n\n".join([*parts, f"Write {POEMS} poems of {bayt_count} bayts each."])


def parse(text: str) -> list[dict]:
    """[{"image", "likelihood", "lines": [[sadr, ajuz], ...]}] from an answer's text; ValueError when it is not one."""
    try:
        poems = json.loads(text)["poems"]
        return [{"image": str(p["image"]), "likelihood": p["likelihood"], "lines": [[str(b["sadr"]), str(b["ajuz"])] for b in p["bayts"]]}
                for p in poems[:POEMS]]
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        raise ValueError(f"not an answer with poems ({type(e).__name__})") from None


def cost(usage: dict, model: dict) -> float:
    return (usage["input_tokens"] * model["input_usd_per_mtok"] + usage["output_tokens"] * model["output_usd_per_mtok"]) / 1e6


class WriterError(Exception):
    """Why there are no poems. kind: key | credit | limit | network | refused | cut | answer | cap | service."""

    def __init__(self, kind: str, detail: str = ""):
        super().__init__(detail or kind)
        self.kind = kind


def error_kind(e: Exception) -> str:
    """The kind of an exception from the anthropic package, told by its status and its name: the package itself is not
    imported here."""
    status, name, text = getattr(e, "status_code", None), type(e).__name__, str(e).lower()
    if status in (401, 403):
        return "key"
    if status == 402 or "credit balance" in text or "billing" in text:
        return "credit"
    if status == 429:
        return "limit"
    if status is None and ("Connection" in name or "Timeout" in name):
        return "network"
    return "service"


class Writer:
    """client: anthropic.Anthropic, or anything with messages.create(). cfg: configs/external/claude.yaml."""

    name = "claude"

    def __init__(self, cfg: dict, client, model_key: str = "primary"):
        self.model, self.request = cfg["models"][model_key], cfg["request"]
        limits = cfg["variety_request"]
        self.max_tokens, self.retries, self.cap = limits["max_tokens"], cfg["request"]["schema_retries"], cfg["spend_cap_usd"]
        self.client, self.spent = client, 0.0

    def worst_case(self, user: str) -> float:
        """The most one request can cost: its text at about two characters a token, and every output token used."""
        chars = len(SYSTEM) + len(user) + len(json.dumps(SCHEMA))
        return cost({"input_tokens": chars // 2 + 1, "output_tokens": self.max_tokens}, self.model)

    def write(self, meter_id: str, rawi: str, subject: str, bayt_count: int, seen: list | tuple = ()) -> dict:
        """{"poems", "model", "usd", "seconds"}; WriterError when there are none."""
        user, t0, usd = request_text(meter_id, rawi, subject, bayt_count, seen), time.time(), 0.0
        for attempt in range(self.retries + 1):
            if self.spent + self.worst_case(user) > self.cap:
                raise WriterError("cap", f"${self.spent:.2f} of ${self.cap}")
            try:
                msg = self.client.messages.create(
                    model=self.model["id"], max_tokens=self.max_tokens, system=SYSTEM, messages=[{"role": "user", "content": user}],
                    output_config={"effort": self.request["effort"], "format": {"type": "json_schema", "schema": SCHEMA}})
            except Exception as e:  # noqa: BLE001 - the package has retried what can be retried
                # never the exception's own text: it can quote the request's headers
                raise WriterError(error_kind(e), f"{type(e).__name__} {getattr(e, 'status_code', None) or ''}".strip()) from None
            usage = {"input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens}
            usd += cost(usage, self.model)
            self.spent += cost(usage, self.model)
            if msg.stop_reason == "schema_enforcement_failed" and attempt < self.retries:
                continue                                                              # asked once more, as in the trials
            if msg.stop_reason in ("refusal", "max_tokens"):
                raise WriterError("refused" if msg.stop_reason == "refusal" else "cut", msg.stop_reason)
            text = "".join(getattr(b, "text", "") for b in msg.content if getattr(b, "type", "") == "text")
            try:
                poems = parse(text) if msg.stop_reason == "end_turn" else []
            except ValueError as e:
                raise WriterError("answer", str(e)) from None
            if not poems:
                raise WriterError("answer", f"no poems ({msg.stop_reason})")
            return {"poems": poems, "model": msg.model, "usd": round(usd, 4), "seconds": round(time.time() - t0, 1)}
        raise WriterError("answer", "the answer missed its form twice")


class Saved:
    """The poems of earlier runs in place of Claude (the studio's --demo): each request gets the next saved answer on its
    subject, and after the last one the first again. rows: [{"request": {...}, "poems": [{"image", "likelihood", "lines"}]}]"""

    name = "saved"

    def __init__(self, rows: list, model: str):
        self.by_subject, self.model, self.spent, self.cap, self._next = OrderedDict(), model, 0.0, 0.0, {}
        for r in rows:
            self.by_subject.setdefault(r["request"]["subject"], (r["request"], []))[1].append(r["poems"])

    def requests(self) -> list:
        return [{k: q[k] for k in ("subject", "meter_id", "rawi", "bayt_count")} for q, _ in self.by_subject.values()]

    def write(self, meter_id: str, rawi: str, subject: str, bayt_count: int, seen: list | tuple = ()) -> dict:
        q, answers = self.by_subject.get(subject, (None, []))
        if not answers or (q["meter_id"], q["rawi"], q["bayt_count"]) != (meter_id, rawi, bayt_count):
            raise WriterError("answer", "no saved poems for this request")
        n = self._next.get(subject, 0)
        self._next[subject] = n + 1
        return {"poems": answers[n % len(answers)], "model": self.model, "usd": 0.0, "seconds": 0.0}

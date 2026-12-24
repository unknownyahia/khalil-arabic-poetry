"""The poet, whatever model it is (D-0050 to D-0058): five unlike poems on a subject, in any classical meter, in one answer, each
with full tashkīl.

The system text, the schema and the request here are the ones tested with Claude Opus 5.6: tools/llm/claude_variety.py writes its
trials' requests from them, and the studio sends the same to every model. `Writer` asks one model through its door
(`doors.py`), prices each answer and stops before a request that could take the session past the cap. `Saved` gives the
answers of an earlier run, for a studio without a key.

Nothing here judges a poem: the model's marks go to the verifier, which reads them as written (D-0027).
"""
from __future__ import annotations

import copy
import json
import re
import time
from collections import OrderedDict

from .doors import WriterError

METERS = {"taweel": "الطويل", "kamil": "الكامل"}         # asked for by name alone, as their trials were (D-0050, D-0051)
# the other meters and short forms, all of whose trials with Claude Opus 5.6 held (D-0055): the meters in the handbooks' order, then the forms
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


def form(bayt_count: int) -> tuple:
    """(schema, example) for a model on the person's own computer. Such a model writes under a grammar made from the schema, so the schema
    can hold it to the number of poems and bayts, which small models lose count of; and it is shown what an answer looks like."""
    schema = copy.deepcopy(SCHEMA)
    poems = schema["properties"]["poems"]
    poems.update(minItems=POEMS, maxItems=POEMS)
    poems["items"]["properties"]["bayts"].update(minItems=bayt_count, maxItems=bayt_count)
    return schema, {"poems": [{"image": "…", "likelihood": 0.05, "bayts": [{"sadr": "…", "ajuz": "…", "feet": "…"}] * bayt_count}]}


def _foot(rules: dict, foot: str) -> str:
    """The name readers know: فعَلْ of «فعو (فعَلْ)». The study's file writes one foot the other way round."""
    arabic = rules["feet"][foot]["arabic"]
    return "فعولن" if foot == "faulun_h" else (re.search(r"\((.+)\)", arabic) or [None, arabic])[1]


def offered() -> dict:
    """{id: name} of the meters a model is asked for in the studio."""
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


def _object(text: str) -> dict:
    """The JSON object of an answer. A service that was not held to the schema may put a thought before it, or a code fence round it."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
        return json.loads(text[text.index("{"):text.rindex("}") + 1])


def parse(text: str) -> list[dict]:
    """[{"image", "likelihood", "lines": [[sadr, ajuz], ...]}] from an answer's text, without a poem that is not whole; ValueError when there
    is none."""
    poems = []
    try:
        found = _object(text)["poems"][:POEMS]
    except (ValueError, KeyError, TypeError) as e:
        raise ValueError(f"not an answer with poems ({type(e).__name__})") from None
    for p in found:
        try:
            lines = [[str(b["sadr"]), str(b["ajuz"])] for b in p["bayts"]]
        except (KeyError, TypeError):
            continue
        if lines:
            poems.append({"image": str(p.get("image", "")), "likelihood": p.get("likelihood"), "lines": lines})
    if not poems:
        raise ValueError("no poem in the answer")
    return poems


class Writer:
    """One model behind its door. model: `models.Model`, its names, price and room; door: anything with ask(), `doors.py`; session: how
    much may be spent before the studio is started again, and how many requests where the price is not known."""

    kind = "model"

    def __init__(self, model, door, session: dict):
        self.model, self.door, self.cap, self.unpriced = model, door, session["spend_cap_usd"], session["requests_without_a_price"]
        self.id, self.spent, self.asked = model.id, 0.0, 0

    def about(self) -> dict:
        m = self.model
        return {"id": m.id, "kind": self.kind, "name": m.name, "service": m.service_name, "local": m.local, "measured": m.measured,
                "priced": m.price is not None or m.local}

    def room(self, bayt_count: int) -> int:
        """The most tokens an answer may take: what the service was given in the trials, or, on the person's own computer, what five
        poems of this length need, since a longer answer there is minutes and memory."""
        return self.model.max_tokens if not self.model.local else POEMS * (100 + 400 * bayt_count)

    def worst_case(self, user: str) -> float:
        """The most one request can cost: its text at about two characters a token, and every output token used."""
        chars = len(SYSTEM) + len(user) + len(json.dumps(SCHEMA))
        return self.model.cost(chars // 2 + 1, self.model.max_tokens)

    def before(self, user: str) -> None:
        """Stops a session that has spent, or asked, as much as it may."""
        if self.model.local:
            return
        if self.model.price is None:
            if self.asked >= self.unpriced or self.spent >= self.cap:
                raise WriterError("cap", f"{self.asked} requests to a model whose price is not known, ${self.spent:.2f} by its service's count")
        elif self.spent + self.worst_case(user) > self.cap:
            raise WriterError("cap", f"${self.spent:.2f} of ${self.cap}")

    def write(self, meter_id: str, rawi: str, subject: str, bayt_count: int, seen: list | tuple = ()) -> dict:
        """{"poems", "model", "usd", "tokens", "seconds"}; WriterError when there are none. usd is None where nobody has said the price."""
        user, t0, usd, tokens = request_text(meter_id, rawi, subject, bayt_count, seen), time.time(), 0.0, [0, 0]
        schema, example = form(bayt_count)
        if not self.model.local:
            schema = SCHEMA                                                           # the tested one
        for again in (True, False):
            self.before(user)
            self.asked += 1
            r = self.door.ask(self.model.model, SYSTEM, user, schema, example, self.room(bayt_count))
            price = r.usd if r.usd is not None else self.model.cost(r.tokens_in, r.tokens_out)
            usd = None if price is None or usd is None else usd + price
            self.spent += price or 0.0
            tokens = [tokens[0] + r.tokens_in, tokens[1] + r.tokens_out]
            if r.stop in ("refused", "cut"):
                raise WriterError(r.stop, r.said)
            poems, why = [], r.said
            if r.stop == "end":
                try:
                    poems = parse(r.text)
                except ValueError as e:
                    why = str(e)
            if poems:
                return {"poems": poems, "model": r.model or self.model.model, "usd": None if usd is None else round(usd, 4),
                        "tokens": tokens, "seconds": round(time.time() - t0, 1)}
            if not again:                                                             # asked once more, as in the trials
                raise WriterError("answer", f"no poems twice ({why})")


class Saved:
    """The poems of earlier runs in place of a model (the studio's --demo): each request gets the next saved answer on its
    subject, and after the last one the first again. rows: [{"request": {...}, "poems": [{"image", "likelihood", "lines"}]}]; model: the
    `models.Model` that wrote them."""

    kind = "saved"

    def __init__(self, rows: list, model):
        self.by_subject, self.model, self.id, self.spent, self._next = OrderedDict(), model, model.id, 0.0, {}
        for r in rows:
            self.by_subject.setdefault(r["request"]["subject"], (r["request"], []))[1].append(r["poems"])

    about = Writer.about

    def requests(self) -> list:
        return [{k: q[k] for k in ("subject", "meter_id", "rawi", "bayt_count")} for q, _ in self.by_subject.values()]

    def write(self, meter_id: str, rawi: str, subject: str, bayt_count: int, seen: list | tuple = ()) -> dict:
        q, answers = self.by_subject.get(subject, (None, []))
        if not answers or (q["meter_id"], q["rawi"], q["bayt_count"]) != (meter_id, rawi, bayt_count):
            raise WriterError("answer", "no saved poems for this request")
        n = self._next.get(subject, 0)
        self._next[subject] = n + 1
        return {"poems": answers[n % len(answers)], "model": self.model.id, "usd": 0.0, "tokens": [0, 0], "seconds": 0.0}

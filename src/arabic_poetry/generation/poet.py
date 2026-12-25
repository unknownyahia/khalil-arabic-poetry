"""The poet, whatever model it is (D-0050 to D-0060): five unlike poems on a subject, in any classical meter, in one answer, each
with full tashkīl.

The system text, the schema and the request here are the ones tested with Claude Opus 5.6: tools/llm/claude_variety.py writes its
trials' requests from them, and the studio sends the same to every model. A `Poet` is a name on the page with the models that its
service has. `Writer` asks one of them through its door (`doors.py`), prices each answer and stops before a request that could
take the `Session` past its cap. `Saved` gives the answers of an earlier run, for a studio without a key.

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


class Session:
    """What a studio may spend and ask before it is started again, over all its models together (P-0097). limits: the file's `session`."""

    def __init__(self, limits: dict):
        self.cap, self.unpriced = limits["spend_cap_usd"], limits["requests_without_a_price"]
        self.spent, self.asked = 0.0, 0                                               # US dollars, and requests to models without a price


class Writer:
    """One model behind its door. model: `models.Model`, its name, price and service; door: anything with ask(), `doors.py`."""

    def __init__(self, model, door, session: Session):
        self.model, self.door, self.session = model, door, session

    def room(self, bayt_count: int) -> int:
        """The most tokens an answer may take: what the service was given in the trials, or, on the person's own computer, what five
        poems of this length need, since a longer answer there is minutes and memory."""
        return self.model.service.max_tokens if not self.model.service.local else POEMS * (100 + 400 * bayt_count)

    def worst_case(self, user: str) -> float:
        """The most one request can cost: its text at about two characters a token, and every output token used."""
        chars = len(SYSTEM) + len(user) + len(json.dumps(SCHEMA))
        return self.model.cost(chars // 2 + 1, self.model.service.max_tokens)

    def before(self, user: str) -> None:
        """Stops a session that has spent, or asked, as much as it may."""
        s = self.session
        if self.model.service.local:
            return
        if self.model.price is None:
            if s.asked >= s.unpriced or s.spent >= s.cap:
                raise WriterError("cap", f"{s.asked} requests to models whose price is not known, ${s.spent:.2f} spent")
            s.asked += 1
        elif s.spent + self.worst_case(user) > s.cap:
            raise WriterError("cap", f"${s.spent:.2f} of ${s.cap}")

    def write(self, meter_id: str, rawi: str, subject: str, bayt_count: int, seen: list | tuple = ()) -> dict:
        """{"poems", "model", "usd", "session_usd", "tokens", "seconds"}; WriterError when there are none. usd is None where nobody has said the
        price."""
        user, t0, usd, tokens = request_text(meter_id, rawi, subject, bayt_count, seen), time.time(), 0.0, [0, 0]
        schema, example = form(bayt_count)
        if not self.model.service.local:
            schema = SCHEMA                                                           # the tested one
        for again in (True, False):
            self.before(user)
            r = self.door.ask(self.model.id, SYSTEM, user, schema, example, self.room(bayt_count))
            price = r.usd if r.usd is not None else self.model.cost(r.tokens_in, r.tokens_out)
            usd = None if price is None or usd is None else usd + price
            self.session.spent += price or 0.0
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
                return {"poems": poems, "model": r.model or self.model.id, "usd": None if usd is None else round(usd, 4),
                        "session_usd": round(self.session.spent, 4), "tokens": tokens, "seconds": round(time.time() - t0, 1)}
            if not again:                                                             # asked once more, as in the trials
                raise WriterError("answer", f"no poems twice ({why})")


class Poet:
    """A name on the studio's page and the models behind it (D-0060), each with a door of its own, since a door remembers what its model refused.
    door: what opens one; first: the id of the model asked unless the person picks another, None where a pick is needed; now: whether the
    models are the service's own list of today, or names the project knows because the list could not be had."""

    kind = "model"

    def __init__(self, id: str, name: str, models: list, door, session: Session, first: str | None = None, now: bool = True):
        self.id, self.name, self.models, self.door, self.session = id, name, {m.id: m for m in models}, door, session
        self.first, self.now, self.writers = first, now, {}

    def about(self) -> dict:
        s = next(iter(self.models.values())).service
        return {"id": self.id, "kind": self.kind, "name": self.name, "service": s.name, "local": s.local, "first": self.first, "now": self.now,
                "models": [m.about() for m in self.models.values()]}

    def pick(self, model: str | None):
        """The model a request names, or the first; None where it names none of these, or none where a pick is needed."""
        return self.models.get(model or self.first) if isinstance(model, (str, type(None))) else None

    def credit(self, m) -> dict:
        """Who wrote an answer, for the page and for what it keeps of it."""
        return {"id": self.id, "kind": self.kind, "model": m.id, "service": m.service.name, "local": m.service.local, **{k: v for k, v in m.about().items() if k != "id"}}

    def write(self, m, **request) -> dict:
        if m.id not in self.writers:
            self.writers[m.id] = Writer(m, self.door(m), self.session)
        return self.writers[m.id].write(**request)


class Saved(Poet):
    """The poems of earlier runs in place of a model (the studio's --demo): each request gets the next saved answer on its
    subject, and after the last one the first again. rows: [{"request": {...}, "poems": [{"image", "likelihood", "lines"}]}]; model: the
    `models.Model` that wrote them."""

    kind = "saved"

    def __init__(self, rows: list, model):
        super().__init__(model.id, model.name, [model], None, None, model.id)
        self.by_subject, self._next = OrderedDict(), {}
        for r in rows:
            self.by_subject.setdefault(r["request"]["subject"], (r["request"], []))[1].append(r["poems"])

    def requests(self) -> list:
        return [{k: q[k] for k in ("subject", "meter_id", "rawi", "bayt_count")} for q, _ in self.by_subject.values()]

    def write(self, m, meter_id: str, rawi: str, subject: str, bayt_count: int, seen: list | tuple = ()) -> dict:
        q, answers = self.by_subject.get(subject, (None, []))
        if not answers or (q["meter_id"], q["rawi"], q["bayt_count"]) != (meter_id, rawi, bayt_count):
            raise WriterError("answer", "no saved poems for this request")
        n = self._next.get(subject, 0)
        self._next[subject] = n + 1
        return {"poems": answers[n % len(answers)], "model": m.id, "usd": 0.0, "session_usd": 0.0, "tokens": [0, 0], "seconds": 0.0}

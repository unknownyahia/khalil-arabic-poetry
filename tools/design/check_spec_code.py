"""Execute the Python snippets printed in 02-generation-and-selection.md against the fixtures."""
import json, re, sys, unicodedata
from types import SimpleNamespace as NS
from collections import namedtuple
from _paths import DESIGN
D = str(DESIGN) + "/"
md = open(D + "02-generation-and-selection.md", encoding="utf-8").read()
blocks = re.findall(r"```python\n(.*?)```", md, re.S)
def block_with(s): return next(b for b in blocks if s in b)

# helpers the snippets assume
def complete_lines(text):
    out, i, start, n = [], 0, 0, len(text)
    while i < n:
        c = text[i]
        if c == "\n": out.append((start, i, i + 1)); i += 1; start = i; continue
        if c == "\r" and i + 1 < n and text[i + 1] == "\n": out.append((start, i, i + 2)); i += 2; start = i; continue
        i += 1
    return out, start
Stop = namedtuple("Stop", "stop payload_start payload_end boundary_end leading_blank_lines")
ParseResult = namedtuple("ParseResult", "structure_ok actual_bayt_count well_formed_lines length_ok reasons malformed_lines")
def has_arabic_letter(s): return any(0x0621 <= ord(c) <= 0x063A or 0x0641 <= ord(c) <= 0x064A or 0x0671 <= ord(c) <= 0x06D3 for c in s)
class Outcome:
    def __init__(self, outcome, slot=None): self.outcome, self.slot = outcome, slot
g = dict(complete_lines=complete_lines, Stop=Stop, ParseResult=ParseResult, has_arabic_letter=has_arabic_letter,
         unicodedata=unicodedata, Outcome=Outcome)
exec(block_with("def find_boundary"), g)
exec(block_with("def parse_payload"), g)
exec(block_with("def likelihood"), g)
fails = 0

# boundary
for c in json.load(open(D + "fixtures/boundary_cases.json", encoding="utf-8"))["cases"]:
    text, b = "", None
    for ch in c["chunks"]:
        text += ch
        b = g["find_boundary"](text, c["requested_lines"], None)
        if b: break
    if not b:
        if c["terminal_input"] == "none": got = {"stop": None}
        else: b = g["find_boundary"](text, c["requested_lines"], c["terminal_input"])
    if b:
        ps, pe = b.payload_start, b.payload_end
        payload = "" if ps is None else text[ps:pe]
        enc = lambda k: None if k is None else len(text[:k].encode())
        got = {"stop": b.stop, "payload": payload, "payload_nonempty": bool(payload),
               "leading_blank_lines": b.leading_blank_lines, "suffix": text[b.boundary_end:],
               "payload_start_byte": enc(ps), "payload_end_byte": enc(pe),
               "delivery_eligible": b.stop in ("eos", "line_guard", "blank_line") and bool(payload)}
    exp = c["expected"]
    bad = {k: (got.get(k), v) for k, v in exp.items() if k in got and got.get(k) != v}
    if bad or (exp.get("stop") is None) != (got.get("stop") is None): fails += 1; print("BOUNDARY", c["id"], bad)

# parser
for c in json.load(open(D + "fixtures/parser_cases.json", encoding="utf-8"))["cases"]:
    r = g["parse_payload"](c["payload"], c["requested"])._asdict()
    bad = {k: (r[k], v) for k, v in c["expected"].items() if r[k] != v}
    if bad: fails += 1; print("PARSER", c["id"], bad)

# selectors
def slot_ns(s):
    p = s.get("parse") or {}
    return NS(slot=s["index"], status=s["stop"], tokens=s.get("content_tokens", 0),
              payload_nonempty=s.get("payload_nonempty", True),
              parse=NS(structure_ok=p.get("structure_ok", False), length_ok=p.get("length_ok", False)),
              mean_logprob=(s["logp_sum"] / s["content_tokens"]) if s.get("content_tokens") else None,
              check={k: s.get(k) for k in ("meter", "rawi", "copy")}, subject_score=s.get("subject_score", 0.0))
arms = {"likelihood": lambda P: g["likelihood"](P), "likelihood_permissive": lambda P: g["likelihood"](P, permissive=True),
        "verified": lambda P: g["verified"](P), "ablation_format_only": lambda P: g["verified"](P, gates=("copy",)),
        "ablation_no_meter": lambda P: g["verified"](P, gates=("rawi", "copy")), "ablation_no_rawi": lambda P: g["verified"](P, gates=("meter", "copy"))}
sel = json.load(open(D + "fixtures/selection_cases.json", encoding="utf-8"))
n_sel = 0
for c in sel["cases"]:
    P = [slot_ns(s) for s in c["slots"]]
    for arm, exp in c["expected"].items():
        if arm not in arms: continue
        o = arms[arm](P); n_sel += 1
        got = {"selected_slot": o.slot, "served": o.outcome == "served", "outcome": o.outcome}
        if got != {k: exp[k] for k in got}: fails += 1; print("SELECT", c["pool"], arm, got, exp)
print("boundary/parser/selection checked; selector comparisons:", n_sel, "failures:", fails)
sys.exit(1 if fails else 0)

"""Write poems with QCRI's Fanar-2-Diwan, with the request's tags forced (D-0037).

The model writes each line as `first half[meter][era][topic][poet]second half[rawī]` and a line break, and every tag
is one token. A Writer holds one poem's tokens and key-value cache and samples one token at a time with the model
card's settings: top-p, a repetition penalty and no repeated n-grams. write_poem() samples each half until the model
chooses a tag, a line break or the end of text, drops that token, and forces the request's own tags in its place.

Needs torch and transformers: 4.51.3 for the model's remote code, any recent version for a stand-in model in tests.
"""
from __future__ import annotations

import copy
import re
import time
from collections import Counter
from dataclasses import dataclass, fields

import torch
from transformers import LogitsProcessorList, NoRepeatNGramLogitsProcessor, TemperatureLogitsWarper, TopPLogitsWarper

KINDS = ("meter", "era", "topic", "poet")


@dataclass(frozen=True)
class Settings:
    top_p: float = 0.92
    temperature: float = 1.0             # below 1 sharpens the distribution before top-p; 1.0 adds no step (D-0038)
    repetition_penalty: float = 3.0
    no_repeat_ngram_size: int = 6
    max_half_tokens: int = 40
    start: str = "eos"                   # before the first line: "eos" (the end-of-text token) or "newline"
    penalize_structure: bool = True      # the card's penalty also lowers the tags and line breaks every line repeats
    first_rawi_tries: int = 1            # second halves sampled for the first bayt until one ends on the rawī

    @classmethod
    def from_dict(cls, d: dict) -> "Settings":
        return cls(**{f.name: d[f.name] for f in fields(cls) if f.name in d})


@dataclass(frozen=True)
class Structure:
    """The tokenizer's structural tokens: the bracketed tags, the line break and the end of text."""
    tags: dict[str, int]
    newline: tuple[int, ...]
    eos: int

    @classmethod
    def of(cls, tok) -> "Structure":
        tags = {t: i for t, i in tok.get_added_vocab().items() if t.startswith("[") and t.endswith("]")}
        return cls(tags, tuple(tok("\n", add_special_tokens=False)["input_ids"]), tok.eos_token_id)

    @property
    def tag_ids(self) -> frozenset[int]:
        return frozenset(self.tags.values())

    @property
    def stop(self) -> frozenset[int]:
        return self.tag_ids | set(self.newline) | {self.eos}

    def id(self, tag: str) -> int:
        if tag not in self.tags:
            raise KeyError(f"{tag} is not one of the model's tags")
        return self.tags[tag]

    def kind(self, token: int) -> str:
        return "limit" if token is None else "tag" if token in self.tag_ids else "line" if token in self.newline else "end"


class RepetitionPenalty:
    """The card's repetition penalty (transformers' rule: a seen token's logit is divided by the penalty when positive
    and multiplied by it when negative), sparing the given tokens."""

    def __init__(self, penalty: float, spare=()):
        self.penalty = penalty
        self.spare = torch.tensor(sorted(spare), dtype=torch.long)

    def __call__(self, input_ids: torch.LongTensor, scores: torch.FloatTensor) -> torch.FloatTensor:
        ids = input_ids
        if self.spare.numel():
            ids = input_ids[:, ~torch.isin(input_ids[0], self.spare.to(input_ids.device))]
        if ids.shape[1] == 0:
            return scores
        seen = torch.gather(scores, 1, ids)
        seen = torch.where(seen < 0, seen * self.penalty, seen / self.penalty)
        return scores.scatter(1, ids, seen)


class Writer:
    """One poem's tokens and key-value cache. feed() adds tokens; next_token() samples one without adding it."""

    def __init__(self, model, structure: Structure, settings: Settings, ids, device="cpu"):
        self.model, self.structure, self.settings, self.device = model, structure, settings, device
        steps = []
        if settings.repetition_penalty != 1.0:
            steps.append(RepetitionPenalty(settings.repetition_penalty,
                                           () if settings.penalize_structure else structure.stop))
        if settings.no_repeat_ngram_size:
            steps.append(NoRepeatNGramLogitsProcessor(settings.no_repeat_ngram_size))
        if settings.temperature != 1.0:
            steps.append(TemperatureLogitsWarper(settings.temperature))     # as generate() orders them: before top-p
        steps.append(TopPLogitsWarper(settings.top_p))
        self.process = LogitsProcessorList(steps)
        self.ids, self.past, self.logits = [], None, None
        self.logprob, self.sampled = 0.0, 0         # the model's own log-probability of the tokens write() sampled
        self.feed(ids)

    @torch.no_grad()
    def feed(self, new) -> None:
        new = list(new)
        out = self.model(input_ids=torch.tensor([new], device=self.device), past_key_values=self.past, use_cache=True)
        self.past, self.logits = out.past_key_values, out.logits[0, -1].float()
        self.ids += new

    @torch.no_grad()
    def next_token(self) -> int:
        scores = self.process(torch.tensor([self.ids], device=self.device), self.logits[None].clone())
        return int(torch.multinomial(torch.softmax(scores, -1)[0], 1))

    def fork(self) -> "Writer":
        """An independent copy of this poem so far, to try a continuation without losing the current state."""
        twin = copy.copy(self)
        twin.ids, twin.past, twin.logits = list(self.ids), copy.deepcopy(self.past), self.logits.clone()
        return twin

    def write(self, limit: int) -> tuple[list[int], int | None]:
        """Sample until the model chooses a structural token, which is returned and not added (None at the limit)."""
        new = []
        while len(new) < limit:
            token = self.next_token()
            if token in self.structure.stop:
                return new, token
            self.logprob += float(torch.log_softmax(self.logits, -1)[token])
            self.sampled += 1
            self.feed([token])
            new.append(token)
        return new, None


def _sha256(path) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def load_pinned(cfg: dict, device="cpu", cache_dir=None):
    """The model, its tokenizer and a report, from configs/external/fanar-2-diwan.yaml: downloaded at the pinned
    revision, every pinned file checked by digest before anything loads it, and the remote code transformers
    fetched checked against the reviewed copy (D-0037). Needs transformers 4.51.3 and huggingface_hub 0.30."""
    import os
    from huggingface_hub import snapshot_download
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer
    from transformers.dynamic_module_utils import HF_MODULES_CACHE
    m, rc = cfg["model"], cfg["remote_code"]
    local = snapshot_download(m["hf_repo"], revision=m["revision"], cache_dir=cache_dir,
                              allow_patterns=[f["path"] for f in m["files"]] + m["unhashed"])
    for f in m["files"]:
        got = _sha256(os.path.join(local, f["path"]))
        if got != f["sha256"]:
            raise RuntimeError(f"{f['path']}: sha256 {got}, pinned {f['sha256']}")
    config = AutoConfig.from_pretrained(local, trust_remote_code=True, code_revision=rc["revision"])
    model = AutoModelForCausalLM.from_pretrained(local, config=config, trust_remote_code=True, code_revision=rc["revision"],
                                                 torch_dtype=getattr(torch, cfg["runtime"]["dtype"]),
                                                 low_cpu_mem_usage=True).eval()
    tok = AutoTokenizer.from_pretrained(local)
    names, found = {f["path"] for f in rc["files"]}, {}
    for root, _, files in os.walk(HF_MODULES_CACHE):
        for name in files:
            if name in names:
                found.setdefault(name, set()).add(_sha256(os.path.join(root, name)))
    for f in rc["files"]:
        if found.get(f["path"]) != {f["sha256"]}:
            raise RuntimeError(f"remote code {f['path']}: {found.get(f['path'])}, pinned {f['sha256']}")
    report = {"revision": m["revision"], "remote_code_revision": rc["revision"], "digests_checked": True,
              "unhashed": {n: _sha256(os.path.join(local, n)) for n in m["unhashed"]},
              "parameters": sum(p.numel() for p in model.parameters()), "dtype": cfg["runtime"]["dtype"],
              "class": type(model).__name__, "tokenizer": type(tok).__name__}
    return model.to(device), tok, report


def write_poem(model, tok, structure: Structure, settings: Settings, head: list[int], rawi: int, bayt_count: int,
               seed: int, device="cpu", choose=None, bayt_tries: int = 1, prime: list | None = None) -> dict:
    """head: the tag ids forced after each first half, in the model's order; rawi: the rawī tag id.

    choose(i, pair, logprob, before) -> {"key": sortable, "done": bool, ...}: with bayt_tries > 1, each bayt is written
    up to bayt_tries times from the same point, and the attempt with the highest key is kept; "done" stops early
    (D-0041). logprob is the model's mean log-probability of the bayt's sampled tokens; before is the bayts kept so far.
    Without choose, nothing changes: the same seed gives the same poem as before.

    prime: (ṣadr, ʿajuz) pairs of real verse fed first, each with the same tags as the bayts that follow, as Shaer
    prompted Fanar-2-Diwan with a poem's first bayt; they are context only, never part of the poem written."""
    torch.manual_seed(seed)
    start = [structure.eos] if settings.start == "eos" else list(structure.newline)
    t0 = time.time()
    w = Writer(model, structure, settings, start, device)
    for s, a in prime or []:
        for ids in (tok.encode(s, add_special_tokens=False), head, tok.encode(a, add_special_tokens=False),
                    [rawi, *structure.newline]):
            w.feed(ids)
    primed = len(w.ids)
    letter = rawi_letter(structure, rawi)
    lines, stops, tries, attempts = [], [], [], []
    for i in range(bayt_count):
        here = w.fork() if choose is not None and bayt_tries > 1 else None
        best, seen = None, []
        for attempt in range(bayt_tries if here is not None else 1):
            if here is not None:
                w = here.fork()
            lp0, n0 = w.logprob, w.sampled
            w, pair, kinds, first = _write_bayt(w, tok, structure, settings, head, rawi, letter, i == 0)
            if here is None:
                best = (None, w, pair, kinds, first, 0)
                break
            verdict = choose(i, pair, (w.logprob - lp0) / max(1, w.sampled - n0), list(lines))
            seen.append({"pair": pair, **{k: v for k, v in verdict.items() if k != "key"}})
            if best is None or verdict["key"] > best[0]:
                best = (verdict["key"], w, pair, kinds, first, attempt)
            if verdict.get("done"):
                break
        _, w, pair, kinds, first, chosen = best
        if first is not None:
            tries.append(first)
        if here is not None:
            attempts.append({"tries": len(seen), "chosen": chosen + 1, "attempts": seen})
        lines.append(pair)
        stops.append(kinds)
    out = {"lines": lines, "stops": stops, "raw": tok.decode(w.ids[primed:], skip_special_tokens=False),
           "tokens": len(w.ids) - primed, "seconds": round(time.time() - t0, 2)}
    if prime:
        out["prime"] = [list(pair) for pair in prime]
    if tries:
        out["first_rawi_tries"] = tries[0]
    if attempts:
        out["bayt_attempts"] = attempts
    return out


def _write_bayt(w: "Writer", tok, structure: Structure, settings: Settings, head, rawi, letter, first_bayt: bool):
    """One bayt from w's state: the first half, the forced tags, the second half (resampled up to first_rawi_tries
    times in the first bayt until it can end on the rawī), the rawī tag and a line break."""
    pair, kinds, tries = [], [], None
    for half, forced in enumerate((head, [rawi, *structure.newline])):
        n = settings.first_rawi_tries if (first_bayt and half == 1) else 1
        base = w.fork() if n > 1 else None
        for attempt in range(n):
            if base is not None:
                w = base.fork()
            new, stop = w.write(settings.max_half_tokens)
            text = tok.decode(new, skip_special_tokens=True).strip()
            if base is None or letter in rawi_candidates(text):
                break
        if base is not None:
            tries = attempt + 1
        pair.append(text)
        kinds.append(structure.kind(stop))
        w.feed(forced)
    return w, pair, kinds, tries


def rawi_letter(structure: Structure, tag_id: int) -> str:
    return next(t for t, i in structure.tags.items() if i == tag_id)[1:-1]


WASL = "اوي"


def rawi_candidates(half: str) -> set[str]:
    """Letters that could be the rawī of a bare second half: its last letter, or the one before a final alif, wāw or
    yāʾ of prolongation, or before a final hāʾ or hāʾ-alif. A cheap filter while writing; the verifier decides."""
    words = re.sub(r"[\u064B-\u0652\u0670\u0640]", "", half).split()
    if not words:
        return set()
    w = words[-1]
    out = {w[-1]}
    if len(w) > 1 and w[-1] in WASL:
        out.add(w[-2])
    if w.endswith("ها") and len(w) > 2:
        out.add(w[-3])
    elif w.endswith("ه") and len(w) > 1:
        out.add(w[-2])
    return {"ء" if c in "أإؤئءآ" else c for c in out}


def continue_freely(model, structure: Structure, settings: Settings, ids, limit: int, seed: int, device="cpu") -> list[int]:
    """The model's own continuation of ids, nothing forced, up to limit tokens or the end of text."""
    torch.manual_seed(seed)
    w = Writer(model, structure, settings, ids, device)
    new = []
    for _ in range(limit):
        token = w.next_token()
        new.append(token)
        if token == structure.eos:
            break
        w.feed([token])
    return new


def tag_kind(tag: str, vocabulary: dict) -> str | None:
    """meter, era, topic or poet from the tag's name, by the model's own lists; None for any other tag."""
    name = tag[1:-1]
    if name.startswith("poet_"):
        return "poet"
    if name in vocabulary["eras"]:
        return "era"
    if name in vocabulary["topics"]:
        return "topic"
    if any(m in name for m in vocabulary["meters"]):
        return "meter"
    return None


def tag_orders(ids, structure: Structure, vocabulary: dict) -> Counter:
    """For each run of four tags that are one meter, era, topic and poet, the order the kinds come in."""
    names = {i: t for t, i in structure.tags.items()}
    orders, run = Counter(), []
    for token in [*ids, None]:
        if token is not None and token in names:
            run.append(tag_kind(names[token], vocabulary))
            continue
        if len(run) == 4 and sorted(k or "" for k in run) == sorted(KINDS):
            orders[",".join(run)] += 1
        run = []
    return orders

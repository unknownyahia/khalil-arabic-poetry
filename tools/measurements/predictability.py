"""How predictable the poems are next to real verse, and how much two poems for one request repeat each other.

Nobakhtian et al. (December 2026, arXiv 2612.26638) found that generated classical Persian verse reaches the meter
and still differs from the poets' in one thing: its wording is far more predictable to a language model, and
readers rate freshness as its weakest quality. This measures the same on Khalīl's poems, as a baseline for any change
meant to make them fresher. It is a distance from real verse, not a score to maximize.

Every bayt is scored alone, without marks, its two halves joined by a space: the bits a base language model needs per
letter. Two scorers that wrote none of the poems are used (Qwen3-0.6B-Base and BLOOM-560m, pinned), since the paper's
finding had to hold under more than one. Real verse is the Wikisource set's ṭawīl and kāmil poems, the neoclassical
poets (al-Bārūdī, Shawqī, Ḥāfiẓ) apart from the older ones, whose vocabulary is itself rarer to a model of modern text.

Sameness: halves and opening words that Claude's two poems for one request share, and Fanar's two; and the share of
distinct word pairs in the 24 bayts of eight poems on eight subjects (one draw, the mean of the two), against 500
draws of 24 bayts from eight real poems. The two draws are not pooled, since real poems do not come in twos on one
subject.

    python tools/measurements/predictability.py <rewrite.json> <bayts.jsonl> <labels.json> <out.json> [--variety=<variety.json>]

--variety adds the passing poems of claude_variety.py's report (D-0050) as a group of their own, for the bits per
letter only. The output holds numbers only: no Wikisource text.
"""
from __future__ import annotations

import json
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from arabic_poetry.generation.copies import key, near  # noqa: E402
from arabic_poetry.verification.readings import strip_marks  # noqa: E402

SCORERS = {"Qwen/Qwen3-0.6B-Base": "da87bfb608c14b7cf20ba1ce41287e8de496c0cd",
           "bigscience/bloom-560m": "ac2ae5fab2ce3f9f40dc79b5ca9f637430d24971"}
NEOCLASSICAL = ("محمود سامي البارودي", "أحمد شوقي", "حافظ إبراهيم")
PER_POEM, SEED = 12, 2026                       # at most this many bayts of one real poem, so no poem dominates
POEMS, EACH = 8, 3                              # a real pool of word pairs: as many poems and bayts as one draw holds
SCORED = 240                                    # real bayts of each kind that the models score, drawn at random


def bare(half: str) -> str:
    return " ".join(strip_marks(half).replace("ٱ", "ا").split())


UNLIKE = "claude, five unlike"


def groups(rewrite: dict, real: list, labels: dict, variety: dict | None = None) -> dict:
    """{group: [(poem id, meter, bayt text)]}"""
    out = {"claude": [], "fanar": [], "real, neoclassical": [], "real, older": []}
    for r in rewrite["rows"]:
        for name, pairs in (("claude", [b["pair"] for b in r["bayts"]]), ("fanar", r["draft"])):
            out[name] += [(r["id"], r["request"]["meter_id"], " ".join(bare(h) for h in p)) for p in pairs]
    if variety is not None:
        out[UNLIKE] = [(f"{r['id']}#{x['poem']}", r["request"]["meter_id"], " ".join(bare(h) for h in b))
                       for r in variety["rows"] for x in r["poems"] if x["passes"] for b in x["lines"]]
    rng = random.Random(SEED)
    for p in real:
        meter = labels.get(str(p["pageid"]))
        if meter not in ("taweel", "kamil"):
            continue
        bayts = [b for b in p["bayts"] if all(b)]
        name = "real, neoclassical" if p["poet"] in NEOCLASSICAL else "real, older"
        out[name] += [(p["pageid"], meter, " ".join(bare(h) for h in b))
                      for b in rng.sample(bayts, min(PER_POEM, len(bayts)))]
    return out


def bits_per_letter(texts: list, name: str, revision: str) -> list:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(name, revision=revision)
    model = AutoModelForCausalLM.from_pretrained(name, revision=revision, torch_dtype=torch.float32).eval()
    start = tok.bos_token_id if tok.bos_token_id is not None else tok.eos_token_id
    out = []
    with torch.inference_mode():
        for n, t in enumerate(texts):
            if n % 100 == 0:
                print(f"{name}: {n} of {len(texts)} bayts", file=sys.stderr, flush=True)
            ids = torch.tensor([[start] + tok(t, add_special_tokens=False)["input_ids"]])
            logp = torch.log_softmax(model(ids).logits[0, :-1], -1)
            nats = -logp.gather(1, ids[0, 1:, None]).sum().item()
            out.append(nats / 0.6931471805599453 / len(t.replace(" ", "")))
    return out


def summary(values: list) -> dict:
    q = statistics.quantiles(values, n=4)
    return {"bayts": len(values), "median": round(statistics.median(values), 3), "quartiles": [round(q[0], 3), round(q[2], 3)]}


def gap(a: list, b: list, rng: random.Random) -> dict:
    """The difference of the medians of a and b, each [(poem, score)], with a 95% interval from 2,000 resamples of
    whole poems: bayts of one poem are not independent."""
    by = [{}, {}]
    for d, xs in zip(by, (a, b)):
        for i, v in xs:
            d.setdefault(i, []).append(v)
    med = lambda d, ids: statistics.median(v for i in ids for v in d[i])
    diffs = sorted(med(by[0], rng.choices(list(by[0]), k=len(by[0]))) - med(by[1], rng.choices(list(by[1]), k=len(by[1])))
                   for _ in range(2000))
    return {"median difference": round(med(by[0], by[0]) - med(by[1], by[1]), 3),
            "95% interval": [round(diffs[49], 3), round(diffs[1949], 3)]}


def distinct_pairs(bayts: list) -> float:
    pairs = [p for b in bayts for w in [b.split()] for p in zip(w, w[1:])]
    return len(set(pairs)) / len(pairs)


def sameness(rewrite: dict) -> dict:
    """Halves (folded, within two letters) and opening words that the two poems for one request share."""
    rows, out = {r["id"]: r for r in rewrite["rows"]}, {}
    for name, lines in (("claude", lambda r: [b["pair"] for b in r["bayts"]]), ("fanar", lambda r: r["draft"])):
        halves = openings = pairs = 0
        for req in sorted({i.split(".")[0] for i in rows}):
            a, b = lines(rows[f"{req}.0"]), lines(rows[f"{req}.1"])
            pairs += 1
            halves += sum(any(near(key(x), key(y)) for q in b for y in q) for p in a for x in p)
            openings += bare(a[0][0]).split()[0] == bare(b[0][0]).split()[0]
        out[name] = {"pairs of poems": pairs, "halves repeated": halves, "same opening word": openings}
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    variety = next((Path(a.split("=", 1)[1]) for a in argv if a.startswith("--variety=")), None)
    argv = [a for a in argv if not a.startswith("--")]
    rewrite = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    real = [json.loads(x) for x in Path(argv[1]).read_text(encoding="utf-8").splitlines() if x.strip()]
    labels = json.loads(Path(argv[2]).read_text(encoding="utf-8"))["labels by poem"]
    g = groups(rewrite, real, labels, json.loads(variety.read_text(encoding="utf-8")) if variety else None)
    written = [n for n in g if not n.startswith("real")]
    rng = random.Random(SEED)
    flat = [(name, *x) for name, xs in g.items() for x in (rng.sample(xs, SCORED) if len(xs) > SCORED else xs)]
    out = {"rewrite": Path(argv[0]).name, **({"variety": variety.name} if variety else {}), "real verse": "Wikisource ṭawīl and kāmil poems, labels of 23 December 2026",
           "poems scored": {n: len({i for m, i, _, _ in flat if m == n}) for n in g}, "bits per letter": {}}
    for name, revision in SCORERS.items():
        scores = bits_per_letter([t for *_, t in flat], name, revision)
        table = {n: [s for (m, *_), s in zip(flat, scores) if m == n] for n in g}
        real_median = statistics.median(table["real, neoclassical"])
        out["bits per letter"][name] = {
            "revision": revision, **{n: summary(v) for n, v in table.items()},
            "by meter": {f"{n}, {m}": summary([s for (a, _, b, _), s in zip(flat, scores) if (a, b) == (n, m)])
                         for n in g for m in ("taweel", "kamil")},
            "bayts below the neoclassical median": {n: f"{sum(s < real_median for s in table[n])} of {len(table[n])}"
                                                    for n in written},
            "against real, neoclassical": {
                n: gap([(i, s) for (a, i, *_), s in zip(flat, scores) if a == n],
                       [(i, s) for (a, i, *_), s in zip(flat, scores) if a == "real, neoclassical"], random.Random(SEED))
                for n in written}}
        if variety:
            out["bits per letter"][name]["five unlike against today's rewrites"] = gap(
                *([(i, s) for (a, i, *_), s in zip(flat, scores) if a == n] for n in (UNLIKE, "claude")), random.Random(SEED))
    rng = random.Random(SEED)
    pools = {}
    for name in ("claude", "fanar"):
        pools[name] = round(statistics.mean(distinct_pairs([t for i, _, t in g[name] if i.endswith(f".{d}")])
                                            for d in (0, 1)), 4)
    for name in ("real, neoclassical", "real, older"):
        by_poem = {}
        for i, _, t in g[name]:
            by_poem.setdefault(i, []).append(t)
        usable = [v for v in by_poem.values() if len(v) >= EACH]
        draws = sorted(distinct_pairs([t for v in rng.sample(usable, POEMS) for t in rng.sample(v, EACH)])
                       for _ in range(500))
        pools[name] = {"mean": round(statistics.mean(draws), 4), "lowest of 500": round(draws[0], 4)}
    out["distinct word pairs in 24 bayts of 8 poems"] = pools
    out["two poems for one request"] = sameness(rewrite)
    out["opening words of Claude's 16 poems"] = dict(Counter(
        bare(r["bayts"][0]["pair"][0]).split()[0] for r in rewrite["rows"]).most_common())
    Path(argv[3]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

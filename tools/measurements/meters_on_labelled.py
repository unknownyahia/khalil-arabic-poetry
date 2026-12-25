"""Every meter of the verifier on verse whose meter a site's editors have named (D-0054). Counts only: no text is written.

The verse is MetRec's test set (Zaid/metrec on the Hugging Face hub, al-Shaibani et al.): single bayts from aldiwan.net, most
of them marked in part, with the meter their page gives, fourteen meters (no muḍāriʿ, no muqtaḍab). It states no licence, so
it stays out of the repository, and what is kept is counts. (The Ashaar dataset, from the same site, has poems and all
sixteen, but its text has lost the letters إ and آ, so nothing can be measured on it.)

For each meter a seeded sample of bayts. Each bayt is weighed as `verification/identify.py` weighs it: read once, as the
studio reads marked and bare words (CAMeL Tools and CATT under configs/verification/any-meter.yaml), and tried against every
meter's rules. A bayt "passes" a meter when some reading of it scans in the meter or in one of its short forms, which editors
file under the same name, and its meter is "named" by its plainest reading. The set often pairs the second half of one bayt
with the first half of the next, so a bayt that no meter fits is counted apart where each of its halves scans alone in the
meter its page names. Whether a bayt opened its poem is not known, so its ṣadr may end as an ʿajuz does (taṣrīʿ) only where the
two halves end alike.

Usage (the studio's environment, with CAMeL Tools' data and CATT's model):
    PYTHONPATH=src python tools/measurements/meters_on_labelled.py sample <test parquet> <sample.json> [--bayts=150] [--seed=54] [--not=<sample.json>]
    PYTHONPATH=src python tools/measurements/meters_on_labelled.py weigh <sample.json> <out.json> [--bare] [--without=camel,catt] [--shard=i/n] [--config=<yaml>]
    python tools/measurements/meters_on_labelled.py report <out.json> [<out.json> ...] [--json=<counts.json>]
`sample` needs pyarrow. It writes text, so its file belongs outside the repository.
"""
from __future__ import annotations

import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

# the dataset's class numbers, in its card's order, as the verifier names the meters
CLASSES = ["sari", "kamil", "mutaqarib", "mutadarik", "munsarih", "madid", "mujtathth", "ramal", "basit", "khafif", "taweel",
           "wafir", "hazaj", "rajaz"]


def option(argv, name, default):
    return next((type(default)(a.split("=", 1)[1]) for a in argv if a.startswith(f"--{name}=")), default)


def sample(parquet: str, out: str, argv) -> None:
    import pyarrow.parquet as pq
    found = {m: [] for m in CLASSES}
    for r in pq.read_table(parquet).to_pylist():
        halves = [h.strip() for h in r["text"].split("#")]
        if len(halves) == 2 and all(halves):
            found[CLASSES[r["label"]]].append(halves)
    used = option(argv, "not", "")                                          # the bayts of an earlier sample, which mistakes were found on
    if used:
        seen = {tuple(r["halves"]) for r in json.loads(Path(used).read_text(encoding="utf-8"))}
        found = {m: [b for b in bayts if tuple(b) not in seen] for m, bayts in found.items()}
    rng, rows, n = random.Random(option(argv, "seed", 54)), [], option(argv, "bayts", 150)
    for m, bayts in found.items():
        rows += [{"meter": m, "halves": h} for h in rng.sample(bayts, min(n, len(bayts)))]
        print(m, len(bayts), "bayts, taken", min(n, len(bayts)))
    Path(out).write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8", newline="\n")


def weigh(source: str, out: str, argv) -> None:
    import yaml

    from arabic_poetry.verification import camel, diacritizer as D, identify as I, readings as R
    cfg = yaml.safe_load((REPO / option(argv, "config", "configs/verification/any-meter.yaml")).read_text(encoding="utf-8"))
    dcfg = yaml.safe_load((REPO / cfg["diacritizer"]).read_text(encoding="utf-8"))
    without, bare = option(argv, "without", "").split(","), "--bare" in argv
    provider = R.MarksOnly() if "camel" in without else camel.CamelMLE(top=cfg["search"]["retrieval_bound"])
    if "catt" not in without:
        provider = D.WithDiacritizer(provider, D.CattEO(dcfg), dcfg["name"])
    profile = R.profile_from(cfg, provider.profile)
    i, n = map(int, option(argv, "shard", "0/1").split("/"))
    rows, t0 = [], time.time()
    for k, bayt in enumerate(json.loads(Path(source).read_text(encoding="utf-8"))):
        if k % n != i:
            continue
        halves = [R.strip_marks(h) if bare else h for h in bayt["halves"]]
        w = I.weigh(*halves, provider, profile)
        named = I.meter_of([w])                                                            # plainest first
        row = {"bayt": k, "meter": bayt["meter"], "entries": {e: round(nats, 1) for e, nats, _ in named},
               "crossing": bool(named) and w["entries"][named[0][0]].crossing, "unread": len(w["unread"])}
        if bayt["meter"] not in {I.base(e) for e in row["entries"]}:
            row["halves"] = [bayt["meter"] in {I.base(e) for e in I.half_fits(h, provider, profile)} for h in halves]
        if not named:
            near = I.nearest(*halves, provider, profile)                                   # but for a word in a half
            row["nearest"] = I.base(near.entry) if near else None
        rows.append(row)
    Path(out).write_text(json.dumps({"bare": bare, "provider": provider.profile, "source": Path(source).name, "seconds": round(time.time() - t0, 1), "rows": rows}) + "\n", encoding="utf-8", newline="\n")
    print(len(rows), "bayts", round(time.time() - t0, 1), "s")


COLUMNS = ("bayts", "named right", "passes, another is plainer", "only another", "none, its halves scan alone", "none", "not read")


def verdict(r: dict) -> str:
    from arabic_poetry.verification import identify as I
    bases = [I.base(e) for e in r["entries"]]                                              # plainest first
    if bases:
        return COLUMNS[1] if bases[0] == r["meter"] else COLUMNS[2] if r["meter"] in bases else COLUMNS[3]
    return COLUMNS[6] if r["unread"] else COLUMNS[4] if all(r["halves"]) else COLUMNS[5]


def summary(rows: list) -> dict:
    from arabic_poetry.verification import identify as I
    out = {}
    for m in dict.fromkeys(r["meter"] for r in rows):
        mine = [r for r in rows if r["meter"] == m]
        c = Counter(verdict(r) for r in mine)
        c["bayts"], c["with a word across the halves"] = len(mine), sum(r["crossing"] for r in mine)
        near = [r["nearest"] for r in mine if r.get("nearest")]
        c["fit none, nearest right"], c["fit none, nearest another"] = near.count(m), len(near) - near.count(m)
        wrong = Counter(I.base(next(iter(r["entries"]))) for r in mine if verdict(r) in COLUMNS[2:4])
        out[m] = {**{k: c[k] for k in (*COLUMNS, "with a word across the halves", "fit none, nearest right", "fit none, nearest another")},
                  "named instead": dict(sorted(wrong.items(), key=lambda x: (-x[1], x[0])))}
    return out


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    pos = [a for a in argv if not a.startswith("--")]
    if pos[0] == "sample":
        return sample(pos[1], pos[2], argv)
    if pos[0] == "weigh":
        return weigh(pos[1], pos[2], argv)
    runs = [json.loads(Path(p).read_text(encoding="utf-8")) for p in pos[1:]]
    if len({(r["bare"], r["provider"]) for r in runs}) != 1:
        raise SystemExit("refused: marked and bare text, and different readers, are reported apart")
    out, total = summary([r for run in runs for r in run["rows"]]), Counter()
    for m, d in out.items():
        total.update({k: v for k, v in d.items() if isinstance(v, int)})
        print(f"{m:10}", ", ".join(f"{k} {d[k]}" for k in COLUMNS), "|", d["named instead"])
    named = total["named right"] + total["passes, another is plainer"] + total["only another"]
    print("all", dict(total), f"| of the {named} with a reading, {total['named right'] / named:.1%} named right")
    kept = option(argv, "json", "")
    if kept:
        Path(kept).write_text(json.dumps({"bare": runs[0]["bare"], "provider": runs[0]["provider"], "all": dict(total), "meters": out}, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

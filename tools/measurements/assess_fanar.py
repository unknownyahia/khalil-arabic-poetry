"""Assess the Fanar-2-Diwan poems (D-0037). For every bayt: the requested meter under the lenient rule of D-0036
(existential, mark-led expansion of up to two letters, paths 256, window 8); the requested rawī under the verifier's
rules; whether the first half ends in a bare article, a word split across the halves (the verifier flags a split only
when it is marked); and whether either half repeats a half of the local Shawqi files exactly, marks and spaces aside
(the model was trained on AlDiwan, and the poems carry Shawqi's tag). Also counts halves cut at the token limit and
poems whose first word has a reading (a real word, not a word piece). Prints counts, and with --poems each poem's
text and results. Generated text only: no corpus text is printed.

Usage (an environment with camel_tools and its calima-msa-r13 data):
    PYTHONPATH=src python tools/measurements/assess_fanar.py <fanar_poems.jsonl> [Shawqi corpus dir] [--poems] > out.json

With --profile=<verifier yaml>, every bayt is checked as the studio checks it: `verifier.verify` under that profile,
for the meter and the rawī. --catt adds CATT's reading of each word (`diacritizer.WithDiacritizer`, D-0040), with
the files from `configs/external/catt-eo.yaml`; --catt-alternatives=N gives up to N of its readings for each half
(`CattEO.alternatives`), as `verify_wikisource.py` does. Without --profile the output is the committed assessment's.
"""
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
POEMS_ONLY = "--poems" in sys.argv[1:]
PROFILE_YAML = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--profile=")), None)
USE_CATT = "--catt" in sys.argv[1:]
CATT_K = next((int(a.split("=", 1)[1]) for a in sys.argv[1:] if a.startswith("--catt-alternatives=")), 1)
sys.argv = [sys.argv[0], "--paths=256", "--window=8"]           # try_reading_rules reads the D-0036 setting from argv
sys.path.insert(0, str(Path(__file__).resolve().parent))
import try_reading_rules as T  # noqa: E402
from arabic_poetry.verification import camel, meter as M, readings as R, verifier as V  # noqa: E402


ARTICLES = ("ال", "وال", "فال", "بال", "كال", "لل", "ولل", "فلل")    # the verifier sees only marked splits (03 §3)


def bare(text: str) -> str:
    return "".join(re.sub("[\u064B-\u0652\u0670\u0640]", "", unicodedata.normalize("NFC", text)).split())


def corpus_halves(folder):
    out = set()
    for path in sorted(Path(folder).iterdir()) if folder else []:
        for line in path.read_bytes().decode("utf-8").split("\r\n"):
            if bare(line):
                out.add(bare(line))
    return out


def worst(outcomes):
    return "pass" if all(o == "pass" for o in outcomes) else "fail" if "fail" in outcomes else "uncertain"


def passing_reading(v, provider, pair):
    """The reading with which the verifier scanned a passing bayt, for a reader to judge (P-0066): of the pairs of
    readings that match, the one whose words agree most with CATT's own reading of each half, when the provider has
    CATT, as the reading a reader is likeliest to choose; ties to the first."""
    b = v["bayts"][0]
    found = {h: {x["pattern"]: x.get("reading") for x in b[h]["patterns"]} for h in ("sadr", "ajuz")}
    pairs = [(found["sadr"].get(m["sadr_pattern"]), found["ajuz"].get(m["ajuz_pattern"])) for m in b["matches"]]
    pairs = [x for x in pairs if x[0] and x[1]]
    if not pairs:
        return None
    catt = getattr(provider, "diacritize", None)
    if catt is None:
        return list(pairs[0])
    best = [unicodedata.normalize("NFC", w).split() for w in catt([R.strip_marks(h) for h in pair])]
    agree = lambda x: sum(a == b for half, ref in zip(x, best) for a, b in zip(unicodedata.normalize("NFC", half).split(), ref))
    return list(max(pairs, key=agree))


def main():
    poems = [json.loads(x) for x in open(ARGS[0], encoding="utf-8")]
    known = corpus_halves(ARGS[1] if len(ARGS) > 1 else None)
    provider, g = camel.CamelMLE(top=T.PROFILE.retrieval_bound), M.load()
    studio_profile = None
    if PROFILE_YAML:
        import yaml
        from arabic_poetry.verification import diacritizer as D
        if USE_CATT:
            catt_cfg = yaml.safe_load(Path("configs/external/catt-eo.yaml").read_text(encoding="utf-8"))
            provider = D.WithDiacritizer(provider, D.CattEO(catt_cfg), catt_cfg["name"], alternatives=CATT_K)
        studio_profile = R.profile_from(yaml.safe_load(Path(PROFILE_YAML).read_text(encoding="utf-8")), provider.profile)
    counts = {k: Counter() for k in ("bayt meter", "bayt rawi", "first bayt meter", "first bayt rawi",
                                     "later bayt meter", "later bayt rawi", "poem meter", "poem rawi", "bayts")}
    if PROFILE_YAML:
        counts["bayt meter, checked against the other meter"] = Counter()
    by_meter = {}
    rows = []
    for p in poems:
        rq = p["request"]
        results = []
        for i, (s, a) in enumerate(p["lines"]):
            if not s or not a:
                results.append({"empty": True, "meter": "uncertain", "rawi": "uncertain"})
                counts["bayts"]["an empty half"] += 1
                continue
            if studio_profile:
                # only the first bayt may have taṣrīʿ (P-0056)
                v = V.verify([(s, a)], rq["meter_id"], rq["rawi"], provider, studio_profile, g, starts_poem=i == 0)
                r = {"meter": v["meter"]["outcome"], "rawi": v["rawi"]["outcome"]}
                if r["meter"] == "pass":
                    r["reading"] = passing_reading(v, provider, (s, a))
                other = {"taweel": "kamil", "kamil": "taweel"}[rq["meter_id"]]      # a pass here is a false pass
                counts["bayt meter, checked against the other meter"][
                    V.verify([(s, a)], other, rq["rawi"], provider, studio_profile, g, starts_poem=i == 0)["meter"]["outcome"]] += 1
            else:
                h = (R.half_patterns(s, T.propose(s, provider, 2), "sadr", T.PROFILE),
                     R.half_patterns(a, T.propose(a, provider, 2), "ajuz", T.PROFILE))
                r = {"meter": T.decide(g, rq["meter_id"], [h], "existential", starts_poem=i == 0),
                     "rawi": V.verify([(s, a)], rq["meter_id"], rq["rawi"], provider, T.PROFILE,
                                      starts_poem=i == 0)["rawi"]["outcome"]}
            r.update({"split": s.split()[-1] in ARTICLES, "copied": [bare(x) in known for x in (s, a)]})
            results.append(r)
            if i == 0:
                first = R.propose_readings(s, provider, T.PROFILE)
                counts["bayts"]["poems whose first word has a reading"] += bool(first and first[0].forms)
            counts["bayts"]["halves cut at the token limit"] += sum(k == "limit" for k in p["stops"][i])
            counts["bayts"]["first half ends in a bare article (a word split across the halves)"] += r["split"]
            counts["bayts"]["a half found in the Shawqi files"] += any(r["copied"])
            counts["bayts"]["total"] += 1
            for key in ("meter", "rawi"):
                counts[f"bayt {key}"][r[key]] += 1
                counts[f"{'first' if i == 0 else 'later'} bayt {key}"][r[key]] += 1
            by_meter.setdefault(rq["meter_id"], Counter())[r["meter"]] += 1
        full = [(s, a) for s, a in p["lines"] if s and a]
        poem = {"meter": worst([r["meter"] for r in results]),
                "rawi": V.verify(full, rq["meter_id"], rq["rawi"], provider, studio_profile or T.PROFILE)["rawi"]["outcome"]
                if len(full) == len(p["lines"]) else "uncertain"}
        counts["poem meter"][poem["meter"]] += 1
        counts["poem rawi"][poem["rawi"]] += 1
        rows.append({"request_id": p["request_id"], "draw": p["draw"], "meter_id": rq["meter_id"], "rawi": rq["rawi"],
                     "lines": p["lines"], "bayts": results, "poem": poem})
    out = {"poems": len(poems), "rule": "D-0036 lenient: existential, E2, paths 256, window 8"
           + (f"; every bayt by verifier.verify under {PROFILE_YAML}, provider {provider.profile}" if PROFILE_YAML else ""),
           "shawqi_halves_compared": len(known),
           "counts": {k: dict(sorted(v.items())) for k, v in counts.items()},
           "bayt meter by requested meter": {k: dict(sorted(v.items())) for k, v in sorted(by_meter.items())}}
    if POEMS_ONLY:
        out["poems_detail"] = rows
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

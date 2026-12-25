"""Which tashkīl the studio shows for a bayt that scans, against the other readings that scan (24 December 2026).

Usage (in the studio's environment, with CAMeL Tools' data and CATT's model):
    python tools/measurements/studio_shown_reading.py <poems.jsonl> <out.json> [--draws=2]

Each bayt of the run's poems (draws below --draws) is checked as the studio checks it (`Studio.check`: one bayt at a
time under the personal profile, with CATT, the first bayt allowed taṣrīʿ). For each bayt that scans, three of the
readings that scan are compared, by CATT's surprise at them (tools/measurements/reading_plausibility.py: how much less
likely CATT's model finds the reading than its own, in nats) and by the words that differ from CATT's reading:

- `first`: the reading of the verifier's first match, which the studio showed until now (`ev["matches"][0]`);
- `closest`: the match whose words agree most with CATT's, which the third review page showed
  (tools/measurements/assess_fanar.py, `passing_reading`);
- `least`: the match CATT finds least surprising, as `verifier.plainest_match` picks it for the studio (P-0067).

Yahia's friend said of the third page that the tashkīl, not the meter, is its problem. The studio shows the reading
that scans; this measures whether it shows the plainest one it has.
"""
import json
import statistics
import sys
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
DRAWS = int(next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--draws=")), "2"))


def main():
    import yaml
    from arabic_poetry.verification import camel
    from arabic_poetry.verification import diacritizer as D
    from arabic_poetry.verification import meter as M
    from arabic_poetry.verification import readings as R
    from arabic_poetry.verification import verifier as V
    cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    catt_cfg = yaml.safe_load((REPO / "configs" / "external" / "catt-eo.yaml").read_text(encoding="utf-8"))
    provider = D.WithDiacritizer(camel.CamelMLE(top=cfg["search"]["retrieval_bound"]), D.CattEO(catt_cfg),
                                 catt_cfg["name"])
    profile, grammar = R.profile_from(cfg, provider.profile), M.load()
    surprise = provider.diacritize.surprise
    nfc = lambda t: unicodedata.normalize("NFC", t)
    rows = []
    for line in Path(ARGS[0]).read_text(encoding="utf-8").splitlines():
        p = json.loads(line)
        if p["draw"] >= DRAWS:
            continue
        for i, (s, a) in enumerate(p["lines"]):
            if not s or not a:
                continue
            v = V.verify([(s, a)], p["request"]["meter_id"], p["request"]["rawi"], provider, profile, grammar,
                         starts_poem=i == 0)
            ev = v["bayts"][0]
            if not ev["matches"]:
                continue
            found = {h: {x["pattern"]: x["reading"] for x in ev[h]["patterns"]} for h in ("sadr", "ajuz")}
            pairs = []
            for m in ev["matches"]:
                pair = (found["sadr"].get(m["sadr_pattern"]), found["ajuz"].get(m["ajuz_pattern"]))
                if pair[0] and pair[1] and pair not in pairs:
                    pairs.append(pair)
            catt = [nfc(w).split() for w in provider.diacritize([R.strip_marks(h) for h in (s, a)])]
            cache = {}

            def score(pair):
                if pair not in cache:
                    nats = sum(surprise(R.strip_marks(h), nfc(r)) for h, r in zip((s, a), pair))
                    differ = sum(x != y for r, ref in zip(pair, catt) for x, y in zip(nfc(r).split(), ref))
                    cache[pair] = (round(nats, 3), differ)
                return cache[pair]

            agree = lambda pair: sum(x == y for r, ref in zip(pair, catt) for x, y in zip(nfc(r).split(), ref))
            picks = {"first": pairs[0], "closest": max(pairs, key=agree),
                     "least": tuple(V.plainest_match(ev, surprise)[1])}      # what the studio shows now (P-0067)
            rows.append({"key": f"{p['request_id'][-2:]}.{p['draw']}.{i + 1}", "readings_that_scan": len(pairs),
                         **{k: {"reading": list(x), "surprise": score(x)[0], "words_unlike_catt": score(x)[1]}
                            for k, x in picks.items()}})
    summary = {}
    for k in ("first", "closest", "least"):
        values = [r[k]["surprise"] for r in rows]
        summary[k] = {"median_surprise": round(statistics.median(values), 1), "above_36": sum(x > 36 for x in values),
                      "median_words_unlike_catt": statistics.median(r[k]["words_unlike_catt"] for r in rows)}
    out = {"poems": ARGS[0].split("/")[-1], "draws": DRAWS, "bayts_that_scan": len(rows),
           "first_is_not_closest": sum(r["first"]["reading"] != r["closest"]["reading"] for r in rows),
           "summary": summary, "rows": rows}
    Path(ARGS[1]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: out[k] for k in ("bayts_that_scan", "first_is_not_closest", "summary")}, ensure_ascii=False))


if __name__ == "__main__":
    main()

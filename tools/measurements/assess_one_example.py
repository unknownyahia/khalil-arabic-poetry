"""Read the one-example check's pools (H-005, D-0035): for every survey payload, whether it is well formed and how much
of it copies the example; then check every newly written bayt against its requested meter with the lenient rule of
D-0036 (existential, mark-led expansion of up to two letters, paths 256, window 8), and every all-new poem's rawī with
the verifier. Generated text only; prints counts.

Usage (an environment with camel_tools and its calima-msa-r13 data):
    PYTHONPATH=src python tools/measurements/assess_one_example.py <unpacked one_example_pools.zip folder> > out.json
"""
import json
import os
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
POOLS = sys.argv[1]
sys.argv = [sys.argv[0], "--paths=256", "--window=8"]           # try_reading_rules reads the D-0036 setting from argv
sys.path.insert(0, str(Path(__file__).resolve().parent))
import yaml  # noqa: E402
import try_reading_rules as T  # noqa: E402
from arabic_poetry.generation import worker  # noqa: E402
from arabic_poetry.verification import camel, meter as M, readings as R, verifier as V  # noqa: E402
from arabic_poetry.verification.parser import parse_payload  # noqa: E402

REQUESTS = {json.loads(x)["request_id"]: json.loads(x)["request"]
            for x in (REPO / "data" / "requests" / "readiness.jsonl").read_text(encoding="utf-8").splitlines()}
RECORD = yaml.safe_load((REPO / "data" / "remedies" / "one-example-v1.yaml").read_text(encoding="utf-8"))


def bare(text: str) -> str:
    return " ".join(re.sub("[\u064B-\u0652\u0670]", "", unicodedata.normalize("NFC", text)).split())


EXAMPLE = {bare(h) for b in RECORD["example"]["bayts"] for h in b}


def main():
    provider, g = camel.CamelMLE(top=32), M.load()
    out = {}
    for key in ("qwen3-06b-base", "qwen3-17b-base"):
        kinds, bayts, poems, rawi = Counter(), Counter(), Counter(), Counter()
        for rid in sorted(REQUESTS):
            rq = REQUESTS[rid]
            d = os.path.join(POOLS, "pools", key, "survey", rid)
            for row in (json.loads(x) for x in open(os.path.join(d, "slots.jsonl"), encoding="utf-8")):
                text = worker.read_payload(d, row) or ""
                p = parse_payload(text, rq["bayt_count"])
                halves = [h for pair in p.halves for h in pair] if p.structure_ok else []
                copied = [h for h in halves if bare(h) in EXAMPLE]
                if not p.structure_ok:
                    kinds["not well formed" + (", contains an example half" if any(e in bare(text) for e in EXAMPLE) else "")] += 1
                    continue
                kinds["well formed: only the example" if len(copied) == len(halves) else
                      "well formed: the example plus new lines" if copied else "well formed: all new"] += 1
                new = [(i, s, a) for i, (s, a) in enumerate(p.halves) if bare(s) not in EXAMPLE and bare(a) not in EXAMPLE]
                results = []
                for i, s, a in new:
                    h = (R.half_patterns(s, T.propose(s, provider, 2), "sadr", T.PROFILE),
                         R.half_patterns(a, T.propose(a, provider, 2), "ajuz", T.PROFILE))
                    results.append(T.decide(g, rq["meter_id"], [h], "existential", starts_poem=i == 0))   # P-0056
                bayts.update(results)
                new = [(s, a) for _, s, a in new]
                if new and len(new) == len(p.halves):
                    poems["pass" if all(r == "pass" for r in results) else "fail" if "fail" in results else "uncertain"] += 1
                    rawi[V.verify(new, rq["meter_id"], rq["rawi"], provider, T.PROFILE)["rawi"]["outcome"]] += 1
        out[key] = {"payloads": dict(sorted(kinds.items())), "new bayts, requested meter": dict(sorted(bayts.items())),
                    "all-new poems, requested meter": dict(sorted(poems.items())),
                    "all-new poems, requested rawi": dict(sorted(rawi.items()))}
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

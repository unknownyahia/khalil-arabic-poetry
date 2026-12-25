"""Where else bare text loses the reading verse uses (P-0061's class). For halves whose every word the Wikisource
editors marked in full, it asks whether the bare half, read as the personal profile reads it, can give the pattern
of the editors' reading; and when it cannot, which single word, given the editors' reading, would let it. Words are
compared by the patterns they make in their half, so a difference of marks that the prosody makes up for (a sākin
before hamzat al-waṣl, PW13) is no loss. Counts, and the bare words to blame with the editors' commonest reading of
each: single words, not verse, so they may be committed; the halves stay out of Git.

Usage (an environment with camel_tools and its data; --catt needs onnxruntime and catt-tashkeel):
    PYTHONPATH=src python tools/measurements/analyzer_coverage.py <bayts.jsonl> <out.json> [--halves=3000] [--catt]
        [--top=60]
--halves takes that many fully marked halves, evenly spaced through the file in its order.
"""
import json
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from arabic_poetry.verification import camel, readings as R

REPO = Path(__file__).resolve().parents[2]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = {a.split("=", 1)[0]: a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--") and "=" in a}
    src, out = Path(args[0]), Path(args[1])
    want, top = int(opt.get("--halves", 3000)), int(opt.get("--top", 60))
    t0 = time.perf_counter()
    cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    provider = camel.CamelMLE(top=cfg["search"]["retrieval_bound"])
    if "--catt" in sys.argv[1:]:
        from arabic_poetry.verification import diacritizer as D
        dcfg = yaml.safe_load((REPO / cfg["diacritizer"]).read_text(encoding="utf-8"))
        provider = D.WithDiacritizer(provider, D.CattEO(dcfg), dcfg["name"])
    profile = R.profile_from(cfg, provider.profile)
    marked = []
    for line in src.read_text(encoding="utf-8").splitlines():
        for pair in json.loads(line)["bayts"]:
            for role, half in zip(("sadr", "ajuz"), pair):
                half = unicodedata.normalize("NFC", half)
                words = [w for w, _ in R.segment(half)]
                if words and all(R.fully_marked(w) for w in words):
                    marked.append((role, half))
    step = max(1, len(marked) // want)
    sample = marked[::step][:want]
    counts, blame, readings = Counter(), Counter(), defaultdict(Counter)
    counts["fully marked halves"] = len(marked)
    for role, half in sample:
        bare = R.strip_marks(half)
        ed_words = R.propose_readings(half, provider, profile)
        target = set(R.half_patterns(half, ed_words, role, profile).patterns)
        words = R.propose_readings(bare, provider, profile)
        counts["halves"] += 1
        if not target or len(words) != len(ed_words):
            counts["halves the editors' reading gives no pattern for"] += 1
            continue
        if target & set(R.half_patterns(bare, words, role, profile).patterns):
            counts["bare half can give the editors' pattern"] += 1
            continue
        found = []
        for j in range(len(words)):
            trial = words[:j] + [ed_words[j]] + words[j + 1:]
            if target & set(R.half_patterns(bare, trial, role, profile).patterns):
                found.append(j)
        if not found:
            counts["needs the editors' reading of two words or more"] += 1
        for j in found:
            w = R.strip_marks(ed_words[j].text)
            blame[w] += 1
            readings[w][ed_words[j].forms[0].diac] += 1
        counts["one word's reading is enough"] += bool(found)
    out.write_text(json.dumps({
        "what": "fully marked Wikisource halves, evenly spaced: can the bare half, read under the personal profile "
                f"({provider.profile}), give the pattern of the editors' reading; if not, which single word given the "
                "editors' reading lets it",
        "counts": dict(counts), "seconds": round(time.perf_counter() - t0, 1),
        "words to blame (bare word, halves, the editors' commonest reading)":
            [[w, n, readings[w].most_common(1)[0][0]] for w, n in blame.most_common(top)]},
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(counts, ensure_ascii=False))


if __name__ == "__main__":
    main()

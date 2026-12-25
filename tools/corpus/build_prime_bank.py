"""Build the studio's bank of real first bayts (D-0044) from the Wikisource bayts (`wikisource_bayts.py`): every poem's
first bayt that passes الطويل or الكامل as its editors marked it, and the rawī it passes, under the personal profile
(CAMeL Tools; a first bayt may have taṣrīʿ). The halves are kept bare, as Fanar-2-Diwan writes. The bank holds
public-domain verse; it stays on the machine that built it, out of Git, and only its counts are printed. It also
keeps every half of the pages, folded, so that the studio can tell a copied half from a written one (P-0060).

It reads either the fetched pages (`wikisource/data/poems.jsonl`, parsed here as `wikisource_bayts.py` parses them)
or that tool's bayts.

Usage (the studio's environment, with CAMeL Tools' data):
    python tools/corpus/build_prime_bank.py <poems.jsonl or bayts.jsonl> [<out.json>]   (default ~/.cache/khalil/prime-bank.json)
"""
import datetime as dt
import json
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from arabic_poetry.generation import copies, primes  # noqa: E402
from arabic_poetry.generation.fanar import rawi_candidates  # noqa: E402
from arabic_poetry.studio.app import METERS, RAWI  # noqa: E402
from arabic_poetry.verification import camel, meter as M, readings as R, verifier as V  # noqa: E402


def main():
    src = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else primes.DEFAULT
    cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    provider = camel.CamelMLE(top=cfg["search"]["retrieval_bound"])
    profile = R.profile_from(cfg, provider.profile)
    g = M.load()
    bank = {m: {r: [] for r in RAWI} for m in METERS}
    counts = Counter()
    sys.path.insert(0, str(REPO / "tools" / "corpus"))
    import wikisource_bayts as W
    known = set()
    for line in src.read_text(encoding="utf-8").splitlines():
        p = json.loads(line)
        if "bayts" not in p:                                  # a fetched page: parse its bayts first
            p["bayts"] = W.page_bayts(p["wikitext"], Counter())
            if not p["bayts"]:
                continue
        poem = sorted({k for pair in p["bayts"] for k in map(copies.key, pair) if len(k) >= copies.SHORTEST})
        known.update(poem)                                   # every half, for the studio's copy check (P-0060)
        s, a = (unicodedata.normalize("NFC", x) for x in p["bayts"][0])
        counts["poems"] += 1
        letters = [r for r in RAWI if r in rawi_candidates(R.strip_marks(a))]
        if not letters:
            continue
        for meter_id in METERS:
            for r in letters:
                v = V.verify([(s, a)], meter_id, r, provider, profile, g, starts_poem=True)
                if v["meter"]["outcome"] == "pass" and v["rawi"]["outcome"] == "pass":
                    bank[meter_id][r].append({"pageid": p["pageid"], "poet": p["poet"],
                                              "bayt": [R.strip_marks(s), R.strip_marks(a)], "poem": poem})
                    counts[f"{meter_id} {r}"] += 1
    out.parent.mkdir(parents=True, exist_ok=True)
    counts["known halves"] = len(known)
    out.write_text(json.dumps({"format": primes.FORMAT, "source": src.name, "built": dt.date.today().isoformat(),
                               "rule": "first bayt passes the meter and the rawī as marked, personal profile",
                               "known_halves": sorted(known), "meters": bank}, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8", newline="\n")
    print(out)
    print(json.dumps(dict(sorted(counts.items())), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

"""Run the formal verifier over every bayt of the local Shawqi files with a CAMeL Tools provider, and print
counts only (no text). Development measurement: these files are rule-author material, never qualification items.

Usage (an environment with camel_tools and its calima-msa-r13 data):
    PYTHONPATH=src python tools/measurements/verify_shawqi.py [corpus dir] > report.json
"""
import json
import os
import sys
import time
import unicodedata
from collections import Counter
from pathlib import Path

from arabic_poetry.verification import camel
from arabic_poetry.verification import readings as R
from arabic_poetry.verification import verifier as V

REPO = Path(__file__).resolve().parents[2]
CORPUS = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("KHALIL_CORPUS", REPO / "Poetry" / "AhmedShawqi"))
PROFILE = R.Profile(window_per_token=4, retrieval_bound=32, paths_per_half=16, provider_profile=camel.CamelMLE.profile)


def bayts(path: Path):
    lines = path.read_bytes().decode("utf-8").split("\r\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    lines = [unicodedata.normalize("NFC", ln).strip(" ") for ln in lines]
    return list(zip(lines[0::2], lines[1::2]))


def main():
    t0 = time.perf_counter()
    provider = camel.CamelMLE(top=PROFILE.retrieval_bound)
    report = {"provider": provider.profile, "profile": PROFILE.__dict__, "files": {}}
    words = Counter()
    for path in sorted(CORPUS.iterdir(), key=lambda p: unicodedata.normalize("NFC", p.name)):
        name = unicodedata.normalize("NFC", path.name)
        rows = {"bayts": 0}
        for meter in ("taweel", "kamil"):
            outcomes, reasons = Counter(), Counter()
            for i, (sadr, ajuz) in enumerate(bayts(path)):
                out = V.verify([(sadr, ajuz)], meter, "ب", provider, PROFILE, starts_poem=i == 0)     # P-0056
                outcomes[out["meter"]["outcome"]] += 1
                reasons.update(out["meter"]["reasons"])
            rows[meter] = {"outcomes": dict(sorted(outcomes.items())), "reasons": dict(sorted(reasons.items()))}
        rawi = Counter()
        for i, (sadr, ajuz) in enumerate(bayts(path)):
            rows["bayts"] += 1
            for half in (sadr, ajuz):
                for w in R.propose_readings(half, provider, PROFILE):
                    words["fully_marked" if R.fully_marked(w.text) else
                          ("provider_agrees" if w.forms else (w.reason or "none"))] += 1
            rawi[V.verify([(sadr, ajuz)], "taweel", "ب", provider, PROFILE, starts_poem=i == 0)["rawi"]["outcome"]] += 1
        rows["rawi_requested_ba"] = dict(sorted(rawi.items()))
        report["files"][name] = rows
    report["words"] = dict(sorted(words.items()))
    report["seconds"] = round(time.perf_counter() - t0, 1)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

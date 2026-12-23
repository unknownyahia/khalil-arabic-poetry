"""Run the parser and the formal verifier over the pools from the Kaggle survey (survey_pools.zip) and print counts
only. Needs camel_tools and its calima-msa-r13 data (CAMELTOOLS_DATA). Development evidence: the survey is unscored.

Usage: PYTHONPATH=src python tools/measurements/assess_survey.py survey_pools.zip > assessed.json
"""
import json
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

from arabic_poetry.generation import worker
from arabic_poetry.verification import camel
from arabic_poetry.verification import readings as R
from arabic_poetry.verification import verifier as V
from arabic_poetry.verification.parser import parse_payload

REQUESTS = {json.loads(x)["request_id"]: json.loads(x)["request"]
            for x in (Path(__file__).resolve().parents[2] / "data" / "requests" / "readiness.jsonl").read_text(encoding="utf-8").splitlines()}
PROFILE = R.Profile(4, 32, 16, camel.CamelMLE.profile)


def main(zip_path: str):
    provider = camel.CamelMLE(top=PROFILE.retrieval_bound)
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        zipfile.ZipFile(zip_path).extractall(tmp)
        for slots in sorted(Path(tmp).glob("pools/*/survey/*/slots.jsonl")):
            key, request_id = slots.parts[-4], slots.parts[-2]
            req = REQUESTS[request_id]
            c = out.setdefault(key, {"slots": 0, "payloads": 0, "structure_ok": 0, "length_ok": 0,
                                     "meter": Counter(), "rawi": Counter(), "eligible": Counter(), "reasons": Counter()})
            for line in slots.read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                c["slots"] += 1
                text = worker.read_payload(slots.parent, row)
                if not text:
                    continue
                c["payloads"] += 1
                parsed = parse_payload(text, req["bayt_count"])
                c["structure_ok"] += parsed.structure_ok
                if not (parsed.structure_ok and parsed.length_ok):
                    continue
                c["length_ok"] += 1
                v = V.verify(parsed.halves, req["meter_id"], req["rawi"], provider, PROFILE)
                c["meter"][v["meter"]["outcome"]] += 1
                c["rawi"][v["rawi"]["outcome"]] += 1
                c["eligible"][v["eligible"]] += 1
                c["reasons"].update(v["meter"]["reasons"] + v["rawi"]["reasons"])
    print(json.dumps({k: {kk: (dict(vv) if isinstance(vv, Counter) else vv) for kk, vv in c.items()}
                      for k, c in out.items()}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])

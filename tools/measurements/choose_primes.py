"""Choose, for each readiness request, one real bayt to prime Fanar-2-Diwan with (Shaer's prompt, literature review):
the first bayt of a Wikisource poem the checker labels in the request's meter, which passes that meter and the
request's rawī as marked, under the personal profile. Prints the choices with page ids; the text stays out of Git.

Usage (an environment with camel_tools and its data):
    PYTHONPATH=src python tools/measurements/choose_primes.py <bayts.jsonl> <labels.json>[,<labels.json>...] <out.json>
The chosen poem is the shortest of those that qualify (ties to the lower page id): a long famous poem, such as a
muʿallaqa, is the likeliest to be in the model's memory and continued word for word.

D-0044's trials used these choices, through `fanar_trials.py --primes=` at commit d23ba63. Trials now take each
draw's bayt from the studio's bank, as the studio does (`fanar_trials.py --prime-bank=`, P-0060); this tool is kept
as the record of how D-0044's primes were chosen.
"""
import json
import sys
import unicodedata
from pathlib import Path

import yaml

from arabic_poetry.verification import camel, meter as M, readings as R, verifier as V

REPO = Path(__file__).resolve().parents[2]


def main():
    src, labels_arg, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    labels = {}
    for p in labels_arg.split(","):
        labels.update(json.loads(Path(p).read_text(encoding="utf-8"))["labels by poem"])
    cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    provider = camel.CamelMLE(top=cfg["search"]["retrieval_bound"])
    profile = R.profile_from(cfg, provider.profile)
    g = M.load()
    requests = [json.loads(x) for x in (REPO / "data" / "requests" / "readiness.jsonl").read_text(encoding="utf-8").splitlines()]
    poems = [json.loads(x) for x in src.read_text(encoding="utf-8").splitlines()]
    chosen = {}
    for row in requests:
        rq = row["request"]
        best = None
        for p in poems:
            if labels.get(str(p["pageid"])) != rq["meter_id"]:
                continue
            s, a = (unicodedata.normalize("NFC", x) for x in p["bayts"][0])
            v = V.verify([(s, a)], rq["meter_id"], rq["rawi"], provider, profile, g, starts_poem=True)
            if v["meter"]["outcome"] != "pass" or v["rawi"]["outcome"] != "pass":
                continue
            key = (len(p["bayts"]), p["pageid"])
            if best is None or key < best[0]:
                best = (key, p)
        if best:
            p = best[1]
            chosen[row["request_id"]] = {"pageid": p["pageid"], "poet": p["poet"], "bayt": 1,
                                         "prime": [[R.strip_marks(x) for x in p["bayts"][0]]]}
    out.write_text(json.dumps(chosen, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    for rid, c in chosen.items():
        print(rid, c["pageid"], c["poet"])
    print(len(chosen), "of", len(requests), "requests have a prime")


if __name__ == "__main__":
    main()

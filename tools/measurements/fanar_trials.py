"""Compare decoding settings for Fanar-2-Diwan on the eight readiness requests, four draws each, with the same seeds
as the notebook (D-0037). Loads the model once from a local snapshot, checks the pinned digests, and writes one
fanar_poems-style JSONL per variant; assess each with assess_fanar.py.

Usage (an environment with torch, and the pinned transformers stack in <deps>, as the notebook installs it):
    HF_HOME=<cache> python tools/measurements/fanar_trials.py <deps> <snapshot> <out dir> <variant> [...] [--poems=N]
        [--share-cpu] [--primes=<json>]
Refuses to start while the machine is busy (P-0057); --share-cpu runs on one thread instead. A variant with a prime
takes each request's real bayt from --primes (tools/measurements/choose_primes.py).
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
LIMIT = next((int(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("--poems=")), None)
DEPS, SNAPSHOT, OUT, NAMES = ARGS[0], Path(ARGS[1]), Path(ARGS[2]), ARGS[3:]
REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [DEPS, str(REPO / "src")]

import torch  # noqa: E402
import yaml  # noqa: E402
from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: E402

from arabic_poetry.generation import fanar  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cpu_guard import refuse_if_busy  # noqa: E402

CFG = yaml.safe_load((REPO / "configs" / "external" / "fanar-2-diwan.yaml").read_text(encoding="utf-8"))
ROWS = [json.loads(x) for x in (REPO / "data" / "requests" / "readiness.jsonl").read_text(encoding="utf-8").splitlines()]
CARD = {k: CFG["decoding"][k] for k in ("top_p", "repetition_penalty", "no_repeat_ngram_size", "max_half_tokens")}
VARIANTS = {                                   # each changes one thing from the one before it
    "card": {**CARD, "start": "eos", "penalize_structure": True},           # the notebook's first run
    "spare": {**CARD, "start": "eos", "penalize_structure": False},          # tags and line breaks not penalized
    "spare-newline": {**CARD, "start": "newline", "penalize_structure": False},
    "spare-1.2": {**CARD, "start": "eos", "penalize_structure": False, "repetition_penalty": 1.2},  # a line break
    "spare-1.0": {**CARD, "start": "eos", "penalize_structure": False, "repetition_penalty": 1.0},  # start gave
}                                                                                                # word soup
FINAL = {**{k: v for k, v in CFG["decoding"].items() if k not in ("do_sample", "draws", "seed")},
         "temperature": 1.0}                   # D-0038's settings, the final run of 23 Dec (D-0042 lowered it later)
VARIANTS.update({                              # the literature review: Shaer sampled every system at temperature 0.55
    "final": FINAL,
    "final-t0.7": {**FINAL, "temperature": 0.7},
    "final-t0.55": {**FINAL, "temperature": 0.55},
    "final-tries4": {**FINAL, "bayt_tries": 4},       # D-0041: the studio's choice among up to four tries per bayt
    "final-t0.55-tries4": {**FINAL, "temperature": 0.55, "bayt_tries": 4},
    "final-t0.55-prime": {**FINAL, "temperature": 0.55, "prime": "first bayt"},   # Shaer's prompt (--primes=)
    "final-t0.55-prime-tries4": {**FINAL, "temperature": 0.55, "prime": "first bayt", "bayt_tries": 4},
})
PRIMES = next((Path(a.split("=", 1)[1]) for a in sys.argv[1:] if a.startswith("--primes=")), None)


def studio_chooser():
    """The studio's chooser (D-0041) with its real readings: CAMeL Tools and CATT under the personal profile. Needs
    CAMELTOOLS_DATA, onnxruntime and catt-tashkeel, as the studio does."""
    from arabic_poetry.studio.app import Studio
    from arabic_poetry.verification import diacritizer as D
    from arabic_poetry.verification.camel import CamelMLE
    profile_cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    dcfg = yaml.safe_load((REPO / profile_cfg["diacritizer"]).read_text(encoding="utf-8"))
    provider = D.WithDiacritizer(CamelMLE(top=profile_cfg["search"]["retrieval_bound"]), D.CattEO(dcfg), dcfg["name"])
    return Studio(CFG, profile_cfg, lambda: None, provider).chooser


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def main():
    for f in CFG["model"]["files"]:
        if sha256(SNAPSHOT / f["path"]) != f["sha256"]:
            raise SystemExit(f"{f['path']} differs from its pinned digest")
    share = "--share-cpu" in sys.argv[1:]
    refuse_if_busy(os.getloadavg()[0], os.cpu_count() or 1, share)
    torch.set_num_threads(1 if share else (os.cpu_count() or 1))
    model = AutoModelForCausalLM.from_pretrained(SNAPSHOT, trust_remote_code=True,
                                                 code_revision=CFG["remote_code"]["revision"],
                                                 torch_dtype=torch.float32, low_cpu_mem_usage=True).eval()
    tok = AutoTokenizer.from_pretrained(SNAPSHOT)
    st = fanar.Structure.of(tok)
    T, order = CFG["tags"], CFG["tags"]["default_order"]
    OUT.mkdir(parents=True, exist_ok=True)
    chooser = studio_chooser() if any(VARIANTS[n].get("bayt_tries", 1) > 1 for n in NAMES) else None
    primes = json.loads(PRIMES.read_text(encoding="utf-8")) if PRIMES else {}
    for name in NAMES:
        if VARIANTS[name].get("prime") and not primes:
            raise SystemExit(f"refused: {name} needs --primes=<choose_primes.py output>")
        settings = fanar.Settings.from_dict({k: v for k, v in VARIANTS[name].items() if k != "prime"})
        tries = VARIANTS[name].get("bayt_tries", 1)
        t0, n = time.time(), 0
        with open(OUT / f"{name}.jsonl", "w", encoding="utf-8") as f:
            for index, row in enumerate(ROWS):
                rid, rq = row["request_id"], row["request"]
                tags = {"meter": f"[{T['meters'][rq['meter_id']]}]", "era": f"[{T['era']}]",
                        "topic": f"[{T['topics'][rid]}]", "poet": f"[{T['poet']}]", "rawi": f"[{rq['rawi']}]"}
                for draw in range(CFG["decoding"]["draws"]):
                    if LIMIT is not None and n >= LIMIT:
                        break
                    seed = CFG["decoding"]["seed"] + 1000 * draw + index
                    prime = primes[rid]["prime"] if VARIANTS[name].get("prime") and rid in primes else None
                    choose = chooser(rq["meter_id"], rq["rawi"], prime) if tries > 1 else None
                    r = fanar.write_poem(model, tok, st, settings, [st.id(tags[k]) for k in order], st.id(tags["rawi"]),
                                         rq["bayt_count"], seed, choose=choose, bayt_tries=tries, prime=prime)
                    record = {"request_id": rid, "request": rq, "draw": draw, "seed": seed, "order": order, "tags": tags,
                              "variant": name, "settings": VARIANTS[name], **r,
                              "payload": "\n".join(f"{a} || {b}" for a, b in r["lines"])}
                    f.write(json.dumps(record, ensure_ascii=False) + "\n")
                    n += 1
        print(name, n, "poems", round(time.time() - t0, 1), "s", flush=True)


if __name__ == "__main__":
    main()

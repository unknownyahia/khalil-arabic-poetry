"""Whether a real first bayt makes Fanar-2-Diwan go on with that poem from memory (D-0044's risk, P-0060). For each
entry of the studio's prime bank whose poem has at least --min-bayts bayts (or at most --max-bayts), write a two-bayt
poem after it as the studio writes one: its decoding settings, its chooser with four tries per bayt (which prefers
bayts that pass, as a remembered real bayt does), the topic «عام». Every half is then compared with the halves of the
poem the prime came from and with every Wikisource half, marks aside and hamza seats and final yāʾ folded as
copy_check.py folds them: exact, or within two letters for a half of 8 letters or more. Counts and page ids only;
the text stays out of Git.

Usage (the studio's environment, with CAMeL Tools' data and CATT's files; the pinned transformers stack in <deps>):
    HF_HOME=<cache> python tools/measurements/prime_copy_risk.py <deps> <snapshot> <bank.json> <bayts.jsonl> <out.json>
        [--min-bayts=30] [--max-bayts=N] [--share-cpu]
Refuses to start while the machine is busy (P-0057), as fanar_trials.py does.
"""
import hashlib
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from copy_check import key, near  # noqa: E402

TOPIC = "عام"
BAYT_COUNT = 2


def index(poems: dict) -> tuple[dict, dict]:
    """Every half of 8 letters or more, by its folded letters (first page id) and by length."""
    corpus, by_length = {}, {}
    for pageid, bayts in poems.items():
        for s, a in bayts:
            for h in (s, a):
                k = key(h)
                if len(k) >= 8:
                    corpus.setdefault(k, pageid)
                    by_length.setdefault(len(k), []).append((k, pageid))
    return corpus, by_length


def copies(lines: list, source: list, corpus: dict, by_length: dict) -> list:
    """The halves of `lines` that repeat a half of the source poem's bayts or of any indexed poem, each as
    {"bayt", "half", "source poem": [exact|near, bayt index], "wikisource": [exact|near, page id]}."""
    mine = {key(h): i for i, pair in enumerate(source) for h in pair}
    found = []
    for b, pair in enumerate(lines):
        for role, h in zip(("sadr", "ajuz"), pair):
            k = key(h)
            hit = {"bayt": b, "half": role}
            if k in mine:
                hit["source poem"] = ["exact", mine[k]]
            else:
                close = next((i for s, i in mine.items() if len(k) >= 8 and abs(len(s) - len(k)) <= 2 and near(k, s)), None)
                if close is not None:
                    hit["source poem"] = ["near", close]
            if k in corpus:
                hit["wikisource"] = ["exact", corpus[k]]
            elif len(k) >= 8:
                other = next((pid for n in range(len(k) - 2, len(k) + 3) for s, pid in by_length.get(n, []) if near(k, s)), None)
                if other is not None:
                    hit["wikisource"] = ["near", other]
            if len(hit) > 2:
                found.append(hit)
    return found


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = {a.split("=", 1)[0]: a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--") and "=" in a}
    deps, snapshot, bank_path, bayts_path, out = args[0], Path(args[1]), Path(args[2]), Path(args[3]), Path(args[4])
    min_b, max_b = int(opt.get("--min-bayts", 0)), int(opt.get("--max-bayts", 10 ** 6))
    sys.path[:0] = [deps, str(REPO / "src")]
    import torch
    import yaml
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from arabic_poetry.generation import fanar
    from arabic_poetry.studio.app import DEFAULT_TRIES, METERS, Studio
    from arabic_poetry.verification import diacritizer as D
    from arabic_poetry.verification.camel import CamelMLE
    from cpu_guard import refuse_if_busy
    cfg = yaml.safe_load((REPO / "configs" / "external" / "fanar-2-diwan.yaml").read_text(encoding="utf-8"))
    for f in cfg["model"]["files"]:
        if sha256(snapshot / f["path"]) != f["sha256"]:
            raise SystemExit(f"{f['path']} differs from its pinned digest")
    share = "--share-cpu" in sys.argv[1:]
    refuse_if_busy(os.getloadavg()[0], os.cpu_count() or 1, share)
    torch.set_num_threads(1 if share else (os.cpu_count() or 1))
    poems = {}
    for line in bayts_path.read_text(encoding="utf-8").splitlines():
        p = json.loads(line)
        poems[p["pageid"]] = p["bayts"]
    corpus, by_length = index(poems)
    bank = json.loads(bank_path.read_text(encoding="utf-8"))
    chosen = [(m, r, e) for m, by in sorted(bank["meters"].items()) for r, es in sorted(by.items()) for e in es
              if min_b <= len(poems.get(e["pageid"], [])) <= max_b]
    model = AutoModelForCausalLM.from_pretrained(snapshot, trust_remote_code=True,
                                                 code_revision=cfg["remote_code"]["revision"],
                                                 torch_dtype=torch.float32, low_cpu_mem_usage=True).eval()
    tok = AutoTokenizer.from_pretrained(snapshot)
    st, t = fanar.Structure.of(tok), cfg["tags"]
    profile_cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    dcfg = yaml.safe_load((REPO / profile_cfg["diacritizer"]).read_text(encoding="utf-8"))
    provider = D.WithDiacritizer(CamelMLE(top=profile_cfg["search"]["retrieval_bound"]), D.CattEO(dcfg), dcfg["name"])
    # its settings and chooser, built without the bank so that the model's own tendency is measured, not the copy
    # check the bank gives the studio (P-0060)
    studio = Studio(cfg, profile_cfg, lambda: None, provider)
    counts, rows, t0 = Counter(), [], time.time()
    for i, (meter_id, rawi, entry) in enumerate(chosen):
        tags = {"meter": f"[{METERS[meter_id]}]", "era": f"[{t['era']}]", "topic": f"[{TOPIC}]", "poet": f"[{t['poet']}]"}
        head = [st.id(tags[k]) for k in t["default_order"]]
        prime, seed = [entry["bayt"]], cfg["decoding"]["seed"] + i
        r = fanar.write_poem(model, tok, st, studio.settings, head, st.id(f"[{rawi}]"), BAYT_COUNT, seed,
                             choose=studio.chooser(meter_id, rawi, prime), bayt_tries=DEFAULT_TRIES, prime=prime)
        found = copies(r["lines"], poems[entry["pageid"]], corpus, by_length)
        counts["poems"] += 1
        counts["halves"] += 2 * len(r["lines"])
        counts["halves from the source poem"] += sum("source poem" in h for h in found)
        counts["halves from any Wikisource poem"] += sum("wikisource" in h for h in found)
        counts["poems with a half from the source poem"] += any("source poem" in h for h in found)
        rows.append({"meter_id": meter_id, "rawi": rawi, "pageid": entry["pageid"], "poet": entry["poet"],
                     "poem_bayts": len(poems[entry["pageid"]]), "seed": seed, "copies": found,
                     "tries": [a["tries"] for a in r.get("bayt_attempts", [])]})
        print(i + 1, "of", len(chosen), entry["pageid"], len(found), "copied halves", flush=True)
    out.write_text(json.dumps({
        "what": f"prime-bank entries whose poem has {min_b} to {max_b} bayts; a {BAYT_COUNT}-bayt poem after each, as "
                f"the studio writes one ({DEFAULT_TRIES} tries per bayt, topic {TOPIC}); halves compared with the source "
                "poem and every Wikisource half, exact or within two letters",
        "bank": {"source": bank.get("source"), "built": bank.get("built")}, "settings": studio.settings.__dict__,
        "counts": dict(counts), "seconds": round(time.time() - t0, 1), "poems": rows}, ensure_ascii=False, indent=1),
        encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

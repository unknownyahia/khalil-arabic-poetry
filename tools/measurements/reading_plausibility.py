"""How far the reading the checker scanned a passing bayt with departs from CATT's reading of the same bare half
(P-0066), written down before Yahia's friend says which readings are right, so that his answers test it.

Usage (in the studio's environment, with CAMeL Tools' data and CATT's model):
    python tools/measurements/reading_plausibility.py <assessment.json> <out.json> [--draws=2]

For each bayt of the page's poems (draws below --draws) that has a `reading` (the checker passed it; the assessment
chose, of the readings that scan, the one closest to CATT's, tools/measurements/assess_fanar.py), it records:

- `surprise`: how much less likely CATT's model finds the checker's reading than its own best reading of the same bare
  halves, in nats: the sum, over every letter, of the log-probability of CATT's best mark less that of the reading's
  mark, from the same per-letter distributions CATT diacritizes with. 0 when the reading is CATT's own. Case endings
  count too, since a reader who rejects a wrong case ending rejects the reading.
- `exact_words`: words that are not CATT's word letter for letter, marks included (what the assessment minimized).
- per word, `rank`: the position of the word's reading among CAMeL Tools' analyses that the verifier offered, 0 for
  its first; `catt` when only CATT's reading gives it, `marked` for a word the poem marked in full, `fixed` for a
  function word's verse reading (D-0043), `expanded` for a mark-led expansion; and `nontop_words`, the words whose
  CAMeL rank is 1 or more.

The hypothesis, written before the friend's answers on the third page (P-0066): the readings he calls wrong have a
larger `surprise` than the readings he calls right. A threshold for the chooser is to be chosen on the second page's
hand-read labels, not on his answers.
"""
import json
import sys
import unicodedata
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from arabic_poetry.verification import readings as R  # noqa: E402

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
DRAWS = int(next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--draws=")), "2"))


def surprise(model, bare: str, reading: str) -> tuple[float, bool]:
    """(nats, aligned): CATT's best reading's log-probability less the reading's, letter by letter."""
    import numpy as np
    ids = model._prepare_batch_input([model._preprocess_text(bare)])[0, 1:-1]
    logits = model._run_decoder(model._run_encoder(ids[None]))[0]
    logp = logits - logits.max(-1, keepdims=True)
    logp = logp - np.log(np.exp(logp).sum(-1, keepdims=True))
    letters_, target = (x[1:-1] for x in model.tokenizer.encode(reading, test_match=False))   # without BOS and EOS
    if len(letters_) != len(ids):
        return float("nan"), False
    # the reading's letters may differ from the written ones only by the spellings the verifier treats as one
    # (readings.same_letters: ى and ي, ة and ه, the hamza seats): its marks are scored on the written letters
    space = ids == model.tokenizer.letters_map[" "]
    best = logp.max(-1)
    got = logp[np.arange(len(ids)), target]
    return float((best - got)[~space].sum()), True


def provenance(word: R.WordCandidates, chosen: str) -> str | int:
    if R.fully_marked(word.text):
        return "marked"
    if R.function_word(R.strip_marks(word.text)):
        return "fixed"
    for f in word.forms:
        if f.diac == chosen:
            if f.score == float("-inf"):
                return "catt"
            return f.rank
    return "expanded"


def main():
    import yaml
    from arabic_poetry.verification import camel
    from arabic_poetry.verification import diacritizer as D
    cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    catt_cfg = yaml.safe_load((REPO / "configs" / "external" / "catt-eo.yaml").read_text(encoding="utf-8"))
    provider = D.WithDiacritizer(camel.CamelMLE(top=cfg["search"]["retrieval_bound"]), D.CattEO(catt_cfg),
                                 catt_cfg["name"])
    profile = R.profile_from(cfg, provider.profile)
    assessment = json.loads(Path(ARGS[0]).read_text(encoding="utf-8"))
    rows, totals = [], Counter()
    for p in assessment["poems_detail"]:
        if p["draw"] >= DRAWS:
            continue
        for i, (pair, b) in enumerate(zip(p["lines"], p["bayts"]), 1):
            if not b.get("reading"):
                continue
            words_out, bad, nats = [], False, 0.0
            for written, read in zip(pair, b["reading"]):
                n, ok = surprise(provider.diacritize.model, R.strip_marks(written), unicodedata.normalize("NFC", read))
                nats, bad = nats + n, bad or not ok
                read_words = unicodedata.normalize("NFC", read).split()
                catt_words = unicodedata.normalize("NFC", provider.diacritize([R.strip_marks(written)])[0]).split()
                cands = R.propose_readings(written, provider, profile)
                if not (len(read_words) == len(catt_words) == len(cands)):
                    bad = True
                    continue
                for w, r, c in zip(cands, read_words, catt_words):
                    words_out.append({"written": w.text, "reading": r, "catt": c, "exact": r != c,
                                      "rank": provenance(w, r)})
            key = f"{p['request_id'][-2:]}.{p['draw']}.{i}"
            row = {"key": key, "meter_id": p["meter_id"], "reading": b["reading"], "aligned": not bad,
                   "surprise": round(nats, 3), "exact_words": sum(w["exact"] for w in words_out),
                   "nontop_words": sum(isinstance(w["rank"], int) and w["rank"] >= 1 for w in words_out),
                   "words": words_out}
            rows.append(row)
            totals["aligned" if row["aligned"] else "not aligned"] += 1
    out = {"assessment": Path(ARGS[0]).name, "draws": DRAWS, "provider": provider.profile, "bayts": len(rows),
           "hypothesis": "the readings the friend calls wrong have a larger surprise than those he calls right; a "
                         "threshold for the chooser is chosen on the second page's hand-read labels, not his answers",
           "counts": dict(sorted(totals.items())), "rows": rows}
    Path(ARGS[1]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("bayts", "counts")}, ensure_ascii=False))


if __name__ == "__main__":
    main()

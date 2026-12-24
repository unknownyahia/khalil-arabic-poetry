"""Measure a diacritizer's reading as one more candidate reading of bare words (literature review §3, 23 Dec).

CATT's encoder-only model (Apache 2.0, ONNX) diacritizes each bare half. Its reading of each word is added beside
the provider's window, never instead of it. A word that had readings keeps its coverage flag; a word that had none
gets the diacritizer's reading with its coverage incomplete, so under D-0036's existential rule it can turn an
uncertain bayt into a pass but never into a fail. The change can only add passes, so what matters is where they land:

1. Shawqi's ṭawīl poem (Ahmed02), every mark stripped: passes among real verse (recall).
2. The 1,154 wrong-meter checks (Ahmed02 against الكامل, the other four poems against both): passes there are false.
3. How often CATT's word agrees with every mark the poet wrote (a quality figure for poetry).

The profile is the personal project's (`configs/verification/personal-two-meter.yaml`): existential, window 8,
retrieval 32, paths 256, mark-led expansion of up to two letters. Prints counts only (D-0002, D-0034).

Usage (an environment with camel_tools and its data, onnxruntime and catt-tashkeel 1.0.2 installed --no-deps):
    PYTHONPATH=src python tools/measurements/try_diacritizer.py <Shawqi corpus dir> <CATT eo model dir> > out.json
        [--endings] [--function-words] [--diacritizer-expand] [--catt-alternatives=N]

--catt-alternatives=N measures only the package's path, with up to N readings from CATT for each half
(`CattEO.alternatives`: its second choices where it is least sure), as `verify_wikisource.py` does.
"""
import json
import sys
import time
import unicodedata
from collections import Counter
from pathlib import Path

from arabic_poetry.verification import camel, meter as M, readings as R

PROFILE = R.Profile(window_per_token=8, retrieval_bound=32, paths_per_half=256,
                    provider_profile=camel.CamelMLE.profile, decision_rule=R.EXISTENTIAL, expand_unmarked=2,
                    function_words="--function-words" in sys.argv[3:],     # FUNCTION_WORDS' readings (D-0043)
                    diacritizer_expand="--diacritizer-expand" in sys.argv[3:])  # CATT's unmarked letters expanded
TAWEEL_POEM = "Ahmed02"
CATT_K = next((int(a.split("=", 1)[1]) for a in sys.argv[3:] if a.startswith("--catt-alternatives=")), 1)


def bayts(path: Path):
    lines = path.read_bytes().decode("utf-8").split("\r\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    lines = [unicodedata.normalize("NFC", ln).strip(" ") for ln in lines]
    return list(zip(lines[0::2], lines[1::2]))


class Catt:
    """CATT's encoder-only model from explicit ONNX files (the package would otherwise download into itself)."""

    def __init__(self, model_dir: Path):
        import contextlib
        from catt_tashkeel import CATTEncoderOnly
        with contextlib.redirect_stdout(sys.stderr):                 # it prints a greeting; stdout is the report
            self.model = CATTEncoderOnly(encoder_path=str(model_dir / "encoder.onnx"),
                                         decoder_path=str(model_dir / "decoder.onnx"))

    def __call__(self, halves: list[str]) -> list[str]:
        return [unicodedata.normalize("NFC", h) for h in self.model.do_tashkeel_batch(halves, verbose=False)]


STATS = Counter()


def with_extra(words: list, extra_half: str | None, policy: str = "full") -> list:
    """Add the diacritizer's reading of each word beside the provider's window (see the module docstring).
    CATT leaves some letters without a mark (its "no mark" class), and the prosodic writer reads a letter without a
    mark as sākin, which is not a reading CATT proposed. Policy "full" keeps only fully marked words; "expand" gives
    their unmarked letters each mark, as D-0036 does for a poet's partly marked word (at most two letters); "as-is"
    keeps them unchanged (the first run)."""
    if extra_half is None:
        return words
    extra = R.segment(extra_half)
    if len(extra) != len(words):
        STATS["halves where the diacritizer's words do not line up"] += 1
        return words
    for wc, (d, _) in zip(words, extra):
        if not R.same_letters(d, wc.text) or not R.agrees_with_marks(d, wc.text):
            STATS["diacritizer words rejected (letters or marks differ)"] += 1
            continue
        if policy == "as-is" or R.fully_marked(d):
            ds = [d]
        elif policy == "expand":
            ds = R.expansions(d, PROFILE.expand_unmarked)
            STATS["diacritizer words not fully marked, expanded" if ds else "diacritizer words not fully marked, dropped"] += 1
        else:
            STATS["diacritizer words not fully marked, dropped"] += 1
            continue
        new = [x for x in ds if not any(f.diac == x for f in wc.forms)]
        if not new:
            STATS["diacritizer words already among the readings"] += 1
            continue
        STATS["diacritizer words added"] += 1
        if not wc.forms:
            STATS["diacritizer words added where there was no reading"] += 1
            wc.complete, wc.reason = False, None
        wc.forms = wc.forms + [R.Form(x, PROFILE.window_per_token, float("-inf")) for x in new]
    return words


def ending_variants(diac: str, tanwin: bool) -> list[str]:
    """The diacritizer's reading with its last letter's mark replaced by each short vowel or sukūn, and with
    tanwīn too when asked; shadda kept. None when the word ends on a long vowel letter (its ending is fixed)."""
    from arabic_poetry.verification.camel import render
    from arabic_poetry.verification.prosody import DAMMA, FATHA, KASRA, units
    us = units(diac)
    if not us or (us[-1].ch in "اوىي" and not (us[-1].vowel or us[-1].tanwin or us[-1].sukun or us[-1].shadda)):
        return []
    out = []
    marks = [(v, None, False) for v in (FATHA, DAMMA, KASRA)] + [(None, None, True)]
    if tanwin:
        marks += [(None, v, False) for v in (FATHA, DAMMA, KASRA)]
    for vowel, tan, sukun in marks:
        us[-1].vowel, us[-1].tanwin, us[-1].sukun = vowel, tan, sukun
        r = render(us)
        if r != diac and r not in out:
            out.append(r)
    return out


def with_endings(words: list, tanwin: bool) -> list:
    """D-0040's readings plus, for each word read only by the diacritizer, its ending variants (still incomplete
    coverage: they can add passes, never fails)."""
    for wc in words:
        if wc.only_diacritizer:
            have = {f.diac for f in wc.forms}
            new = [x for x in ending_variants(wc.forms[-1].diac, tanwin) if x not in have]
            STATS["ending variants added"] += len(new)
            wc.forms = wc.forms + [R.Form(x, PROFILE.window_per_token, float("-inf")) for x in new]
    return words


def attribution(g, meter_id, pair, words_pair, first: bool) -> dict:
    """For a pass: how the diacritizer took part. Words with no other reading (it let the half be read at all), and
    its readings inside the passing reading (it supplied the pattern). Evidence for naming a cause (P-0041)."""
    hs, ha = pair
    for sp in hs.patterns:
        for ap in ha.patterns:
            if M.bayt_families(g, meter_id, sp, ap, first):
                used = 0
                for h, p, words in ((hs, sp, words_pair[0]), (ha, ap, words_pair[1])):
                    for wc, d in zip(words, h.evidence[p][0].split(" ")):
                        used += any(f.diac == d and f.score == float("-inf") for f in wc.forms)
                return {"words read only by the diacritizer": sum(w.only_diacritizer for ws in words_pair for w in ws),
                        "diacritizer readings in the passing reading": used}
    return {}


def decide(g, meter_id, pair, first: bool):
    if any(h.reasons and not h.patterns for h in pair):
        return M.UNCERTAIN
    return M.check_meter_existential(g, meter_id, [pair], starts_poem=first).outcome      # P-0056


def main():
    corpus, model_dir = Path(sys.argv[1]), Path(sys.argv[2])
    t0 = time.perf_counter()
    provider, g, catt = camel.CamelMLE(top=PROFILE.retrieval_bound), M.load(), Catt(model_dir)
    report = {"provider": provider.profile, "profile": PROFILE.__dict__, "diacritizer": "catt-tashkeel 1.0.2, eo_model v2",
              "variants": {}, "marks": {}}
    files = sorted(corpus.iterdir(), key=lambda p: unicodedata.normalize("NFC", p.name))
    poems = {unicodedata.normalize("NFC", p.name): bayts(p) for p in files}
    t_catt = time.perf_counter()
    halves = sorted({h for b in poems.values() for pair in b for h in pair})
    bare = {h: R.strip_marks(h) for h in halves}
    dia = dict(zip(halves, catt([bare[h] for h in halves])))
    report["diacritizer_seconds"] = round(time.perf_counter() - t_catt, 1)
    report["halves"] = len(halves)
    # 3. agreement with the poet's marks, word by word
    agree = Counter()
    for h in halves:
        poet, mine = R.segment(h), R.segment(dia[h])
        if len(poet) != len(mine):
            agree["halves not lined up"] += 1
            continue
        for (pw, _), (cw, _) in zip(poet, mine):
            if not any(c in R.MARKS for c in pw):
                continue
            agree["poet-marked words"] += 1
            agree["CATT agrees with every mark"] += R.agrees_with_marks(cw, pw) and R.same_letters(cw, R.strip_marks(pw))
    report["marks"] = dict(agree)
    from arabic_poetry.verification.diacritizer import WithDiacritizer
    package = WithDiacritizer(provider, lambda texts: [dia_by_bare[t] for t in texts], "catt_eo_v2")
    dia_by_bare = {bare[h]: dia[h] for h in halves}
    variants = ("camel", "camel+catt as-is", "camel+catt full", "camel+catt expand", "package")
    if "--endings" in sys.argv[3:]:
        variants = ("package", "package+endings", "package+endings+tanwin")
    if CATT_K > 1:
        import yaml
        from arabic_poetry.verification import diacritizer as D
        dcfg = yaml.safe_load(Path("configs/external/catt-eo.yaml").read_text(encoding="utf-8"))
        package = WithDiacritizer(provider, D.CattEO(dcfg, model_dir), dcfg["name"], alternatives=CATT_K)
        variants = ("package",)
        report["catt alternatives"] = CATT_K
    for variant in variants:
        STATS.clear()
        cache, words_of, wrong_passes = {}, {}, []
        policy = variant.split(" ")[-1]
        for name, bs in poems.items():
            for s, a in bs:
                if variant.startswith("package"):        # the package's path (D-0040): must equal "camel+catt full"
                    ws, wa = R.propose_readings(bare[s], package, PROFILE), R.propose_readings(bare[a], package, PROFILE)
                    if "endings" in variant:
                        ws, wa = with_endings(ws, "tanwin" in variant), with_endings(wa, "tanwin" in variant)
                else:
                    ws = with_extra(R.propose_readings(bare[s], provider, PROFILE), dia[s] if variant != "camel" else None, policy)
                    wa = with_extra(R.propose_readings(bare[a], provider, PROFILE), dia[a] if variant != "camel" else None, policy)
                cache[(s, a)] = (R.half_patterns(bare[s], ws, "sadr", PROFILE), R.half_patterns(bare[a], wa, "ajuz", PROFILE))
                words_of[(s, a)] = (ws, wa)
        rows = {}
        wrong = Counter()
        for name, bs in poems.items():
            for meter_id in ("taweel", "kamil"):
                verdicts = [decide(g, meter_id, cache[b], i == 0) for i, b in enumerate(bs)]
                out = Counter(verdicts)
                if name.startswith(TAWEEL_POEM) and meter_id == "taweel":
                    rows["Ahmed02 taweel"] = {k: out.get(k, 0) for k in ("pass", "fail", "uncertain")}
                else:
                    wrong.update(out)
                    wrong_passes += [{"file": name.split(" ")[0] if name.startswith("Ahmed0") else name[:8], "bayt": i,
                                      "meter": meter_id, **attribution(g, meter_id, cache[b], words_of[b], i == 0)}
                                     for i, (b, v) in enumerate(zip(bs, verdicts)) if v == "pass"]
        rows["wrong-meter checks"] = sum(wrong.values())
        rows["wrong-meter passes"] = wrong.get("pass", 0)
        rows["wrong-meter passes, each"] = wrong_passes
        rows["stats"] = dict(STATS)
        report["variants"][variant] = rows
    report["seconds"] = round(time.perf_counter() - t0, 1)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

"""CAMeL Tools reading providers (03 §5, DES §16). Imported only when a provider is built, so `--help` and the
CLI never import camel_tools. The calima-msa-r13 data are GPL v2: they are downloaded with `camel_data` on each
machine and never copied into this repository or a release.

CAMeL's `diac` is not a full vocalization (measured 23 Dec, P-0029): it leaves the article's lām unmarked and the
sun letter after it without shadda, drops the fatha before a long alif, and gives no case or mood ending where the
analysis leaves case or mood undefined (`cas` or `mod` = "u"). `complete` makes those positions explicit from the
analysis's own features, so the binding-mark rule and the prosodic writer see a full reading. DRAFT, reviewed with
the prosody rules (03 §1).
"""
from __future__ import annotations

import unicodedata

from .prosody import (DAGGER, DAMMA, DAMMATAN, FATHA, FATHATAN, KASRA, KASRATAN, SHADDA, SUKUN, SUN, Unit,
                      units)

LONG_LETTERS = set("اوىي")
NOUNISH = ("noun", "adj", "noun_num", "noun_quant", "adj_comp", "adj_num", "abbrev")
ENCLITIC_TAGS = ("PRON", "_DO")


def render(us: list[Unit]) -> str:
    out = []
    for u in us:
        out.append(u.ch)
        if u.vowel:
            out.append(u.vowel)
        if u.tanwin:
            out.append({FATHA: FATHATAN, DAMMA: DAMMATAN, KASRA: KASRATAN}[u.tanwin])
        if u.shadda:
            out.append(SHADDA)
        if u.sukun:
            out.append(SUKUN)
        if u.dagger:
            out.append(DAGGER)
    return unicodedata.normalize("NFC", "".join(out))


def _morphemes(bw: str) -> list[tuple[str, str]]:
    out = []
    for part in (bw or "").split("+"):
        form, _, tag = part.rpartition("/")
        out.append((form, tag))
    return out


def complete(analysis: dict) -> list[str]:
    """Full readings for one analysis: one, or one per plausible ending where the analysis leaves it open.
    An analysis without a single mark (a back-off guess for an unknown word) gives none."""
    diac = unicodedata.normalize("NFC", analysis.get("diac") or "")
    us = units(diac)
    if not us or (len(us) > 1 and all(u.bare for u in us)):
        return []
    spans, k = [], 0
    for form, tag in _morphemes(analysis.get("bw", "")):
        n = len(units(form))
        spans.append((k, k + n, tag))
        k += n
    if k != len(us):
        spans = [(0, len(us), "")]
    det = next(((a, b) for a, b, tag in spans if tag == "DET" and b - a == 2), None)
    if det:                                                       # the article: sun letter or moon letter
        lam = det[0] + 1
        if lam + 1 < len(us) and us[lam].bare:
            if us[lam + 1].ch in SUN:
                us[lam + 1].shadda = True
            else:
                us[lam].sukun = True
    for i in range(1, len(us)):                                   # a consonant before a long alif has fatha
        u, prev = us[i], us[i - 1]
        if u.ch == "ا" and u.bare and not (det and i == det[0]) and prev.ch not in "اى" \
                and not prev.vowel and not prev.sukun and not prev.tanwin:
            # but the wāw of a plural verb is itself a long ū, and the alif after it is only written («قَالُوا»); in the
            # dual («أَنْ يَدْعُوَا») it is a consonant (P-0080)
            if prev.ch == "و" and i == len(us) - 1 and i > 1 and us[i - 2].vowel == DAMMA and analysis.get("num") != "d":
                continue
            prev.vowel = FATHA
    enclitic = next((a for a, b, tag in reversed(spans) if any(t in tag for t in ENCLITIC_TAGS)), None)
    end = (enclitic if enclitic is not None else len(us)) - 1
    last = us[end] if end >= 0 else None
    mine = "1S" in spans[-1][2] and any(t in spans[-1][2] for t in ENCLITIC_TAGS) and len(us) > 1 and us[-1].ch == "ي" and us[-1].bare \
        and us[-2].vowel == KASRA
    if last is None or last.vowel or last.tanwin or last.sukun or (last.ch in LONG_LETTERS and last.bare):
        said = render(us)
        return [said, said + FATHA] if mine else [said]           # «إِنِّي» and «إِنِّيَ»: verse says either (P-0090)
    if analysis.get("cas") == "u":
        endings = [(DAMMA, None), (FATHA, None), (KASRA, None)]
        if analysis.get("pos") in NOUNISH and analysis.get("stt") == "i" and enclitic is None:
            endings += [(None, DAMMA), (None, FATHA), (None, KASRA)]
    elif analysis.get("mod") == "u":
        endings = [(DAMMA, None), (FATHA, None), (None, None)]
    else:
        endings = [(None, None)]                                  # uninflected: an unmarked end is sākin
    out = []
    for vowel, tanwin in endings:
        last.vowel, last.tanwin, last.sukun = vowel, tanwin, vowel is None and tanwin is None
        r = render(us)
        if r not in out:
            out.append(r)
    return out


class CamelMLE:
    """MLEDisambiguator.pretrained("calima-msa-r13"), returning up to `top` analyses per word, best first, each
    completed into full readings. Each reading carries its analysis's index, so the reading adapter can tell
    whether the retrieval bound was reached."""

    profile = "camel_mle_calima_msa_r13"

    def __init__(self, top: int):
        from camel_tools.disambig.mle import MLEDisambiguator
        self.top = top
        self._d = MLEDisambiguator.pretrained("calima-msa-r13", top=top)

    def analyses(self, words: list[str], top: int):
        if top > self.top:
            raise ValueError(f"built for top={self.top}, asked for {top}")
        out = []
        for dw in self._d.disambiguate(words):
            forms = []
            for i, a in enumerate(dw.analyses[:top]):                    # the same ones a provider built for `top` would give
                forms += [(f, float(a.score), i) for f in complete(a.analysis)]
            out.append(forms)
        return out

"""tools/measurements/one_change.py finds the word whose reading keeps a real half from fitting its meter, replayed on
the mistake it was written for: «أَنَا» read long before another word (P-0074)."""
import importlib.util
from pathlib import Path

import yaml

from arabic_poetry.verification import meter as M
from arabic_poetry.verification import prosody as P
from arabic_poetry.verification import readings as R

REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("one_change", REPO / "tools" / "measurements" / "one_change.py")
O = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(O)
HALF = "صَدِئْتُ وَلَمْ يَصْدَأْ وَمَا أَنَا صَابِرُ"                 # Claude's, in his own marks (D-0050)


class MarksOnly:
    """No analyses: every reading comes from the written marks (D-0027)."""
    profile = "fixture"

    def analyses(self, words, top):
        return [[] for _ in words]


def profile():
    cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    return R.profile_from(cfg, "fixture")


def test_it_names_the_word_the_verifier_misread(monkeypatch):
    before = R.write_word
    monkeypatch.setattr(R, "write_word", lambda *a: [w for w in before(*a) if "PW06" not in w.rules])        # as before P-0074
    poem = {"pageid": 1, "bayts": [[HALF, HALF], ["", HALF]]}
    report = O.search([poem, {**poem, "pageid": 2}, {**poem, "pageid": 3}], {"1": "taweel", "2": "taweel", "3": "neither"},
                      MarksOnly(), profile(), M.load(), bare=False)
    assert report["halves"] == {"not readable": 2, "fits after one change": 2}                          # poem 3 is not measured
    rows = {(r["word"], r["change"]): (r["halves it frees"], r["poems"]) for r in report["words and changes, two poems or more"]}
    assert rows["أنا", "long vowel dropped at the end"] == (2, 2)
    assert R.write_word("أَنَا", P.Junction(True, "short"), None)[0].text == "أَنَا"                       # the writer is put back


def test_every_change_changes_one_letter():
    w = P.write_word("كِتَابٌ", P.Junction(True, "short"), None)[0]
    assert w.pattern == "11010"
    assert {kind: new.pattern for kind, new in O.changes(w)} == {
        "short vowel read long inside": "101010", "long vowel dropped inside": "1110", "sākin letter dropped at the end": "1101",
        "sukūn given a vowel at the end": "11011"}

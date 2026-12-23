"""The reading adapter (03 §5), half patterns (03 §6) and the verifier pipeline (03 §2–3, §9) with a fixed
provider. Readings are those of scansion_examples.json; the provider never sees the requested meter or rawī."""
import inspect

import pytest

from arabic_poetry import records
from arabic_poetry.verification import readings as R
from arabic_poetry.verification import verifier as V

SADR = "بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ"
AJUZ = "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَضْرِبُ"
TABLE = {R.strip_marks(w): [(w, 0.9)] for w in (SADR + " " + AJUZ).split()}
PROFILE = R.Profile(window_per_token=4, retrieval_bound=32, paths_per_half=16)


class Fixed:
    def __init__(self, table):
        self.table, self.calls = table, []

    def analyses(self, words, top):
        self.calls.append(list(words))
        return [list(self.table.get(w, []))[:top] for w in words]


def test_the_worked_example_passes():
    out = V.verify([(SADR, AJUZ)], "taweel", "ب", Fixed(TABLE), PROFILE)
    assert out["meter"] == {"outcome": "pass", "reasons": []} and out["rawi"] == {"outcome": "pass", "reasons": []}
    assert out["eligible"] == "yes" and out["families_reachable"] == ["TAW-A1D2"]
    b = out["bayts"][0]
    assert b["matches"][0]["sadr_feet"] == ["faulu", "mafailun", "faulun", "mafailun_q"]
    assert b["sadr"]["patterns"][0]["prosodic_writing"] == "بِسَيْفِكَ يَعْلُلْحَقْقُ وَلْحَقْقُ أَغْلَبُو".replace(" ", "")


def test_unvocalized_text_is_read_by_the_provider():
    plain = R.strip_marks(SADR), R.strip_marks(AJUZ)
    assert V.verify([plain], "taweel", "ب", Fixed(TABLE), PROFILE)["eligible"] == "yes"


def test_wrong_rawi_and_wrong_meter_fail():
    assert V.verify([(SADR, AJUZ)], "taweel", "ر", Fixed(TABLE), PROFILE)["rawi"] == {"outcome": "fail", "reasons": ["rawi.mismatch"]}
    out = V.verify([(SADR, AJUZ)], "kamil", "ب", Fixed(TABLE), PROFILE)
    assert out["meter"]["outcome"] == "fail" and out["eligible"] == "no"


def test_binding_mark_rule():
    partial = SADR.replace("بِسَيْفِكَ", "بِسَيِفك")                          # kasra written on the yāʾ, ending open
    table = dict(TABLE)
    out = V.verify([(partial, AJUZ)], "taweel", "ب", Fixed(table), PROFILE)   # no analysis carries the kasra
    assert out["meter"] == {"outcome": "uncertain", "reasons": ["vocalization.conflicting_marks"]}
    table["بسيفك"] = [("بِسَيْفِكَ", 0.9), ("بِسَيِفِكَ", 0.1)]                 # one does: the scansion fails
    out = V.verify([(partial, AJUZ)], "taweel", "ب", Fixed(table), PROFILE)
    assert out["meter"] == {"outcome": "fail", "reasons": ["meter.no_allowed_pattern"]}


def test_a_fully_marked_word_is_read_as_written():
    """D-0027: the written marks fix every position, so no provider analysis is needed, and a wrong mark fails."""
    no_provider = Fixed({})
    assert V.verify([(SADR, AJUZ)], "taweel", "ب", no_provider, PROFILE)["eligible"] == "yes"
    wrong = SADR.replace("بِسَيْفِكَ", "بِسَيِفِكَ")
    out = V.verify([(wrong, AJUZ)], "taweel", "ب", no_provider, PROFILE)
    assert out["meter"] == {"outcome": "fail", "reasons": ["meter.no_allowed_pattern"]}
    assert R.fully_marked("وَيُنْصَرُ") and R.fully_marked("الشُّعَرَاءُ") and not R.fully_marked("بِسَيْفكَ")


def test_no_analysis_is_uncertain():
    table = {k: v for k, v in TABLE.items() if k != "أغلب"}
    out = V.verify([(R.strip_marks(SADR), AJUZ)], "taweel", "ب", Fixed(table), PROFILE)
    assert out["meter"] == {"outcome": "uncertain", "reasons": ["vocalization.no_analysis"]} and out["eligible"] == "maybe"


def test_readings_that_disagree_are_uncertain():
    table = dict(TABLE)
    table["يعلو"] = [("يَعْلُو", 0.9), ("يَعْلَوْ", 0.8)]                         # a second reading breaks the foot
    plain = (R.strip_marks(SADR), AJUZ)                    # unmarked, so the written text binds neither reading
    out = V.verify([plain], "taweel", "ب", Fixed(table), PROFILE)
    assert out["meter"] == {"outcome": "uncertain", "reasons": ["vocalization.conflicting_readings"]}
    out = V.verify([(SADR, AJUZ)], "taweel", "ب", Fixed(table), PROFILE)            # the written ḍamma binds
    assert out["meter"]["outcome"] == "pass"


def test_search_limit():
    table = dict(TABLE)
    table["أغلب"] = [("أَغْلَبُ", 0.9), ("أَغْلَبَ", 0.9), ("أَغْلُبُ", 0.8), ("أُغْلِبُ", 0.7), ("أَغْلَبٌ", 0.6)]
    small = R.Profile(window_per_token=4, retrieval_bound=5, paths_per_half=16)
    plain = R.strip_marks(SADR)
    assert R.propose_readings(plain, Fixed(table), small)[-1].complete      # window full, next score lower: closed
    partial = plain.replace("أغلب", "أَغْلَب")          # the marks leave 3 agreeing forms of the 5 retrieved
    words = R.propose_readings(partial, Fixed(table), small)
    assert len(words[-1].forms) == 3 and not words[-1].complete   # bound reached before the window filled up
    out = V.verify([(partial, AJUZ)], "taweel", "ب", Fixed(table), small)
    assert out["meter"]["reasons"] == ["vocalization.search_limit"]


def test_take_window_keeps_ties_and_orders_them():
    forms = [R.Form("ب", 0, 0.5), R.Form("أ", 1, 0.5), R.Form("ج", 2, 0.9), R.Form("د", 3, 0.5)]
    kept, _ = R.take_window(forms, 2)
    assert [f.diac for f in kept] == ["ج", "أ", "ب", "د"]


def test_spelling_map():
    assert R.same_letters("أَكَلَ", "اكل") and not R.same_letters("اكل", "أكل")      # a written hamza binds
    assert R.same_letters("مُسْتَشْفَى", "مستشفي") and R.same_letters("رَحْمَة", "رحمه")
    assert not R.same_letters("رَحْمَة", "رحمهم")


def test_tadwir_and_boundary_uncertain():
    out = V.verify([(SADR + "ـ", AJUZ)], "taweel", "ب", Fixed(TABLE), PROFILE)
    assert out["meter"] == {"outcome": "fail", "reasons": ["meter.tadwir_unsupported"]}
    table = dict(TABLE)
    table["حوالي"] = []
    table["ها"] = []
    table["حواليها"] = [("حَوالَيْها", 0.9)]
    out = V.verify([("بِسَيْفِكَ حوالي", "ها تَضْرِبُ")], "taweel", "ب", Fixed(table), PROFILE)
    assert out["meter"] == {"outcome": "uncertain", "reasons": ["meter.boundary_uncertain"]}


def test_the_provider_never_sees_the_request():
    params = inspect.signature(R.Provider.analyses).parameters
    assert list(params) == ["self", "words", "top"]
    p = Fixed(TABLE)
    V.verify([(SADR, AJUZ)], "taweel", "ب", p, PROFILE)
    assert all("taweel" not in w and w != "ب" for call in p.calls for w in call)


def test_the_evidence_fits_the_report_schema():
    out = V.verify([(SADR, AJUZ)], "taweel", "ب", Fixed(TABLE), PROFILE)
    report = {"schema_version": 1, "pool_id": None, "slot": None, "request_sha256": "0" * 64, "parser_version": "x",
              "ruleset_id": "classical-two-meter", "ruleset_revision": "draft-1", "provider_profile": "fixture",
              "decision_rule": "unanimous_plausible_readings_v1", "structure_ok": True, "length_ok": True,
              "meter": out["meter"], "rawi": out["rawi"], "copy": None, "eligible": out["eligible"],
              "families_reachable": out["families_reachable"], "bayts": out["bayts"],
              "elapsed_ms": {"parse": 0, **out["elapsed_ms"]}}
    records.validate(report, "verification-report")

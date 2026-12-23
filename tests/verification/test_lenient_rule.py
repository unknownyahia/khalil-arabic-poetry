"""The personal project's lenient meter check (D-0036): the existential rule, mark-led readings for words with none,
the profile that switches them on, and the formal report's refusal of it. A fixed provider stands in for CAMeL Tools."""
from pathlib import Path

import pytest
import yaml

from arabic_poetry import records
from arabic_poetry.verification import readings as R
from arabic_poetry.verification import verifier as V

REPO = Path(__file__).resolve().parents[2]
SADR = "بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ"
AJUZ = "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَضْرِبُ"
TABLE = {R.strip_marks(w): [(w, 0.9)] for w in (SADR + " " + AJUZ).split()}
STRICT = R.Profile(8, 32, 256)
LENIENT = R.Profile(8, 32, 256, decision_rule=R.EXISTENTIAL, expand_unmarked=2)


class Fixed:
    def __init__(self, table):
        self.table = table

    def analyses(self, words, top):
        return [list(self.table.get(w, []))[:top] for w in words]


def bare(text):
    return R.strip_marks(text)


def meter(sadr, table, profile, meter_id="taweel"):
    return V.verify([(sadr, AJUZ)], meter_id, "ب", Fixed(table), profile)["meter"]


def test_some_reading_that_scans_is_enough():
    table = dict(TABLE)
    table["أغلب"] = [("أَغْلَبُ", 0.9), ("أُغَلِّبُ", 0.5)]          # the second reading breaks the last foot
    plain = bare(SADR)
    assert meter(plain, table, STRICT) == {"outcome": "uncertain", "reasons": ["vocalization.conflicting_readings"]}
    assert meter(plain, table, LENIENT) == {"outcome": "pass", "reasons": []}


def test_no_reading_in_the_wrong_meter_still_fails():
    assert meter(bare(SADR), TABLE, LENIENT, "kamil")["outcome"] == "fail"


def test_a_word_with_no_reading_gets_readings_from_its_own_marks():
    partly = SADR.replace("أَغْلَبُ", "أَغْلب")                          # two letters left unmarked
    table = {k: v for k, v in TABLE.items() if k != "أغلب"}             # and no analysis for the word
    assert meter(partly, table, R.Profile(8, 32, 256, decision_rule=R.EXISTENTIAL)) == \
        {"outcome": "uncertain", "reasons": ["vocalization.no_analysis"]}
    assert meter(partly, table, LENIENT) == {"outcome": "pass", "reasons": []}
    assert meter(partly, table, R.Profile(8, 32, 256, expand_unmarked=2))["outcome"] != "pass"


def test_expansion_stops_past_its_limit():
    assert R.expansions("أَغْلب", 2) and len(R.expansions("أَغْلب", 2)) == 16
    assert R.expansions("أغلب", 2) == []                                   # four unmarked letters
    table = {k: v for k, v in TABLE.items() if k != "أغلب"}
    assert meter(bare(SADR), table, LENIENT)["outcome"] == "uncertain"


def test_profiles_come_from_the_verifier_configs():
    personal = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    strict = yaml.safe_load((REPO / "configs" / "verification" / "two-meter.yaml").read_text(encoding="utf-8"))
    assert R.profile_from(personal, "p") == R.Profile(8, 32, 256, "p", decision_rule=R.EXISTENTIAL, expand_unmarked=2)
    assert R.profile_from(strict, "p") == R.Profile(4, 32, 16, "p")


def test_the_formal_report_refuses_the_lenient_rule():
    out = V.verify([(SADR, AJUZ)], "taweel", "ب", Fixed(TABLE), LENIENT)
    report = {"schema_version": 1, "pool_id": None, "slot": None, "request_sha256": "0" * 64, "parser_version": "x",
              "ruleset_id": "classical-two-meter", "ruleset_revision": "draft-1", "provider_profile": "fixture",
              "decision_rule": LENIENT.decision_rule, "structure_ok": True, "length_ok": True,
              "meter": out["meter"], "rawi": out["rawi"], "copy": None, "eligible": out["eligible"],
              "families_reachable": out["families_reachable"], "bayts": out["bayts"],
              "elapsed_ms": {"parse": 0, **out["elapsed_ms"]}}
    with pytest.raises(Exception):
        records.validate(report, "verification-report")
    records.validate({**report, "decision_rule": R.UNANIMOUS}, "verification-report")

"""D-0049: Claude rewrites Fanar's poems on the subject, and the studio's chooser keeps a bayt only if it passes in
Claude's own marks. No key and no credit: the answers are written here, and a provider with no analyses stands in for
CAMeL Tools, so every reading comes from the marks alone (D-0027). The cases are the ways a rewritten bayt can fail
the studio: marks that break the meter on letters that scan in other marks (P-0066), a rhyme word used before
(D-0044), a ḍarb other than the poem's, and a half of real verse (P-0060); then the second round that tells Claude
what failed, sent by the same ask command, and a bayt that fails every version keeping Fanar's."""
import json
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "llm"))

import claude_edit as E  # noqa: E402
from arabic_poetry.generation import copies  # noqa: E402
from arabic_poetry.studio.app import Studio  # noqa: E402
from arabic_poetry.verification import readings as R  # noqa: E402

GOOD = ["بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ", "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَضْرِبُ"]
STRAINED = [GOOD[0].replace("يَعْلُو", "يَعَلُو"), GOOD[1]]          # the same letters, marks that break the meter
SECOND = ["بِعَزْمِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ", "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَطْلُبُ"]
OTHER_DARB = ["أَعَزُّ مَكَانٍ فِي الدُّنَى ظَهْرُ سَابِحٍ", "وَخَيْرُ صَدِيقٍ فِي الزَّمَانِ كِتَابُ"]   # ends on فعولن
REAL = ["أَعَزُّ مَكَانٍ فِي الدُّنَى سَرْجُ سَابِحٍ", "وَخَيْرُ جَلِيسٍ فِي الزَّمَانِ كِتَابُ"]     # al-Mutanabbī
DRAFT = [[R.strip_marks(h) for h in GOOD], ["قصيدة فنار في بيتها الثاني", "عجز لا يعرف الموضوع"]]


class Fixed:
    profile = "fixture"

    def analyses(self, words, top):
        return [[] for _ in words]


def studio():
    pytest.importorskip("torch")         # the studio loads Fanar's settings; these run where torch is (P-0034)
    cfg = yaml.safe_load((REPO / "configs" / "external" / "fanar-2-diwan.yaml").read_text(encoding="utf-8"))
    prof = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    return Studio(cfg, prof, None, Fixed(), "cpu", {"known_halves": [copies.key(h) for h in REAL]})


def poem():
    return {"request_id": "dev-readiness-01", "draw": 0, "lines": DRAFT,
            "request": {"bayt_count": 2, "meter_id": "taweel", "rawi": "ب", "subject": "رحلة القافلة عبر الصحراء"}}


def answer(rid, bayts, note="قصيدة عن القافلة"):
    text = json.dumps({"bayts": [{"position": k, "from_draft": fd,
                                  "versions": [{"sadr": s, "ajuz": a, "feet": "…"} for s, a in vs]}
                                 for k, fd, vs in bayts], "note": note}, ensure_ascii=False)
    return {"id": rid, "stop_reason": "end_turn", "usd": 0.05, "text": text}


def prepared(tmp_path):
    src = tmp_path / "poems.jsonl"
    other = {**poem(), "draw": 2}
    src.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in (poem(), other)), encoding="utf-8")
    out = tmp_path / "requests.jsonl"
    assert E.prepare(src, out, 2) == {"requests": 1}                          # draw 2 is past --draws
    return [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()]


def test_a_request_holds_the_subject_and_fanars_poem(tmp_path):
    settings, item = prepared(tmp_path)
    assert settings["schema"] == E.SCHEMA and settings["system"] == E.SYSTEM and settings["model"] == "claude-opus-5-6"
    assert item["id"] == "01.0" and "«رحلة القافلة عبر الصحراء»" in item["user"] and "الطويل" in item["user"]
    assert f"1. {DRAFT[0][0]} ⁂ {DRAFT[0][1]}" in item["user"] and "Rewrite all 2 bayts." in item["user"]


def test_only_a_version_that_passes_in_its_own_marks_is_kept_and_the_rest_go_back_with_reasons(tmp_path):
    requests = prepared(tmp_path)
    first = answer("01.0", [(1, "edited", [STRAINED, GOOD]), (2, "replaced", [GOOD, OTHER_DARB, REAL])])
    st = studio()
    out, more = E.assess(requests, {"01.0": first}, {("dev-readiness-01", 0): poem()}, st)
    b1, b2 = out["rows"][0]["bayts"]
    assert b1["source"] == "claude round 1 version 2" and b1["pair"] == GOOD and b1["from_draft"] == "edited"
    assert "reads" in b1["tried"][0]["why"] and "no form of الطويل's ṣadr" in b1["tried"][0]["why"]
    assert b2["source"] == "fanar" and b2["pair"] == DRAFT[1]                  # nothing passed: Fanar's bayt stays
    reasons = [t["why"] for t in b2["tried"]]
    assert "«تضرب» ends another bayt" in reasons[0]
    assert "not with the same ending" in reasons[1]
    assert reasons[2] == "a half repeats a half of known verse"
    assert [m["id"] for m in more] == ["01.0.r2"] and out["second_round_requests_added"] == 1
    ask = more[0]["user"]
    assert f"1. {GOOD[0]} ⁂ {GOOD[1]}" in ask and "Write bayt 2 again" in ask and "Answer for bayt 2 only." in ask
    assert all(f"{s} ⁂ {a}: {w}" in ask for (s, a), w in zip([GOOD, OTHER_DARB, REAL], reasons))
    assert out["counts"]["round 1 versions"] == 5 and out["counts"]["round 1 versions passing"] == 1

    second = answer("01.0.r2", [(2, "replaced", [SECOND])])
    out, more = E.assess(requests + more, {"01.0": first, "01.0.r2": second}, {("dev-readiness-01", 0): poem()}, st)
    b1, b2 = out["rows"][0]["bayts"]
    assert b2["source"] == "claude round 2 version 1" and b2["pair"] == SECOND and more == []
    assert out["rows"][0]["whole_in_marks"] == {"meter": "pass", "rawi": "pass"} and out["usd"] == 0.1
    assert out["counts"]["bayts from claude round 2"] == 1 and out["poems"] == 1


def test_an_answer_that_did_not_end_normally_is_not_used(tmp_path):
    requests = prepared(tmp_path)
    cut = {**answer("01.0", [(1, "kept", [GOOD])]), "stop_reason": "max_tokens"}
    out, more = E.assess(requests, {"01.0": cut}, {("dev-readiness-01", 0): poem()}, studio())
    assert out["rows"][0]["problem"] == "no usable answer" and more == []

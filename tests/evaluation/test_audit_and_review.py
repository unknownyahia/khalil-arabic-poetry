"""Pilot audits (05 §3) and the blind review (05 §4, 06 §5)."""
import itertools

import pytest

from arabic_poetry import states
from arabic_poetry.evaluation import audit, review


def _requests():
    return [{"request_id": f"pilot-{m}{i:02d}", "sampling_stratum": f"{m}.common.len2", "request": {"meter_id": m}}
            for m in ("taweel", "kamil") for i in range(12)]


def test_audit_sample_is_five_per_meter_and_deterministic():
    a = audit.audit_requests(_requests(), protocol_seed=7)
    assert len(a) == 10 and sum(x.startswith("pilot-taweel") for x in a) == 5
    assert a == audit.audit_requests(list(reversed(_requests())), protocol_seed=7)
    assert a != audit.audit_requests(_requests(), protocol_seed=8)


@pytest.mark.parametrize("truths,expected", [(["invalid", "valid"], "present"), (["invalid", "failed_operationally"], "absent"),
                                             (["invalid", "unknown"], "indeterminate"), ([], "indeterminate")])
def test_availability(truths, expected):
    assert audit.availability(truths) == expected


def test_verdict_sample_caps_each_disposition():
    cands = [{"pool_id": f"pool-{i:016x}", "slot": s, "disposition": d}
             for i, (s, d) in enumerate(itertools.product(range(4), ["pass"] * 3 + ["fail"]))]
    out = audit.verdict_sample(cands, "run-20261223T000000Z-0000abcd")
    assert len(out["pass"]) == 8 and len(out["fail"]) == 4
    assert audit.disposition("token_limit", True, True, True, "yes") is None
    assert audit.disposition("eos", True, False, True, None) == "fail"
    assert audit.disposition("eos", True, True, True, "maybe") == "uncertain"


def _served():
    text, digest = "أ || ب\nج || د", "a" * 64
    return [{"request_id": "pilot-x", "schedule_id": f"sch-{i:016x}", "subject": "موضوع", "display_text": text,
             "display_sha256": digest} for i in range(2)]                  # two arms, identical bytes


def test_identical_displays_share_one_item_per_role():
    ids = iter(f"b-{c * 16}" for c in "abcdefgh")
    items, mapping = review.make_items(_served(), ("literary_rater", "prosody_reader"), "r1", "batch-1", lambda: next(ids))
    assert len(items) == 2 and all(len(v) == 2 for v in mapping.values())
    prosody = next(i for i in items if i["role"] == "prosody_reader")
    assert "subject" not in prosody                                         # prosody items show only the text


def test_assignment_order_and_exclusions():
    roster = [{"rater_id": f"r-{i:08d}", "roles": {"literary_rater", "prosody_reader"},
               "excluded": {"qualification"} if i == 2 else set()} for i in range(6)]
    item = {"blind_id": "b-" + "a" * 16, "role": "literary_rater"}
    a = review.assign(item, roster, review_seed=3)
    assert len(a["raters"]) == 3 and a["reserve"] not in a["raters"]
    q = review.assign({**item, "role": "prosody_reader"}, roster, 3, kind="qualification")
    assert "r-00000002" not in q["raters"] + [q["adjudicator"]] and len(q["raters"]) == 2
    with pytest.raises(ValueError):
        review.assign(item, roster[:3], 3)
    ids = [f"b-{c * 16}" for c in "abcd"]
    assert review.order(ids, 3, "batch-1", "r-00000001") == review.order(list(reversed(ids)), 3, "batch-1", "r-00000001")


def _rating(rev=1, supersedes=None, fluency=4):
    r = {"schema_version": 1, "blind_id": "b-" + "a" * 16, "rater_id": "r-00000001", "role": "literary_rater",
         "revision": rev, "active": True, "rubric_version": "r1", "judgment_status": "complete",
         "submitted_at": "2026-12-23T07:00:00.000Z", "elapsed_s": 60,
         "literary": {"subject_fit": 4, "fluency": fluency, "coherence": 4, "craft": 4}}
    if supersedes:
        r["supersedes_revision"] = supersedes
    return r


def test_import_rules():
    assignments = {"b-" + "a" * 16: {"raters": ["r-00000001", "r-00000002", "r-00000003"], "reserve": "r-00000004"}}
    rs = review.import_rating([], _rating(), assignments, "r1", {"r-00000001"})
    assert review.import_rating(rs, _rating(), assignments, "r1", {"r-00000001"}) == rs          # identical: no-op
    rs2 = review.import_rating(rs, _rating(2, 1, fluency=5), assignments, "r1", {"r-00000001"})
    assert [r["active"] for r in rs2] == [False, True]
    for bad in (dict(consented=set()), dict(rubric="r2"), dict(assign={})):
        with pytest.raises(review.ImportRefused):
            review.import_rating([], _rating(), bad.get("assign", assignments), bad.get("rubric", "r1"),
                                 bad.get("consented", {"r-00000001"}))
    with pytest.raises(review.ImportRefused):
        review.import_rating(rs, _rating(3, 1), assignments, "r1", {"r-00000001"})              # skips a revision


def test_item_states_follow_the_role():
    s = "created"
    for e in ("packet_exported", "ratings_complete"):
        s = review.advance(s, e, "literary_rater")
    assert review.advance(s, "scoring_cutoff", "literary_rater") == "sealed"
    with pytest.raises(states.InvalidTransition):
        review.advance("rated", "scoring_cutoff", "prosody_reader")                             # resolve first
    assert review.advance("rated", "readers_disagree_or_uncertain", "prosody_reader") == "adjudication_pending"
    assert review.advance("reserve_requested", "scoring_cutoff", "literary_rater") == "sealed_missing"

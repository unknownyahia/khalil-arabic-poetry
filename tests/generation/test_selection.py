import pytest

from arabic_poetry.domain import derive_seed
from arabic_poetry.generation import selection as sel
from conftest import load

F = load("selection_cases")


def _pool(case):
    return [sel.SlotView(slot=s["index"], status=s["stop"], payload_nonempty=s.get("payload_nonempty", True),
                         structure_ok=(s.get("parse") or {}).get("structure_ok", False),
                         length_ok=(s.get("parse") or {}).get("length_ok", False),
                         logp_sum=s.get("logp_sum"), content_tokens=s.get("content_tokens", 0),
                         checks={g: s[g] for g in ("meter", "rawi", "copy") if g in s},
                         subject_score=s.get("subject_score"))
            for s in case["slots"]]


@pytest.mark.parametrize("case", F["cases"], ids=[c["pool"] for c in F["cases"]])
def test_every_arm(case):
    pool, exp = _pool(case), case["expected"]
    request_id = f"pilot-{F['cases'].index(case) + 1:04d}"
    got = {
        "likelihood": sel.select("likelihood", pool, copy_gate=False),
        "likelihood_permissive": sel.select("likelihood_permissive", pool, copy_gate=False),
        "verified": sel.select("verified", pool, copy_gate=False),
        "ablation_format_only": sel.select("ablation_format_only", pool, copy_gate=False),
        "ablation_no_meter": sel.select("ablation_no_meter", pool, copy_gate=False),
        "ablation_no_rawi": sel.select("ablation_no_rawi", pool, copy_gate=False),
        "single_draw_slot0": sel.select("single_draw", pool, copy_gate=False),
        "random": sel.select("random", pool, copy_gate=False, protocol_seed=7, request_id=request_id, replicate=0),
    }
    for arm, outcome in got.items():
        assert (outcome.slot, outcome.served, outcome.outcome) == (
            exp[arm]["selected_slot"], exp[arm]["served"], exp[arm]["outcome"]), arm
    assert derive_seed("random_selector", protocol_seed=7, request_id=request_id, replicate=0) == \
        exp["random"]["random_seed63"]


def test_missing_assessment_is_selector_input_failure():
    s = sel.SlotView(0, "eos", True, True, True, -1.0, 4, {"meter": "pass"}, 0.5)
    assert sel.verified([s], ("meter", "rawi")).outcome == "selector_input_failure"


def test_an_eligible_candidate_without_a_subject_score_is_selector_input_failure():
    """P-0032 replayed: the verified arm met an eligible slot whose subject score was absent and raised TypeError
    (`-None`) instead of completing the row (06 §3)."""
    s = sel.SlotView(0, "eos", True, True, True, -1.0, 4, {"meter": "pass", "rawi": "pass"}, None)
    assert sel.verified([s], ("meter", "rawi")).outcome == "selector_input_failure"
    failing = sel.SlotView(1, "eos", True, True, True, -1.0, 4, {"meter": "fail", "rawi": "pass"}, None)
    assert sel.verified([failing], ("rawi",)).outcome == "selector_input_failure"      # an ablation arm's gates
    assert sel.verified([failing], ("meter", "rawi")).outcome == "no_eligible_candidate"


def test_a_likelihood_candidate_without_its_score_is_selector_input_failure():
    """P-0032 replayed: a scorable slot without its likelihood score made `mean_logprob` divide None."""
    s = sel.SlotView(0, "eos", True, True, True, None, 4)
    assert sel.likelihood([s]).outcome == "selector_input_failure"
    assert sel.likelihood([sel.SlotView(0, "eos", True, True, True, None, 0)]).outcome == "no_normal_completion"


def test_copy_gate_only_in_the_full_profile():
    assert sel.gates_for("verified", copy_gate=False) == ("meter", "rawi")
    assert sel.gates_for("verified", copy_gate=True) == ("meter", "rawi", "copy")
    assert sel.gates_for("ablation_format_only", copy_gate=False) == ()

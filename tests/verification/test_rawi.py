"""The rawī (03 §9) against rawi_cases.draft.json. Binding: rawi, suffix, rule, outcome and reason; ridf and
pilot_inventory where a case gives them. Commentary fields (lengthening, confirm, note) are not compared (P-0028).
The RW10 cases replay P-0064: a long ī or ū written out at the end was taken for the rawī."""
import pytest

from arabic_poetry.verification.rawi import Rawi, check_rawi, rawi_of
from conftest import load

F = load("rawi_cases.draft")


@pytest.mark.parametrize("case", F["cases"], ids=[c["id"] for c in F["cases"]])
def test_rawi_cases(case):
    r, e = rawi_of(case["ending"]), case["expected"]
    assert (r.letter, r.rule) == (e["rawi"], e["rule"])
    if "suffix" in e:
        assert r.suffix == e["suffix"]
    if "outcome" in e:
        assert (e["outcome"], r.reason) == ("uncertain", e["reason"]) and r.letter is None
    if "ridf" in e:
        assert r.ridf == e["ridf"]
    if "pilot_inventory" in e:
        assert r.in_pilot_inventory == e["pilot_inventory"]


def test_poem_outcome():
    b, r = Rawi("ب", "", "RW01"), Rawi("ر", "", "RW01")
    unclear = Rawi(None, "", "RW08", "rawi.ambiguous_suffix")
    assert check_rawi("ب", [[b], [b]]) == ("pass", [])
    assert check_rawi("ب", [[b], [r]]) == ("fail", ["rawi.mismatch"])
    assert check_rawi("ب", [[b], [b, r]]) == ("uncertain", ["vocalization.conflicting_readings"])
    assert check_rawi("ب", [[b], [unclear]]) == ("uncertain", ["rawi.ambiguous_suffix"])
    assert check_rawi("ب", [[b], [unclear], [r]]) == ("fail", ["rawi.mismatch"])

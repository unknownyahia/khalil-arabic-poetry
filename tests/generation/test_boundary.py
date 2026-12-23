import pytest

from arabic_poetry.generation.boundary import BoundaryTracker, result
from conftest import load

F = load("boundary_cases")


@pytest.mark.parametrize("case", F["cases"], ids=[c["id"] for c in F["cases"]])
def test_boundary(case):
    t = BoundaryTracker(case["requested_lines"])
    stop = None
    for chunk in case["chunks"]:
        stop = t.feed(chunk)
        if stop:
            break
    exp = case["expected"]
    if stop is None and case["terminal_input"] == "none":
        assert exp["stop"] is None
        return
    stop = stop or t.finish(case["terminal_input"])
    r = result(t.text, stop)
    got = {k: getattr(r, k) for k in ("stop", "payload", "payload_nonempty", "leading_blank_lines", "suffix",
                                      "payload_start_byte", "payload_end_byte", "delivery_eligible")}
    assert got == {k: exp[k] for k in got}

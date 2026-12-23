"""arabic_one_example_v1 (02 §1): the example sits between the format line and الأبيات:, and its text comes from the
remedy record, never from code. The bayts below are placeholders written for this test, not an approved example."""
import pytest

from arabic_poetry.generation import prompts
from arabic_poetry.requests import Request

REQ = Request("هدوء البحر عند الفجر", "taweel", "ب", 2)
RECORD = {"remedy": "one_example", "example": {"bayts": [["سطر أول للمثال", "وسطر ثان له"], ["سطر ثالث للمثال", "وسطر رابع له"]]}}


def test_layout():
    zero = prompts.render_zero_shot_v1(REQ)
    one = prompts.renderer("arabic_one_example_v1", RECORD)(REQ)
    head, tail = zero.rsplit("الأبيات:\n", 1)
    assert tail == "" and one == head + "مثال:\nسطر أول للمثال || وسطر ثان له\nسطر ثالث للمثال || وسطر رابع له\nالأبيات:\n"


@pytest.mark.parametrize("bad", [
    {"example": {"bayts": [["أ", "ب"]]}},                                   # one bayt
    {"example": {"bayts": [["أ || ج", "ب"], ["د", "ه"]]}},                   # a separator inside a half
    {"example": {"bayts": [["أ", ""], ["د", "ه"]]}},                         # an empty half
    {},
])
def test_bad_records_are_refused(bad):
    with pytest.raises(ValueError):
        prompts.renderer("arabic_one_example_v1", bad)


def test_the_example_never_comes_from_code():
    with pytest.raises(ValueError):
        prompts.renderer("arabic_one_example_v1")
    assert prompts.renderer("arabic_zero_shot_v1") is prompts.render_zero_shot_v1

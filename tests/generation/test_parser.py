import pytest

from arabic_poetry.verification.parser import display_bytes, parse_payload
from conftest import load

F = load("parser_cases")


@pytest.mark.parametrize("case", F["cases"], ids=[c["id"] for c in F["cases"]])
def test_parser(case):
    r = parse_payload(case["payload"], case["requested"])
    got = {k: getattr(r, k) for k in ("structure_ok", "actual_bayt_count", "well_formed_lines", "length_ok",
                                      "reasons", "malformed_lines")}
    assert got == case["expected"]


def test_display_bytes_are_canonical():
    r = parse_payload("طابَ الهَوى ||  بَدا القَمَرُ\r\nمَرَّ النَّسيمُ || صَفا الخَبَرُ\n", 2)
    assert display_bytes(r) == "طابَ الهَوى || بَدا القَمَرُ\nمَرَّ النَّسيمُ || صَفا الخَبَرُ".encode("utf-8")

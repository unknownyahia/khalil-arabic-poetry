import pytest

from arabic_poetry.data import text


def test_canonical_trims_collapses_and_records_repairs():
    """P-0027: each trimmed end is its own row, with the exact spans."""
    raw = "  بَدا   القَمَرُ "
    out, reps = text.canonical_half(raw)
    assert out == "بَدا القَمَرُ"
    # 18 code points with harakāt; spaces at 0, 1, 6, 7, 8 and 17. Spans are in the text before each repair.
    assert [(r.kind, r.before, r.after) for r in reps] == [("trim", (0, 2), (0, 0)), ("trim", (15, 16), (15, 15)),
                                                           ("collapse", (4, 7), (4, 5))]
    assert text.canonical_half("بَدا")[1] == []


def test_canonical_nfc_is_a_repair():
    out, reps = text.canonical_half("أمل".encode("utf-8").decode("utf-8").replace("أ", "ا\u0654"))
    assert out == "أمل" and reps[0].kind == "nfc"


@pytest.mark.parametrize("bad", ["بحر\tليل", "بحر\u00a0ليل", "بحر\u200cليل", "بحر\ufffd", "بحر\u0007"])
def test_illegal_characters_quarantine(bad):
    with pytest.raises(text.IllegalCharacter):
        text.canonical_half(bad)


def test_match_view_and_folds():
    assert text.match_view("بَدا، القَمَرُ!") == "بدا القمر"
    assert text.match_view("أحمد إلى آمنة", fold=True) == "احمد الي امنه"
    assert text.match_view("قمـــر") == "قمر"


def test_keys_and_digest():
    b = [{"sadr": "بَدا القَمَرُ", "ajuz": "صَفا الخَبَرُ"}]
    assert text.poem_key(b) == "بدا القمر || صفا الخبر"
    assert len(text.key_digest(text.poem_key(b))) == 64


def test_split_markers_and_vocalization():
    assert text.split_marked("قمـ") and text.split_marked("-قمر") and not text.split_marked("قمر")
    assert text.vocalization_condition(*text.marked_share("بَدا القَمَرُ")) == "full"
    assert text.vocalization_condition(*text.marked_share("بدا القمر")) == "unvocalized"

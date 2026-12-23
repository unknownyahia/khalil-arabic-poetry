"""Training examples (07 §1) with a character tokenizer stand-in: no torch needed."""
import io
import zipfile

import pytest

from arabic_poetry.domain import example_id
from arabic_poetry.generation.prompts import render_zero_shot_v1
from arabic_poetry.requests import Request
from arabic_poetry.training import examples as E

SADR = "بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ"
AJUZ = "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَضْرِبُ"


def tok(text, add_special_tokens=False):
    return {"input_ids": ([0] if add_special_tokens else []) + [ord(c) for c in text]}


def label(value):
    return {"original": value, "canonical": value, "method": "source_supplied", "actor": "test",
            "confidence": "reliable", "review_status": "not_reviewed"}


def poem(n, pid="poem-0000000000000001"):
    return {"poem_id": pid, "record_version": 1, "meter": label("taweel"), "rawi": label("ب"),
            "bayts": [{"sadr": SADR, "ajuz": AJUZ}] * n}


KW = {"add_special_tokens": False, "eos_id": 1, "tokenizer_sha256": "e" * 64, "max_train_context": 10_000}


@pytest.mark.parametrize("n,expected", [(1, []), (2, [(0, 2)]), (3, [(0, 3)]), (5, [(0, 4)])])
def test_short_poems_give_one_opening_excerpt(n, expected):
    assert E.excerpts("p-1", 1, n) == expected


def test_long_poems_add_one_later_two_bayt_excerpt():
    for n in range(8, 20):
        opening, later = E.excerpts(f"p-{n}", 1, n)
        assert opening == (0, 4) and later[1] - later[0] == 2 and 4 <= later[0] and later[1] <= n and later[0] % 2 == 0
    assert E.excerpts("p-9", 1, 9) == E.excerpts("p-9", 1, 9)                 # derived, not random


def test_tokens_match_inference_and_labels_mask_the_prompt():
    row, (prompt, target) = E.build_example(poem(2), (0, 2), "رحلة القافلة عبر الصحراء", "train", "clu-0000000000000001",
                                            tok, **KW)
    req = Request("رحلة القافلة عبر الصحراء", "taweel", "ب", 2)
    assert prompt == tok(render_zero_shot_v1(req))["input_ids"]                # identical to inference
    assert "".join(map(chr, target)) == f"{SADR} || {AJUZ}\n{SADR} || {AJUZ}"     # no terminal LF
    seq = E.sequences(prompt, target, 1)
    assert seq["input_ids"][-1] == 1 and seq["labels"][: len(prompt)] == [-100] * len(prompt)
    assert seq["labels"][len(prompt):] == target + [1]
    assert row["example_id"] == example_id("poem-0000000000000001", (0, 2), 1)
    assert row["supervised_tokens"] == len(target) + 1


def test_an_opening_excerpt_over_the_context_is_shortened_once_then_omitted():
    long_poem = poem(4)
    full = sum(len(x) for x in E.build_example(long_poem, (0, 4), "رحلة", "train", "clu-0000000000000001", tok, **KW)[1]) + 1
    two = sum(len(x) for x in E.build_example(long_poem, (0, 2), "رحلة", "train", "clu-0000000000000001", tok, **KW)[1]) + 1
    row, _ = E.build_example(long_poem, (0, 4), "رحلة", "train", "clu-0000000000000001", tok, **{**KW, "max_train_context": two})
    assert row["bayt_range"] == [0, 2] and row["request"]["bayt_count"] == 2 and two < full
    row, omitted = E.build_example(long_poem, (0, 4), "رحلة", "train", "clu-0000000000000001", tok, **{**KW, "max_train_context": two - 1})
    assert row is None and omitted == {"poem_id": "poem-0000000000000001", "bayt_range": [0, 2],
                                       "reason": "context_overflow", "tokens": two}
    row, omitted = E.build_example(poem(10), (4, 6), "رحلة", "train", "clu-0000000000000001", tok, **{**KW, "max_train_context": 10})
    assert row is None and omitted["reason"] == "context_overflow"              # a later excerpt is not shortened


def test_out_of_scope_requests_and_missing_subjects_are_omitted_with_reasons():
    other = {**poem(2), "meter": label("basit")}
    assert E.build_example(other, (0, 2), "رحلة", "train", "clu-0000000000000001", tok, **KW)[1]["reason"] == "request_invalid"
    rows, arrays, omitted = E.build_all([poem(2), poem(2, "poem-0000000000000002")],
                                        {("poem-0000000000000001", 1): ("train", "clu-0000000000000001"),
                                         ("poem-0000000000000002", 1): ("validation", "clu-0000000000000002")},
                                        {("poem-0000000000000001", 1, 0, 2): "رحلة القافلة"}, tok, **KW)
    assert [r["partition"] for r in rows] == ["train"] and omitted[0]["reason"] == "subject_missing"
    assert E.report(rows, omitted) == {"examples": {"train": 1}, "by_meter": {"train.taweel": 1},
                                       "by_bayt_count": {"train.2": 1}, "omitted": {"subject_missing": 1}}


def test_npz_is_byte_stable_and_loads_back():
    pytest.importorskip("numpy")
    arrays = {"ex-0000000000000002": ([5, 6], [7, 8, 9]), "ex-0000000000000001": ([1], [2])}
    data = E.npz_bytes(arrays)
    assert data == E.npz_bytes(dict(reversed(list(arrays.items()))))
    assert all(i.compress_type == zipfile.ZIP_STORED and i.date_time == (1980, 1, 1, 0, 0, 0)
               for i in zipfile.ZipFile(io.BytesIO(data)).infolist())
    assert E.load_npz(data) == {k: (list(a), list(b)) for k, (a, b) in arrays.items()}

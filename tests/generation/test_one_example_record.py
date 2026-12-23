"""The one-example remedy record (D-0035) is the output of tools/remedies/make_one_example.py on the fetched Wikisource
page, byte for byte, so its example cannot be typed or edited by hand (P-0001), and it is a valid record for the
one-example prompt (02 §1)."""
import contextlib
import importlib.util
import io
from pathlib import Path

import yaml

from arabic_poetry.generation import prompts

REPO = Path(__file__).resolve().parents[2]
RECORD = REPO / "data" / "remedies" / "one-example-v1.yaml"
SOURCE = REPO / "data" / "remedies" / "sources" / "dimashq.wiki"
spec = importlib.util.spec_from_file_location("make_one_example", REPO / "tools" / "remedies" / "make_one_example.py")
make = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make)


def test_the_record_is_rebuilt_from_its_source_byte_for_byte():
    record = yaml.safe_load(RECORD.read_text(encoding="utf-8"))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        make.main(str(SOURCE), "دمشق", record["source"]["fetched_on"])
    assert out.getvalue().encode("utf-8") == RECORD.read_bytes()


def test_the_record_is_a_valid_one_example_record():
    record = yaml.safe_load(RECORD.read_text(encoding="utf-8"))
    assert len(prompts.example_lines(record)) == 2
    assert record["source"]["decision"] == "D-0035"


def test_a_hand_edited_example_no_longer_matches(tmp_path):
    edited = RECORD.read_text(encoding="utf-8").replace("أَرَقُّ", "أَرَقٌّ")
    assert edited != RECORD.read_text(encoding="utf-8")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        make.main(str(SOURCE), "دمشق", "2026-12-23")
    assert out.getvalue() != edited

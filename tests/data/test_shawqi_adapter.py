"""Runs only where the Shawqi files are held (KHALIL_CORPUS or Poetry/AhmedShawqi); skipped in CI. Prints counts,
never text."""
import os
import unicodedata
from pathlib import Path

import pytest
import yaml

from arabic_poetry.data import prepare, registry, shawqi
from conftest import load

REPO = Path(__file__).resolve().parents[2]
CORPUS = Path(os.environ.get("KHALIL_CORPUS", REPO / "Poetry" / "AhmedShawqi"))
F = load("shawqi_adapter_expected")
pytestmark = pytest.mark.skipif(not CORPUS.is_dir(), reason="the Shawqi files are not on this machine")


def _on_disk(display_name):
    for p in CORPUS.iterdir():
        if unicodedata.normalize("NFC", p.name) == display_name:
            return p


@pytest.mark.parametrize("exp", F["files"], ids=[f["poem_id"] for f in F["files"]])
def test_adapter_matches_the_fixture(exp):
    path = _on_disk(exp["display_name"])
    data = path.read_bytes()
    u = shawqi.split_file("shawqi-local", path.name, data, data.decode("utf-8"))
    raws = [h[0] for h in u.halves]
    got = {"display_name": u.display_name, "bytes": len(data), "physical_lines": u.physical_lines, "crlf": u.crlf,
           "terminal_newline": u.terminal_newline, "candidate_pairs": len(u.halves) // 2, "poem_id": u.poem_id,
           "first_pair": {"source_lines": [u.halves[0][2], u.halves[1][2]],
                          "source_bytes": [list(u.halves[0][1]), list(u.halves[1][1])]},
           "lines_with_surrounding_space": [i + 1 for i, r in enumerate(raws) if r != r.strip()],
           "nfc_changed_lines": sum(unicodedata.normalize("NFC", r) != r for r in raws)}
    assert got == {k: exp[k] for k in got}
    record, _, q = prepare.build_record(u, yaml.safe_load((REPO / "data" / "sources.yaml").read_text(encoding="utf-8"))[0],
                                        exp["sha256"])
    assert q is None and record["pairing_status"] == exp["pairing_status"]
    assert {(b["boundary_kind"], b["boundary_source"]) for b in record["bayts"]} == {(exp["boundary_kind"], exp["boundary_source"])}


def test_prepare_local_fixture_reconciles():
    sources = registry.load_sources(REPO / "data" / "sources.yaml")
    files, summary = prepare.prepare(sources, CORPUS.parent.parent, local_fixture=True)
    assert summary["poems"] == 5 and summary["bayts"] == F["totals"]["pairs"] and summary["use"] == "fixture_only"
    assert summary["quarantined"] == 0

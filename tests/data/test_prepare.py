import json

import pytest

from arabic_poetry import records
from arabic_poetry.data import prepare, registry
from data_helpers import P1, P2, text_of, write_source


def _run(tmp_path, files, **kw):
    sources = registry.load_sources(write_source(tmp_path, files, **kw))
    return prepare.prepare(sources, tmp_path, local_fixture=False)


def _jsonl(data):
    return [json.loads(x) for x in data.decode("utf-8").splitlines()]


def test_poems_repairs_and_reconciliation(tmp_path):
    """Also guards P-0027: both trimmed ends and the collapsed run are separate repair rows."""
    spaced = text_of(P2).replace(P2[0][1], "  " + P2[0][1].replace(" ", "   ", 1) + " ")
    files, summary = _run(tmp_path, {"one.txt": text_of(P1), "two.txt": spaced})
    poems = _jsonl(files["poems.jsonl"])
    assert summary == {"poems": 2, "quarantined": 0, "repairs": 3, "bayts": 7}
    assert [p["poem_id"] for p in poems] == sorted(p["poem_id"] for p in poems)
    for p in poems:
        records.validate(p, "poem-record")
        assert p["content_sha256"] == prepare.content_digest(p)
        assert p["pairing_status"] == "pending_edition_check" and p["meter"]["confidence"] == "questionable"
    two = next(p for p in poems if p["source"]["record_locator"] == "two.txt")
    assert two["bayts"][0]["ajuz"] == P2[0][1]
    assert two["bayts"][0]["source_lines"] == [1, 2]
    assert sorted(r["kind"] for r in _jsonl(files["repairs.jsonl"])) == ["collapse", "trim", "trim"]
    recon = json.loads(files["reconciliation.json"])
    assert recon["input_units"] == recon["poems"] + recon["quarantined"] == 2


@pytest.mark.parametrize("body,reason", [
    (b"\xd8\xb3\xd9\x84\xff", "decode_error"),
    ("سطر أول\nسطر ثان".encode("utf-8"), "unexpected_line_ending"),
    ("سطر أول\r\n \r\nسطر\r\nسطر".encode("utf-8"), "blank_line"),
    ("سطر أول\r\nسطر ثان\r\nسطر ثالث".encode("utf-8"), "odd_line_count"),
    ("سطر\tأول\r\nسطر ثان".encode("utf-8"), "illegal_character"),
])
def test_quarantine(tmp_path, body, reason):
    files, summary = _run(tmp_path, {"bad.txt": body, "good.txt": text_of(P1)})
    q = _jsonl(files["quarantine.jsonl"])
    assert [r["reason"] for r in q] == [reason] and summary["poems"] == 1 and summary["quarantined"] == 1


def test_two_sources_with_the_same_file_name_get_different_poem_ids(tmp_path):
    """P-0025: the adapter once derived every poem ID from `shawqi-local`, whatever the source."""
    a = registry.load_sources(write_source(tmp_path / "a", {"one.txt": text_of(P1)}, source_id="source-a"))
    b = registry.load_sources(write_source(tmp_path / "b", {"one.txt": text_of(P2)}, source_id="source-b"))
    ids_a = {p["poem_id"] for p in _jsonl(prepare.prepare(a, tmp_path / "a", False)[0]["poems.jsonl"])}
    ids_b = {p["poem_id"] for p in _jsonl(prepare.prepare(b, tmp_path / "b", False)[0]["poems.jsonl"])}
    assert len(ids_a) == len(ids_b) == 1 and not ids_a & ids_b


def test_terminal_crlf_is_not_an_empty_line(tmp_path):
    files, summary = _run(tmp_path, {"one.txt": text_of(P1) + "\n"})
    assert summary["poems"] == 1


def test_digest_change_after_preflight_is_exit_3_material(tmp_path):
    """P-0026: a file that changes after the preflight fails inside the work (exit 3 in the CLI)."""
    path = write_source(tmp_path, {"one.txt": text_of(P1)})
    sources = registry.load_sources(path)
    (tmp_path / "src" / "one.txt").write_bytes(b"changed")
    with pytest.raises(prepare.DigestMismatch):
        prepare.prepare(sources, tmp_path, local_fixture=False)


def test_permissions(tmp_path):
    pending = registry.load_sources(write_source(tmp_path, {"one.txt": text_of(P1)},
                                                 permitted={"acquisition": "pending", "training": "pending"}))
    entry = next(iter(pending.values()))
    with pytest.raises(registry.PermissionRefused):
        registry.require(entry, "prepare")
    registry.require(entry, "prepare", local_fixture=True)
    with pytest.raises(registry.PermissionRefused):
        registry.require(entry, "training", local_fixture=True)       # --local-fixture covers prepare only
    files, summary = prepare.prepare(pending, tmp_path, local_fixture=True)
    assert summary["use"] == "fixture_only"


def test_the_shawqi_registry_entry_is_valid_and_pending():
    from data_helpers import REPO
    sources = registry.load_sources(REPO / "data" / "sources.yaml")
    entry = sources["shawqi-local"]
    assert set(entry["permitted_uses"].values()) == {"pending"} and len(entry["files"]) == 5

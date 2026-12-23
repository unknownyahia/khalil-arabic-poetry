import pytest

from arabic_poetry.artifacts import PathResolutionError, resolve, resolve_segments
from conftest import load

F = load("path_resolution")


def _name(entry):
    name = bytes.fromhex(entry["utf8_hex"]).decode("utf-8")
    assert name == entry["name"]            # the JSON string keeps the exact code points too
    return name


@pytest.mark.parametrize("case", F["cases"], ids=[c["id"] for c in F["cases"]])
def test_resolution(case):
    listing = {key: [_name(e) for e in entries] for key, entries in case["listing"].items()}
    listdir = lambda parts: listing["/".join(parts) if parts else "."]
    spelling = [_name(e) for e in case["spelling"]]
    exp = case["expected"]
    if exp["status"] == "resolved":
        parts, aliases = resolve_segments(listdir, spelling)
        assert parts == exp["path"]
        assert aliases == exp["aliases"]
    else:
        with pytest.raises(PathResolutionError) as e:
            resolve_segments(listdir, spelling)
        assert (e.value.kind, e.value.segment) == (exp["status"], exp["at_segment"])


def test_resolve_on_disk(tmp_path):
    (tmp_path / "Poetry").mkdir()
    (tmp_path / "Poetry" / "a.txt").write_bytes(b"x")
    path, aliases = resolve(tmp_path, "Poetry/a.txt")
    assert path.read_bytes() == b"x" and aliases == []
    with pytest.raises(PathResolutionError):
        resolve(tmp_path, "Poetry/b.txt")

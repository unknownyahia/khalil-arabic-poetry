import pytest

from arabic_poetry import artifacts, records
from arabic_poetry.domain import canonical_bytes, sha256_hex

MANIFEST = {"schema_version": 1, "artifact_type": "request_manifest", "artifact_id": "req-test",
            "producer": {"command": "test", "code_revision": "0" * 40, "package_version": "0.1.0"},
            "run_id": None, "protocol_ref": None, "inputs": [], "access_scope": "project",
            "permissions_ref": "0" * 64, "summary": {}}


def _manifest(**over):
    m = dict(MANIFEST, **over)
    return m


def test_publish_and_read_back(tmp_path):
    files = {"requests.jsonl": b'{"a":1}\n', "sub/notes.md": "سطر\n".encode("utf-8")}
    digest = artifacts.publish(tmp_path / "pkg", files, _manifest())
    manifest, read = artifacts.read_package(tmp_path / "pkg", digest)
    assert read == files and digest == sha256_hex((tmp_path / "pkg" / "manifest.json").read_bytes())
    assert manifest["files"][0]["path"] == "requests.jsonl"
    assert not list(tmp_path.glob("*.staging-*"))


def test_published_packages_are_immutable(tmp_path):
    artifacts.publish(tmp_path / "pkg", {"a.json": b"{}"}, _manifest())
    with pytest.raises(artifacts.PublishConflict):
        artifacts.publish(tmp_path / "pkg", {"a.json": b"{}"}, _manifest())


def test_reader_rejects_changed_and_unlisted_files(tmp_path):
    artifacts.publish(tmp_path / "pkg", {"a.json": b"{}"}, _manifest())
    (tmp_path / "pkg" / "extra.txt").write_bytes(b"x")
    with pytest.raises(artifacts.ManifestError):
        artifacts.read_package(tmp_path / "pkg")
    (tmp_path / "pkg" / "extra.txt").unlink()
    (tmp_path / "pkg" / "a.json").write_bytes(b"[]")
    with pytest.raises(artifacts.ManifestError):
        artifacts.read_package(tmp_path / "pkg")


def test_publish_refuses_escaping_paths(tmp_path):
    for bad in ("../x", "/abs", "a/../../b", "manifest.json"):
        with pytest.raises(artifacts.ManifestError):
            artifacts.publish(tmp_path / "pkg", {bad: b""}, _manifest())


def test_pointer_is_canonical(tmp_path):
    artifacts.write_pointer(tmp_path / "LATEST", "runs/x", "a" * 64)
    assert (tmp_path / "LATEST").read_bytes() == canonical_bytes({"path": "runs/x", "manifest_sha256": "a" * 64})


def test_writer_lock_refuses_a_second_writer(tmp_path):
    with artifacts.WriterLock(tmp_path):
        with pytest.raises(artifacts.LockHeld):
            with artifacts.WriterLock(tmp_path):
                pass


def test_problem_stub_leaves_text_out(tmp_path):
    try:
        raise ValueError("قافية مكسورة in the poem")
    except ValueError as e:
        path = artifacts.write_problem_stub(tmp_path, ["arabic-poetry", "verify"], "c" * 64, None, e,
                                            [{"seq": 1, "event": "start", "text": "قصيدة"}])
    stub = path.read_text(encoding="utf-8")
    assert "## Identify" in stub and "ValueError" in stub and "test_artifacts.py" in stub
    assert "قافية" not in stub and "قصيدة" not in stub        # no message, no event payloads

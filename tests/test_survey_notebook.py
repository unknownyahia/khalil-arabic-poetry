"""The survey notebook's embedded package (P-0031): stored, not compressed, and marked as made on Unix, so its
bytes are the same on every machine; and it holds exactly the package's tracked files."""
import base64
import io
import json
import re
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
NB = REPO / "notebooks" / "kaggle_vocalization_survey.ipynb"


def _zip() -> zipfile.ZipFile:
    cells = json.loads(NB.read_text(encoding="utf-8"))["cells"]
    src = next("".join(c["source"]) for c in cells if "PACKAGE_ZIP_B64" in "".join(c["source"]) and "b64decode" not in "".join(c["source"]))
    return zipfile.ZipFile(io.BytesIO(base64.b64decode(re.search(r'PACKAGE_ZIP_B64 = "([^"]+)"', src).group(1))))


def test_the_embedded_zip_is_machine_independent():
    infos = _zip().infolist()
    assert infos and all(i.compress_type == zipfile.ZIP_STORED and i.create_system == 3
                         and i.date_time == (2026, 1, 1, 0, 0, 0) for i in infos)
    names = [i.filename for i in infos]
    assert names == sorted(names)


def test_the_embedded_zip_matches_the_package():
    z = _zip()
    pkg = REPO / "src" / "arabic_poetry"
    files = {"arabic_poetry/" + p.relative_to(pkg).as_posix(): p.read_bytes() for p in pkg.rglob("*")
             if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}
    assert {n: z.read(n) for n in z.namelist()} == files

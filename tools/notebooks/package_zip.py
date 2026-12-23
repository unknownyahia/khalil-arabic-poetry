"""The arabic_poetry package as a deterministic zip, for the notebooks that embed it (build_kaggle_survey.py,
build_kaggle_fanar.py), so Kaggle never needs the private repository."""
import io
import zipfile
from pathlib import Path

PKG = Path(__file__).resolve().parents[2] / "src" / "arabic_poetry"


def package_zip() -> bytes:
    """The package's files in sorted order with fixed timestamps, stored uncompressed and marked as made on Unix:
    identical bytes on every machine. DEFLATE's output depends on the zlib build, and zipfile marks a file made on
    Windows differently, so either would differ between machines (P-0031)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as z:
        for p in sorted(PKG.rglob("*"), key=lambda q: q.relative_to(PKG).as_posix()):   # one order on every OS
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                info = zipfile.ZipInfo("arabic_poetry/" + p.relative_to(PKG).as_posix(), date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type, info.external_attr, info.create_system = zipfile.ZIP_STORED, 0o644 << 16, 3
                z.writestr(info, p.read_bytes())
    return buf.getvalue()

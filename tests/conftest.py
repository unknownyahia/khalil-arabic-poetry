import json
import os
import tempfile
from pathlib import Path

# Every command a test runs writes its runs to a temporary store, never to the working copy (P-0033). Set before the
# test modules import, so the environments they build for subprocesses carry it.
os.environ["KHALIL_STORE"] = tempfile.mkdtemp(prefix="khalil-test-store-")

FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str):
    """A fixture file as written. json.loads keeps 1 and 1.0 apart and never normalizes strings."""
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))

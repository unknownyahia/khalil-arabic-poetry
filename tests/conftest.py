import json
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str):
    """A fixture file as written. json.loads keeps 1 and 1.0 apart and never normalizes strings."""
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))

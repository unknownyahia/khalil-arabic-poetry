"""Repository paths shared by the design tools. The Shawqi corpus is optional: it stays out of Git."""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DESIGN = REPO / "docs" / "design"
FIXTURES = DESIGN / "fixtures"
RULES = DESIGN / "rules" / "meters.draft.yaml"
DES = Path(os.environ.get("KHALIL_DES", REPO / "docs" / "ARABIC_POETRY_IMPROVED_DESIGN.md"))   # override: test_versioned_names.py
PLAN = REPO / "ARABIC_POETRY_RESEARCH_IMPROVEMENT_PLAN.md"
CORPUS = Path(os.environ.get("KHALIL_CORPUS", REPO / "Poetry" / "AhmedShawqi"))
HAVE_CORPUS = CORPUS.is_dir() and any(CORPUS.iterdir())

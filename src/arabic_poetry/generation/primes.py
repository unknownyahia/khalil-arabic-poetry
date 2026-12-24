"""Real bayts to start a poem from (D-0044): Fanar-2-Diwan reads one as a hidden first bayt, in the requested meter
and rawī, and writes the poem after it, as Shaer's authors prompted it with a real poem's first bayt. The bank is
built on the user's machine from the Wikisource pages (`tools/corpus/build_prime_bank.py`) and stays out of Git.

Bank format 2: {"format": 2, "source": ..., "built": ..., "known_halves": [...], "meters": {meter_id: {rawi_letter:
[{"pageid", "poet", "bayt": [ṣadr, ʿajuz], "poem": [...]}, ...]}}}, the halves bare. `known_halves` holds every half of
the pages it was built from and `poem` every half of the entry's own poem, folded as `copies.key` folds them, so that
the studio can tell when the model repeats real verse instead of writing (P-0060: after a bayt of a famous two-bayt
poem, the model wrote that poem's second ʿajuz).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULT = Path(os.path.expanduser("~/.cache/khalil/prime-bank.json"))
FORMAT = 2


def load_bank(path: Path | str | None = None) -> dict | None:
    """The bank at path (default ~/.cache/khalil/prime-bank.json), or None when there is none."""
    p = Path(path) if path else DEFAULT
    if not p.is_file():
        return None
    bank = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(bank.get("meters"), dict):
        raise ValueError(f"{p}: not a prime bank (no 'meters')")
    if bank.get("format") != FORMAT:
        raise ValueError(f"{p}: a prime bank without the halves the copy check needs (P-0060); build it again with "
                         "tools/corpus/build_prime_bank.py")
    return bank


def pick(bank: dict | None, meter_id: str, rawi: str, seed: int) -> dict | None:
    """One entry for the meter and rawī, chosen by the seed so that the same request gives the same poem; None when
    the bank has none."""
    if not bank:
        return None
    entries = bank["meters"].get(meter_id, {}).get(rawi, [])
    return entries[seed % len(entries)] if entries else None

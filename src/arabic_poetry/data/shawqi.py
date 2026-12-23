"""Shawqi adapter, `shawqi-lines-v1` (04 §3). One file is one poem; lines are separated by exactly CRLF;
lines 2i−1 and 2i are the ṣadr and ʿajuz of bayt i. The poem ID comes from the registry entry's source ID
(`shawqi-local` for the Shawqi files), never from a constant (P-0025)."""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field

from ..domain import poem_id

ADAPTER = "shawqi-lines-v1"


@dataclass
class FileUnits:
    display_name: str                 # NFC
    poem_id: str
    physical_lines: int
    crlf: int
    terminal_newline: bool
    halves: list[tuple[str, tuple[int, int], int]] = field(default_factory=list)   # (raw text, byte span, line)
    quarantine: dict | None = None    # {reason, byte_offset}


def split_file(source_id: str, display_name: str, data: bytes, text: str) -> FileUnits:
    disp = unicodedata.normalize("NFC", display_name)
    lines = text.split("\r\n")
    u = FileUnits(disp, poem_id(source_id, disp), len(lines), text.count("\r\n"), text.endswith("\n"))
    if lines and lines[-1] == "" and text.endswith("\r\n"):
        lines = lines[:-1]               # a terminal CRLF ends the last line; it does not start a new one
    if any("\r" in ln or "\n" in ln for ln in lines):        # a lone CR or LF anywhere
        u.quarantine = {"reason": "unexpected_line_ending", "byte_offset": None}
        return u
    if any(not ln.strip(" ") for ln in lines):
        u.quarantine = {"reason": "blank_line", "byte_offset": None}
        return u
    if len(lines) % 2:
        u.quarantine = {"reason": "odd_line_count", "byte_offset": None}
        return u
    pos = 0
    for i, ln in enumerate(lines, 1):
        b = len(ln.encode("utf-8"))
        u.halves.append((ln, (pos, pos + b), i))
        pos += b + 2
    return u

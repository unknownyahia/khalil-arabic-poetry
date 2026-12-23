"""Payload parser (02 §4). Separator is exactly ' || '; only ASCII spaces at half edges are trimmed."""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field

from ..requests import has_arabic_letter

SEP = " || "


@dataclass(frozen=True)
class ParseResult:
    structure_ok: bool
    actual_bayt_count: int | None
    well_formed_lines: int
    length_ok: bool
    reasons: list[str]
    malformed_lines: list[int]
    halves: list[tuple[str, str]] = field(default_factory=list)   # canonical halves of well-formed lines


def parse_payload(payload: str, n_requested: int) -> ParseResult:
    text = payload.replace("\r\n", "\n")
    if text.endswith("\n"):
        text = text[:-1]                 # at most one terminal LF
    text = unicodedata.normalize("NFC", text)
    if not text:
        return ParseResult(False, None, 0, False, ["format.empty_payload"], [])
    reasons, bad, good, halves = [], [], 0, []
    for i, line in enumerate(text.split("\n"), 1):
        r = []
        if any(unicodedata.category(c) in ("Cc", "Cf") for c in line):
            r.append("format.invalid_control")
        if "\ufffd" in line:
            r.append("format.replacement_character")
        if all(c == " " for c in line):
            r.append("format.internal_blank_line")
        elif line.count(SEP) == 0:
            r.append("format.missing_separator")
            if "|" in line:
                r.append("format.residual_pipe")
        elif line.count(SEP) > 1:
            r.append("format.extra_separator")
        else:
            sadr, ajuz = (h.strip(" ") for h in line.split(SEP))
            if "|" in sadr or "|" in ajuz:
                r.append("format.residual_pipe")
            if not sadr or not ajuz:
                r.append("format.empty_half")
            elif not has_arabic_letter(sadr) or not has_arabic_letter(ajuz):
                r.append("format.no_arabic_letter")
            if not r:
                halves.append((sadr, ajuz))
        if r:
            bad.append(i)
            reasons += [x for x in r if x not in reasons]
        else:
            good += 1
    ok = not reasons
    return ParseResult(structure_ok=ok, actual_bayt_count=good if ok else None, well_formed_lines=good,
                       length_ok=ok and good == n_requested,
                       reasons=sorted(reasons) + (["length.mismatch"] if ok and good != n_requested else []),
                       malformed_lines=bad, halves=halves if ok else [])


def display_bytes(parse: ParseResult) -> bytes:
    """Display bytes of a served poem (02 §6): canonical halves joined by ' || ' and LF, NFC, no terminal LF.
    The same function runs for every arm; display_sha256 is the digest of these bytes."""
    if not parse.structure_ok:
        raise ValueError("only a structurally valid payload has display bytes")
    text = "\n".join(s + SEP + a for s, a in parse.halves)
    return unicodedata.normalize("NFC", text).encode("utf-8")

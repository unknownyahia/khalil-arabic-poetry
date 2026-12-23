"""Output boundary, stop policy requested_lines_blank_eos_v2 (02 §2–3).

The tracker rescans the whole decoded text after every decoding step. While generating it holds back an
incomplete tail (a trailing U+FFFD from a partial UTF-8 sequence, or a CR that may start a CRLF).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..domain import NORMAL_STOPS

POLICY = "requested_lines_blank_eos_v2"


@dataclass(frozen=True)
class Stop:
    stop: str                       # line_guard | blank_line | eos | token_limit | deadline
    payload_start: int | None       # character offsets into the decoded text
    payload_end: int | None
    boundary_end: int
    leading_blank_lines: int


def _complete_lines(text: str):
    """(content_start, content_end, line_end) for every line ended by LF or CRLF; a lone CR is ordinary text."""
    out, i, start, n = [], 0, 0, len(text)
    while i < n:
        c = text[i]
        if c == "\n":
            out.append((start, i, i + 1)); i += 1; start = i; continue
        if c == "\r" and i + 1 < n and text[i + 1] == "\n":
            out.append((start, i, i + 2)); i += 2; start = i; continue
        i += 1
    return out, start


def _blank(s: str) -> bool:
    return all(ch == " " for ch in s)        # empty or ASCII spaces only; a tab is not blank


def find_boundary(text: str, n_required: int, final: str | None) -> Stop | None:
    """final is None while generating, else the terminal status: eos, token_limit or deadline."""
    scan = text
    if final is None:
        while scan.endswith("\ufffd"):
            scan = scan[:-1]
        if scan.endswith("\r"):
            scan = scan[:-1]
    lines, tail_start = _complete_lines(scan)
    leading, start, count = 0, None, 0
    for cs, ce, le in lines:
        content = scan[cs:ce]
        if start is None:
            if _blank(content):
                leading += 1          # leading blank lines never end the output
                continue
            start = cs
        if _blank(content):
            return Stop("blank_line", start, cs, le, leading)
        count += 1
        if count == n_required:
            return Stop("line_guard", start, le, le, leading)
    if final is None:
        return None
    tail = text[tail_start:]
    if start is None:                   # no nonblank line at all
        if _blank(tail):
            return Stop(final, None, None, len(text), leading)     # empty payload
        start, end = tail_start, len(text)
    else:
        end = len(text) if not _blank(tail) else lines[-1][2]
    return Stop(final, start, end, len(text), leading)


@dataclass(frozen=True)
class BoundaryResult:
    stop: str
    payload: str
    payload_nonempty: bool
    leading_blank_lines: int
    suffix: str
    payload_start_byte: int | None      # UTF-8 byte offsets into the raw text
    payload_end_byte: int | None
    suffix_bytes: int
    delivery_eligible: bool              # a normal stop and a nonempty payload


def result(text: str, b: Stop) -> BoundaryResult:
    payload = "" if b.payload_start is None else text[b.payload_start:b.payload_end]
    to_bytes = lambda k: None if k is None else len(text[:k].encode("utf-8"))
    suffix = text[b.boundary_end:]
    return BoundaryResult(b.stop, payload, bool(payload), b.leading_blank_lines, suffix,
                          to_bytes(b.payload_start), to_bytes(b.payload_end), len(suffix.encode("utf-8")),
                          b.stop in NORMAL_STOPS and bool(payload))


class BoundaryTracker:
    """Feed decoded text step by step; `feed` returns a Stop as soon as a boundary is found, and `finish`
    closes the slot with its terminal status (eos, token_limit or deadline)."""

    def __init__(self, n_required: int):
        self.n_required = n_required
        self.text = ""
        self.stop: Stop | None = None

    def feed(self, chunk: str) -> Stop | None:
        if self.stop is None:
            self.text += chunk
            self.stop = find_boundary(self.text, self.n_required, None)
        return self.stop

    def finish(self, terminal: str) -> Stop:
        if self.stop is None:
            self.stop = find_boundary(self.text, self.n_required, terminal)
        return self.stop

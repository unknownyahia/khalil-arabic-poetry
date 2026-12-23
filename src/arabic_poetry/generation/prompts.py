"""Prompt rendering (02 §1). `arabic_zero_shot_v1` equals the template in DES §4 byte for byte.
`arabic_one_example_v1`, the fixed-example remedy, inserts one approved example between the format line and
`الأبيات:`, as `مثال:` + LF + two example bayts + LF. Its text comes from the frozen remedy record, never from code."""
from __future__ import annotations

import unicodedata

METER_LABEL = {"taweel": "الطويل", "kamil": "الكامل"}
DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
SEP = " || "


def _head(req) -> list[str]:
    return ["اكتب شعرًا عربيًا عموديًا وفق الشروط التالية.",
            "الموضوع: " + req.subject,
            "البحر: " + METER_LABEL[req.meter_id],
            "الروي: " + req.rawi,
            "عدد الأبيات: " + str(req.bayt_count).translate(DIGITS),
            "اكتب كل بيت في سطر واحد وضع || بين الصدر والعجز."]


def render_zero_shot_v1(req) -> str:
    return "\n".join(_head(req) + ["الأبيات:"]) + "\n"          # exactly one LF after الأبيات:


def example_lines(record: dict) -> list[str]:
    """The two example bayts of a frozen remedy record, checked: NFC, two bayts, each half nonempty and free of
    the separator and of line breaks."""
    bayts = record.get("example", {}).get("bayts") if isinstance(record, dict) else None
    if not isinstance(bayts, list) or len(bayts) != 2:
        raise ValueError("a one-example remedy record needs example.bayts: exactly two [ṣadr, ʿajuz] pairs")
    out = []
    for pair in bayts:
        if not (isinstance(pair, list) and len(pair) == 2 and all(isinstance(h, str) and h.strip() for h in pair)):
            raise ValueError("each example bayt is [ṣadr, ʿajuz], both nonempty")
        if any(unicodedata.normalize("NFC", h) != h or "|" in h or "\n" in h or h != h.strip(" ") for h in pair):
            raise ValueError("example halves must be NFC, trimmed, and contain no '|' or line break")
        out.append(pair[0] + SEP + pair[1])
    return out


def render_one_example_v1(req, record: dict) -> str:
    return "\n".join(_head(req) + ["مثال:", *example_lines(record), "الأبيات:"]) + "\n"


PROFILES = {"arabic_zero_shot_v1": render_zero_shot_v1}


def renderer(profile: str, remedy_record: dict | None = None):
    """The render function for a prompt profile; the one-example profile needs its frozen remedy record."""
    if profile == "arabic_one_example_v1":
        if remedy_record is None:
            raise ValueError("arabic_one_example_v1 needs the frozen remedy record that holds its example")
        example_lines(remedy_record)
        return lambda req: render_one_example_v1(req, remedy_record)
    return PROFILES[profile]

"""Prompt rendering, profile arabic_zero_shot_v1 (02 §1). The output equals the template in DES §4 byte for byte."""
from __future__ import annotations

METER_LABEL = {"taweel": "الطويل", "kamil": "الكامل"}
DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def render_zero_shot_v1(req) -> str:
    lines = ["اكتب شعرًا عربيًا عموديًا وفق الشروط التالية.",
             "الموضوع: " + req.subject,
             "البحر: " + METER_LABEL[req.meter_id],
             "الروي: " + req.rawi,
             "عدد الأبيات: " + str(req.bayt_count).translate(DIGITS),
             "اكتب كل بيت في سطر واحد وضع || بين الصدر والعجز.",
             "الأبيات:"]
    return "\n".join(lines) + "\n"          # exactly one LF after الأبيات:


PROFILES = {"arabic_zero_shot_v1": render_zero_shot_v1}

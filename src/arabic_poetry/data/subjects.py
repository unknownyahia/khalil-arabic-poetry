"""Training subjects (04 §5): the local generator's prompt, post-processing, and the batch review."""
from __future__ import annotations

import math
import unicodedata

from ..domain import derive_seed
from ..requests import RequestRejected, validate_request

GENERATOR = "Qwen/Qwen3-1.7B"        # the instruction checkpoint, enable_thinking=False, greedy, 32 new tokens
PROMPT_REVISION = "subject-v1"
REVIEW_SAMPLE_MAX = 100
DOUBLE_READ_SHARE = 0.20
ACCEPT_SCORE = 4
APPROVAL_SHARE = 0.90


def render_subject_prompt(excerpt_bayts) -> str:
    """One user message; excerpt: one bayt per line, halves joined by ' || '."""
    lines = "\n".join(f"{b['sadr']} || {b['ajuz']}" for b in excerpt_bayts)
    return ("اقرأ الأبيات التالية واكتب موضوعها في عبارة عربية قصيرة واحدة من ثلاث إلى ثماني كلمات، دون شرح.\n"
            "الأبيات:\n" + lines + "\nالموضوع:")


def normalize_proposal(raw: str) -> str | None:
    """First line only, NFC, trimmed; None unless it passes the request subject rules (08 §3)."""
    first = unicodedata.normalize("NFC", raw.split("\n", 1)[0]).strip()
    import json
    body = json.dumps({"subject": first, "meter_id": "taweel", "rawi": "ر", "bayt_count": 2}, ensure_ascii=False)
    try:
        validate_request(body)
    except RequestRejected:
        return None
    return first


def review_sample(batch_id: str, proposal_ids):
    sample = sorted(proposal_ids, key=lambda p: derive_seed("subject_review_sample", batch_id=batch_id,
                                                            proposal_id=p))[:min(REVIEW_SAMPLE_MAX, len(proposal_ids))]
    double = sorted(sample, key=lambda p: derive_seed("subject_review_sample", batch_id=batch_id, proposal_id=p,
                                                      stage="double_read"))[:math.ceil(DOUBLE_READ_SHARE * len(sample))]
    return sample, double


def accepted(final_score: float, unsupported_specifics: bool) -> bool:
    return final_score >= ACCEPT_SCORE and not unsupported_specifics


def batch_decision(n_reviewed: int, n_accepted: int) -> str:
    return "batch_approved" if n_accepted >= APPROVAL_SHARE * n_reviewed else "batch_quarantined"

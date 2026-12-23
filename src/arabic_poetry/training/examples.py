"""Training examples (07 §1): the excerpt policy `excerpt-v1` and token sequences built exactly as at inference.

The prompt is `render_zero_shot_v1` of the excerpt's request, tokenized with the model config's
`add_special_tokens`; the target is the canonical halves joined by " || " and LF (NFC, no terminal LF), then EOS.
Labels mask the prompt by position (-100). An opening excerpt of four bayts that exceeds `max_train_context` is
shortened to two bayts once; anything else over it is omitted as `context_overflow` with its token count.
"""
from __future__ import annotations

import io
import unicodedata
import zipfile
from collections import Counter

from .. import records
from ..domain import canonical_bytes, derive_seed, example_id, sha256_hex
from ..generation.prompts import SEP, render_zero_shot_v1
from ..requests import Request, RequestRejected, validate_request

EXCERPT_POLICY = "excerpt-v1"
PROMPT_PROFILE = "arabic_zero_shot_v1"


def excerpts(poem_id: str, record_version: int, n: int) -> list[tuple[int, int]]:
    """[start, end) bayt ranges: the opening 2–4 bayts, and for poems of 8 or more one later 2-bayt excerpt."""
    out = []
    if n >= 2:
        out.append((0, min(n, 4)))
    if n >= 8:
        k = derive_seed("split", purpose="excerpt", poem_id=poem_id, record_version=record_version) % ((n - 4) // 2)
        out.append((4 + 2 * k, 6 + 2 * k))
    return out


def _canonical(label):
    """A label's canonical value: poem records carry labels with their provenance (04 §3)."""
    return label.get("canonical") if isinstance(label, dict) else label


def target_text(bayts: list[dict], start: int, end: int) -> str:
    return unicodedata.normalize("NFC", "\n".join(f"{b['sadr']}{SEP}{b['ajuz']}" for b in bayts[start:end]))


def build_example(poem: dict, bayt_range: tuple[int, int], subject: str, partition: str, cluster_id: str,
                  tokenizer, *, add_special_tokens: bool, eos_id: int, tokenizer_sha256: str, max_train_context: int):
    """(row, (prompt_ids, target_ids)) for one excerpt, or (None, omission) with the reason and token count."""
    start, end = bayt_range
    while True:
        req = {"subject": subject, "meter_id": _canonical(poem["meter"]), "rawi": _canonical(poem["rawi"]),
               "bayt_count": end - start}
        try:
            validate_request(canonical_bytes(req).decode("utf-8"))      # meter, rawī and subject in scope (08 §3)
        except RequestRejected as e:
            return None, {"poem_id": poem["poem_id"], "bayt_range": [start, end], "reason": "request_invalid",
                          "code": e.code}
        prompt_ids = list(tokenizer(render_zero_shot_v1(Request(**req)), add_special_tokens=add_special_tokens)["input_ids"])
        target_ids = list(tokenizer(target_text(poem["bayts"], start, end), add_special_tokens=False)["input_ids"])
        tokens = len(prompt_ids) + len(target_ids) + 1
        if tokens <= max_train_context:
            break
        if start == 0 and end - start == 4:
            end = 2                                                     # shorten an opening excerpt once
            continue
        return None, {"poem_id": poem["poem_id"], "bayt_range": [start, end], "reason": "context_overflow",
                      "tokens": tokens}
    row = {"schema_version": 1, "example_id": example_id(poem["poem_id"], (start, end), poem["record_version"]),
           "poem_id": poem["poem_id"], "record_version": poem["record_version"], "cluster_id": cluster_id,
           "partition": partition, "bayt_range": [start, end], "request": req, "prompt_profile": PROMPT_PROFILE,
           "tokenizer_sha256": tokenizer_sha256, "prompt_ids_sha256": sha256_hex(canonical_bytes(prompt_ids)),
           "target_ids_sha256": sha256_hex(canonical_bytes(target_ids)), "prompt_tokens": len(prompt_ids),
           "target_tokens": len(target_ids), "eos_id": eos_id, "supervised_tokens": len(target_ids) + 1}
    records.validate(row, "training-example")
    return row, (prompt_ids, target_ids)


def sequences(prompt_ids: list[int], target_ids: list[int], eos_id: int) -> dict:
    """input_ids and labels: the prompt masked by position, the target and EOS supervised (07 §1)."""
    return {"input_ids": prompt_ids + target_ids + [eos_id], "labels": [-100] * len(prompt_ids) + target_ids + [eos_id]}


def build_all(poems: list[dict], assignments: dict, subjects: dict, tokenizer, **kw) -> tuple[list[dict], dict, list[dict]]:
    """Rows, ID arrays by example ID, and omissions, for the train and validation poems. `assignments` maps
    (poem_id, record_version) to (partition, cluster_id); `subjects` maps (poem_id, record_version, start, end) to an
    approved subject."""
    rows, arrays, omitted = [], {}, []
    for poem in sorted(poems, key=lambda p: (p["poem_id"], p["record_version"])):
        part = assignments.get((poem["poem_id"], poem["record_version"]))
        if part is None or part[0] not in ("train", "validation"):
            continue
        for rng in excerpts(poem["poem_id"], poem["record_version"], len(poem["bayts"])):
            subject = subjects.get((poem["poem_id"], poem["record_version"], *rng))
            if subject is None:
                omitted.append({"poem_id": poem["poem_id"], "bayt_range": list(rng), "reason": "subject_missing"})
                continue
            row, got = build_example(poem, rng, subject, part[0], part[1], tokenizer, **kw)
            if row is None:
                omitted.append(got)
                continue
            rows.append(row)
            arrays[row["example_id"]] = got
    return rows, arrays, omitted


def report(rows: list[dict], omitted: list[dict]) -> dict:
    return {"examples": dict(Counter(r["partition"] for r in rows)),
            "by_meter": dict(sorted(Counter(f"{r['partition']}.{r['request']['meter_id']}" for r in rows).items())),
            "by_bayt_count": dict(sorted(Counter(f"{r['partition']}.{r['request']['bayt_count']}" for r in rows).items())),
            "omitted": dict(sorted(Counter(o["reason"] for o in omitted).items()))}


def npz_bytes(arrays: dict) -> bytes:
    """examples.npz (07 §1): uint32 arrays `<example_id>.prompt` and `<example_id>.target`. Built by hand with stored
    entries, Unix-made and a fixed time, so equal arrays give equal bytes on every machine (P-0031)."""
    import numpy as np
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for ex_id in sorted(arrays):
            for part, ids in zip(("prompt", "target"), arrays[ex_id]):
                one = io.BytesIO()
                np.lib.format.write_array(one, np.asarray(ids, dtype="<u4"), allow_pickle=False)
                info = zipfile.ZipInfo(f"{ex_id}.{part}.npy", date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system, info.external_attr = 3, 0o644 << 16
                z.writestr(info, one.getvalue())
    return buf.getvalue()


def load_npz(data: bytes) -> dict:
    import numpy as np
    with np.load(io.BytesIO(data), allow_pickle=False) as z:
        names = sorted({k.rsplit(".", 1)[0] for k in z.files})
        return {n: (z[f"{n}.prompt"].astype(int).tolist(), z[f"{n}.target"].astype(int).tolist()) for n in names}

"""Blind review (05 §4; review items 06 §5): items, the final panel, rater assignment and order, and rating import."""
from __future__ import annotations

from collections import defaultdict

from .. import records, states
from ..domain import blind_id as new_blind_id, derive_seed

NEEDED = {"literary_rater": 3, "prosody_reader": 2}          # plus 1 reserve / 1 adjudicator


def make_items(served: list[dict], roles: tuple[str, ...], rubric_version: str, batch_id: str, make_id=new_blind_id):
    """served: dicts with request_id, schedule_id, subject, display_text and display_sha256. One item per (request,
    display digest, role): arms that return identical bytes share it. Returns the items and the coordinator's map
    from blind ID to schedule IDs, which never goes to raters."""
    items, mapping, seen = [], defaultdict(list), {}
    for s in sorted(served, key=lambda x: (x["request_id"], x["display_sha256"], x["schedule_id"])):
        for role in roles:
            key = (s["request_id"], s["display_sha256"], role)
            if key not in seen:
                item = {"schema_version": 1, "blind_id": make_id(), "role": role, "rubric_version": rubric_version,
                        "batch_id": batch_id, "display_text": s["display_text"], "display_sha256": s["display_sha256"]}
                if role == "literary_rater":
                    item["subject"] = s["subject"]                     # prosody items show only the display text
                records.validate(item, "blind-item")
                seen[key] = item
                items.append(item)
            mapping[seen[key]["blind_id"]].append(s["schedule_id"])
    return items, {b: sorted(v) for b, v in mapping.items()}


def panel(requests: list[dict], n_per_stratum: dict, protocol_seed: int) -> list[str]:
    """Within each stratum, the first n_s request IDs by ascending panel seed."""
    by = defaultdict(list)
    for r in requests:
        by[r["sampling_stratum"]].append(r["request_id"])
    out = []
    for stratum in sorted(by):
        ids = sorted(by[stratum], key=lambda rid: derive_seed("panel_sample", protocol_seed=protocol_seed, request_id=rid))
        out += ids[:n_per_stratum.get(stratum, 0)]
    return out


def assign(item: dict, roster: list[dict], review_seed: int, kind: str = "panel") -> dict:
    """roster: dicts with rater_id, roles and excluded (the item kinds the rater may not read, such as
    "qualification" for rule authors, provider tuners and calibration-access holders). Round-robin from
    the roster sorted by rater_id, starting at the assignment seed, skipping anyone excluded. Literary items get 3
    raters and 1 reserve; prosody items 2 readers and 1 adjudicator."""
    role = item["role"]
    pool = sorted((r for r in roster if role in r["roles"] and kind not in r.get("excluded", ())),
                  key=lambda r: r["rater_id"])
    need = NEEDED[role] + 1
    if len(pool) < need:
        raise ValueError(f"{role}: {len(pool)} eligible raters, {need} needed")
    start = derive_seed("blind_order", review_seed=review_seed, blind_id=item["blind_id"], purpose="assignment") % len(pool)
    chosen = [pool[(start + i) % len(pool)]["rater_id"] for i in range(need)]
    extra = "reserve" if role == "literary_rater" else "adjudicator"
    return {"raters": chosen[:-1], extra: chosen[-1]}


def order(blind_ids: list[str], review_seed: int, batch_id: str, rater_id: str) -> list[str]:
    return sorted(blind_ids, key=lambda b: derive_seed("blind_order", review_seed=review_seed, batch_id=batch_id,
                                                      blind_id=b, rater_id=rater_id))


class ImportRefused(Exception):
    pass


def import_rating(existing: list[dict], rating: dict, assignments: dict, rubric_version: str, consented: set) -> list[dict]:
    """Validate and apply one rating: schema, assignment, rubric version and consent. An identical resubmission is a
    no-op; a correction (a higher revision that names the one it supersedes) deactivates the earlier revision."""
    records.validate(rating, "rating")
    if rating["rater_id"] not in consented:
        raise ImportRefused(f"{rating['rater_id']} has no recorded consent")
    assigned = assignments.get(rating["blind_id"], {})
    if rating["rater_id"] not in assigned.get("raters", []) + [assigned.get("reserve"), assigned.get("adjudicator")]:
        raise ImportRefused(f"{rating['rater_id']} is not assigned to {rating['blind_id']}")
    if "role" in assigned and rating["role"] != assigned["role"]:
        raise ImportRefused(f"{rating['blind_id']} is a {assigned['role']} item, not {rating['role']}")
    if rating["rubric_version"] != rubric_version:
        raise ImportRefused(f"rubric {rating['rubric_version']} differs from {rubric_version}")
    mine = [r for r in existing if r["blind_id"] == rating["blind_id"] and r["rater_id"] == rating["rater_id"]]
    if any(r == rating for r in mine):
        return existing                                                       # identical resubmission
    if mine:
        latest = max(r["revision"] for r in mine)
        if rating["revision"] != latest + 1 or rating.get("supersedes_revision") != latest:
            raise ImportRefused(f"a correction must be revision {latest + 1} and supersede revision {latest}")
    elif rating["revision"] != 1:
        raise ImportRefused("a first rating is revision 1")
    out = [({**r, "active": False} if r in mine else r) for r in existing]
    return out + [{**rating, "active": True}]


def complete(ratings: list[dict], blind_id: str, role: str) -> bool:
    active = [r for r in ratings if r["blind_id"] == blind_id and r["active"] and r["judgment_status"] == "complete"]
    return len(active) >= NEEDED[role]


def advance(state: str, event: str, role: str) -> str:
    """06 §5 with the role rule: a literary item seals from `rated`; a prosody item must be resolved first."""
    if role == "prosody_reader" and state == "rated" and event == "scoring_cutoff":
        raise states.InvalidTransition("a prosody item is resolved (agreement or adjudication) before it seals")
    if role == "literary_rater" and event in ("readers_agree", "readers_disagree_or_uncertain"):
        raise states.InvalidTransition("literary items are not adjudicated")
    return states.transition("review_item", state, event)

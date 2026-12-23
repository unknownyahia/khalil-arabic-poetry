"""Throwaway reference implementations used only to compute fixture values.
Not part of the delivered design package."""
import hashlib, json, math, unicodedata, itertools
from collections import defaultdict

# ---------------------------------------------------------------- contracts
def _norm(v):
    if v is None or isinstance(v, (bool, str)):
        return v
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError("non-finite number")
        return 0.0 if v == 0.0 else v
    if isinstance(v, (list, tuple)):
        return [_norm(x) for x in v]
    if isinstance(v, dict):
        for k in v:
            if not isinstance(k, str):
                raise TypeError("record keys must be strings")
        return {k: _norm(x) for k, x in v.items()}
    raise TypeError(f"unsupported type {type(v).__name__}")


def canonical_bytes(v):
    return json.dumps(_norm(v), ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha256_hex(b):
    return hashlib.sha256(b).hexdigest()


def hex16(obj):
    return sha256_hex(canonical_bytes(obj))[:16]


SEED_DOMAINS = {
    "slot": "arabic-poetry/v1/slot-seed",
    "random_selector": "arabic-poetry/v1/random-selector",
    "panel_sample": "arabic-poetry/v1/panel-sample",
    "audit_sample": "arabic-poetry/v1/audit-sample",
    "verdict_sample": "arabic-poetry/v1/verdict-sample",
    "bootstrap": "arabic-poetry/v1/bootstrap",
    "split": "arabic-poetry/v1/split",
    "subject_review_sample": "arabic-poetry/v1/subject-review-sample",
    "training_shuffle": "arabic-poetry/v1/training-shuffle",
    "blind_order": "arabic-poetry/v1/blind-order",
}


def derive_seed(domain, **fields):
    if "domain" in fields:
        raise ValueError("field name 'domain' is reserved")
    payload = dict(fields)
    payload["domain"] = SEED_DOMAINS[domain]
    return int.from_bytes(hashlib.sha256(canonical_bytes(payload)).digest()[:8], "big") & ((1 << 63) - 1)


def seed32(s):
    return s % (1 << 32)


def poem_id(source_id, locator):
    return "poem-" + hex16({"locator": locator, "source_id": source_id})


def cluster_id(member_poem_ids):
    return "clu-" + sha256_hex("\n".join(sorted(member_poem_ids)).encode("utf-8"))[:16]


def resolve_path(listing, segments):
    """listing: dict dir_tuple -> list of entry names. segments: list of spelled names."""
    cur = ()
    aliases = []
    for seg in segments:
        entries = listing.get(cur, [])
        exact = [e for e in entries if e.encode("utf-8") == seg.encode("utf-8")]
        if exact:
            cur = cur + (exact[0],)
            continue
        target = unicodedata.normalize("NFC", seg)
        eq = [e for e in entries if unicodedata.normalize("NFC", e) == target]
        if len(eq) == 1:
            cur = cur + (eq[0],)
            aliases.append({"spelling": seg, "on_disk": eq[0]})
            continue
        return {"status": "not_found" if not eq else "ambiguous", "at_segment": seg}
    return {"status": "resolved", "path": list(cur), "aliases": aliases}


# ---------------------------------------------------------------- prompt
METER_LABEL = {"taweel": "الطويل", "kamil": "الكامل"}
ARABIC_INDIC = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
PROMPT_V1_HEAD = "اكتب شعرًا عربيًا عموديًا وفق الشروط التالية."
PROMPT_V1_FORMAT = "اكتب كل بيت في سطر واحد وضع || بين الصدر والعجز."


def render_prompt_v1(req):
    lines = [PROMPT_V1_HEAD,
             "الموضوع: " + req["subject"],
             "البحر: " + METER_LABEL[req["meter_id"]],
             "الروي: " + req["rawi"],
             "عدد الأبيات: " + str(req["bayt_count"]).translate(ARABIC_INDIC),
             PROMPT_V1_FORMAT,
             "الأبيات:"]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- boundary
NORMAL_STOPS = ("eos", "line_guard", "blank_line")


def _complete_lines(text):
    out, i, start, n = [], 0, 0, len(text)
    while i < n:
        c = text[i]
        if c == "\n":
            out.append((start, i, i + 1)); i += 1; start = i; continue
        if c == "\r" and i + 1 < n and text[i + 1] == "\n":
            out.append((start, i, i + 2)); i += 2; start = i; continue
        i += 1
    return out, start


def _blank(s):
    return all(ch == " " for ch in s)


def find_boundary(text, n_required, final=None):
    """final: None while generating, else 'eos' | 'token_limit' | 'deadline'."""
    scan = text
    if final is None:
        while scan.endswith("\ufffd"):
            scan = scan[:-1]
        if scan.endswith("\r"):
            scan = scan[:-1]
    lines, tail_start = _complete_lines(scan)
    leading, pstart, count = 0, None, 0
    for cs, ce, le in lines:
        content = scan[cs:ce]
        if pstart is None:
            if _blank(content):
                leading += 1
                continue
            pstart = cs
        if _blank(content):
            return dict(stop="blank_line", payload_start=pstart, payload_end=cs,
                        boundary_end=le, leading_blank_lines=leading)
        count += 1
        if count == n_required:
            return dict(stop="line_guard", payload_start=pstart, payload_end=le,
                        boundary_end=le, leading_blank_lines=leading)
    if final is None:
        return None
    tail = text[tail_start:]
    if pstart is None:
        if _blank(tail):
            return dict(stop=final, payload_start=None, payload_end=None,
                        boundary_end=len(text), leading_blank_lines=leading)
        pstart = tail_start
        pend = len(text)
    else:
        pend = len(text) if not _blank(tail) else lines[-1][2]
    return dict(stop=final, payload_start=pstart, payload_end=pend,
                boundary_end=len(text), leading_blank_lines=leading)


def simulate_boundary(chunks, n_required, terminal):
    text = ""
    for ch in chunks:
        text += ch
        b = find_boundary(text, n_required, None)
        if b:
            break
    else:
        if terminal == "none":
            return {"stop": None, "note": "still generating"}
        b = find_boundary(text, n_required, terminal)
    ps, pe = b["payload_start"], b["payload_end"]
    payload = "" if ps is None else text[ps:pe]
    enc = lambda k: None if k is None else len(text[:k].encode("utf-8"))
    return {
        "stop": b["stop"],
        "payload": payload,
        "payload_nonempty": bool(payload),
        "leading_blank_lines": b["leading_blank_lines"],
        "suffix": text[b["boundary_end"]:],
        "payload_start_byte": enc(ps),
        "payload_end_byte": enc(pe),
        "delivery_eligible": b["stop"] in NORMAL_STOPS and bool(payload),
    }


# ---------------------------------------------------------------- parser
SEP = " || "


def is_arabic_letter(ch):
    o = ord(ch)
    return 0x0621 <= o <= 0x063A or 0x0641 <= o <= 0x064A or 0x0671 <= o <= 0x06D3


def parse_payload(payload, requested):
    text = payload.replace("\r\n", "\n")
    if text.endswith("\n"):
        text = text[:-1]
    text = unicodedata.normalize("NFC", text)
    lines = text.split("\n") if text else []
    reasons, bad_lines, good = [], [], 0
    for idx, line in enumerate(lines, 1):
        r = []
        if any(unicodedata.category(c) in ("Cc", "Cf") for c in line):
            r.append("format.invalid_control")
        if "\ufffd" in line:
            r.append("format.replacement_character")
        if _blank(line):
            r.append("format.internal_blank_line")
        else:
            k = line.count(SEP)
            if k == 0:
                r.append("format.missing_separator")
                if "|" in line:
                    r.append("format.residual_pipe")
            elif k > 1:
                r.append("format.extra_separator")
            else:
                sadr, ajuz = line.split(SEP)
                sadr, ajuz = sadr.strip(" "), ajuz.strip(" ")
                if "|" in sadr or "|" in ajuz:
                    r.append("format.residual_pipe")
                if not sadr or not ajuz:
                    r.append("format.empty_half")
                elif not any(is_arabic_letter(c) for c in sadr) or not any(is_arabic_letter(c) for c in ajuz):
                    r.append("format.no_arabic_letter")
        if r:
            bad_lines.append(idx)
            for x in r:
                if x not in reasons:
                    reasons.append(x)
        else:
            good += 1
    structure_ok = bool(lines) and not reasons
    if not lines:
        reasons.append("format.empty_payload")
    return {
        "structure_ok": structure_ok,
        "actual_bayt_count": good if structure_ok else None,
        "well_formed_lines": good,
        "length_ok": structure_ok and good == requested,
        "reasons": sorted(reasons) + (["length.mismatch"] if structure_ok and good != requested else []),
        "malformed_lines": bad_lines,
    }


# ---------------------------------------------------------------- selectors
def mean_lp(s):
    return s["logp_sum"] / s["content_tokens"]


def _parse_of(s):
    return s.get("parse") or {}


def deliverable(s):
    return s["stop"] in NORMAL_STOPS and s.get("payload_nonempty", True) and _parse_of(s).get("structure_ok", False)


def _fail_for_slot(s):
    if s["stop"] in ("token_limit", "deadline"):
        return "truncated_output"
    if s["stop"] in ("budget_unstarted", "worker_error", "cancelled"):
        return "slot_unavailable"
    if not s.get("payload_nonempty", True):
        return "empty_payload"
    if not _parse_of(s).get("structure_ok", False):
        return "malformed_output"
    return None


def select_likelihood(slots, permissive=False):
    cands = [s for s in slots if s.get("content_tokens", 0) > 0 and (
        (s["stop"] in NORMAL_STOPS and s.get("payload_nonempty", True)) or
        (permissive and s["stop"] == "token_limit"))]
    if not cands:
        return {"selected_slot": None, "served": False, "outcome": "no_normal_completion"}
    best = min(cands, key=lambda s: (-mean_lp(s), s["index"]))
    f = _fail_for_slot(best)
    return {"selected_slot": best["index"], "served": f is None, "outcome": f or "served"}


def _eligible(s, gates):
    if s["stop"] not in NORMAL_STOPS or not s.get("payload_nonempty", True):
        return "no"
    p = _parse_of(s)
    if not p.get("structure_ok") or not p.get("length_ok"):
        return "no"
    state = "yes"
    for g in gates:
        v = s.get(g)
        if v == "fail":
            return "no"
        if v == "uncertain":
            state = "maybe"
    return state


def select_verified(slots, gates=("meter", "rawi", "copy")):
    elig = [s for s in slots if _eligible(s, gates) == "yes"]
    if elig:
        best = min(elig, key=lambda s: (-s.get("subject_score", 0.0), s["index"]))
        return {"selected_slot": best["index"], "served": True, "outcome": "served"}
    if any(_eligible(s, gates) == "maybe" for s in slots):
        return {"selected_slot": None, "served": False, "outcome": "verification_uncertain"}
    return {"selected_slot": None, "served": False, "outcome": "no_eligible_candidate"}


def select_index(slots, idx):
    s = next(x for x in slots if x["index"] == idx)
    f = _fail_for_slot(s)
    return {"selected_slot": idx, "served": f is None, "outcome": f or "served"}


# ---------------------------------------------------------------- vocalization
MARKS = {chr(c) for c in range(0x064B, 0x0653)}


def marked_share(text):
    t = unicodedata.normalize("NFC", text)
    letters = marked = 0
    for i, ch in enumerate(t):
        if is_arabic_letter(ch):
            letters += 1
            if i + 1 < len(t) and t[i + 1] in MARKS:
                marked += 1
    return (marked, letters)


def vocal_condition(marked, letters, lo=0.05, hi=0.30):
    if letters == 0:
        return None
    s = marked / letters
    return "unvocalized" if s < lo else ("full" if s >= hi else "partial")


def allocate(total, shares, minimum, order=("unvocalized", "partial", "full")):
    """Largest-remainder allocation with a per-condition minimum."""
    base = {c: minimum for c in order}
    rest = total - minimum * len(order)
    s = sum(shares[c] for c in order)
    quotas = {c: rest * shares[c] / s for c in order}
    alloc = {c: base[c] + math.floor(quotas[c]) for c in order}
    left = total - sum(alloc.values())
    rema = sorted(order, key=lambda c: (-(quotas[c] - math.floor(quotas[c])), order.index(c)))
    for c in rema[:left]:
        alloc[c] += 1
    return alloc


# ---------------------------------------------------------------- statistics
def cp_upper(x, n, conf=0.95):
    from scipy.stats import beta
    if x >= n:
        return 1.0
    return float(beta.ppf(conf, x + 1, n - x))


def aggregate_ratings(vals):
    v = sorted(vals)
    if len(v) >= 3:
        return float(v[len(v) // 2]) if len(v) % 2 == 1 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2
    if len(v) == 2:
        return (v[0] + v[1]) / 2
    return None


def joint_outcome(row):
    if not row["served"]:
        return "delivery_failure"
    if not row["length_ok"]:
        return "length_failure"
    if row["meter"] == "invalid" or row["rawi"] == "invalid":
        return "formal_defect"
    if row["meter"] != "valid" or row["rawi"] != "valid":
        return "formal_indeterminate"
    agg = aggregate_ratings(row["subject_ratings"])
    if agg is None:
        return "annotation_missing"
    if agg < 4.0:
        return "subject_below_threshold"
    return "joint_success"


def scarcity(pools):
    present = sum(1 for p in pools if p == "present")
    if present >= 2:
        return "no_trigger"
    if any(p == "indeterminate" for p in pools):
        return "undetermined"
    return "trigger"


def stratified_bootstrap(rows, weights, analysis_seed, B):
    """rows: list of dicts with family, stratum, d (request-level contrast)."""
    strata = sorted(weights)
    fam = {s: defaultdict(list) for s in strata}
    for r in rows:
        fam[r["stratum"]][r["family"]].append(r["d"])
    fam_lists = {s: [fam[s][f] for f in sorted(fam[s])] for s in strata}

    def est(sel):
        tot = 0.0
        for s in strata:
            vals = [d for f in sel[s] for d in f]
            tot += weights[s] * (sum(vals) / len(vals))
        return tot
    point = est(fam_lists)
    reps = []
    for b in range(B):
        sel = {}
        for s in strata:
            fl = fam_lists[s]
            sel[s] = [fl[derive_seed("bootstrap", analysis_seed=analysis_seed, replicate=b, stratum=s, draw=j) % len(fl)]
                      for j in range(len(fl))]
        reps.append(est(sel))
    reps.sort()
    lo = reps[math.floor(0.025 * B)]
    hi = reps[math.ceil(0.975 * B) - 1]
    return point, lo, hi


def nearest_rank(values, q):
    v = sorted(values)
    k = max(1, math.ceil(q * len(v)))
    return v[k - 1]

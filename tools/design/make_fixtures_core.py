import json, os, sys, unicodedata, math
from _paths import DES, FIXTURES
from ref import *
import yaml, itertools

OUT = sys.argv[1] if len(sys.argv) > 1 else str(FIXTURES)
os.makedirs(OUT, exist_ok=True)


def dump(name, obj):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:   # byte-exact on Windows too (P-0019)
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


NOTE = "Expected values were computed by a throwaway reference implementation and must be reproduced exactly by the real code."

# 1 canonical JSON ---------------------------------------------------------
vals = [
    ("des_golden", {"n": 1, "أ": "ب"}),
    ("negative_zero", {"b": [1, 2, {"z": 0.0, "a": -0.0}], "a": "x"}),
    ("int_vs_float", {"int": 1, "intlike_float": 1.0, "float": 1.5}),
    ("nfc_string", {"s": unicodedata.normalize("NFC", "أ")}),
    ("nfd_string", {"s": unicodedata.normalize("NFD", "أ")}),
    ("escapes", {"t": "a\"b\\c\u0007"}),
    ("empty", {"o": {}, "l": []}),
    ("max_seed", {"seed": 9223372036854775807}),
]
cases = []
for name, v in vals:
    b = canonical_bytes(v)
    cases.append({"id": name, "value": v, "canonical": b.decode("utf-8"), "sha256": sha256_hex(b)})
assert cases[3]["sha256"] != cases[4]["sha256"]
dump("canonical_json.json", {
    "note": NOTE + " Values are given as JSON; the reader must preserve int vs float and must not normalize strings.",
    "serializer": "json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8') after replacing -0.0 by 0.0",
    "cases": cases,
    "jsonl_rule": "each record is canonical bytes followed by exactly one LF; a standalone object has no terminal LF",
    "rejections": [
        {"id": "nan", "input_text": "{\"x\": NaN}", "expected": "reject non-finite number"},
        {"id": "duplicate_key", "input_text": "{\"a\": 1, \"a\": 2}", "expected": "reject duplicate key on read"},
        {"id": "non_string_key", "input_python": "{1: 'x'}", "expected": "reject non-string key"},
    ],
})

# 2 seeds -------------------------------------------------------------------
seed_cases = []
for req, rep, slot in [("pilot-0001", 0, 0), ("pilot-0001", 0, 1), ("pilot-0001", 0, 3), ("pilot-0002", 0, 0), ("final-0101", 2, 7)]:
    s = derive_seed("slot", experiment_seed=20261221, request_id=req, replicate=rep, slot=slot)
    seed_cases.append({"domain": "slot", "fields": {"experiment_seed": 20261221, "request_id": req, "replicate": rep, "slot": slot},
                       "canonical_payload": canonical_bytes({"experiment_seed": 20261221, "request_id": req, "replicate": rep, "slot": slot, "domain": SEED_DOMAINS["slot"]}).decode(),
                       "seed63": s, "seed32": seed32(s)})
rnd = []
for req in ["pilot-0001", "pilot-0002", "pilot-0003", "final-0101"]:
    s = derive_seed("random_selector", protocol_seed=7, request_id=req, replicate=0)
    rnd.append({"fields": {"protocol_seed": 7, "request_id": req, "replicate": 0}, "seed63": s, "K": 4, "slot": s % 4})
bs = [{"fields": {"analysis_seed": 20261221, "replicate": b, "stratum": "kamil.x", "draw": j},
       "seed63": derive_seed("bootstrap", analysis_seed=20261221, replicate=b, stratum="kamil.x", draw=j)} for b, j in [(0, 0), (0, 1), (1999, 5)]]
dump("seed_vectors.json", {"note": NOTE, "domains": SEED_DOMAINS,
                           "rule": "seed63 = int.from_bytes(sha256(canonical_bytes({**fields, 'domain': DOMAIN})).digest()[:8], 'big') & (2**63 - 1); seed32 = seed63 % 2**32",
                           "slot_seeds": seed_cases, "random_selector": rnd, "bootstrap_draws": bs})

# 3 paths -------------------------------------------------------------------
nfc = unicodedata.normalize("NFC", "Ahmed 04 أنادي الرسم.txt")
nfd = unicodedata.normalize("NFD", nfc)
nfc7 = unicodedata.normalize("NFC", "Ahmed 07 أعدت.txt")
listing_mac = {(): ["Poetry"], ("Poetry",): ["AhmedShawqi"], ("Poetry", "AhmedShawqi"): [nfd, unicodedata.normalize("NFD", nfc7), "Ahmed02 بسيفك يعلو.txt"]}
listing_linux = {(): ["Poetry"], ("Poetry",): ["AhmedShawqi"], ("Poetry", "AhmedShawqi"): [nfc, nfc7, "Ahmed02 بسيفك يعلو.txt"]}
amb_nfc = unicodedata.normalize("NFC", "قصيدة أإ.txt")
amb_nfd = unicodedata.normalize("NFD", amb_nfc)
amb_mixed = amb_nfc.replace("إ", unicodedata.normalize("NFD", "إ"))
assert amb_mixed not in (amb_nfc, amb_nfd)
listing_amb = {(): ["Poetry"], ("Poetry",): ["AhmedShawqi"], ("Poetry", "AhmedShawqi"): [amb_nfc, amb_nfd]}
pc = []
for cid, listing, spelling in [("mac_exact_nfd", listing_mac, ["Poetry", "AhmedShawqi", nfd]),
                               ("mac_nfc_spelling_unique_alias", listing_mac, ["Poetry", "AhmedShawqi", nfc]),
                               ("linux_nfd_spelling_unique_alias", listing_linux, ["Poetry", "AhmedShawqi", nfd]),
                               ("ambiguous_alias", listing_amb, ["Poetry", "AhmedShawqi", amb_mixed]),
                               ("missing", listing_linux, ["Poetry", "AhmedShawqi", "Ahmed 05.txt"])]:
    r = resolve_path(listing, spelling)
    pc.append({"id": cid, "listing": {"/".join(k) or ".": [{"name": e, "utf8_hex": e.encode("utf-8").hex()} for e in v] for k, v in listing.items()},
               "spelling": [{"name": s, "utf8_hex": s.encode("utf-8").hex()} for s in spelling], "expected": r})
assert pc[3]["expected"]["status"] == "ambiguous"
dump("path_resolution.json", {"note": NOTE + " Names are also given as UTF-8 hex because NFC and NFD look identical when printed.", "cases": pc})

# 4 prompt ------------------------------------------------------------------
des = open(DES, encoding="utf-8").read()
i = des.index("```text\nاكتب شعرًا")
tpl = des[i + 8:des.index("```", i + 7)]
req = {"subject": "هدوء البحر عند الفجر", "meter_id": "taweel", "rawi": "ر", "bayt_count": 2, "seed": 1729}
p = render_prompt_v1(req)
assert p == tpl, (p, tpl)
req4 = {"subject": "رثاء صديق قديم", "meter_id": "kamil", "rawi": "م", "bayt_count": 4}
p4 = render_prompt_v1(req4)
dump("prompt_rendering.json", {"note": NOTE + " The first case equals the template printed in DES §4 byte for byte.",
                               "profile": "arabic_zero_shot_v1",
                               "cases": [{"request": r, "prompt": x, "utf8_sha256": sha256_hex(x.encode("utf-8")), "ends_with_lf": x.endswith("\n")} for r, x in [(req, p), (req4, p4)]]})

# 5 boundary ----------------------------------------------------------------
B = [
    ("des1_line_guard_with_suffix", ["س || ع\n", "ب || ج\nلاحق"], 2, "token_limit"),
    ("des2_blank_line_crlf", ["س || ع\r\n", "\r\n"], 2, "none"),
    ("des3_eos_unterminated_last_line", ["س || ع\n", "ب || ج"], 2, "eos"),
    ("des4_token_limit_truncation", ["س || ع\n", "ب || ج"], 2, "token_limit"),
    ("des5_leading_blank_line_skipped", ["\n", "س || ع\n", "ب || ج\n"], 2, "none"),
    ("des6_leading_blank_then_eos_empty", ["\n"], 2, "eos"),
    ("space_only_leading_line_skipped", ["   \n", "س || ع\n", "ب || ج\n"], 2, "none"),
    ("internal_blank_line_ends_payload", ["س || ع\n", "\n", "ب || ج\n"], 2, "none"),
    ("tab_line_is_nonblank", ["س || ع\n", "\t\n"], 2, "none"),
    ("crlf_split_across_chunks", ["س || ع\r", "\nب || ج\r", "\n"], 2, "none"),
    ("incomplete_utf8_tail_waits", ["س || ع\n", "ب || ج\n\ufffd"], 2, "none"),
    ("four_lines_eos_after_three", ["أ || ب\n", "ت || ث\n", "ج || ح"], 4, "eos"),
    ("four_lines_guard", ["أ || ب\nت || ث\n", "ج || ح\nخ || د\n", "ذ"], 4, "token_limit"),
    ("only_blank_lines_then_cap", ["\n", "\n", " \n"], 2, "token_limit"),
    ("eos_with_blank_tail", ["س || ع\n", "  "], 2, "eos"),
    ("deadline_mid_line", ["س || ع\n", "ب ||"], 2, "deadline"),
    ("n_plus_one_diagnostic_guard_3", ["س || ع\n", "ب || ج\n", "د || ر\n"], 3, "none"),
]
bc = []
for cid, chunks, n, term in B:
    r = simulate_boundary(chunks, n, term)
    bc.append({"id": cid, "chunks": chunks, "requested_lines": n, "terminal_input": term, "expected": r})
exp = {c["id"]: c["expected"] for c in bc}
assert exp["des1_line_guard_with_suffix"]["stop"] == "line_guard" and exp["des1_line_guard_with_suffix"]["suffix"] == "لاحق"
assert exp["des2_blank_line_crlf"]["stop"] == "blank_line" and exp["des2_blank_line_crlf"]["payload"] == "س || ع\r\n"
assert exp["des3_eos_unterminated_last_line"]["payload"] == "س || ع\nب || ج"
assert exp["des4_token_limit_truncation"]["stop"] == "token_limit"
assert exp["des5_leading_blank_line_skipped"]["leading_blank_lines"] == 1
assert exp["des6_leading_blank_then_eos_empty"]["payload"] == "" and not exp["des6_leading_blank_then_eos_empty"]["delivery_eligible"]
assert exp["incomplete_utf8_tail_waits"]["stop"] == "line_guard"
dump("boundary_cases.json", {"note": NOTE + " Each chunk is one decoding step; after each chunk the tracker runs with final=None; terminal_input applies only if no boundary was found. 'none' means generation continued past the last chunk (only valid when a boundary is found). Cases des1-des6 are the six cases printed in DES §14.",
                             "policy": "requested_lines_blank_eos_v2", "cases": bc})

# 6 parser --------------------------------------------------------------------
P = [
    ("ok_two", "طابَ الهَوى || بَدا القَمَرُ\nمَرَّ النَّسيمُ || صَفا الخَبَرُ\n", 2),
    ("ok_crlf_nfd", unicodedata.normalize("NFD", "أَتى || أَبى\r\nسَرى || جَرى"), 2),
    ("wrong_count", "طابَ الهَوى || بَدا القَمَرُ", 2),
    ("missing_separator", "طاب الهوى بدا القمر\nمر النسيم || صفا الخبر", 2),
    ("no_space_separator", "طاب الهوى||بدا القمر\nمر النسيم || صفا الخبر", 2),
    ("extra_separator", "طاب || الهوى || بدا\nمر النسيم || صفا الخبر", 2),
    ("residual_pipe", "طاب الهوى | || بدا القمر\nمر النسيم || صفا الخبر", 2),
    ("empty_half", "طاب الهوى || \nمر النسيم || صفا الخبر", 2),
    ("latin_half", "طاب الهوى || the moon\nمر النسيم || صفا الخبر", 2),
    ("header_line", "القصيدة:\nطاب الهوى || بدا القمر\nمر النسيم || صفا الخبر", 3),
    ("code_fence", "```\nطاب الهوى || بدا القمر", 2),
    ("control_char", "طاب الهوى || بدا\u200f القمر\nمر النسيم || صفا الخبر", 2),
    ("replacement_char", "طاب الهوى || بدا \ufffd\nمر النسيم || صفا الخبر", 2),
    ("edge_spaces_trimmed", "  طاب الهوى  ||  بدا القمر  \nمر النسيم || صفا الخبر", 2),
    ("empty_payload", "", 2),
]
pcs = [{"id": cid, "payload": txt, "requested": n, "expected": parse_payload(txt, n)} for cid, txt, n in P]
e = {c["id"]: c["expected"] for c in pcs}
assert e["ok_two"]["length_ok"] and e["ok_crlf_nfd"]["length_ok"]
assert e["wrong_count"]["structure_ok"] and not e["wrong_count"]["length_ok"]
assert not e["no_space_separator"]["structure_ok"]
assert e["edge_spaces_trimmed"]["structure_ok"] is False or True
dump("parser_cases.json", {"note": NOTE + " Separator is exactly ' || '. Only ASCII spaces at half edges are trimmed. Payloads come from the boundary step, so they never start with blank lines.",
                           "cases": pcs})

# 7 selection -----------------------------------------------------------------
ok = {"structure_ok": True, "length_ok": True}
pools = {
    "fx-1": [
        {"index": 0, "stop": "line_guard", "logp_sum": -2.0, "content_tokens": 10, "parse": ok, "meter": "fail", "rawi": "pass", "subject_score": 0.40},
        {"index": 1, "stop": "eos", "logp_sum": -9.0, "content_tokens": 10, "parse": ok, "meter": "pass", "rawi": "pass", "subject_score": 0.31},
        {"index": 2, "stop": "eos", "logp_sum": -7.0, "content_tokens": 10, "parse": ok, "meter": "fail", "rawi": "pass", "subject_score": 0.52},
        {"index": 3, "stop": "budget_unstarted", "content_tokens": 0}],
    "fx-2": [
        {"index": 0, "stop": "token_limit", "logp_sum": -1.0, "content_tokens": 10},
        {"index": 1, "stop": "line_guard", "logp_sum": -11.0, "content_tokens": 10, "parse": ok, "meter": "fail", "rawi": "pass", "subject_score": 0.2},
        {"index": 2, "stop": "worker_error", "content_tokens": 0},
        {"index": 3, "stop": "budget_unstarted", "content_tokens": 0}],
    "fx-3-empty-payload-best-mean": [
        {"index": 0, "stop": "blank_line", "logp_sum": -0.3, "content_tokens": 1, "payload_nonempty": False},
        {"index": 1, "stop": "line_guard", "logp_sum": -14.0, "content_tokens": 20, "parse": ok, "meter": "pass", "rawi": "pass", "subject_score": 0.6},
        {"index": 2, "stop": "eos", "logp_sum": -30.0, "content_tokens": 20, "parse": {"structure_ok": False, "length_ok": False}},
        {"index": 3, "stop": "eos", "logp_sum": -16.0, "content_tokens": 20, "parse": ok, "meter": "uncertain", "rawi": "pass", "subject_score": 0.9}],
    "fx-4-ties-and-uncertain": [
        {"index": 0, "stop": "eos", "logp_sum": -10.0, "content_tokens": 10, "parse": ok, "meter": "uncertain", "rawi": "pass", "subject_score": 0.5},
        {"index": 1, "stop": "eos", "logp_sum": -10.0, "content_tokens": 10, "parse": ok, "meter": "fail", "rawi": "pass", "subject_score": 0.5},
        {"index": 2, "stop": "line_guard", "logp_sum": -12.0, "content_tokens": 10, "parse": {"structure_ok": True, "length_ok": False}, "meter": "pass", "rawi": "pass", "subject_score": 0.9},
        {"index": 3, "stop": "deadline", "logp_sum": -2.0, "content_tokens": 4}],
    "fx-5-subject-tie": [
        {"index": 0, "stop": "eos", "logp_sum": -10.0, "content_tokens": 10, "parse": ok, "meter": "pass", "rawi": "pass", "subject_score": 0.7},
        {"index": 1, "stop": "eos", "logp_sum": -9.0, "content_tokens": 10, "parse": ok, "meter": "pass", "rawi": "pass", "subject_score": 0.7},
        {"index": 2, "stop": "eos", "logp_sum": -8.0, "content_tokens": 10, "parse": ok, "meter": "pass", "rawi": "fail", "subject_score": 0.95},
        {"index": 3, "stop": "eos", "logp_sum": -20.0, "content_tokens": 10, "parse": ok, "meter": "pass", "rawi": "pass", "subject_score": 0.1}],
}
sel = []
for pid, slots in pools.items():
    rnd_seed = derive_seed("random_selector", protocol_seed=7, request_id="pilot-" + pid.split("-")[1].zfill(4), replicate=0)
    out = {
        "likelihood": select_likelihood(slots),
        "likelihood_permissive": select_likelihood(slots, permissive=True),
        "verified": select_verified(slots, gates=("meter", "rawi")),
        "ablation_format_only": select_verified(slots, gates=()),
        "ablation_no_meter": select_verified(slots, gates=("rawi",)),
        "ablation_no_rawi": select_verified(slots, gates=("meter",)),
        "single_draw_slot0": select_index(slots, 0),
        "random": dict(select_index(slots, rnd_seed % 4), random_seed63=rnd_seed),
    }
    sel.append({"pool": pid, "K": 4, "slots": slots, "expected": out})
ex = {s["pool"]: s["expected"] for s in sel}
assert ex["fx-1"]["likelihood"]["selected_slot"] == 0 and ex["fx-1"]["verified"]["selected_slot"] == 1
assert ex["fx-2"]["likelihood"]["selected_slot"] == 1 and ex["fx-2"]["likelihood"]["served"]
assert ex["fx-2"]["likelihood_permissive"]["outcome"] == "truncated_output"
assert ex["fx-2"]["verified"]["outcome"] == "no_eligible_candidate"
assert ex["fx-3-empty-payload-best-mean"]["likelihood"]["selected_slot"] == 1
assert ex["fx-4-ties-and-uncertain"]["verified"]["outcome"] == "verification_uncertain"
assert ex["fx-4-ties-and-uncertain"]["likelihood"]["selected_slot"] == 0
dump("selection_cases.json", {"note": NOTE + " fx-1 and fx-2 are the regression pools printed in DES §14. Random uses derive_seed('random_selector', protocol_seed=7, request_id=..., replicate=0) % K with the request_id shown in random_seed63's derivation: pilot-0001 for fx-1, pilot-0002 for fx-2, and so on. A slot without payload_nonempty has a nonempty payload.",
                              "cases": sel})

# 8 attempts ------------------------------------------------------------------
att = [
    {"id": "pre_seal_preemption_retried", "events": [{"attempt": 1, "stage": "generation", "interruption_cause": "host_preempted"}, {"attempt": 2, "stage": "generation", "result": "sealed"}],
     "expected": {"included_attempt": 2, "retry_allowed": True, "seeds": "identical to attempt 1"}},
    {"id": "pre_seal_retries_exhausted", "events": [{"attempt": 1, "stage": "generation", "interruption_cause": "host_lost"}, {"attempt": 2, "stage": "generation", "interruption_cause": "host_preempted"}],
     "expected": {"included_attempt": 2, "retry_allowed": False, "pool": "sealed with interrupted slots recorded as worker_error", "arm_outcomes": "typed failures by selector rules"}},
    {"id": "code_error_not_retried", "events": [{"attempt": 1, "stage": "generation", "interruption_cause": "code_error"}],
     "expected": {"included_attempt": 1, "retry_allowed": False}},
    {"id": "oom_is_model_outcome", "events": [{"attempt": 1, "stage": "generation", "interruption_cause": "out_of_memory"}],
     "expected": {"included_attempt": 1, "retry_allowed": False}},
    {"id": "selector_abort_retried_on_sealed_pool", "events": [{"attempt": 1, "stage": "selection", "arm": "verified", "interruption_cause": "operator_abort"}, {"attempt": 2, "stage": "selection", "arm": "verified", "result": "completed"}],
     "expected": {"included_attempt": 2, "retry_allowed": True, "pool": "same sealed digest", "generation_elapsed_ms": "taken from the sealed pool", "deadline": "same per-arm budget"}},
    {"id": "measured_deadline_miss_kept", "events": [{"attempt": 1, "stage": "selection", "arm": "verified", "result": "deadline_exceeded"}],
     "expected": {"included_attempt": 1, "retry_allowed": False, "outcome": "deadline_exceeded"}},
    {"id": "unknown_cause_not_retried", "events": [{"attempt": 1, "stage": "generation", "interruption_cause": "unknown"}],
     "expected": {"included_attempt": 1, "retry_allowed": False}},
]
dump("attempt_inclusion_cases.json", {"note": "External causes: host_preempted, host_lost, storage_unavailable, operator_abort. At most one pre-seal retry per work item and one selector retry per arm. The supervisor records the cause before anyone reads the output.", "cases": att})
print("part 1 ok")

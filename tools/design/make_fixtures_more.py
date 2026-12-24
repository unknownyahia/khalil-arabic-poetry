import json, os, sys, unicodedata, math, statistics
from _paths import FIXTURES, CORPUS, HAVE_CORPUS
SKIPPED = []
from ref import *
import yaml, itertools
from meter_dict import G, FEET, halves, dictionary

OUT = sys.argv[1] if len(sys.argv) > 1 else str(FIXTURES)
NOTE = "Expected values were computed by a throwaway reference implementation and must be reproduced exactly by the real code."


def dump(name, obj):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:   # byte-exact on Windows too (P-0019)
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


# 9 meter dictionary -----------------------------------------------------------
md = {}
for meter in ("taweel", "kamil"):
    sadr, ajuz, st, pairs = dictionary(meter)
    md[meter] = {
        "sadr_patterns": len(sadr),
        "ajuz_patterns": len(ajuz),
        "pairs_total": len(pairs),
        "pairs_without_tasri": sum(1 for v in pairs.values() if any(not e["tasri"] for e in v)),
        "ajuz_patterns_with_two_darb_ids": sorted(p for p, v in ajuz.items() if len(v) > 1),
        "sample_sadr": {p: v for p, v in list(sorted(sadr.items()))[:3]},
    }
dump("meter_dictionary.json", {"note": NOTE + " Generated from rules/meters.draft.yaml; regenerate after prosodist sign-off.",
                               "ruleset_revision": G["ruleset_revision"], "meters": md,
                               "kamil_note": "D3 and D5 share the foot متْفا (1010). In a taṣrīʿ first bayt both KAM-A1D3 and KAM-A2D5 are reachable; the other bayts' ʿarūḍ resolves the family."})

# 10 scansion examples ----------------------------------------------------------
taw = dictionary("taweel")[3]
kam = dictionary("kamil")[3]


def half(segs):
    return "".join(s["pattern"] for s in segs)


ahmed_sadr = [
    {"reading": "بِسَيْفِكَ", "prosodic": "بِسَيْفِكَ", "pattern": "11011", "rules": []},
    {"reading": "يَعْلُو الْحَقُّ", "prosodic": "يَعْلُلْحَقْقُ", "pattern": "1010101", "rules": ["PW03", "PW05", "PW01"]},
    {"reading": "وَالْحَقُّ", "prosodic": "وَلْحَقْقُ", "pattern": "10101", "rules": ["PW03", "PW01"]},   # PW04 removed 23 Dec 2026 (P-0028): the lām already carries its sukūn
    {"reading": "أَغْلَبُ", "prosodic": "أَغْلَبُو", "pattern": "10110", "rules": ["PW09"]},
]
ahmed_ajuz = [
    {"reading": "وَيُنْصَرُ", "prosodic": "وَيُنْصَرُ", "pattern": "11011", "rules": []},
    {"reading": "دِينُ اللَّهِ", "prosodic": "دِينُلْلَاهِ", "pattern": "1010101", "rules": ["PW03", "PW04", "PW07", "PW01"]},   # PW04 added 23 Dec 2026 (P-0028): the article's lām is dropped
    {"reading": "أَيَّانَ", "prosodic": "أَيْيَانَ", "pattern": "10101", "rules": ["PW01"]},
    {"reading": "تَضْرِبُ", "prosodic": "تَضْرِبُو", "pattern": "10110", "rules": ["PW09"]},
]
antara_sadr = [
    {"reading": "هَلْ", "prosodic": "هَلْ", "pattern": "10", "rules": []},
    {"reading": "غَادَرَ الشُّعَرَاءُ", "prosodic": "غَادَرَشْشُعَرَاءُ", "pattern": "1011011101", "rules": ["PW03", "PW04", "PW01"]},
    {"reading": "مِنْ", "prosodic": "مِنْ", "pattern": "10", "rules": []},
    {"reading": "مُتَرَدَّمِ", "prosodic": "مُتَرَدْدَمِي", "pattern": "1110110", "rules": ["PW01", "PW09"]},
]
antara_ajuz = [
    {"reading": "أَمْ", "prosodic": "أَمْ", "pattern": "10", "rules": []},
    {"reading": "هَلْ", "prosodic": "هَلْ", "pattern": "10", "rules": []},
    {"reading": "عَرَفْتَ الدَّارَ", "prosodic": "عَرَفْتَدْدَارَ", "pattern": "11010101", "rules": ["PW03", "PW04", "PW01"]},
    {"reading": "بَعْدَ", "prosodic": "بَعْدَ", "pattern": "101", "rules": []},
    {"reading": "تَوَهُّمِ", "prosodic": "تَوَهْهُمِي", "pattern": "110110", "rules": ["PW01", "PW09"]},
]
bad_sadr = [dict(ahmed_sadr[0], reading="بِسَيِفِكَ", prosodic="بِسَيِفِكَ", pattern="11111")] + ahmed_sadr[1:]

examples = []
for eid, src, meter, d, s, a, exp_out in [
    ("ahmed02-bayt1", "Local Shawqi file Ahmed02, lines 1-2. Internal rule-author example: permission pending, not a qualification item.", "taweel", taw, ahmed_sadr, ahmed_ajuz, "pass"),
    ("antara-muallaqa-bayt1", "ʿAntara ibn Shaddād, muʿallaqa, opening bayt (public domain). Rule-author example: keep this poem out of qualification clusters.", "kamil", kam, antara_sadr, antara_ajuz, "pass"),
    ("binding-mark-wrong-kasra", "Ahmed02 bayt 1 with one wrong emitted mark: kasra instead of sukūn on the yāʾ of بسيفك.", "taweel", taw, bad_sadr, ahmed_ajuz, "fail"),
]:
    sp, ap = half(s), half(a)
    entries = d.get((sp, ap)) or []
    fams = sorted({e["family"] for e in entries})
    out = "pass" if entries else "fail"
    assert out == exp_out, eid
    examples.append({
        "id": eid, "source": src, "requested_meter": meter,
        "sadr": {"segments": s, "pattern": sp}, "ajuz": {"segments": a, "pattern": ap},
        "expected": {"meter": out, "families": fams,
                     "feet": ({"sadr": entries[0]["sadr_feet"][0], "ajuz": entries[0]["ajuz_feet"][0]} if entries else None),
                     "reason": None if entries else "meter.no_allowed_pattern"},
    })
TYPED = ("The readings, their prosodic writing, patterns and rule lists were typed by hand from 03 §4 (the meter verdicts, families and feet are computed);"
         " the real code reproduces every one of them. A rule list names, in the order applied, the rules that changed the reading's text."
         " Corrected 23 Dec 2026 (P-0028): two rule lists did not follow that convention.")
dump("scansion_examples.json", {"note": TYPED + " Inputs are full readings (the stage after the reading provider). Prosodic writing rule IDs refer to 03-verifier.md §4 and are DRAFT pending prosodist sign-off. 1 = mutaḥarrik, 0 = sākin.",
                                 "examples": examples})

# 11 rawi (draft) ------------------------------------------------------------------
rawi = [
    {"id": "ishba_after_rawi", "ending": "أَغْلَبُ", "source": "Ahmed02 line 1", "expected": {"rawi": "ب", "suffix": "", "lengthening": "ū (unwritten)", "rule": "RW01"}},
    {"id": "itlaq_alif_written", "ending": "الجَوابا", "source": "Ahmed 04 line 2", "expected": {"rawi": "ب", "suffix": "ا", "rule": "RW02"}},
    {"id": "alif_maqsura_after_rawi", "ending": "حابى", "source": "Ahmed 04 line 86", "expected": {"rawi": "ب", "suffix": "ى", "rule": "RW03"}},
    {"id": "plural_waw_silent_alif", "ending": "وَأَسهَبوا", "source": "Ahmed02 line 68", "expected": {"rawi": "ب", "suffix": "وا", "rule": "RW04"}},
    {"id": "hamza_on_waw_seat", "ending": "جاؤوا", "source": "Ahmed01 line 78", "expected": {"rawi": "ء", "suffix": "وا", "rule": "RW05", "pilot_inventory": False}},
    {"id": "hamza_after_long_alif", "ending": "الماءُ", "source": "Ahmed01 line 2", "expected": {"rawi": "ء", "suffix": "", "ridf": "ا", "rule": "RW01", "pilot_inventory": False}},
    {"id": "muqayyad_sukun", "ending": "الطَّرَبْ", "source": "synthetic", "expected": {"rawi": "ب", "suffix": "", "rule": "RW06"}},
    {"id": "pronoun_hah_after_vowel", "ending": "قَدْرَهُ", "source": "synthetic", "expected": {"rawi": "ر", "suffix": "هُ", "rule": "RW07", "confirm": "hāʾ after a mutaḥarrik is waṣl; prosodist to confirm"}},
    {"id": "pronoun_hah_after_sukun", "ending": "مِنْهُ", "source": "synthetic", "expected": {"rawi": None, "outcome": "uncertain", "reason": "rawi.ambiguous_suffix", "rule": "RW08"}},
    {"id": "ta_marbuta_final", "ending": "رَحْمَةْ", "source": "synthetic", "expected": {"rawi": None, "outcome": "uncertain", "reason": "rawi.unresolved", "rule": "RW09", "note": "out of pilot scope"}},
    {"id": "written_long_i_after_rawi", "ending": "مِحْمَلِي", "source": "Imruʾ al-Qays, muʿallaqa (Wikisource page 1437)", "expected": {"rawi": "ل", "suffix": "ي", "rule": "RW10", "note": "P-0064: the long ī written out is the waṣl"}},
    {"id": "written_long_u_after_rawi", "ending": "يَدْعُو", "source": "synthetic", "expected": {"rawi": "ع", "suffix": "و", "rule": "RW10"}},
]
dump("rawi_cases.draft.json", {"note": "DRAFT pending prosodist sign-off. Grades the rawī as a letter only; other rhyme defects are recorded separately. Shawqi-derived endings are internal rule-author examples. The expected answers were typed by hand from 03 §9 (P-0028); rawi, suffix, rule, outcome and reason are binding, while lengthening, confirm and note are commentary.",
                               "cases": rawi})

if HAVE_CORPUS:  # needs the local Shawqi files, which stay out of Git
    # 12 vocalization -----------------------------------------------------------------
    root = str(CORPUS)
    a02 = open(os.path.join(root, "Ahmed02 بسيفك يعلو.txt"), "rb").read().decode("utf-8").split("\r\n")
    line1 = a02[0]
    stripped = "".join(c for c in line1 if c not in MARKS)
    partial = "بِسيفك يعلو الحقُّ والحقُّ أغلبُ"
    vc = []
    for cid, t in [("shawqi_line_as_transcribed", line1), ("same_line_marks_removed", stripped), ("same_line_few_marks", partial), ("no_arabic_letters", "|| 123"), ("fully_marked_reading", "بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ")]:
        m, l = marked_share(t)
        vc.append({"id": cid, "text": t, "marked_letters": m, "letters": l, "share": None if not l else round(m / l, 6), "condition": vocal_condition(m, l)})
    shares = []
    for fn in sorted(os.listdir(root)):
        for ln in open(os.path.join(root, fn), "rb").read().decode("utf-8").split("\r\n"):
            m, l = marked_share(ln)
            if l:
                shares.append(m / l)
    shares.sort()
    n = len(shares)
    alloc_cases = []
    for survey in [{"base_0.6b": {"unvocalized": 0.85, "partial": 0.10, "full": 0.05}, "base_1.7b": {"unvocalized": 0.70, "partial": 0.26, "full": 0.04}},
                   {"base_0.6b": {"unvocalized": 0.40, "partial": 0.35, "full": 0.25}, "base_1.7b": {"unvocalized": 0.50, "partial": 0.30, "full": 0.20}}]:
        pooled = {c: (survey["base_0.6b"][c] + survey["base_1.7b"][c]) / 2 for c in ("unvocalized", "partial", "full")}
        gated = sorted(c for c in pooled if any(survey[k][c] >= 0.25 for k in survey))
        alloc_cases.append({"survey_shares": survey, "pooled": pooled, "gated_conditions": gated,
                            "valid_displays_30_min3": allocate(30, pooled, 3), "invalid_displays_46": allocate(46, pooled, 0)})
    dump("vocalization_cases.json", {
        "note": NOTE + " Marked letter = Arabic letter (U+0621–U+063A, U+0641–U+064A, U+0671–U+06D3) immediately followed, after NFC, by one of U+064B–U+0652. Cut-offs: unvocalized < 0.05 <= partial < 0.30 <= full. Pooled shares are the mean over checkpoints; allocation is largest-remainder with ties in the order unvocalized, partial, full.",
        "cases": vc,
        "shawqi_lines": {"lines": n, "median_share": statistics.median(shares), "p1_nearest_rank": shares[math.ceil(0.01 * n) - 1], "min": shares[0],
                         "lines_below_0.30": sum(1 for s in shares if s < 0.30)},
        "allocation_cases": alloc_cases})

else:
    SKIPPED.append('12 vocalization')

# 13 qualification gates ------------------------------------------------------------
cp = [{"false_accepts": x, "n": nn, "upper_95": round(cp_upper(x, nn), 6)} for x, nn in [(0, 28), (0, 29), (1, 45), (1, 46), (2, 60), (2, 61), (3, 75), (3, 76)]]


def gate(valid_pass, valid_n, fa, inv_n, strata=None):
    vr = valid_pass / valid_n
    fr = fa / inv_n
    ub = cp_upper(fa, inv_n)
    g = {"valid_pass_ge_0.80": vr >= 0.80, "false_accept_rate_le_0.05": fr <= 0.05, "cp_upper_le_0.10": ub <= 0.10}
    for s, (p, nn) in (strata or {}).items():
        g[f"valid_pass_{s}_ge_0.80"] = p / nn >= 0.80
    return {"valid_pass_rate": round(vr, 6), "false_accept_rate": round(fr, 6), "cp_upper_95": round(ub, 6), "gates": g,
            "decision": "qualified" if all(g.values()) else "not_qualified"}


gcases = [
    {"id": "meets_all", "input": {"valid_n": 30, "valid_pass": 25, "valid_abstain": 3, "valid_fail": 2, "invalid_n": 46, "false_accepts": 1}, "expected": gate(25, 30, 1, 46)},
    {"id": "one_fa_in_45_fails_bound", "input": {"valid_n": 30, "valid_pass": 27, "invalid_n": 45, "false_accepts": 1}, "expected": gate(27, 30, 1, 45)},
    {"id": "abstentions_sink_valid_rate", "input": {"valid_n": 30, "valid_pass": 23, "valid_abstain": 7, "invalid_n": 46, "false_accepts": 0}, "expected": gate(23, 30, 0, 46)},
    {"id": "unvocalized_stratum_fails", "input": {"valid_n": 30, "valid_pass": 25, "invalid_n": 46, "false_accepts": 0, "gated_strata": {"unvocalized": {"valid_n": 18, "valid_pass": 14}}},
     "expected": gate(25, 30, 0, 46, {"unvocalized": (14, 18)})},
]
dump("qualification_gate_cases.json", {"note": NOTE + " Upper bound: scipy.stats.beta.ppf(0.95, x+1, n-x), or 1 when x = n. Abstentions on valid displays count as non-passes; abstentions on invalid displays are not false accepts.",
                                       "clopper_pearson": cp, "cases": gcases})

# 14 scarcity -------------------------------------------------------------------------
sc = [
    {"id": "one_present", "pools": ["present"] + ["absent"] * 9},
    {"id": "none_present", "pools": ["absent"] * 10},
    {"id": "two_present", "pools": ["present", "present"] + ["absent"] * 8},
    {"id": "one_present_one_open", "pools": ["present", "indeterminate"] + ["absent"] * 8},
    {"id": "two_present_with_open", "pools": ["present", "present", "indeterminate"] + ["absent"] * 7},
]
for c in sc:
    c["expected"] = scarcity(c["pools"])
dump("scarcity_cases.json", {"note": "A pool is present when at least one candidate is expert-confirmed valid for structure, meter and rawī; absent when every candidate is confirmed invalid or failed operationally; indeterminate otherwise. Trigger needs at most one present pool and no indeterminate pool.", "cases": sc})

# 15 evaluation: aggregation and joint outcomes --------------------------------------------
agg = [{"ratings": r, "aggregate": aggregate_ratings(r)} for r in [[3, 4, 5], [4, 4, 2], [3, 4], [3, 5], [5], []]]
jo_rows = [
    {"id": "success", "served": True, "length_ok": True, "meter": "valid", "rawi": "valid", "subject_ratings": [4, 5, 3]},
    {"id": "undelivered", "served": False, "length_ok": None, "meter": "not_applicable", "rawi": "not_applicable", "subject_ratings": []},
    {"id": "wrong_count", "served": True, "length_ok": False, "meter": "valid", "rawi": "valid", "subject_ratings": [5, 5, 5]},
    {"id": "meter_defect", "served": True, "length_ok": True, "meter": "invalid", "rawi": "valid", "subject_ratings": [5, 5, 5]},
    {"id": "rawi_unresolved", "served": True, "length_ok": True, "meter": "valid", "rawi": "indeterminate", "subject_ratings": [5, 5, 5]},
    {"id": "subject_midpoint_fail", "served": True, "length_ok": True, "meter": "valid", "rawi": "valid", "subject_ratings": [3, 4]},
    {"id": "subject_midpoint_pass", "served": True, "length_ok": True, "meter": "valid", "rawi": "valid", "subject_ratings": [3, 5]},
    {"id": "subject_missing", "served": True, "length_ok": True, "meter": "valid", "rawi": "valid", "subject_ratings": [4]},
]
for r in jo_rows:
    r["expected"] = joint_outcome(r)
dump("evaluation_cases.json", {"note": NOTE + " Aggregate: median of three, midpoint of exactly two (not rounded), missing below two. Joint outcome precedence: delivery, length, formal defect, formal indeterminate, annotation missing, subject below 4.",
                               "aggregation": agg, "joint_outcomes": jo_rows})

# 16 bootstrap ------------------------------------------------------------------------------
rows = []
data = {"taweel.x": {"fam-a": [1, 0], "fam-b": [1], "fam-c": [0, 0], "fam-d": [-1], "fam-e": [1, 1], "fam-f": [0]},
        "kamil.x": {"fam-g": [0], "fam-h": [1, 0], "fam-i": [-1, 0], "fam-j": [1], "fam-k": [0, 1], "fam-l": [1]}}
for s, fams in data.items():
    for f, ds in fams.items():
        for k, d in enumerate(ds):
            rows.append({"request_id": f"final-{f[4:]}{k}", "family": f, "stratum": s, "d": d})
w = {"taweel.x": 0.5, "kamil.x": 0.5}
pt, lo, hi = stratified_bootstrap(rows, w, 20261221, 2000)
dump("bootstrap_case.json", {"note": NOTE + " Families resampled with replacement within strata; draw j of replicate b in stratum s picks family index derive_seed('bootstrap', analysis_seed, replicate=b, stratum=s, draw=j) % n_families_in_stratum, families sorted by ID. Interval = sorted replicates at indices floor(0.025*B) and ceil(0.975*B)-1.",
                             "analysis_seed": 20261221, "replicates": 2000, "weights": w, "rows": rows,
                             "expected": {"point": pt, "lower": lo, "upper": hi}})

if HAVE_CORPUS:  # needs the local Shawqi files, which stay out of Git
    # 17 Shawqi adapter -----------------------------------------------------------------------
    files = []
    for fn in sorted(os.listdir(root)):
        raw = open(os.path.join(root, fn), "rb").read()
        text = raw.decode("utf-8")
        lines = text.split("\r\n")
        offs, pos = [], 0
        for ln in lines:
            b = len(ln.encode("utf-8"))
            offs.append([pos, pos + b])
            pos += b + 2
        disp = unicodedata.normalize("NFC", fn)
        has_hamza = disp != unicodedata.normalize("NFD", disp)
        files.append({
            "display_name": disp,
            "on_device_spelling": "NFD" if disp.startswith("Ahmed 0") else "NFC (identical to NFD)" if not has_hamza else "NFC",
            "sha256": sha256_hex(raw), "bytes": len(raw), "physical_lines": len(lines), "crlf": text.count("\r\n"), "terminal_newline": text.endswith("\n"),
            "candidate_pairs": len(lines) // 2,
            "poem_id": poem_id("shawqi-local", disp),
            "first_pair": {"source_lines": [1, 2], "source_bytes": [offs[0], offs[1]]},
            "lines_with_surrounding_space": [i + 1 for i, ln in enumerate(lines) if ln != ln.strip()],
            "nfc_changed_lines": sum(1 for ln in lines if unicodedata.normalize("NFC", ln) != ln),
            "pairing_status": "pending_edition_check", "boundary_kind": "unknown", "boundary_source": "line_pairing",
        })
    dump("shawqi_adapter_expected.json", {"note": NOTE + " Local, permission-pending files: run this fixture only on the machine that holds them; never publish their text. poem_id uses source_id 'shawqi-local' and the NFC display name as locator. Byte spans exclude the CRLF.",
                                          "source_id": "shawqi-local", "totals": {"bytes": sum(f["bytes"] for f in files), "lines": sum(f["physical_lines"] for f in files), "pairs": sum(f["candidate_pairs"] for f in files), "nfc_changed_lines": sum(f["nfc_changed_lines"] for f in files)},
                                          "files": files})

else:
    SKIPPED.append('17 Shawqi adapter')

# 18 reliability suite ------------------------------------------------------------------
rel = [
    ("invalid_json", '{"subject": "بحر"', "input.invalid_json"),
    ("duplicate_key", '{"subject":"بحر","subject":"ليل","meter_id":"taweel","rawi":"ر","bayt_count":2}', "input.invalid_json"),
    ("missing_subject", '{"meter_id":"taweel","rawi":"ر","bayt_count":2}', "input.missing_field"),
    ("unknown_field", '{"subject":"بحر","meter_id":"taweel","rawi":"ر","bayt_count":2,"k":8}', "input.unknown_field"),
    ("latin_subject", '{"subject":"sea","meter_id":"taweel","rawi":"ر","bayt_count":2}', "input.invalid_subject"),
    ("subject_control", '{"subject":"بحر\\u0007","meter_id":"taweel","rawi":"ر","bayt_count":2}', "input.invalid_subject"),
    ("subject_bidi_control", '{"subject":"بحر\\u202e","meter_id":"taweel","rawi":"ر","bayt_count":2}', "input.invalid_subject"),
    ("subject_surrounding_space", '{"subject":" بحر","meter_id":"taweel","rawi":"ر","bayt_count":2}', "input.invalid_subject"),
    ("subject_not_nfc", json.dumps({"subject": unicodedata.normalize("NFD", "أمل"), "meter_id": "taweel", "rawi": "ر", "bayt_count": 2}, ensure_ascii=False), "input.not_nfc"),
    ("subject_241_code_points", json.dumps({"subject": "ب" * 241, "meter_id": "taweel", "rawi": "ر", "bayt_count": 2}, ensure_ascii=False), "input.subject_too_long"),
    ("unsupported_meter", '{"subject":"بحر","meter_id":"basit","rawi":"ر","bayt_count":2}', "input.unsupported_meter"),
    ("disallowed_rawi", '{"subject":"بحر","meter_id":"taweel","rawi":"ه","bayt_count":2}', "input.unsupported_rawi"),
    ("multi_letter_rawi", '{"subject":"بحر","meter_id":"taweel","rawi":"بر","bayt_count":2}', "input.unsupported_rawi"),
    ("length_3", '{"subject":"بحر","meter_id":"taweel","rawi":"ر","bayt_count":3}', "input.unsupported_length"),
    ("length_string", '{"subject":"بحر","meter_id":"taweel","rawi":"ر","bayt_count":"2"}', "input.invalid_type"),
    ("length_boolean", '{"subject":"بحر","meter_id":"taweel","rawi":"ر","bayt_count":true}', "input.invalid_type"),
    ("length_float_token", '{"subject":"بحر","meter_id":"taweel","rawi":"ر","bayt_count":2.0}', "input.invalid_type"),
    ("seed_negative", '{"subject":"بحر","meter_id":"taweel","rawi":"ر","bayt_count":2,"seed":-1}', "input.invalid_seed"),
    ("seed_too_large", '{"subject":"بحر","meter_id":"taweel","rawi":"ر","bayt_count":2,"seed":9007199254740992}', "input.invalid_seed"),
]
dump("reliability_suite.json", {"note": "Every case is rejected before any pool exists: CLI exit 2, API 422 with the code shown. Check order: JSON syntax and duplicates, unknown or missing fields, types (JSON integer tokens only), subject rules, meter, rawī, length, seed. A context overflow found after rendering returns input.context_overflow.",
                                "cases": [{"id": i, "body": b, "expected_code": c} for i, b, c in rel]})

# 19 subject review -----------------------------------------------------------------------
dump("subject_review_cases.json", {"note": "Review min(100, batch size) proposals drawn by ascending derive_seed('subject_review_sample', batch_id=..., proposal_id=...). A proposal is accepted when its reviewed score is at least 4 of 5 and it adds no unsupported specifics. Approve the batch when at least 90% of reviewed proposals are accepted.",
                                   "cases": [
                                       {"id": "large_batch_approved", "batch_size": 640, "reviewed": 100, "accepted": 92, "expected": "batch_approved"},
                                       {"id": "large_batch_quarantined", "batch_size": 640, "reviewed": 100, "accepted": 88, "expected": "batch_quarantined"},
                                       {"id": "small_batch_all_reviewed", "batch_size": 40, "reviewed": 40, "accepted": 36, "expected": "batch_approved"},
                                       {"id": "boundary_exactly_90", "batch_size": 300, "reviewed": 100, "accepted": 90, "expected": "batch_approved"}]})
print("part 2 ok", pt, lo, hi)

if SKIPPED:
    print("skipped without the corpus:", ", ".join(SKIPPED))

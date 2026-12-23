"""Build one valid example per schema plus negative cases, validate them, write fixtures/schema_examples.json."""
import hashlib, json, os, sys, unicodedata
sys.path.insert(0, os.path.dirname(__file__))
from ref import canonical_bytes, hex16, derive_seed, poem_id, cluster_id, render_prompt_v1
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from _paths import DESIGN
D = str(DESIGN) + "/"
OUT = sys.argv[1] if len(sys.argv) > 1 else D + "fixtures"
schemas = {}
for f in sorted(os.listdir(D + "schemas")):
    s = json.load(open(D + "schemas/" + f, encoding="utf-8")); schemas[f[:-len(".schema.json")]] = s
reg = Registry().with_resources([(s["$id"], Resource.from_contents(s)) for s in schemas.values()])
def V(name): return Draft202012Validator(schemas[name], registry=reg)
H = lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()
Z = "0" * 64
TS = "2026-12-21T09:30:00.000Z"
RUN = "run-20261221T093000Z-0a1b2c3d"
ATT = {"run_id": RUN, "parent_run_id": None}

req = {"subject": "هدوء البحر عند الفجر", "meter_id": "taweel", "rawi": "ب", "bayt_count": 2}
display = "بِسَيفِكَ يَعلو الحَقُّ وَالحَقُّ أَغلَبُ || وَيُنصَرُ دينُ اللَهِ أَيّانَ تَضرِبُ\nسطر ثانٍ للعرض || عجز ثانٍ للعرض"
ckpt, gen_prof = H("model"), H("generator-profile")
pk = "pk-" + hex16({"checkpoint_sha256": ckpt, "generator_profile_sha256": gen_prof, "replicate": 0, "request_id": "pilot-0001"})
pool = "pool-" + hex16({"pool_key": pk, "run_id": RUN})
sch = "sch-" + hex16({"arm_id": "verified", "checkpoint_role": "base", "protocol_sha256": H("protocol"), "replicate": 0, "request_id": "pilot-0001"})
pid = poem_id("authored-structure-fixture", "fixture-001")
cid = cluster_id([pid])
A02 = next(f for f in json.load(open(D + "fixtures/shawqi_adapter_expected.json", encoding="utf-8"))["files"] if f["display_name"].startswith("Ahmed02"))
seed0 = derive_seed("slot", experiment_seed=20261221, request_id="pilot-0001", replicate=0, slot=0)

valid = {
  "request": req,
  "request-manifest-row": {"schema_version": 1, "request_id": "pilot-0001", "prompt_family_id": "fam-sea-dawn", "split": "pilot",
                           "sampling_stratum": "taweel.common_rawi.len2", "scope_version": "two-meter-v1", "permission_ref": H("permission"), "request": req},
  "schedule-row": {"schema_version": 1, "schedule_id": sch, "protocol_sha256": H("protocol"), "request_id": "pilot-0001", "prompt_family_id": "fam-sea-dawn",
                   "sampling_stratum": "taweel.common_rawi.len2", "checkpoint_role": "base", "checkpoint_sha256": ckpt, "adaptation_seed": None,
                   "replicate": 0, "arm_id": "verified", "pool_key": pk, "deadline_profile": "pilot-reference", "panel_member": True},
  "candidate-pool": {"schema_version": 1, "pool_id": pool, "pool_key": pk, "attempt": ATT, "request_id": "pilot-0001", "replicate": 0,
                     "checkpoint": {"model_sha256": ckpt, "tokenizer_sha256": H("tokenizer"), "adapter_sha256": None},
                     "generator_profile_sha256": gen_prof, "prompt_profile": "arabic_zero_shot_v1", "boundary_policy": "requested_lines_blank_eos_v2", "K": 4,
                     "budgets": {"max_new_tokens_per_slot": 256, "max_new_tokens_total": 1024, "generator_time_ms": 60000, "end_to_end_deadline_ms": 90000},
                     "observed": {"generated_tokens_total": 412, "generation_elapsed_ms": 18250}, "sealed_at": TS, "slots_sha256": H("slots")},
  "candidate-slot": {"schema_version": 1, "pool_id": pool, "slot": 0, "slot_seed": seed0, "terminal_status": "line_guard", "interruption_cause": None,
                     "started_at": TS, "elapsed_ms": 4100, "max_new_tokens": 256, "generated_token_count": 61,
                     "token_ids": {"path": "pools/%s/slot-0.ids" % pool, "sha256": H("ids")}, "raw_text": {"path": "pools/%s/slot-0.txt" % pool, "sha256": H("raw")},
                     "payload": {"start_byte": 0, "end_byte": 233, "nonempty": True, "leading_blank_lines": 0, "suffix_bytes": 0, "scored_token_span": [0, 61]}, "attempt": ATT},
  "candidate-assessment": {"schema_version": 1, "pool_id": pool, "slot": 0, "assessor": "likelihood", "assessor_version": "likelihood-v1",
                           "likelihood": {"logprob_sum": -97.6, "token_count": 61, "mean": -1.6, "permissive_only": False}, "elapsed_ms": 140},
  "verification-report": {"schema_version": 1, "pool_id": pool, "slot": 0, "request_sha256": hashlib.sha256(canonical_bytes(req)).hexdigest(),
      "parser_version": "bayt_lines_v1", "ruleset_id": "classical-two-meter", "ruleset_revision": "draft-1", "provider_profile": "camel_mle-calima-msa-r13-w4-r32-p16",
      "decision_rule": "unanimous_plausible_readings_v1", "structure_ok": True, "length_ok": True,
      "meter": {"outcome": "uncertain", "reasons": ["vocalization.conflicting_readings"]}, "rawi": {"outcome": "pass", "reasons": []}, "copy": None,
      "eligible": "maybe", "families_reachable": ["TAW-A1D2"],
      "bayts": [{"bayt_index": 0, "boundary_kind": "unknown",
                 "sadr": {"text": "بِسَيفِكَ يَعلو الحَقُّ وَالحَقُّ أَغلَبُ", "coverage_complete": True,
                          "patterns": [{"pattern": "1101110101011010110110", "reading": "بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ", "prosodic_writing": "بِسَيْفِكَ يَعْلُلْحَقْقُ وَلْحَقْقُ أَغْلَبُو", "rank": 0}]},
                 "ajuz": {"text": "وَيُنصَرُ دينُ اللَهِ أَيّانَ تَضرِبُ", "coverage_complete": True,
                          "patterns": [{"pattern": "1101110101011010110110", "reading": "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَضْرِبُ", "prosodic_writing": "وَيُنْصَرُ دِينُلْلَاهِ أَيْيَانَ تَضْرِبُو", "rank": 0}]},
                 "matches": [{"sadr_pattern": "1101110101011010110110", "ajuz_pattern": "1101110101011010110110", "families": ["TAW-A1D2"], "tasri": False,
                              "sadr_feet": ["faulu", "mafailun", "faulun", "mafailun_q"], "ajuz_feet": ["faulu", "mafailun", "faulun", "mafailun_q"]}],
                 "meter_outcome": "pass", "rawi_candidates": [{"letter": "ب", "suffix": "", "rule_id": "RW01"}], "rawi_outcome": "pass", "reasons": []}],
      "elapsed_ms": {"parse": 1, "readings": 850, "meter": 12, "rawi": 2}},
  "selection-result": {"schema_version": 1, "schedule_id": sch, "request_id": "pilot-0001", "replicate": 0, "arm_id": "verified", "pool_id": pool,
                       "selector_version": "verified-v1", "selected_slot": 1, "served": True, "outcome": "served", "display_sha256": H(display),
                       "timing": {"generation_elapsed_ms": 18250, "selector_elapsed_ms": 3900, "end_to_end_ms": 22150, "deadline_ms": 90000, "source": "scheduled_run"},
                       "attempt": ATT, "attempt_history": [{"run_id": RUN, "included": True, "reason": "first eligible attempt"}]},
  "blind-item": {"schema_version": 1, "blind_id": "b-abcdefghijklmnop", "role": "literary_rater", "rubric_version": "literary-v1", "batch_id": "pilot-lit-01",
                 "display_text": display, "display_sha256": H(display), "subject": req["subject"]},
  "rating": {"schema_version": 1, "blind_id": "b-abcdefghijklmnop", "rater_id": "r-a1b2c3d4", "role": "prosody_reader", "revision": 1, "active": True,
             "rubric_version": "formal-v1", "judgment_status": "complete", "submitted_at": TS, "elapsed_s": 190,
             "formal": {"structure_ok": True, "bayts": [{"bayt_index": 0, "meter": "taweel", "family": "TAW-A1D2", "rawi": "ب", "boundary_kind": "word_boundary",
                                                         "scansion": "1101 1101010 11010 110110 | 1101 1101010 11010 110110", "defects": [], "confidence": "high"}]}},
  "adjudication": {"schema_version": 1, "blind_id": "b-abcdefghijklmnop", "method": "adjudicated", "input_ratings": [{"rater_id": "r-a1b2c3d4", "revision": 1}, {"rater_id": "r-e5f6g7h8", "revision": 1}],
                   "adjudicator_id": "r-z9y8x7w6", "revision": 1, "structure_ok": True,
                   "bayts": [{"bayt_index": 0, "meter": "taweel", "family": "TAW-A1D2", "rawi": "ب"}], "rationale": "Second reader misread the sukūn on بسيفك."},
  "scored-request": {"schema_version": 1, "schedule_id": sch, "analysis_revision": "final-analysis-v1", "request_id": "pilot-0001", "prompt_family_id": "fam-sea-dawn",
                     "sampling_stratum": "taweel.common_rawi.len2", "arm_id": "verified", "checkpoint_role": "base", "replicate": 0, "served": True,
                     "selector_outcome": "served", "length_ok": True, "expert_meter": "valid", "expert_rawi": "valid", "subject_ratings_n": 2, "subject_aggregate": 4.0,
                     "literary": {"fluency": 4.0, "coherence": 3.5, "craft": 3.0, "composite": 3.5}, "joint_outcome": "joint_success", "joint_success": True,
                     "flags": ["two_subject_ratings"], "evidence": ["selections/verified.jsonl#" + sch]},
  "decision-row": {"schema_version": 1, "criterion_id": "C2_statistical_evidence", "intent": "Paired 95% lower bound above zero",
                   "estimate": 0.12, "interval": [0.03, 0.21], "denominator": 228, "threshold": 0.0, "unit": "proportion_points", "outcome": "met",
                   "analysis_revision": "final-analysis-v1", "evidence": ["scores/scores.jsonl", "report/bootstrap.json"]},
  "qualification-record": {"schema_version": 1, "item_id": "q-taweel-meter-ahmed-x-broken-01", "set": "qualification", "requested_meter": "taweel", "requested_rawi": "ب",
                           "checks": ["meter"], "cluster_id": cid, "source_poem_ref": "edition-x:poem-12", "poet_id": "poet-x",
                           "display_text": "صدر معدل || عجز سليم\nصدر ثان || عجز ثان", "vocalization_condition": "partial",
                           "perturbation": {"kind": "broken_foot", "description": "One long syllable shortened in bayt 1, foot 2."},
                           "intended_truth": {"meter": "invalid"}, "adjudicated_truth": {"meter": "invalid"}, "primary_for": ["meter:invalid"]},
  "qualification-result": {"schema_version": 1, "meter": "taweel", "check": "meter", "stratum": "all", "valid_n": 30, "valid_pass": 25, "valid_explicit_fail": 2,
                           "valid_abstain": 3, "invalid_n": 46, "false_accepts": 1, "invalid_explicit_fail": 41, "invalid_abstain": 4,
                           "valid_pass_rate": 0.833333, "false_accept_rate": 0.021739, "cp_upper_95": 0.099024, "independent_clusters": 46,
                           "poets": {"poet-x": 14, "poet-y": 12, "poet-z": 20}, "fixture_sha256": H("fixtures"), "labels_sha256": H("labels"),
                           "gates": {"valid_pass_ge_0.80": True, "false_accept_rate_le_0.05": True, "cp_upper_le_0.10": True}, "decision": "qualified"},
  "poem-record": {"schema_version": 1, "poem_id": pid, "record_version": 1, "content_sha256": H("content"),
                  "source": {"source_id": "authored-structure-fixture", "revision": "v1", "record_locator": "fixture-001", "file_sha256": H("file")},
                  "poet": None, "era_id": None, "source_theme": None, "subject": None, "subject_label": None, "meter": None, "rawi": None,
                  "diacritization": "partial", "normalization_version": "nfc-v1",
                  "bayts": [{"sadr": "طابَ الهَوى", "ajuz": "بَدا القَمَرُ", "boundary_kind": "word_boundary", "boundary_source": "source_delimiter", "source_lines": [1, 2], "source_bytes": [[0, 19], [21, 42]]},
                            {"sadr": "مَرَّ النَّسيمُ", "ajuz": "صَفا الخَبَرُ", "boundary_kind": "word_boundary", "boundary_source": "source_delimiter", "source_lines": [3, 4], "source_bytes": [[44, 71], [73, 96]]}],
                  "pairing_status": "source_delimited", "cluster_id": None, "use_decision_ref": H("use-decision")},
  "split-assignment": {"schema_version": 1, "poem_id": pid, "record_version": 1, "cluster_id": cid, "partition": "train", "reason": None},
  "source-registry-entry": {"source_id": "shawqi-local", "kind": "file_tree", "title": "Local Ahmed Shawqi transcriptions", "url": None, "edition": None,
                            "acquired_on": "2026-12-21", "revision": "local-2026-12-21", "terms_evidence": [],
                            "files": [{"spelling": "Poetry/AhmedShawqi/Ahmed02 بسيفك يعلو.txt", "display_name": "Ahmed02 بسيفك يعلو.txt",
                                       "sha256": A02["sha256"], "bytes": A02["bytes"]}],
                            "permitted_uses": {k: "pending" for k in ["acquisition", "internal_indexing", "training", "evaluation", "reviewer_access", "hosted_judge", "excerpt_publication", "adapter_release", "serving"]},
                            "attribution": "Ahmed Shawqi", "owner": "data steward", "restrictions": ["permission pending; local fixtures only"], "status": "pending_review"},
  "training-example": {"schema_version": 1, "example_id": "ex-" + hex16({"bayt_range": [0, 2], "poem_id": pid, "record_version": 1}), "poem_id": pid, "record_version": 1,
                       "cluster_id": cid, "partition": "train", "bayt_range": [0, 2], "request": {"subject": "الحنين إلى الليل", "meter_id": "kamil", "rawi": "ر", "bayt_count": 2},
                       "prompt_profile": "arabic_zero_shot_v1", "tokenizer_sha256": H("tokenizer"), "prompt_ids_sha256": H("p"), "target_ids_sha256": H("t"),
                       "prompt_tokens": 58, "target_tokens": 40, "eos_id": 151643, "supervised_tokens": 41},
  "clearance-record": {"schema_version": 1, "display_sha256": H(display), "subject_context_sha256": H(req["subject"]),
                       "index_versions": {"training": H("train-index"), "external_reference": H("ext-index")}, "audit_policy": "originality-v1",
                       "disposition": "non_substantive", "hits": [{"index_role": "external_reference", "kind": "near_duplicate", "source_ref": "ext:opaque-17", "span": [0, 41], "score": 0.87, "threshold_version": "copy-thresholds-v1"}],
                       "review": [{"reviewer_id": "r-q1w2e3r4", "decision": "non_substantive", "rationale": "Stock opening formula.", "at": TS}],
                       "release_scope": "controlled_demo", "state": "cleared", "updated_at": TS},
  "manifest": {"schema_version": 1, "artifact_type": "candidate_pool", "artifact_id": pool, "producer": {"command": "arabic-poetry generate", "code_revision": "0" * 40, "package_version": "0.1.0"},
               "run_id": RUN, "protocol_ref": {"protocol_id": "pilot-frozen", "sha256": H("protocol")},
               "inputs": [{"role": "requests", "artifact_id": "pilot-requests", "sha256": H("requests")}, {"role": "checkpoint", "artifact_id": "qwen3-06b-base", "sha256": ckpt}],
               "files": [{"path": "pool.json", "bytes": 912, "sha256": H("pool.json"), "media_type": "application/json"},
                         {"path": "slots.jsonl", "bytes": 4380, "sha256": H("slots"), "media_type": "application/x-ndjson", "records": 4}],
               "access_scope": "controlled", "permissions_ref": H("permission"), "summary": {"slots": 4, "normal_stops": 3}},
  "terminal-summary": {"schema_version": 1, "command": "arabic-poetry evaluate score", "status": "completed", "exit_code": 0, "run_id": RUN,
                       "artifact": {"path": "runs/pilot/scores/manifest.json", "sha256": H("scores-manifest")}, "criteria": {"C1_practical_gain": "not_met"},
                       "messages": [{"code": "score.completed", "text": "80 scheduled rows scored"}]},
  "experiment-config": {"schema_version": 1, "purpose": "feasibility", "models": {"initial": "configs/models/qwen3-06b-base.yaml", "fallback": "configs/models/qwen3-17b-base.yaml"},
                        "generation": {"slots": 4, "max_prompt_tokens": 256, "max_new_tokens_per_slot": 256, "max_new_tokens_total": 1024, "line_guard_offset": 0,
                                       "stop_policy": "requested_lines_blank_eos_v2", "prompt_profile": "arabic_zero_shot_v1",
                                       "sampling": {"kind": "top_p", "temperature": 0.8, "top_p": 0.95, "top_k": 0, "repetition_penalty": 1.0}},
                        "selection": {"arms": ["likelihood", "verified"], "verifier_profile": "configs/verification/qualified-two-meter.yaml",
                                      "subject_ranker": "configs/models/multilingual-e5-small-fixed.yaml", "copy_policy": None},
                        "budget_profile": "configs/hardware/pilot-reference.yaml", "evidence_profile": "configs/evaluation/pilot-audit.yaml",
                        "seeds": {"experiment_seed": 20261221, "protocol_seed": 7}},
  "model-config": {"schema_version": 1, "model_id": "qwen3-06b-base", "hf_repo": "Qwen/Qwen3-0.6B-Base", "revision": "a" * 40,
                   "files": [{"path": "model.safetensors", "sha256": H("weights")}], "loader": "AutoModelForCausalLM", "trust_remote_code": False, "code_revision": None,
                   "tokenizer": {"revision": "a" * 40, "add_special_tokens": False, "eos_ids": [151643], "pad_id": 151643}, "precision": "bfloat16",
                   "max_context": 2048, "adapter": None, "license_decision_ref": H("license"), "prompt_adapter": "arabic_zero_shot_v1"},
}
api_req = {"subject": "هدوء البحر عند الفجر", "meter_id": "taweel", "rawi": "ر", "bayt_count": 2, "seed": 1729, "profile_id": "verified-arabic"}
api_resp = {"schema_version": 1, "request_id": "example-request-id", "status": "pending_clearance", "seed": 1729, "profile_id": "verified-arabic",
            "profile_revision": "example-profile-revision", "status_path": "/v1/requests/example-request-id", "poem": None}

invalid = [
  ("candidate-slot", "worker_error without interruption_cause", {**valid["candidate-slot"], "terminal_status": "worker_error", "payload": None}),
  ("candidate-slot", "budget_unstarted with tokens", {**valid["candidate-slot"], "terminal_status": "budget_unstarted", "payload": None, "raw_text": None}),
  ("candidate-slot", "normal stop without payload record", {**valid["candidate-slot"], "payload": None}),
  ("selection-result", "served with a failure outcome", {**valid["selection-result"], "outcome": "no_eligible_candidate"}),
  ("selection-result", "unserved with outcome served", {**valid["selection-result"], "served": False}),
  ("terminal-summary", "refused with exit code 0", {**valid["terminal-summary"], "status": "refused"}),
  ("blind-item", "prosody item carrying the subject", {**valid["blind-item"], "role": "prosody_reader"}),
  ("scored-request", "formal defect marked as joint success", {**valid["scored-request"], "joint_outcome": "formal_defect"}),
  ("request", "bayt_count 3", {**req, "bayt_count": 3}),
  ("request", "rawi outside the inventory", {**req, "rawi": "ق"}),
  ("request", "subject with surrounding space", {**req, "subject": " " + req["subject"]}),
  ("manifest", "file path escaping the package", {**valid["manifest"], "files": [{"path": "../x.json", "bytes": 1, "sha256": Z, "media_type": "application/json"}]}),
  ("request-manifest-row", "request_id prefix missing", {**valid["request-manifest-row"], "request_id": "0001"}),
  ("qualification-record", "truth group spelled with a dot", {**valid["qualification-record"], "primary_for": ["meter.invalid"]}),
  ("rating", "complete literary rating without scores", {k: v for k, v in {**valid["rating"], "role": "literary_rater"}.items() if k != "formal"}),
]
errors = []
for name, ex in valid.items():
    for e in V(name).iter_errors(ex): errors.append(f"valid {name}: {e.json_path} {e.message[:160]}")
api = Draft202012Validator({"$ref": "https://schemas.arabic-poetry.invalid/v1/api.schema.json#/$defs/generate_request"}, registry=reg)
for e in api.iter_errors(api_req): errors.append("api request: " + e.message[:160])
apir = Draft202012Validator({"$ref": "https://schemas.arabic-poetry.invalid/v1/api.schema.json#/$defs/response"}, registry=reg)
for e in apir.iter_errors(api_resp): errors.append("api response: " + e.message[:160])
for name, why, ex in invalid:
    if V(name).is_valid(ex): errors.append(f"negative case passed: {name}: {why}")
if errors: print("\n".join(errors)); sys.exit(1)
out = {"note": "One valid instance per schema and negative cases that must be rejected. Built and validated with jsonschema (draft 2020-12) and a registry of all schemas. Digests are placeholders computed from labels, not real artifacts.",
       "valid": {**valid, "api#generate_request": api_req, "api#response": api_resp},
       "invalid": [{"schema": n, "why": w, "instance": x} for n, w, x in invalid]}
with open(os.path.join(OUT, "schema_examples.json"), "w", encoding="utf-8", newline="\n") as f:   # P-0019
    json.dump(out, f, ensure_ascii=False, indent=1); f.write("\n")
print("ok", len(valid) + 2, "valid,", len(invalid), "invalid")

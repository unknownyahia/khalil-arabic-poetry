# 08 · CLI, request validation, configuration and API

Implements DES §12, §15 and §19. Schemas: `request`, `request-manifest-row`, `schedule-row`, `experiment-config`, `model-config`, `terminal-summary`, `api`. Fixture: `reliability_suite.json`.

## 1. Conventions

- Entry point `arabic-poetry <group> <command>`. Importing the CLI or running `--help` must not import `torch`, `transformers` or `camel_tools`; a test checks `sys.modules` after `--help`.
- Every command: parse arguments → load and validate inputs (schemas, digests, permissions, protocol state, lock) → work → publish → terminal summary. Any failure before work is exit 2; after work starts, exit 3 (01 §9).
- `--env configs/hardware/<profile>.yaml` supplies execution-only values (store root, device, memory capacity). They are recorded in `environment.json` and never enter the experiment fingerprint.
- `--access-role <role>` names the access role; commands check it against the artifact scopes they open. (`--role` belongs to `data index`, as DES §15 uses it; the access role was renamed on 23 Dec 2026, P-0022.)

## 2. Commands

| Command | Required options | Refuses (exit 2) when |
| --- | --- | --- |
| `data prepare` | `--sources --snapshot --out` [`--local-fixture`] | a source lacks `acquisition: allowed` without `--local-fixture`; a file digest differs |
| `data split` | `--dataset --config --out` | the corpus package is `fixture_only`; alias table missing |
| `data index` | `--role {training,external_reference} --input --config --out` [`--training-splits`] | role and input type disagree; external role without `--training-splits` |
| `data subjects` | `--partitions --config --out` | split not published |
| `data takedown` | `--record --out` | record invalid |
| `baseline replay` | `--config --out` | legacy environment not active |
| `verify` | `--requests --candidates --profile --out` [`--fixture`] | profile not frozen for scored use (fixture profiles allowed with `--fixture`) |
| `select` | `--requests --pools --assessments --likelihood-scores --config --out` [`--replay`] | a pool is not sealed; digests differ |
| `generate` | `--config --requests --out` [`--protocol`] | request split prefix differs from the config purpose; final requests without `final_opened` protocol and evaluation role |
| `train` | `--config --splits --out` [`--resume RUN`] | split recheck fails; resume mismatch |
| `evaluate qualify` | `--profile --fixtures --ratings --protocol --out` | protocol not `qualification_frozen`; role exclusion violated |
| `evaluate export-review` | `--run --protocol --out` | run not completed |
| `evaluate import-review` | `--run --ratings` | consent, assignment or rubric mismatch |
| `evaluate score` | `--run --protocol` | labels not sealed |
| `evaluate audit` | `--run --protocol --training-index --reference-index` | index roles or split digests wrong |
| `report` | `--run --out` | scoring revision missing |

`generate` writes `schedule.jsonl`, `pools/`, assessments and `selections/<arm>.jsonl` through the same selection library `select` uses. Purposes and the request splits they run: `readiness`, `vocalization_survey`, `benchmark` and `latency_profile` run `dev`; `feasibility` runs `pilot`; `fallback` runs `fallback`; `remedy` runs `remedy1`–`remedy3`; `bridge` runs `bridge`; `final` runs `final`; `count_control_diagnostic` runs `dev` or `pilot` (written down in slice 4b). `select --replay` uses recorded timing; a selector without recorded timing is published as `timing.source: content_diagnostic`.

## 3. Request validation

Order (the first failure wins), codes and vectors: `reliability_suite.json`. A rejected request never enters a schedule or pool.

1. JSON syntax and duplicate keys → `input.invalid_json`.
2. Unknown fields → `input.unknown_field`; missing required fields → `input.missing_field`.
3. Types: `subject`, `meter_id`, `rawi` strings; `bayt_count` and `seed` JSON integer tokens, not booleans, not `2.0` → `input.invalid_type`.
4. Subject: NFC (else `input.not_nfc`); at most 240 code points and 960 UTF-8 bytes (else `input.subject_too_long`); no C0/C1 controls, no bidi or BOM characters (U+200E, U+200F, U+202A–U+202E, U+2066–U+2069, U+FEFF), no leading or trailing whitespace, at least one Arabic letter (else `input.invalid_subject`).
5. `meter_id` in the profile (`taweel`, `kamil`) → `input.unsupported_meter`.
6. `rawi` exactly one code point from `ب د ر س ع ل م ن` → `input.unsupported_rawi`.
7. `bayt_count` in {2, 4} → `input.unsupported_length`.
8. `seed` in 0 … 2⁵³−1 → `input.invalid_seed`.
9. After rendering: prompt plus per-slot ceiling exceeds the context → `input.context_overflow`.

A request manifest row (`request-manifest-row`) adds `request_id`, `prompt_family_id`, `split`, `sampling_stratum`, `scope_version` and `permission_ref`.

## 4. Configuration

```
configs/
  models/        qwen3-06b-base.yaml  qwen3-17b-base.yaml  multilingual-e5-small-fixed.yaml  legacy-gpt2.yaml
  experiments/   readiness.yaml  vocalization-survey.yaml  pilot.yaml  fallback.yaml  remedy-k8.yaml
                 remedy-one-example.yaml  bridge.yaml  final.yaml  count-control.yaml  latency.yaml
  verification/  fixture.yaml  two-meter.yaml  qualified-two-meter.yaml (written by evaluate qualify)
  evaluation/    fixture.yaml  pilot-audit.yaml  pilot.yaml  final.yaml
  data/          normalization.yaml  split.yaml  matching.yaml  subjects.yaml
  training/      anchor-lora.yaml
  hardware/      cpu-test.yaml  xpu-windows.yaml  kaggle-t4x2.yaml  pilot-reference.yaml  accelerator-study.yaml
```

Authoring YAML may use paths. Before a work item starts, the loader writes `resolved_config.json`: every path replaced by `{"path": ..., "sha256": ...}`, every default filled in, each dependency set exactly once. Experiment fingerprint:

```python
fingerprint = sha256_hex(canonical_bytes({
    "code": code_revision_or_source_manifest_sha256,
    "config": resolved_config_without_execution_fields,
    "environment": environment_identity_sha256,      # lockfile digest, CPython minor, device kind, precision
    "inputs": sorted(input_manifest_digests)}))
```

Pilot experiment (`experiment-config`):

```yaml
schema_version: 1
purpose: feasibility
models: {initial: configs/models/qwen3-06b-base.yaml, fallback: configs/models/qwen3-17b-base.yaml}
generation:
  slots: 4
  max_prompt_tokens: 256
  max_new_tokens_per_slot: 384
  max_new_tokens_total: 1536
  line_guard_offset: 0
  stop_policy: requested_lines_blank_eos_v2
  prompt_profile: arabic_zero_shot_v1
  sampling: {kind: top_p, temperature: 0.8, top_p: 0.95, top_k: 0, repetition_penalty: 1.0}
selection:
  arms: [likelihood, verified]
  verifier_profile: configs/verification/qualified-two-meter.yaml
  subject_ranker: configs/models/multilingual-e5-small-fixed.yaml
  copy_policy: null                      # full profile only
budget_profile: configs/hardware/pilot-reference.yaml
evidence_profile: configs/evaluation/pilot-audit.yaml   # audit samples and seeds (05 §3)
seeds: {experiment_seed: <recorded at pilot freeze>, protocol_seed: <recorded at pilot freeze>}
```

Model (`model-config`; snapshot pinned 22 December 2026, `docs/measurements/2026-12-22-kaggle-t4x2-smoke.md`):

```yaml
schema_version: 1
model_id: qwen3-06b-base
hf_repo: Qwen/Qwen3-0.6B-Base
revision: da87bfb608c14b7cf20ba1ce41287e8de496c0cd
files: [{path: model.safetensors, sha256: cd2a512003e2f9f3cd3c32a9c3573f820bb28c940f73c57b1ddaa983d9223eba},
        {path: tokenizer.json, sha256: c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539},
        {path: config.json, sha256: 504a6b58c4271583724e66584b6b7698aea18450209df6b2f7582df0e89cee59}]
loader: AutoModelForCausalLM
trust_remote_code: false
tokenizer: {revision: da87bfb608c14b7cf20ba1ce41287e8de496c0cd, add_special_tokens: false, eos_ids: [151643], pad_id: 151643}   # no BOS; true and false give the same prompt IDs
precision: bfloat16
max_context: <approved context>
adapter: null
license_decision_ref: <sha256 of the decision record>
prompt_adapter: arabic_zero_shot_v1
```

A folder `$KHALIL_MODELS/<model_id>/` holding the pinned files (a Modal volume, a Kaggle dataset, an offline laptop) is used instead of a download; every listed file is still checked against its digest.

Verifier profile (`verification/two-meter.yaml`; `evaluate qualify` copies it to `qualified-two-meter.yaml` with the qualified scope and evidence digests in a `qualification: {scope, evidence}` block, and `verify` treats only a profile with that block as frozen for scored use):

```yaml
schema_version: 1
ruleset: {path: docs/design/rules/meters.yaml, sha256: <after sign-off>}
decision_rule: unanimous_plausible_readings_v1
parser: bayt_lines_v1
provider: {kind: camel_mle, model: calima-msa-r13, package_version: <pinned>, db_sha256: <hex>}   # or camel_bert_msa
search: {window_per_token: 4, retrieval_bound: 32, paths_per_half: 16}
spelling_map: spelling-map-v1
vocalization_cutoffs: {unvocalized_below: 0.05, full_from: 0.30}
subject_ranker: configs/models/multilingual-e5-small-fixed.yaml
copy_policy: null
deadlines_ms: {verifier: <measured>, ranker: <measured>}
```

Evaluation protocol fields (`evaluation/final.yaml`): arms; panel sample sizes per stratum; stratum weights; raters per role and reserve; reserve and scoring cutoffs; score rules revision; thresholds with units (05 §6); bootstrap B and `analysis_seed`; `min_usable_pairs`; OC simulation seed and table digest; originality thresholds and investigation margin.

The `review` block of an evaluation protocol drives `evaluate export-review` (05 §4): `rubrics` (role → rubric version), `review_seed` (frozen at the pilot freeze), `batch_id`, `arms` (whose served rows are reviewed), an optional `panel: {n_per_stratum}`, an optional `item_kind` (default `panel`, matched against each rater's exclusions) and `roster`, the path of the private rater roster (D-0030). The roster lists pseudonymous `rater_id`s with their `roles`, `excluded` item kinds and a `consent` block; a rater is dispatched only when all four consent fields (`recorded_at`, `access_terms`, `retention`, `withdrawal_contact`) are filled. `import-review` reads the roster again, so a withdrawal stops later imports. Imports are numbered under `<store>/reviews/<packet run>/import-NNNN/`, each naming the one before by digest. `evaluate score` reads a review packet run and publishes under `<store>/scores/<packet run>/score-NNNN/`; the protocol's `scoring.analysis_revision` names the analysis, and `review.scoring_cutoff` (an ISO date) seals any items still open (05 §4). Its `analysis` block holds what `report` reads: `weights`, `analysis_seed`, `bootstrap_replicates`, `practical_gain`, `literary_noninferiority`, `min_usable_pairs` and `delivery_target`. Expert truth follows 05 §2 with the details of D-0031. `evaluate audit` publishes under `<store>/audits/<run>/audit-NNNN/`. Its protocol's `audit` block holds `policy`, `threshold_version`, `near_duplicate_similarity`, `long_span_similarity`, `long_span_min_bayts`, `release_scope`, `rights_clear`, `investigation_margin`, an optional `split_sha256` and, on the second run, `reviews` (rows with `display_sha256`, `reviewer_id`, `decision`, `rationale` and `at`). Each index is searched with the matching profile it was built with. Near duplicates and long spans are scored only among an index's MinHash candidates, so a single near-identical bayt inside an otherwise different poem is found only when it is identical (an exact-bayt hit).

Hardware profile: device kind, dtype, memory capacity in bytes, readiness deadline in seconds, concurrency (1 for the reference profile), `generator_time_ms`, per-arm `deadline_ms`, storage root.

## 5. Demonstration HTTP mapping

Bodies: `schemas/api.schema.json`. The live profile runs one bounded worker, a SQLite job store and the offline clearance job.

| Situation | HTTP | `status` |
| --- | --- | --- |
| Served and cleared | 200 | `served` |
| Generation finished, no eligible or only uncertain candidates | 200 | `no_eligible_candidate`, `verification_uncertain` |
| Baseline profile without a normal stop and nonempty payload | 200 | `no_normal_completion` |
| Clearance pending | 202 | `pending_clearance` (with `status_path`) |
| Clearance withheld | 200 | `withheld` (no text) |
| Invalid request | 422 | body `{code}` from §3 |
| Idempotency key reused with different input | 409 | — |
| Rate limit or queue full | 429 | `retry_after_s` when known |
| Worker or model unavailable | 503 | `unavailable` |
| Live deadline passed | 504 | `timed_out` |

Routes: `GET /v1/profiles`, `POST /v1/generate`, `GET /v1/requests/{request_id}`, `GET /healthz`, `GET /readyz`. Generated-text responses are `Cache-Control: no-store`, and every read rechecks clearance (06 §6). `arabic_poetry.demo` implements this: a `JobStore` (SQLite; a claim is one `BEGIN IMMEDIATE` transaction), a `Service` whose worker runs the live pipeline (`live_respond`: a pool of K slots, the assessment step and the verified arm) and then the clearance scan, and the HTTP handler. Its pools use request IDs `live-<digest>`.

## 6. Environments

| Profile | Use |
| --- | --- |
| `cpu-test` | All contract tests, fixtures, tiny random model. Runs in CI. |
| `xpu-windows` | The project laptop: Windows 11, Intel Core Ultra 7 155H, Intel Arc graphics through PyTorch's `xpu` device, 16 GB shared memory. Development, the pilot and small LoRA runs, after the device qualifies. Confirm first that CAMeL Tools and every pinned package install here. |
| `kaggle-t4x2` | Kaggle Notebooks: two NVIDIA T4 GPUs (16 GB each, no native bf16) through CUDA, with a weekly GPU quota (about 30 hours in December 2026). A session ends after at most 12 hours, and only `/kaggle/working` (20 GB) survives it. Development, the pilot and Qwen3-0.6B LoRA runs: about 2,000 tokens/s per T4, microbatch 4 up to 384 tokens and 2 at 512 (about 1,750 tokens/s). Qwen3-1.7B fits only microbatch 1 at 384 and 512 tokens (about 1,000 tokens/s), so its larger runs belong to `accelerator-study`. Both T4s together measured 1.86 times one T4, but 07 trains on one GPU until it has a data-parallel section. fp16 precision (07 §4). Remove the image's `torchao` before importing PEFT. Checkpoint often enough that a lost session costs less than an hour, and resume in the next session (07 §7). Install the profile lockfile at session start and record the image and `pip freeze` digest in `environment.json`. Corpus files go in only as a private Kaggle dataset. Qualify the device first with `notebooks/kaggle_t4x2_smoke_test.ipynb`; results in `docs/measurements/`. |
| `accelerator-study` | Principal training and inference. |
| `keras-legacy` | Historical replay only. |

One lockfile per profile with exact versions and hashes, a CPython minor supported by the pinned frameworks, and local model snapshots. The resolved lockfile digest is part of the environment identity. A profile's precision overrides the model config's `precision` on that profile and is part of the environment identity too.

# 01 · Shared contracts

Exact rules every module shares: identifiers, canonical bytes, seeds, enumerations, paths, files, errors and time. The improved design (DES) and the research plan (PLAN) decide *what* the study does. This file decides *exactly how* the code represents it. If a rule here contradicts a rule in DES, DES wins until both are amended together. Abbreviated examples in DES are illustrations, not rules.

Schemas live in `schemas/`, test vectors in `fixtures/`. Slice 1 copies both directories unchanged into `src/arabic_poetry/schemas/` and `tests/fixtures/` and checks them against `MANIFEST.sha256`.

## 1. Records and validation

- Every record carries `schema_version: 1`. A semantic change (renamed outcome, new meaning of a field) creates version 2 and a new artifact. Readers accept only versions they declare.
- Validate with JSON Schema draft 2020-12 at every file boundary, on write and on read. Load all schemas into one registry keyed by their `$id` (`https://schemas.arabic-poetry.invalid/v1/<name>.schema.json`). The `.invalid` domain guarantees no network lookup.
- Code-level checks that JSON Schema cannot express:
  - text fields declared canonical are NFC (`unicodedata.is_normalized("NFC", s)`);
  - integer fields came from a JSON integer token. JSON Schema itself accepts `2.0` as an integer, so parse with `json.loads(text, parse_float=FloatToken, object_pairs_hook=reject_duplicates)`, where `class FloatToken(float)` marks float tokens, and validate with a validator class whose `integer` type check is `isinstance(x, int) and not isinstance(x, bool)` (`jsonschema.validators.extend` with `TYPE_CHECKER.redefine`);
  - duplicate keys are rejected on read (`reject_duplicates` raises on a repeated key);
  - the subject's UTF-8 length is at most 960 bytes. This cap cannot bind once the 240-code-point cap and the Arabic-letter rule hold, but stays as a guard.

## 2. Identifiers

`hex16(x)` means the first 16 lowercase hex characters of `sha256(canonical_bytes(x))`. On creation, check that no other ID of the same kind in the store has the same value; fail with exit code 3 if one does.

| ID | Format | Construction |
| --- | --- | --- |
| `source_id` | `^[a-z0-9][a-z0-9-]{1,47}$` | Assigned in `data/sources.yaml`, e.g. `shawqi-local`. |
| `poem_id` | `poem-` + hex16 | `hex16({"locator": L, "source_id": S})`. `L` is the source's stable locator (file display name in NFC, dataset row key, edition page and poem number). |
| `content_sha256` | 64 hex | Digest of the canonical record with `content_sha256` and `record_version` removed. |
| `cluster_id` | `clu-` + 16 hex | First 16 hex of `sha256("\n".join(sorted(member_poem_ids)))`. Recomputed per split version. |
| `request_id` | `<split>-<slug>` | Authored. The prefix must equal the manifest row's `split` (`dev`, `pilot`, `fallback`, `remedy1-3`, `bridge`, `final`, `holdout`, `reliability`). This stops a final request from entering a development run. Demo traffic uses `live-<digest>`, which no experiment purpose runs (08 §5). |
| `prompt_family_id` | `fam-<slug>` | Authored; groups paraphrases and near-identical subjects. |
| `run_id` | `run-YYYYMMDDTHHMMSSZ-xxxxxxxx` | UTC start time plus 8 random hex characters. One per execution attempt. |
| `pool_key` | `pk-` + hex16 | `hex16({checkpoint_sha256, generator_profile_sha256, replicate, request_id})`. Arms that share a pool share this key. |
| `pool_id` | `pool-` + hex16 | `hex16({"pool_key": K, "run_id": R})`. |
| `schedule_id` | `sch-` + hex16 | `hex16({arm_id, checkpoint_role, protocol_sha256, replicate, request_id})`. |
| `blind_id` | `b-` + 16 base32 chars | `base64.b32encode(os.urandom(10)).decode().lower()`. Opaque; only the coordinator's private mapping links it to schedule rows. |
| `rater_id` | `r-` + 8 chars | Assigned by the coordinator; identities stay in the restricted staffing register. |
| `example_id` | `ex-` + hex16 | `hex16({"bayt_range": [a, b], "poem_id": P, "record_version": V})`. |
| `item_id` | `q-<meter>-<check>-<slug>` | Qualification display IDs; `<check>` is `meter`, `rawi` or `shared` for a valid display used by both checks. |

## 3. Canonical bytes and digests

```python
def canonical_bytes(value) -> bytes:
    """Used for every structured digest, ID and seed. Never normalizes strings."""
    def norm(v):
        if v is None or isinstance(v, (bool, str)): return v
        if isinstance(v, int): return v
        if isinstance(v, float):
            if not math.isfinite(v): raise ValueError("non-finite number")
            return 0.0 if v == 0.0 else v          # -0.0 becomes 0.0
        if isinstance(v, (list, tuple)): return [norm(x) for x in v]
        if isinstance(v, dict):
            if not all(isinstance(k, str) for k in v): raise TypeError("non-string key")
            return {k: norm(x) for k, x in v.items()}
        raise TypeError(type(v).__name__)
    return json.dumps(norm(value), ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
```

- Pin the CPython minor version for every artifact producer. Float text comes from `repr`, which is stable across CPython 3 releases.
- Apply field-specific normalization *before* serialization (NFC for declared canonical text, LF line endings). Raw text and on-disk path spellings stay byte-exact.
- A standalone object (manifest, config, pointer) is stored as canonical bytes with no terminal LF. A JSONL file is canonical bytes of each record followed by exactly one LF, rows sorted by the key the schema names.
- `content_sha256` and file digests are lowercase hex SHA-256 over the exact stored bytes.
- Vectors: `fixtures/canonical_json.json` (includes the DES golden case `{"n":1,"أ":"ب"}`, negative zero, int versus float, NFC versus NFD strings and three rejection cases).

## 4. Seeds and deterministic sampling

```python
SEED_DOMAINS = {   # changing any string changes every derived seed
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

def derive_seed(domain: str, **fields) -> int:
    if "domain" in fields: raise ValueError("'domain' is a reserved field name")
    payload = {**fields, "domain": SEED_DOMAINS[domain]}
    digest = hashlib.sha256(canonical_bytes(payload)).digest()
    return int.from_bytes(digest[:8], "big") & (2**63 - 1)    # seed63

def seed32(s: int) -> int: return s % 2**32
```

| Use | Fields | How the seed is used |
| --- | --- | --- |
| Generation slot | `experiment_seed, request_id, replicate, slot` | Immediately before the slot's `generate` call, in the isolated worker: `torch.manual_seed(seed63)`, `random.seed(seed63)`, `numpy.random.seed(seed32)`, plus `torch.xpu.manual_seed_all`, `torch.cuda.manual_seed_all` or `torch.mps.manual_seed` on those devices. Record both values. |
| Random selector | `protocol_seed, request_id, replicate` | `slot = seed63 % K`. Modulo bias is below K/2⁶³. |
| Panel, audit, verdict and subject-review samples | sampling seed plus the item key | **Hash ordering:** sort candidates in each stratum by ascending `derive_seed(...)` of their key and take the first n. No RNG library is involved, so any language reproduces the sample. |
| Split tie-breaks | `split_seed, cluster_id` | Ascending seed breaks ties in 04 §5. |
| Training shuffle | `training_seed, epoch, example_id` | Epoch order is ascending seed. |
| Blind presentation order | `review_seed, batch_id, blind_id` | Ascending seed within a batch. |
| Bootstrap draws | `analysis_seed, replicate, stratum, draw` | See 05 §5. |

Vectors: `fixtures/seed_vectors.json`.

## 5. Closed enumerations

All enumerations live in `schemas/common.schema.json#/$defs`. The ones code branches on:

| Name | Values | Notes |
| --- | --- | --- |
| `terminal_status` | `eos`, `line_guard`, `blank_line`, `token_limit`, `deadline`, `budget_unstarted`, `cancelled`, `worker_error` | The first three are normal stops. |
| `interruption_cause` | external: `host_preempted`, `host_lost`, `storage_unavailable`, `operator_abort`; internal: `code_error`, `out_of_memory`, `unknown` | Required on `worker_error` and `cancelled`, null otherwise. Only external causes allow a retry. |
| `selector_outcome` | `served`, `no_eligible_candidate`, `verification_uncertain`, `no_normal_completion`, `malformed_output`, `truncated_output`, `slot_unavailable`, `empty_payload`, `deadline_exceeded`, `service_unavailable`, `selector_input_failure` | Mapping from slot states in 02 §6. |
| `check_outcome` | `pass`, `fail`, `uncertain`, `not_run` | `not_run` when an earlier gate already failed. |
| `reason_code` | `format.*`, `length.mismatch`, `meter.*`, `rawi.*`, `vocalization.*`, `copy.*`, `verifier.*` | Full list in the schema; meanings in 02 §4 and 03 §9. |
| `joint_outcome` | `joint_success`, `delivery_failure`, `length_failure`, `formal_defect`, `formal_indeterminate`, `annotation_missing`, `subject_below_threshold` | Precedence in 05 §3. |
| `arm_id` | `single_draw`, `random`, `likelihood`, `likelihood_permissive`, `verified`, `ablation_format_only`, `ablation_no_meter`, `ablation_no_rawi` | Paired with `checkpoint_role` `base` or `adapted`. |
| `vocalization_condition` | `unvocalized`, `partial`, `full` | Definition in 03 §8. |
| `boundary_kind` | `word_boundary`, `tadwir`, `unknown` | |

## 6. Time, units and money

- Timestamps: UTC, `YYYY-MM-DDTHH:MM:SS.sssZ`. Durations: integer milliseconds from `time.monotonic_ns()`. Memory: integer bytes. Tokens: integers. Money: decimal string plus ISO currency code (`"12.40 USD"`).
- Deadlines are checked against the monotonic clock only.

## 7. Files, publication and locks

```python
def publish(final_dir: Path, files: dict[str, bytes], manifest: dict) -> str:
    staging = final_dir.with_name(final_dir.name + ".staging-" + secrets.token_hex(4))
    staging.mkdir()
    for rel, data in sorted(files.items()):
        p = staging / rel; p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
    manifest["files"] = [{"path": rel, "bytes": len(d), "sha256": sha256(d), "media_type": media_type(rel)}
                         for rel, d in sorted(files.items())]
    validate(manifest, "manifest.schema.json")
    mbytes = canonical_bytes(manifest)
    write_fsync(staging / "manifest.json", mbytes)
    fsync_dir(staging)
    if final_dir.exists(): raise PublishConflict(final_dir)   # published packages are immutable
    os.replace(staging, final_dir); fsync_dir(final_dir.parent)
    return sha256(mbytes)                                       # the caller records this digest
```

- `fsync_dir` opens the directory and fsyncs it on Linux and macOS. Windows cannot fsync a directory, so there it does nothing; NTFS journals the rename itself.
- On Windows a rename can fail for a moment while antivirus or indexing holds a file open. Retry the final `os.replace` up to 5 times, 200 ms apart, before failing with exit 3, and keep the store root out of OneDrive and real-time indexing.
- Pointer files (`LATEST`, `INCLUDED_ATTEMPT`) hold canonical JSON `{"path": ..., "manifest_sha256": ...}` and are replaced atomically (write a temporary file in the same directory, fsync, `os.replace`).
- Readers open a package only through its manifest: verify every listed file's size and digest, reject unlisted files, paths with `..`, absolute paths and duplicates.
- One writer per run: `runs/<run_id>/.writer.lock` held with the pinned `filelock` package (`FileLock(path).acquire(timeout=0)`), which works on Windows, macOS and Linux. A held lock refuses the command with exit code 2.
- Text files are always opened with `encoding="utf-8"` and `newline=""`; nothing relies on the platform default. Run Python in UTF-8 mode (`PYTHONUTF8=1`) so Arabic prints correctly in the Windows console.

## 8. Path resolution

The Mac stores the names of `Ahmed 04` and `Ahmed 07` decomposed (NFD). Git on a Mac usually stores them composed, and Windows keeps whichever form a copy brings with it. Manifests keep the spelling they were written with and resolve it like this:

```python
def resolve(root: Path, spelling: str) -> Path:
    cur = root
    for seg in spelling.split("/"):
        entries = os.listdir(cur)                       # names as stored on disk
        exact = [e for e in entries if e.encode() == seg.encode()]
        if exact: cur = cur / exact[0]; continue
        want = unicodedata.normalize("NFC", seg)
        eq = [e for e in entries if unicodedata.normalize("NFC", e) == want]
        if len(eq) != 1: raise PathResolutionError("not_found" if not eq else "ambiguous", seg)
        record_alias(seg, eq[0]); cur = cur / eq[0]
    if not cur.resolve().is_relative_to(root.resolve()): raise PathResolutionError("outside_root", spelling)
    return cur                                         # then verify the byte digest
```

On Windows, keep the store root short (for example `C:\nlp\store`) or enable long paths, because nested run and package paths can pass the 260-character limit.

Vectors: `fixtures/path_resolution.json` (names also given as UTF-8 hex).

## 9. Exit codes and terminal summary

| Exit | Meaning | What exists afterwards |
| --- | --- | --- |
| 0 | The command finished and published its result. A failed scientific criterion is still 0. | Published package and summary. |
| 2 | Refused before work: bad arguments, schema or digest failure, missing permission, wrong protocol state, held lock, invalid request. | Summary only. |
| 3 | Failed after work started: crash, I/O error, provider unavailable, ID collision. | The attempt's partial evidence, marked `failed`. |

Exit 1 is never used on purpose; an uncaught exception exits 1 and is treated as a bug. The last stdout line is a canonical JSON terminal summary (`schemas/terminal-summary.schema.json`) followed by LF. Logs go to stderr and never contain prompts, poem text or rater identities.

## 10. Access scopes

`access_scope` on every manifest is `public`, `project`, `controlled` or `restricted`. A command refuses (exit 2) to read an artifact whose scope or permission capability does not cover the operation, and its outputs take the most restrictive scope of their inputs. The final request file stays outside the trainer's and development runner's roots until the protocol records its digest (06 §3).

## 11. Problems, changes and decisions

The platform follows the project's principles (`docs/PRINCIPLES.md`) in its own behaviour, not only in its documents.

1. **A failure writes its own first step.** When a command exits 3, or its top-level handler catches an uncaught exception (exit 1, a bug, §9), it writes `problem-stub.md` in the attempt directory. The stub holds the "identify" step: the command line, the resolved config digest, the environment fingerprint, the exception type and message, and the last 50 events from `events.jsonl`. Like logs, it never contains prompts, poem text or rater identities. Someone completes the other four steps as a new entry in `docs/problems/PROBLEMS.md`.
2. **No fix without a regression case.** A defect fix lands together with a fixture case or test that fails on the original input and passes with the fix, and the problem entry names it. A verifier or parser defect becomes a negative case in the matching fixture file. A case that comes from qualification or test evidence enters the fixtures only after that evidence's decision is recorded. Requalification then draws fresh cases (DES §7), so a fixed error never counts as evidence for its own fix.
3. **A change is a new version, never an edit.** Published packages and pointers (§7), protocol amendments (06 §4), rule tables, prompt profiles and stop policies (`_vN` names) all change by new version with a dated reason. When a `starting` value in `parameters.yaml` changes, its `note` keeps the old value, the date and the evidence.
4. **Decisions carry their alternatives.** Each protocol freeze (06 §4) cites the decision records (`docs/decisions/`) behind its values. A `decide` parameter gets a record when it is decided.
5. **Estimates sit next to actuals.** Where a preflight or a budget predicts time, memory or cost, the run's events record the prediction and then the measured value, so the next estimate can be calibrated against both.

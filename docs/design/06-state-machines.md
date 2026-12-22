# 06 · State machines

Every transition below is written by exactly one owner, appended as an event (`events.jsonl`, sorted by sequence number) and reflected in the attempt's status pointer. A transition not listed is a bug: the code raises and the command exits 3. Implements DES §6, §11, §15, §17 and §19.

## 1. Run attempt

| From | Event | To | Guard / effect |
| --- | --- | --- | --- |
| — | command accepted | `created` | Arguments, schemas, digests, permissions and protocol state checked; otherwise refused (exit 2) and no run directory is written. |
| `created` | writer lock taken | `running` | `run.json`, `resolved_config.json`, `environment.json` published first. |
| `running` | all stages published | `completed` | Exit 0, even if a scientific criterion failed. |
| `running` | uncaught error or I/O failure | `failed` | Partial evidence kept; exit 3. |
| `running` | operator abort | `cancelled` | Open slots closed as `cancelled` with `interruption_cause: operator_abort`. The terminal summary is `failed` (exit 3) with message code `run.cancelled`. |

A rerun is a new `run_id` with `parent_run_id`. Published packages of a failed attempt are never edited.

## 2. Pool and slot

```
slot:  reserved ──start──> running ──> eos | line_guard | blank_line | token_limit | deadline | worker_error | cancelled
          └──(token or time budget exhausted before start)──> budget_unstarted
pool:  reserving ──(K seeds persisted)──> generating ──(K terminal rows)──> sealed
```

- Seeds for all K slots are persisted before the first slot starts.
- A slot row is appended durably before the next slot starts. `sealed` writes `pool.json` with the digest of the slot rows; a sealed pool never changes.
- Pre-seal interruption with an external cause, first time only: the attempt ends `failed`, and a new attempt of the same work item starts with identical seeds. The second attempt is included even if it is also interrupted: unfinished slots close as `worker_error` and the pool seals. Any other cause: the pool seals with the slots as they are.

## 3. Selection row (one per scheduled arm)

| From | Event | To |
| --- | --- | --- |
| `pending` | pool sealed and assessments present | `selecting` |
| `pending` | a required assessment is absent | `completed: selector_input_failure` |
| `selecting` | selector returns within the arm deadline | `completed: <selector outcome>` |
| `selecting` | arm deadline passes | `completed: deadline_exceeded` |
| `selecting` | evaluator or provider failure (internal cause) | `completed: service_unavailable` |
| `selecting` | external interruption, first time | `retrying` (same sealed pool, same budget, generation time from the pool) |
| `retrying` | as `selecting` | `completed: …`; a second external interruption gives `service_unavailable` |

## 4. Study protocol

| State | Entered by recording | Unlocks |
| --- | --- | --- |
| `draft` | — | Development work only. |
| `qualification_frozen` | Scope, rule bundle digest, label tasks, case mix, cluster lists, gates | Qualification labeling and the checker run. |
| `qualified` / `not_qualified` | Qualification result rows | `qualified`: pilot freeze. `not_qualified`: rule change and fresh clusters, or a narrower scope by dated decision. |
| `pilot_frozen` | Request and reserve-set digests, checkpoints, K, decoding, budgets, audit seed, fallback trigger, feasibility-phase ceiling | The pilot run; at most one fallback run. |
| `remedy_frozen` (≤ 1 per remedy, in order K=8, one-example prompt, development LoRA) | Failure class, remedy, fresh request digest, budget, stop rule, remaining ceiling | That remedy's single run. |
| `disposition_recorded` | `proceed`, `narrow` or `feasibility_only`, with evidence, hardware, permissions, staffing, budget | `proceed`/`narrow`: benchmarking and adaptation in scope. `feasibility_only`: report and release only. |
| `bridge_frozen` | Adapted and base checkpoint digests, fresh request digest, K, selectors, audit sample, remaining ceiling | The bridge run and the repeated vocalization survey. |
| `final_frozen` | Arms, checkpoints, custodian's request digest and stratum counts, bridge evidence, weights, score rules, thresholds, analysis config, OC table | Evaluation role may read the final request file. |
| `final_opened` | First authorized open: role, time, run, protocol, digest check | `generate` on the final requests. A digest mismatch is a typed failure (exit 3) and stays in `final_frozen`. |
| `analysis_sealed` | Scoring snapshot and decision rows | Report. |
| `release_reviewed` | File list, distribution scope, report, clearances | The named bundle and, with service readiness, the demo profile. |

- Reaching the feasibility-phase ceiling at any point forces `disposition_recorded` with `narrow` or `feasibility_only`.
- A change to anything frozen is an amendment: new protocol revision, new digest, dated reason. An amendment after `final_opened` cannot support a new confirmatory claim.

## 5. Review item and labels

| From | Event | To |
| --- | --- | --- |
| `created` | packet exported | `dispatched` |
| `dispatched` | required ratings complete (3 literary, or 2 prosody) | `rated` |
| `dispatched` | reserve cutoff with too few ratings | `reserve_requested` |
| `reserve_requested` | reserve rating arrives | `rated` |
| `reserve_requested` | scoring cutoff | `sealed_missing` (missingness reason) |
| `rated` (prosody) | readers disagree or either is uncertain | `adjudication_pending` |
| `rated` (prosody) | readers agree | `resolved: reader_agreement` |
| `adjudication_pending` | adjudication record | `resolved: adjudicated` or `resolved: unresolved` |
| `rated` (literary), `resolved` | scoring cutoff | `sealed` |

A correction after `sealed` creates a new scoring revision; it never edits the sealed snapshot.

## 6. Clearance (displayed text)

| From | Event | To |
| --- | --- | --- |
| — | both scans complete, no flag | `scanned` with `no_detected_match` |
| — | any flag | `pending_review` |
| `scanned` | permissions and release scope allow | `cleared` |
| `pending_review` | all flags `non_substantive`, rights clear | `cleared` |
| `pending_review` | any `substantive` or `unresolved`, or review window ends | `withheld` |
| `cleared` | takedown, permission change, policy or index change | `revoked` |
| `revoked` | fresh scans and review under the new policy | `scanned` or `pending_review` |

Text is shown only from `cleared`, and every read rechecks the display digest, policy and active release scope.

## 7. Demo job (live profile only)

```
received ─(invalid)→ rejected 422 · (key reused with other input)→ 409 · (queue full)→ 429
received → queued → running → pending_clearance → served | withheld
running → no_eligible_candidate | verification_uncertain | no_normal_completion | timed_out | cancelled | unavailable
```

One worker claims a queued job atomically. Exactly one generated outcome is published per job. The live deadline covers queue wait, generation and selection, not offline clearance.

## 8. Training attempt and checkpoint pointer

| From | Event | To |
| --- | --- | --- |
| — | preflight passes (split recheck, layer names, trainable count, data order) | `training` |
| `training` | optimizer step `s` with `s % checkpoint_every == 0` | `training`, checkpoint `s` staged, verified, published; then `LATEST` moves to it |
| `training` | stop rule or budget reached | `completed` |
| `training` | crash, OOM or interruption | `failed` (evidence kept) |
| `failed` | resume command with matching inputs and environment | new linked attempt in `training` from `LATEST` |

The previous checkpoint is kept until the new one has been reloaded once on the qualified profile.

## 9. Final request custody

`authored → committed (custodian gives digest and stratum counts) → frozen in protocol → access granted to the evaluation role → first open logged`. The file stays outside the trainer's and development runner's roots until `final_frozen`. A refreshed file restarts the chain with a new custody record and protocol digest.

# D-0032: Use the instruction checkpoint Qwen/Qwen3-1.7B as the local subject generator under its Apache-2.0 license

- Status: accepted for development runs; the rights reviewer confirms it before any release (DES §19), as for D-0028
- Date: 23 December 2026
- Decided by: Claude, during slice 6a (`data subjects`), reading the license from the Hugging Face API on 23 Dec 2026
- Recorded: 23 December 2026

## Context

04 §5 names the instruction checkpoint `Qwen/Qwen3-1.7B` (not the base generator) as the local subject generator.
Its model config needs a `license_decision_ref`, and D-0028 lists only the base checkpoints, the ranker and CAMeL
Tools. The API reports `apache-2.0` for `Qwen/Qwen3-1.7B` at revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`.

## Options

1. Add the checkpoint to D-0028. That changes D-0028's digest, which the existing model configs cite.
2. Record it here, on the same terms as D-0028 (chosen).

## Decision

Option 2. The checkpoint is downloaded per machine from its pinned revision, checked by digest and never copied into
the repository or a release. Its outputs are subject proposals that people review (04 §5); they enter training only
through an approved batch.

## Why

Same license and same use pattern as the base checkpoints in D-0028, without rewriting a record other files cite.

## Why not

Option 1 would make every model config's `license_decision_ref` stale.

## Revisit when

The rights review before any release, or if the checkpoint's license changes at a new pinned revision.

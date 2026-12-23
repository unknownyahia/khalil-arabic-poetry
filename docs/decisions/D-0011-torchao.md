# D-0011: Uninstall torchao on Kaggle instead of upgrading or patching

- Status: accepted
- Date: 22 December 2026
- Decided by: Claude, after P-0008
- Recorded: 23 December 2026, retroactively (P-0015)

## Context

The Kaggle image ships `torchao` 0.10.0. PEFT 0.19–0.21 refuse to build LoRA layers while an older `torchao` is installed. Nothing in the project uses `torchao`.

## Options

1. Uninstall `torchao` before importing PEFT and record the removal in the report (chosen).
2. Upgrade `torchao`. Newer releases are built against particular torch versions, which is untested with Kaggle's torch 2.11 (CUDA 13.0) build.
3. Pin PEFT 0.18, which works with the old `torchao` but holds PEFT back for everything else.
4. Patch PEFT's version check at runtime, which depends on PEFT's internals and breaks quietly when they change.

## Decision

Option 1.

## Why

It is the smallest change, it removes only something unused, and the report says that it happened. The fix is replayed with Kaggle's exact versions on every notebook change (P-0017).

## Why not

- Upgrade: an untested combination and a large download in every session.
- Pin PEFT 0.18: trades a known problem for unknown missing fixes.
- Patch: brittle.

## Revisit when

Quantized training (QLoRA) through `torchao` is needed; the plan allows QLoRA later (plan §6). Also revisit if the Kaggle image changes its `torchao` or PEFT versions.

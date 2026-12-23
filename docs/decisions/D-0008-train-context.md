# D-0008: Start with a training context of 512 tokens

- Status: accepted
- Date: 22 December 2026
- Decided by: Claude, from the Kaggle token probe
- Recorded: 23 December 2026, retroactively (P-0015)

## Context

A training example is prompt + target + EOS (07 §1). The longest measured example was 381 tokens: a 73-token prompt, 4 fully vocalized bayts (307) and EOS. Status: `starting`, frozen at the training preflight.

## Options

1. 384: fits 381 with 3 tokens to spare.
2. 512 (chosen).
3. 1,024.

## Decision

`max_train_context` is 512.

## Why

It holds the worst case with a third to spare. The real corpus is shorter still: its longest example is 332 tokens as written (23 December count). Every model fits at 512 on a T4: Qwen3-1.7B at microbatch 1 (964 tokens/s, 13.2 GiB). Qwen3-0.6B at 512 is untested below microbatch 4 until the next notebook run (P-0012).

## Why not

- 384: no margin at all for the probe's worst case.
- 1,024: memory without a use. No example comes close.

## Revisit when

At the training preflight, from the real training examples' token lengths. Also revisit if longer excerpts or a new prompt profile are added.

Update, 23 December 2026: version 3 measured Qwen3-0.6B at 512 tokens. Microbatch 2 fits, at 8.9 GiB and 1,747 tokens/s (`docs/measurements/2026-12-23-kaggle-t4x2-smoke-v3.md`).

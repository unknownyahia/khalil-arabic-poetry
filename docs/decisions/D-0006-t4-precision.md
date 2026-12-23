# D-0006: On T4s, train with fp16 autocast over fp32 weights, fp32 LoRA and optimizer, and a GradScaler

- Status: accepted
- Date: 22 December 2026
- Decided by: Claude, while building the Kaggle profile
- Recorded: 23 December 2026, retroactively (P-0015)

## Context

The Qwen3 checkpoints are bf16. The T4 (compute capability 7.5) has fp16 tensor cores but no native bf16.

## Options

1. fp16 autocast for the compute, with base weights stored in fp32, LoRA weights and optimizer state in fp32, and a GradScaler (chosen).
2. bf16 autocast, which is emulated on the T4 and slow.
3. Everything in fp32: exact, but without tensor cores and much slower.
4. Base weights stored in fp16, which halves their memory.

## Decision

Option 1. It is written into 07 §4 as the rule for any device without native bf16. A loss scale below 1 stops the run.

## Why

The fp16 tensor cores give the speed. Converting bf16 to fp32 is exact, so the frozen base keeps every bit of the checkpoint. The fp32 master weights and optimizer avoid fp16 update errors, and the scaler prevents small gradients from underflowing to zero. The fp16 numerics check passed in both Kaggle runs.

## Why not

- bf16: emulated on the T4.
- fp32 only: several times slower.
- fp16 base storage: bf16 has a wider range than fp16, so very small or very large weights would change in the conversion. Memory is not the bottleneck for 0.6B.

## Revisit when

Memory blocks Qwen3-1.7B work on a T4. Then test fp16 base storage with a numerics check. On hardware with native bf16, 07 §4 already selects bf16.

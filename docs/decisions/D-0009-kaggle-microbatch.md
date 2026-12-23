# D-0009: On Kaggle, choose microbatches from measurements, with 30% memory headroom for DDP

- Status: accepted
- Date: 22 December 2026
- Decided by: Claude, after version 1 ran out of memory (P-0010)
- Recorded: 23 December 2026, retroactively (P-0015)

## Context

Version 1 measured Qwen3-0.6B at 256 tokens: microbatch 4 used 9.1 GB and microbatch 8 used 14.4 GB of the T4's 15.6 GB. DDP at microbatch 8 then ran out of memory.

## Options

1. The largest microbatch that fits one GPU: this is what failed in DDP.
2. A fixed microbatch of 4.
3. The largest microbatch whose single-GPU peak is at most 70% of the GPU, with expandable memory segments (chosen).
4. Gradient checkpointing, so that larger microbatches fit.

## Decision

Option 3 for DDP. For single-GPU training: Qwen3-0.6B at microbatch 4 up to 384 tokens, and Qwen3-1.7B at microbatch 1 at 384 and 512 tokens. Larger effective batches come from gradient accumulation, which the loss handles exactly (07 §2).

## Why

Going from microbatch 4 to 8 adds only 3–4% throughput, because one T4 is already saturated. Headroom therefore costs almost nothing. Version 2 passed DDP at microbatch 4 (1.86 times one GPU).

## Why not

- Largest that fits: no room for DDP buffers (P-0010).
- Fixed 4: does not adapt to another model or length.
- Gradient checkpointing: recomputing activations typically costs about a third of the speed. That was not measured here, and it is not needed while accumulation works.

## Revisit when

A new GPU type, model or length is used. Qwen3-0.6B at 512 tokens below microbatch 4 is measured on the next run.

Update, 23 December 2026: version 3 measured Qwen3-0.6B at 512 tokens: microbatch 2, at 1,747 tokens/s. With version 3's numbers the DDP rule again picked microbatch 4, at 1.79 times one T4.

# D-0015: Write a small training loop instead of using the Hugging Face Trainer or TRL

- Status: accepted
- Date: 21 December 2026 (design package, 07 §2–7)
- Decided by: Claude, while writing the detailed design
- Recorded: 23 December 2026, retroactively (P-0015)

## Context

The study needs an exact loss over masked targets across a whole accumulation window, a data order derived from seeds, and a resume that restores everything bit for bit.

## Options

1. A loop of about 200 lines on PyTorch and PEFT (07 §2–7) (chosen).
2. The Hugging Face `Trainer`.
3. TRL's `SFTTrainer`.
4. Unsloth.

## Decision

Option 1.

## Why

Each requirement is a few lines when written directly. The loss is the sum over supervised tokens divided by the window's supervised-token count (`n_sup`), so accumulation is exact whatever the microbatch sizes. Existing tools show how easy this is to get wrong. In October 2024 the Hugging Face Trainer was found to average per-microbatch means across gradient accumulation, and its fix normalizes by the token count across the whole window (Hugging Face, "Fixing Gradient Accumulation"). A 2026 paper reports the same mistake in OpenRLHF and Llama-Factory (arXiv 2604.23747). Writing the loop directly also keeps resume state explicit (D-0010). The notebook's version of the loop is tested on CPU, including exact resume and fp16 loss scaling.

## Why not

- `Trainer`: its loss normalization and resume behaviour change between versions (for example `num_items_in_batch`) and would have to be re-verified on every upgrade.
- `SFTTrainer`: the same, with more dependencies.
- Unsloth: it speeds training up by patching model internals, which makes exact reproduction and pinning harder. Speed is not the constraint at this size.

## Revisit when

Training needs sharding (FSDP or DeepSpeed) or multi-node, where maintaining a loop stops being cheap. Also revisit if a library version can be pinned and shown to reproduce 07's fixtures exactly.

Sources: [Hugging Face, Fixing Gradient Accumulation](https://huggingface.co/blog/gradient_accumulation) · [SFT-then-RL, §2.2 Loss Aggregation Bug](https://arxiv.org/pdf/2604.23747)

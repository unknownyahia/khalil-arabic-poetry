# D-0013: Use Qwen3-0.6B-Base as the first checkpoint, with Qwen3-1.7B-Base as the only fallback

- Status: accepted
- Date: 21 December 2026 (research plan, Revision 5)
- Decided by: the research plan, written by Yahia and revised with Claude's review
- Recorded: 23 December 2026, retroactively (P-0015). The full reasoning is in the plan: §5 and the model table in §6.

## Context

The study compares selection methods within one checkpoint's sealed candidate pool. It needs a base model (not instruction-tuned) whose likelihoods are meaningful, small enough for the compute in D-0005, and licensed for research.

## Options

From the plan's model table:
- `Qwen/Qwen3-0.6B-Base` (chosen): multilingual, Apache 2.0.
- `Qwen/Qwen3-1.7B-Base`: the prespecified fallback.
- `aubmindlab/aragpt2-base` (135M): Arabic-pretrained; a control, and a candidate for full fine-tuning.
- `inception42/jais-family-590m`: needs a custom model class.
- Larger Arabic or poetry models (Fanar-2-Diwan, 7B models such as the one Shaer fine-tunes): poetry-specific comparisons where access permits.

## Decision

Qwen3-0.6B-Base for the feasibility pilot and as the main candidate. Qwen3-1.7B-Base is the single prespecified fallback. The others are controls or comparisons, as in the plan.

## Why

A base checkpoint keeps the likelihood arm clean. The small size fits a free T4 for LoRA (measured: about 2,000 tokens/s). The license is clear. One fallback keeps the pilot's forking paths small.

## Why not

- Larger models: the question is about selection within a pool, not about the strongest generator, and they exceed the free compute.
- Jais 590M: custom code must be pinned and qualified first.
- AraGPT2: it stays as an Arabic-pretrained control.

## Revisit when

The pilot's candidate availability triggers the fallback or a remedy (plan §5), or the resource review supports a scale comparison.

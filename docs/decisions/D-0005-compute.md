# D-0005: Use Kaggle's two T4s for development and the pilot, and Modal B200s for large runs

- Status: accepted
- Date: 22 December 2026
- Decided by: Yahia, on Claude's research and recommendation
- Recorded: 23 December 2026, retroactively (P-0015)

## Context

LoRA training on Qwen3-0.6B and 1.7B needs a CUDA GPU. Neither laptop has one. Yahia asked for free options first, then for the fastest paid option. Prices and terms below were researched on 22 December 2026.

## Options

| Option | What it offers | Outcome |
| --- | --- | --- |
| Kaggle Notebooks | Two T4s (16 GB each, no native bf16), about 30 GPU hours a week, 12-hour sessions, 20 GB kept in `/kaggle/working` | **Chosen** for development, the pilot and Qwen3-0.6B LoRA |
| Modal | Per-second billing and $30 of credit a month. B200 about $7.49/h, B300 about $8.99/h, H100 about $4.29/h | **Chosen** for large runs (`accelerator-study`) |
| Google Colab (free) | One T4, limits not published | Skipped |
| SageMaker Studio Lab | One T4, short sessions | Skipped |
| QU Spark AI Innovation Hub | University GPUs | Needs a faculty lead PI; worth asking for |
| AMD Developer Cloud | $100 of credit, ROCm | Skipped |
| Lightning AI | One-off credit grant | Skipped |
| Azure for Students | Credit, but no GPU quota | Not usable |
| Cherry Servers | A10 at $0.518/h; $2.72 of credit was left there. CPU servers are too slow for training | Skipped |
| Lambda, Runpod | B200 at $7.69/h and $8.99/h | Skipped: Modal is cheaper and has free credit |
| B300 or several GPUs | Same bf16 speed as B200 for this size; more GPUs are not needed | Skipped |

## Decision

Kaggle for everything that fits a T4, and Modal B200 for runs that would take too long there. Measured on 22 December: about 2,000 tokens/s per T4 for Qwen3-0.6B, 1.86 times that on both T4s, and about 1,000 tokens/s for Qwen3-1.7B at microbatch 1.

## Why

Kaggle is free, has two GPUs and enough quota for the pilot and small runs. The smoke test showed it works. Modal's monthly credit pays for the first B200 hours, and per-second billing fits short runs.

## Why not

See the table. In short: the other free options are smaller or less predictable than Kaggle. Cherry's A10 would do work that Kaggle already does for free. B300 costs more for the same speed here. Lambda and Runpod cost more than Modal.

## Revisit when

A run will not fit in a 12-hour Kaggle session even with resume. Also revisit when the weekly quota blocks the schedule, when QU grants GPU access, or when prices change.

Update, 23 December 2026: Yahia confirmed this plan, and added that no B200 time may be wasted and nothing may cost extra. How that is enforced is in D-0022.

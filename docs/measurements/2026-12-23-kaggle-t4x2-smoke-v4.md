# Kaggle T4×2 smoke test, version 4 · 23 December 2026

One interactive run of notebook version 4 on Kaggle, from 07:38:41 to 07:42:44 Qatar time: 243 seconds of compute. Raw report: `2026-12-23-kaggle-t4x2-smoke-v4.json`. The image, the packages after setup and the model snapshots are the same as in versions 1 to 3. Every check passed, every section ran, and there were no errors.

## What version 4 shows

| Question | Answer |
| --- | --- |
| Does the P-0021 fix (ordered teardown, a time limit that kills the whole process group) work on the GPUs? | Yes. DDP over NCCL finished in 26 seconds, at 3,885 tokens/s, 1.94 times one T4, at microbatch 4 with a peak of 58% of a GPU |
| Was it a fresh session? | Yes. The machine had been up 308 seconds when the environment was recorded |
| Does the image still carry `torchao`? | Yes. A fresh session found `torchao` 0.10.0 and removed it, as versions 1 and 2 did. The most likely explanation for version 3's missing `torchao` is a reused session. That cannot be proven for version 3, but from version 4 on, the uptime shows it |
| Resume | Digests equal and example IDs equal. Parameter difference 2.8e-4, noise floor 2.8e-4, tolerance 2.8e-3 |

## Speed against version 3 (one T4)

All within 4% of version 3, which is run-to-run variation, with the same peak memory:

| Model | Length × microbatch | Version 3 tokens/s | Version 4 tokens/s |
| --- | --- | --- | --- |
| Qwen3-0.6B | 256 × 4 | 2,033 | 2,003 |
| Qwen3-0.6B | 256 × 8 | 2,109 | 2,069 |
| Qwen3-0.6B | 384 × 4 | 1,917 | 1,863 |
| Qwen3-0.6B | 512 × 2 | 1,747 | 1,684 |
| Qwen3-1.7B | 256 × 1 | 718 | 721 |
| Qwen3-1.7B | 256 × 2 | 1,096 | 1,053 |
| Qwen3-1.7B | 384 × 1 | 1,035 | 1,005 |
| Qwen3-1.7B | 512 × 1 | 1,012 | 991 |

Across versions 2 to 4, DDP ran at 1.86, 1.79 and 1.94 times one T4. Plan with about 1.8.

## What this settles

The `kaggle-t4x2` profile is qualified, with nothing open: precision, microbatches, token caps, resume and DDP have all been measured on the device, and every fix made today has run there.

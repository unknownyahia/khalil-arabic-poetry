# Kaggle T4×2 smoke test, version 3 · 23 December 2026

One interactive run of notebook version 3 on Kaggle, from 06:42:33 to 06:45:38 Qatar time: 185 seconds of compute. Raw report: `2026-12-23-kaggle-t4x2-smoke-v3.json`. The image, the packages after setup and the model snapshots are the same as in versions 1 and 2 (`2026-12-22-kaggle-t4x2-smoke.md`). Every check passed, every section ran, and there were no errors.

## What version 3 was built to show

| Change | Result on the T4s |
| --- | --- |
| Exact state digest in the resume test (P-0013, D-0010) | `state_equal` true and example IDs equal. The parameter difference was 2.7e-4, against a noise floor of 3.2e-4. The digest works on the GPU as it does on the CPU |
| Halve the microbatch before recording "does not fit" (P-0012) | Qwen3-0.6B at 512 tokens: microbatch 4 ran out of memory, then microbatch 2 fit, at 1,747 tokens/s and 8.9 GiB. The case that had never been tried is now measured |
| DDP microbatch from the 70% rule (P-0010) | It picked 4, with a peak of 58% of one GPU: 3,642 tokens/s, 1.79 times one T4 (version 2: 1.86) |
| Guarded sections (P-0009) | All 10 sections ran, with no errors |

## Speed on one T4

| Model | Length × microbatch | Tokens/s | Peak memory | Version 2 tokens/s |
| --- | --- | --- | --- | --- |
| Qwen3-0.6B | 256 × 4 | 2,033 | 8.4 GiB | 1,995 |
| Qwen3-0.6B | 256 × 8 | 2,109 | 13.4 GiB | 2,056 |
| Qwen3-0.6B | 384 × 4 | 1,917 | 11.2 GiB | 1,856 |
| Qwen3-0.6B | 512 × 2 | 1,747 | 8.9 GiB | not tried |
| Qwen3-1.7B | 256 × 1 | 718 | 11.4 GiB | 717 |
| Qwen3-1.7B | 256 × 2 | 1,096 | 12.9 GiB | 1,054 |
| Qwen3-1.7B | 384 × 1 | 1,035 | 12.2 GiB | 999 |
| Qwen3-1.7B | 512 × 1 | 1,012 | 13.2 GiB | 964 |

Out of memory, the same as in version 2: Qwen3-0.6B at 256 × 16, 384 × 8 and 512 × 4, and Qwen3-1.7B at 256 × 4, 384 × 2 and 512 × 2. Speeds are 0–5% above version 2, which is within run-to-run variation.

## Other observations

- **Numerics:** the loss went from 13.4 to 0.49 over 40 updates. Two fp16 updates were skipped at the start, while the GradScaler lowered its scale from 65,536 to 16,384. Versions 1 and 2 did exactly the same.
- **Resume noise across runs:** the noise floors were 2.3e-4, 2.8e-4 and 3.2e-4, and the resume differences 2.1e-4, 2.6e-4 and 2.7e-4. Each difference is below its own run's noise floor and about a tenth of the fixed GPU tolerance (3.0e-3). The tolerance stays. The exact digest is the primary check (D-0010).
- **`torchao` was not installed when version 3 started.** The image digest and the package list are the same as in versions 1 and 2, which both removed `torchao` 0.10.0. Why is not known. A session where it had already been removed would explain it, but the report cannot show that. This run therefore did not exercise the removal on Kaggle. The local replay still exercises it on every push (P-0017), and in CI it passed with this notebook. Version 4 of the notebook records the machine's uptime, so a reused session will be visible.

## What this settles

- **`kaggle-t4x2` microbatch for Qwen3-0.6B above 384 tokens: 2,** now measured (parameters.yaml, D-0009).
- **The review's first open assumption holds:** the state digest behaves on a T4 as it does on the CPU.

## After version 3

Version 4 of the notebook adds the uptime record and fixes P-0021: the DDP benchmark could hang at exit, which was seen in local CPU runs only. It has not run on Kaggle yet. The fix changes nothing that version 3 measured.

Update, 07:50: version 4 ran in a fresh session (machine uptime 308 seconds), and it found and removed `torchao` 0.10.0. The image still carries it, so version 3 most likely ran in a reused session. See `2026-12-23-kaggle-t4x2-smoke-v4.md`.

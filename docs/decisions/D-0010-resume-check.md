# D-0010: Check resume by exact state equality first, and by parameter tolerance second

- Status: accepted
- Date: 23 December 2026
- Decided by: Claude, after P-0013
- Recorded: 23 December 2026

## Context

Kaggle sessions end after 12 hours, so long runs depend on resume being correct. On T4s, two identical runs differ by up to 2.8e-4 (fp16 kernels), so the tolerance is 3e-3. A restore with the RNG or the optimizer state left out differed by only 1.1e-4 or 4.0e-4, which the tolerance cannot see (P-0013).

## Options

1. Exact output equality on the GPU: impossible, because two identical runs already differ.
2. A tolerance of 10 times the measured noise: the check that was in place, insensitive to missed restores.
3. A SHA-256 over the whole restored state (LoRA weights, optimizer, scheduler, scaler, RNGs, data cursor), compared with the same digest taken at save, plus identical example IDs for every update (chosen as the primary check).
4. Deterministic GPU kernels. They are already requested (`use_deterministic_algorithms` with `warn_only`), and the noise remains.

## Decision

Option 3 is the primary check, and option 2 stays as a second check. CPU runs keep the exact 1e-6 tolerance.

## Why

The digest compares state, not outputs, so it is exact whatever the kernels do. Both deliberate bugs make it fail, in tests that run on every notebook change. The tolerance still catches numeric drift after a correct restore.

## Why not

- Option 1: not achievable on this hardware.
- Option 2 alone: it passes broken restores (P-0013).
- Option 4: in place, and the measured noise is what remains.

## Revisit when

The real trainer is built (slice 5). Add the state digest to 07 §7 and port the two negative controls.

Update, 23 December 2026: on a real T4 (version 3), the digests matched and the example IDs matched. The parameter difference (2.7e-4) stayed below the noise floor (3.2e-4).

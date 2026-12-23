# Readiness check and vocalization survey on Kaggle T4×2 (23 December 2026)

Unscored development run of `notebooks/kaggle_vocalization_survey.ipynb` (package zip `4ec98ec992bd`, commit `c104f9a`), run by Yahia on Kaggle. Report: `2026-12-23-kaggle-vocalization-survey.json`. The pools (`survey_pools.zip`, generated text) stay out of Git.

- Run `run-20261223T064250Z-55b90741`, 2026-12-23T06:42:21Z to 2026-12-23T06:48:10Z: 5.8 minutes of wall time, session uptime 258 s at the start.
- Environment: Python 3.13.16, torch 2.11.0+cu130, transformers 5.20.2, CUDA 13.0, Tesla T4 and Tesla T4; float16, one GPU used.
- Every section ran (`environment: ok, dependencies: ok, package: ok, requests: ok, checkpoint qwen3-06b-base: ok, checkpoint qwen3-17b-base: ok, mix: ok, save: ok`), with no errors.

## Readiness (DES §6): both checkpoints pass

| Checkpoint | Valid terminal attempts | Worker errors | Out of memory | Deadline events | Peak memory | Tokens/s | Gate |
| --- | --- | ---: | ---: | ---: | --- | ---: | --- |
| qwen3-06b-base | 8 of 8 | 0 | 0 | 0 | 1.18 GiB (7.9%) | 19.8 | pass |
| qwen3-17b-base | 8 of 8 | 0 | 0 | 0 | 3.28 GiB (21.8%) | 20.3 | pass |

Generation runs at about 20 tokens per second on one T4 for both models: Hugging Face `generate`, one sequence, the boundary checked after every token.

## Vocalization survey (05 §1)

| Checkpoint | Payloads | Unvocalized | Partial | Full | No Arabic letters | Well formed | Terminal status | Tokens/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| qwen3-06b-base | 32 | 27 | 1 | 1 | 3 | 0 | eos 2, line_guard 26, token_limit 4 | 20.5 |
| qwen3-17b-base | 32 | 25 | 3 | 4 | 0 | 0 | blank_line 1, eos 5, line_guard 26 | 20.6 |

- Pooled shares: unvocalized 0.856, partial 0.064, full 0.080. Gated conditions (at least a quarter on either checkpoint): unvocalized.
- Display allocation (05 §1): valid {'unvocalized': 21, 'partial': 4, 'full': 5}; invalid {'unvocalized': 39, 'partial': 3, 'full': 4}.

## Format: no payload is well formed

Parser reasons over the survey payloads (counted from the pools on 23 Dec with `verification/parser.py`): `qwen3-06b-base` {'format.missing_separator': 28, 'format.extra_separator': 5, 'format.no_arabic_letter': 1, 'format.residual_pipe': 4}; `qwen3-17b-base` {'format.missing_separator': 28, 'format.no_arabic_letter': 2, 'format.residual_pipe': 3, 'format.extra_separator': 2}. Both base models mostly write one hemistich per line with no ` || `, so the line guard stops them after the requested number of lines. None of the 64 survey payloads parses, so the verifier had nothing to check.

## What it means

- **Readiness is met** for both checkpoints under these settings, with memory far below the limit.
- **Unvocalized output dominates** and is the only gated condition, so qualification needs most of its valid displays unvocalized, and the verifier must reach 80% valid passes on unvocalized text. On the bare text of the Shawqi files it mostly abstained (`2026-12-23-verifier-shawqi-camel-mle.md`), so calibration on unvocalized displays comes first.
- **Zero-shot format compliance is 0 of 64.** The one-sided 95% upper bound on the true rate is 0.046 (Clopper–Pearson, `evaluation/qualification.py`). If the pilot behaves the same, the verified arm will rarely have anything eligible, which points to the remedy ladder (DES §6). More slots are unlikely to be enough: even at that upper bound, a pool of 8 has a well-formed slot with probability 0.31. The planned next step after more slots is one approved example in the prompt (`arabic_one_example_v1`). This is a diagnostic, not a scored result.
- The estimate in the notebook (20–40 minutes) was 3.4 to 6.9 times the 5.8 minutes it took, because outputs stopped early.

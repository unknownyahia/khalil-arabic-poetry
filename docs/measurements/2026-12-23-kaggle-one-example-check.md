# The one-example format check on Kaggle T4×2 (23 December 2026)

Unscored development run of `notebooks/kaggle_one_example_survey.ipynb` (D-0035, H-005), run by Yahia on Kaggle. Report:
`2026-12-23-kaggle-one-example-check.json`. Assessment of the pools: `2026-12-23-kaggle-one-example-assessment.json`,
made by `tools/measurements/assess_one_example.py`. The pools (generated text) stay out of Git.

- Run `run-20261223T114936Z-cd9fcf50`, 2026-12-23T11:49:15Z to 2026-12-23T12:00:01Z: 10.8 minutes. Package zip `78955de9985c`,
  prompt `arabic_one_example_v1` with record `one-example-v1`. Same environment as the zero-shot survey
  (torch 2.11.0+cu130, transformers 5.20.2, two Tesla T4).
- Readiness passes on both checkpoints, as before (peak memory 0.0813 and 0.2182 of capacity).
  Generation runs at 21.4 and 21.0 tokens per second.

## The format is fixed, mostly by copying

| Survey payloads (32 per checkpoint) | qwen3-06b-base | qwen3-17b-base |
| --- | ---: | ---: |
| Well formed (zero-shot survey: 0 and 0) | 7 | 30 |
| … only the example, copied | 0 | 19 |
| … the example plus new lines | 2 | 8 |
| … all new | 5 | 3 |
| Not well formed | 25 | 2 |
| Fully vocalized payloads | 27 | 32 |

Pooled vocalization shares: full 0.950, unvocalized 0.033 (zero-shot survey:
unvocalized 0.856). The example's marks carried over into the output.

## No new bayt scans

Every newly written bayt was checked against its requested meter with the lenient rule of D-0036 (existential, mark-led
expansion of up to two letters, paths 256, window 8):

| New bayts | qwen3-06b-base | qwen3-17b-base |
| --- | ---: | ---: |
| Pass | 0 | 0 |
| Fail | 12 | 16 |
| Uncertain | 6 | 3 |

The all-new poems' rawī: {"fail": 5} and {"fail": 2, "uncertain": 1}.

## What it means

- One example fixes the format and the vocalization, but the larger checkpoint mostly repeats it.
- Neither base checkpoint wrote a new bayt that passes in the requested meter: 0 of 37. A fail is not proof,
  because the same checker rejected 84 of 260 real ṭawīl bayts by Shawqi (D-0036). Metrical verse, though, would have
  passed about half the time.
- So at these sizes, without training, the models supply no metrical candidates, and selection has nothing to choose
  from. That is the pilot's feasibility question (DES §7), answered informally on 64 payloads: not without adaptation.

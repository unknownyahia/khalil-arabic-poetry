# D-0035: Check the format now with the one-example prompt, on the survey's requests, using two bayts of Shawqi's «دمشق» as the example

- Status: accepted
- Date: 23 December 2026
- Decided by: Claude, under D-0034 and Yahia's standing permission to choose (08:11)
- Recorded: 23 December 2026

## Context

The zero-shot survey of 23 Dec found no well-formed payload in 64 on either base checkpoint. In 56 of them the parser's reason was `format.missing_separator`: the models leave out ` || ` (`docs/measurements/2026-12-23-kaggle-vocalization-survey.md`). That record also shows why more slots are unlikely to help. Even at the rate's one-sided 95% upper bound of 0.046, a pool of 8 holds a well-formed slot with probability 0.31.

In the formal protocol, the one-example remedy comes only after a failed pilot, with an approved example (06 §4, DES §7). Under D-0034 there is no approval step, and the failure is already measured. The prompt profile `arabic_one_example_v1` exists (02 §1) and needs a record with two example bayts. With the example, the prompts for the eight readiness requests are 169 to 174 tokens, against 69 to 74 without it, and `max_prompt_tokens` is 256 (Qwen3 tokenizer at the pinned revision, counted on 23 Dec).

## Options

1. The one-example prompt, with two bayts from a poem in neither requested meter whose rawī is outside the inventory: the opening of Ahmed Shawqi's «دمشق» (wāfir by Claude's reading, rawī ق), taken from Arabic Wikisource by `tools/remedies/make_one_example.py`.
2. An example in ṭawīl or kāmil, such as the opening of Imruʾ al-Qays's muʿallaqa.
3. Eight slots with the zero-shot prompt.
4. The full pilot first, in the formal order.

## Decision

Option 1. It runs first on the survey's own eight requests with four draws each, on both checkpoints. That is the smallest run (rule 3), and it differs from the zero-shot survey only in the prompt (`configs/experiments/one-example-survey.yaml`, `notebooks/kaggle_one_example_survey.ipynb`). The notebook counts well-formed payloads, and payloads that copy a half of the example while ignoring short vowels. The record `data/remedies/one-example-v1.yaml` is rebuilt from the committed source page byte for byte by `tests/generation/test_one_example_record.py`.

## Why

- An example shows the format directly. In the design's order it is the next remedy after more slots, and more slots are unlikely to be enough (above).
- A meter and a rawī outside the requests show the format without favoring either requested meter, and without putting a requested rawī in front of the model.
- The poem is in the public domain, and its text comes from the source page by code (P-0001). The page marks the two halves of each bayt itself.

## Why not

- Option 2: it favors one requested meter, and the muʿallaqa is among the best-known Arabic poems, so the models are more likely to copy it.
- Option 3: at the measured rate it is unlikely to work, and it costs twice the draws.
- Option 4: the pilot would mostly measure a format failure that is already known.

## Revisit when

- The check shows the example copied often, or no gain in well-formed payloads.
- A formal study resumes (D-0034): the remedies then follow the protocol's order, with approval.

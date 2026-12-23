# D-0042: Sample Fanar-2-Diwan at temperature 0.55

- Status: accepted
- Date: 23 December 2026
- Decided by: Claude, under Yahia's permission to change whatever makes the results better, from the trial below
- Recorded: 23 December 2026

## Context

D-0038 chose the decoding from five trials, all at temperature 1.0: the model card names no temperature. The
literature review found that Shaer's authors sampled every system at temperature 0.55, Fanar-Diwan included, and
their Fanar numbers come from that setting. Khalīl had never tried below 1.0.

## Options

The same 32 requests and seeds as the final run, everything else as D-0038, each run assessed as the studio checks
bayts, with CATT (D-0040). From `docs/measurements/2026-12-23-fanar-trials-2.md`:

| Temperature | Meter pass | fail | uncertain | Rawī pass | fail | uncertain | Wrong-meter passes | Distinct words | Words reused within a poem |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.0 (D-0038) | 10 | 49 | 37 | 36 | 51 | 9 | 0 of 96 | 722 of 945 | 54 |
| 0.7 | 11 | 50 | 35 | 42 | 51 | 3 | 0 of 96 | 621 of 1065 | 108 |
| 0.55 | 17 | 44 | 35 | 52 | 41 | 3 | 0 of 96 | 586 of 1064 | 148 |

The rerun at 1.0 wrote the same 32 poems as the final run, so the runs differ only in temperature.

## Decision

Temperature 0.55, applied before top-p 0.92, as `generate()` orders them (`configs/external/fanar-2-diwan.yaml`,
`Settings.temperature`). The studio and the notebook both read it.

## Why

- **The rawī:** 52 passes against 36 (Fisher's exact test, p = 0.03).
- **The meter:** 17 passes against 10 (p = 0.21, so not shown yet), and 44 fails against 49.
- **No new false passes:** 0 of 96 bayts pass in the meter they were not asked for, at every temperature.
- **No copying found:** no half matches a half of the local Shawqi files exactly, as before.

## Why not

- 1.0: fewer passes of both kinds.
- 0.7: most of the cost in repetition, little of the gain.
- Lower than 0.55: not tried. Repetition already grows: words reused within a poem went from 54 to 148, and distinct
  words from 722 of 945 to 586 of 1064.

## Revisit when

- Yahia's friend marks a sample at 0.55: if he finds the repetition hurts the poems, go back to 0.7.
- A GPU allows beam search, which the card uses.

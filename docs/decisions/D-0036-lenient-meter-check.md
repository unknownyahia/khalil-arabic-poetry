# D-0036: For the personal project, pass a bayt when some reading consistent with the poet's marks scans, and keep the strict rule for a formal study

- Status: accepted. Implemented on 23 December 2026: the rule `existential_plausible_readings_v1` and the mark-led readings are in `arabic_poetry.verification`, switched on by `configs/verification/personal-two-meter.yaml` and tested in `tests/verification/test_lenient_rule.py`. The measurement tools now call the package's code, and on 384 generated bayts the package's meter verdicts equal the tool's, every one. The package also applies the mark-led readings to the rawī: 41 of those bayts' rawī verdicts move from uncertain to decided (29 fail, 12 pass). The verification-report schema still accepts only the strict rule, so the formal pipeline refuses this profile.
- Date: 23 December 2026
- Decided by: Claude, under D-0034 and Yahia's standing permission to choose (08:11), from the measurement below
- Recorded: 23 December 2026

## Context

On Shawqi's ṭawīl poem the verifier passes 2 of 260 marked bayts and abstains on 230 (`docs/measurements/2026-12-23-verifier-shawqi-camel-mle.md`). It also has to judge model output, which is mostly bare: 0.856 of the zero-shot survey's payloads had no marks. The design's rule (03 §7) passes a bayt only if every plausible reading scans. That rule protects a formal study's false-accept gate (05 §1). Under D-0034 there is no such gate, and a checker that almost never passes cannot pick anything.

`docs/measurements/2026-12-23-reading-rules-shawqi.md` measured three levers on the five local Shawqi files: the rule, a mark-led expansion of words that have no agreeing reading, and the search caps. The ṭawīl poem's 260 bayts were the positives, and 1,154 checks against the wrong meter the negatives.

## Options

1. Keep the strict rule, and change only the readings and caps.
2. The existential rule ("some reading consistent with the written marks scans"), with mark-led expansion up to two unmarked letters, `paths_per_half` 256 and `window_per_token` 8, as a profile option. The strict profile stays for a formal study.
3. The same, with no expansion.

## Decision

Option 2, as a separate profile for the personal project (`decision_rule: existential`, `expand_unmarked: 2`, `paths_per_half: 256`, `window_per_token: 8`). The strict profile stays unchanged, and it remains the default for anything formal. Every report says which profile judged a poem.

## Why

- Under the strict rule, nothing moves: 2 marked passes (and 0 bare) with every expansion and cap. Under the existential rule, the ṭawīl poem's passes went from 58 to 129 of 260 marked bayts, and from 32 to 88 of 260 bare ones, as expansion and caps were added.
- Wrong-meter passes stayed at 0 of 1,154 in every run.
- It reads verse the way a human reader does: it looks for a reading that scans, within what the poet wrote.

## Why not

- Option 1: the strict rule passed 2 of 260 whatever the readings.
- Option 3: expansion added 68 marked passes (61 to 129 at the larger caps) and 20 bare ones (68 to 88), with no false pass.
- The risk: the negatives were real poems in other meters, and generated near-misses are a harder test. So the precision that matters is measured on generated poems by Yahia's friend. If he finds false passes, the rule or the caps are revisited.

## Revisit when

- The friend's marks show passes on poems that do not scan.
- A formal study resumes (D-0034): the strict rule and the 05 §1 gate then apply.
- The 84 marked and 82 bare false rejections on the ṭawīl poem are diagnosed (rule gaps or missing readings), or a better reading provider is tried.

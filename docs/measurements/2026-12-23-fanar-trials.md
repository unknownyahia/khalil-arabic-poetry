# Fanar-2-Diwan decoding trials, 23 December 2026 (D-0038)

The eight readiness requests, four draws each (32 poems, 96 bayts), with the same seeds in every run, on this
workspace's CPU (two cores). Every run forces the request's meter, era (الحديث), topic and poet (Ahmed Shawqi,
`poet_1154`) tags after each first half and its rawī tag after each second half. Checked with
`tools/measurements/assess_fanar.py`: the meter under D-0036's lenient rule, the rawī under the verifier's rules.
Counts from `2026-12-23-fanar-trials.json`, written by `tools/measurements/fanar_trials_report.py`.

| Run | Bayts | Meter pass | Meter fail | Meter uncertain | Rawī pass | Rawī fail | First-bayt rawī pass | Halves cut at the limit | Split article | Empty halves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| card | 96 | 1 | 41 | 54 | 12 | 39 | 2 of 32 | 4 | 19 | 0 |
| spare | 96 | 2 | 61 | 33 | 18 | 42 | 2 of 32 | 0 | 1 | 0 |
| spare-newline | 96 | 0 | 6 | 72 | 2 | 12 | 0 of 27 | 3 | 0 | 18 |
| spare-1.2 | 96 | 2 | 59 | 35 | 16 | 42 | 2 of 32 | 0 | 1 | 0 |
| spare-1.0 | 96 | 6 | 54 | 36 | 16 | 53 | 1 of 32 | 0 | 1 | 0 |
| final | 96 | 7 | 53 | 36 | 28 | 38 | 5 of 32 | 0 | 1 | 0 |
| card-samples | 21 | 3 | 4 | 14 | 11 | 1 | 1 of 2 | 0 | 0 | 0 |

- **card**: the card's settings (repetition penalty 3.0 on every token), sampled; the notebook's first run
- **spare**: the same, with the tags, line breaks and end of text spared from the penalty
- **spare-newline**: spare, with a line break before the first line in place of the end-of-text token
- **spare-1.2**: spare, repetition penalty 1.2
- **spare-1.0**: spare, no repetition penalty
- **final**: spare-1.0, with the first ajuz resampled up to 8 times until it can end on the rawī (D-0038)
- **card-samples**: the model card's own two sample poems (beam search; the first bayt given by a person), 21 bayts

How to read it:

- The text is bare: the model writes no marks. The verifier abstains on bare text whenever a word has no reading in
  CAMeL Tools, or the readings outgrow the search. Most "uncertain" verdicts are that, not the model.
- A pass is strong evidence: the same rule passed 0 of 1,154 checks in the wrong meter (D-0036).
- A fail is weak evidence: it means that no reading CAMeL Tools proposed scans, not that none does. On Shawqi's ṭawīl
  poem without marks, all of it real verse, the rule passes 88, fails 82 and abstains on 90 of
  260 bayts (`2026-12-23-reading-rules-shawqi.json`, bare, paths 256, window 8; P-0040).
- Yahia's friend checked the first two draws of each request in the final run (D-0034, H-006). He marked 47
  bayts for meter: 11 scan (some only in their first half, by his notes) and 36 are broken. He scans
  1 of the verifier's passes and calls 0 of them broken
  (`2026-12-23-friend-vs-verifier.md`).
- Halves of these runs that match a half of the local Shawqi files exactly: 0 (1,414 halves compared).

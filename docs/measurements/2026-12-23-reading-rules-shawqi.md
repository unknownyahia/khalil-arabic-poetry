# Why the verifier holds back on real verse, and two changes measured (23 December 2026)

A development measurement on the five local Shawqi files (rule-author material, kept out of Git; counts only).
Provider CAMeL Tools 1.6.0, MLE with calima-msa-r13, in the workspace's CAMeL environment. Not yet run on the Windows
laptop. Data: `2026-12-23-reading-gaps-shawqi.json` (`tools/measurements/diagnose_readings.py`, 8.0 seconds) and
`2026-12-23-reading-rules-shawqi.json` (`tools/measurements/try_reading_rules.py`, five runs).

## 1. Words with no usable reading

Of 6741 words, 905 are fully marked and read as written, and the provider has an analysis agreeing with
the poet's marks for 5174. That leaves 370 words whose every analysis contradicts a
written mark and 292 with no analysis at all. One such word leaves its whole half without a pattern.

- Unmarked letters in those 662 words: one in 435, two in 158, three or more in 69.
- Where the closest analysis contradicts the marks: inside the word for 222,
  at the final letter for 95, both for 25;
  28 have different letters in every analysis.
- Halves: 869 have no such word; in the rest the worst word has one unmarked letter in
  334, two in 143 and three or more in 68.

## 2. Two changes, measured

- **Mark-led expansion (E):** a word with no agreeing reading and at most E unmarked letters gets readings built from its
  own marks, each unmarked letter taking each short vowel or sukūn. E = 0 is the current verifier.
- **Decision rule:** `universal` is the current rule (pass only if every reading of the bayt fits a family);
  `existential` passes if some reading fits, fails if none does, and is uncertain only when the search was cut.

Each bayt is checked alone against الطويل and الكامل (the boundary check skipped). "Bare" strips every mark first,
the unvocalized condition that is 0.856 of the zero-shot survey's payloads. Ahmed02 is the ṭawīl poem. The
wrong-meter checks are Ahmed02 against الكامل and the four other poems against both meters: none of them passes
either meter in any run, so they are counted as negatives (their meters are not checked by anyone yet).

| Text, search caps | E | Rule | Ahmed02 ṭawīl pass | fail | uncertain | Wrong-meter passes |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| marked, paths 16, window 4 | 0 | universal | 2 | 28 | 230 | 0 of 1154 |
| marked, paths 16, window 4 | 0 | existential | 58 | 28 | 174 | 0 of 1154 |
| marked, paths 16, window 4 | 2 | universal | 2 | 79 | 179 | 0 of 1154 |
| marked, paths 16, window 4 | 2 | existential | 120 | 79 | 61 | 0 of 1154 |
| marked, paths 256, window 8 | 0 | universal | 2 | 27 | 231 | 0 of 1154 |
| marked, paths 256, window 8 | 0 | existential | 61 | 27 | 172 | 0 of 1154 |
| marked, paths 256, window 8 | 2 | universal | 2 | 84 | 174 | 0 of 1154 |
| marked, paths 256, window 8 | 2 | existential | 129 | 84 | 47 | 0 of 1154 |
| bare, paths 16, window 4 | 0 | universal | 0 | 39 | 221 | 0 of 1154 |
| bare, paths 16, window 4 | 0 | existential | 32 | 39 | 189 | 0 of 1154 |
| bare, paths 16, window 4 | 2 | universal | 0 | 47 | 213 | 0 of 1154 |
| bare, paths 16, window 4 | 2 | existential | 38 | 47 | 175 | 0 of 1154 |
| bare, paths 64, window 8 | 0 | existential | 59 | 50 | 151 | 0 of 1154 |
| bare, paths 64, window 8 | 2 | existential | 74 | 61 | 125 | 0 of 1154 |
| bare, paths 256, window 8 | 0 | universal | 0 | 67 | 193 | 0 of 1154 |
| bare, paths 256, window 8 | 0 | existential | 68 | 67 | 125 | 0 of 1154 |
| bare, paths 256, window 8 | 2 | universal | 0 | 82 | 178 | 0 of 1154 |
| bare, paths 256, window 8 | 2 | existential | 88 | 82 | 90 | 0 of 1154 |

## What it means

- The rule, not the provider, is what holds the verifier back: with the same readings, `existential` passes 58 of the
  ṭawīl poem's 260 marked bayts where `universal` passes 2. Expansion and wider caps then add more.
- With marks: 129 of 260 pass at E = 2, paths 256, window 8. Bare: 88 of 260. In 1,154 wrong-meter checks per run,
  nothing passed in any run.
- The negatives are real poems in other meters. Generated near-misses are a harder test, so the precision that matters
  is measured on the generated poems by Yahia's friend (D-0034).
- Not yet understood: the fails on the ṭawīl poem (84 marked, 82 bare at the chosen setting) are false rejections. They may
  be rule gaps (for example question 9 of the review packet, two sākins across words) or missing readings. And on bare text,
  a word with no analysis left 551 ṭawīl checks uncertain in every cap setting (summed over E = 0, 1 and 2 and the five
  files): the provider, not the search, limits those.

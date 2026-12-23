# D-0027: Read a fully marked word as written, and complete provider readings from the analysis

- Status: accepted (DRAFT rules: the prosodist reviews this with PW01–PW12, 03 §1)
- Date: 23 December 2026
- Decided by: Claude, during slice 3b, from the first run with the real provider
- Recorded: 23 December 2026

## Context

03 §5 took the provider's `diac` to be a full reading and refused a word (`vocalization.conflicting_marks`, so the
half is `uncertain`) when no analysis agreed with the written marks. The first run with CAMeL Tools 1.6.0
(calima-msa-r13, MLE) showed both assumptions fail on real verse (P-0029). Its readings leave case and mood
endings, the article's lām and the fatha before a long alif unmarked, and its analyses lack valid forms the poet
wrote, such as the passive يُنْصَرُ and the interrogative أَيَّانَ in the worked example. The expert readers'
instruction (05 §2) is that written marks are binding and unmarked positions may take any approved reading.

## Options

1. Keep 03 §5 as written: no agreeing analysis means `uncertain`.
2. Read a fully marked word as written, and complete provider readings from the analysis's own features (chosen).
3. Expand every unmarked position of every word into all vowels and sukūn.

## Decision

Option 2. A word whose every consonant carries a written vowel, tanwīn or sukūn is read as written; long-vowel
letters, a word-initial alif and the article's lām are exempt because their reading follows from the rest. Other
words take the provider's analyses, each completed (03 §5): deterministic marks are added, and an ending the
analysis leaves open becomes one reading per plausible ending.

## Why

A fully marked word has no open position, so the readers would read it exactly as written, and the verifier now
does the same. Completion uses only what the analysis itself says (its case, mood, state, enclitic and article),
so the requested meter and rawī still never reach the readings.

## Why not

- Option 1 abstains on correct, fully vocalized verse whenever the provider's inventory lacks a form, which made
  the worked example `uncertain`.
- Option 3 multiplies readings past the path cap (`vocalization.search_limit`) and lets impossible vocalizations
  decide verdicts.

## Revisit when

Calibration (before qualification) measures the verifier on authentic and broken displays. If reading fully
marked words as written lets invalid displays pass, or completion creates readings the readers reject, change it
there. On the Shawqi files on 23 Dec the verifier still abstained on 230 of 260 bayts of a ṭawīl poem
(`docs/measurements/2026-12-23-verifier-shawqi-camel-mle.md`), so the provider choice and these rules are open
calibration work.

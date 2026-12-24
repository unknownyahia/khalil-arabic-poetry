# D-0048: Bring in Claude as reader and judge beside Fanar-2-Diwan, measured on saved attempts before the studio uses it

- Status: accepted; as judge it cannot bring in the subject (its trial), so the reviser moved forward in D-0049
- Date: 24 December 2026
- Decided by: Yahia proposed at 11:10 to bring in one of the most capable models, so that the poems are good in meaning as well as in meter and rawī; Claude chose the roles and the order of the work, under his standing permission to choose
- Recorded: 24 December 2026

## Context

Fanar-2-Diwan writes with the request's tags (D-0037), the studio keeps the best of several attempts (D-0041), and
Khalīl's verifier checks meter and rawī. On the third page Yahia's friend said the meter is very good this time, and
the tashkīl is the problem; on the second he said most poems do not keep to the requested meaning and lack imagery,
and he called broken 13 bayts the checker passed, six of them through readings no reader would choose (P-0066).
Nothing in the project judges meaning, and the readings come from CAMeL Tools' out-of-context analyses and CATT
(D-0040). The Claude Platform docs, read on 24 December, list Claude Opus 5.6 (`claude-opus-5-6`, $4 / $20 per
million input / output tokens) as the place to start and Claude Fable 5.2 (`claude-fable-5-2`, $8 / $40) for where
Opus falls short. Yahia's Claude plan includes some Claude Platform credit each month, which stops requests when it
runs out unless credit is bought. A subscription cannot pay for API calls (support.claude.com, articles 9876003 and
17154008).

## Options

1. Claude writes the poems itself, and the verifier filters them.
2. Claude works beside Fanar: as a reader (it puts the tashkīl a reader would on each attempt, and the verifier checks
   that reading), as a judge (it scores each attempt for the request's meaning, coherence, imagery and language, and
   the chooser weighs that), and later as a reviser (it rewrites a weak bayt, kept only if it still passes meter, rawī
   and the copy check).
3. Claude only reviews finished poems, for Yahia to read.
4. No frontier model.

## Decision

Option 2, measured first, with option 1 as a baseline later. The first measurement uses no new Fanar runs: Claude
Opus 5.6 reads and judges the attempts the chooser weighed for the third page's 16 poems (48 requests, 114 attempts,
copies of real verse left out), and its readings are checked by the verifier under the studio's profile, the marks
binding (D-0027). They are set beside the friend's marks on the same page. Only then does the studio use Claude, and
only for what the measurement supports. `tools/llm/claude_trial.py` prepares the requests and assesses the answers;
`tools/llm/ask_claude.py`, which needs nothing but the `anthropic` package, sends them from the computer that holds
the key. The model, prices, effort and limits are pinned in `configs/external/claude.yaml`.

## Why

- Each tool does what it is good at: Fanar is the reason the meter is good, the verifier is the guarantee, and a
  frontier model is strongest where the project is weakest: reading, grammar and meaning.
- As reader, Claude targets both of the friend's findings at once: its reading is the tashkīl to show, and a pass
  under it rests on a reading a reader would choose, not on any reading of the letters (P-0066).
- Measuring on saved attempts costs a few dollars of the monthly credit (about $4 estimated with Opus 5.6) and no
  CPU time, and the friend's marks are already there to compare with.
- The spend cap in the ask script, the credit's own stop, and requests that hold no Wikisource text keep the cost
  and the data in hand.

## Why not

- Option 1 alone: the literature review found subword models weak at rhyme and meter (ByGPT5 against ChatGPT,
  `docs/reviews/2026-12-23-literature-review.md`), and Fanar's meter is what the friend now calls very good. It stays
  as a baseline to measure, not the plan.
- Option 3 helps Yahia read but changes no poem.
- Option 4 leaves meaning and tashkīl unmeasured and unimproved.
- Fable 5.2 first: the docs advise starting with Opus 5.6, and it costs twice as much; it is the next step for the
  bayts where Opus falls short.
- Other providers' models: Yahia has Claude's credit; another can be measured on the same requests later if he
  brings a key.

## Revisit when

The first measurement is in: if Claude's readings scan no better against the friend's marks than the checker's, or
its scores do not follow his judgements, drop that role. Revisit too if the monthly credit would not cover the
studio's use (the measurement gives the cost per bayt), or when a newer Claude model is listed.

## Measured, 24 December 2026

The trial ran on Yahia's computer: 48 answers for $1.38 (`docs/measurements/2026-12-24-claude-trial-3.md`). As judge,
Claude found the attempts miss the subject together, so no choice among them brings it in; D-0049 moves the reviser
forward. At 11:48 Yahia told his friend he need not mark the third page, so the comparison of Claude's readings with
his marks moves to the fourth page, under the rules D-0049 writes down.

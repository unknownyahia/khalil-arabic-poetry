# D-0050: Ask Claude for five unlike poems with their likelihoods, and test a judge model on the fourth page's pairs before the friend's marks arrive

- Status: accepted
- Date: 24 December 2026
- Decided by: Yahia, at 13:30, to build ideas 1 and 2 of the ideas review; Claude chose the designs
- Recorded: 24 December 2026, before any answer of either test and before the friend's marks on the fourth page

## Context

The ideas review of 24 December (`docs/reviews/2026-12-24-ideas-review.md`) found that Claude's rewrites keep the
meter and are about as hard to predict as real verse, and that they repeat themselves: its two poems for one request
open on the same word in 5 of 8 requests and share 3 halves (`docs/measurements/2026-12-24-predictability.json`).
Verbalized sampling (Zhang et al., ICML 2026, arXiv 2510.01171) asks for several answers at once with the model's own
likelihood for each. Opus 5.6 refuses a temperature, so sampling cannot be widened that way.

The review also found that model judges follow readers on some questions and not on others, so a judge has to be tried
against the friend before it chooses anything. His marks on the fourth page are due late this evening.

## Options for variety

1. Several unlike versions of each bayt. Later bayts follow from earlier ones, so five versions of a first bayt each
   need their own second bayt.
2. Five whole poems in one answer, each with its likelihood, all from the unlikely end.
3. The same request sent five times: this is what gave the repeats.

## Decision

**Variety: option 2** (`tools/llm/claude_variety.py`). The 16 requests are today's (D-0049): the same subjects, meters,
rawī letters and drafts by Fanar, and the same rules for tashkīl, endings, rhyme words and copying. Only the asking
changes: five poems a reader would never take for the same one, each with another image, another angle and another
opening word, and each with a likelihood below 0.10. The studio's chooser checks every bayt in Claude's marks. A poem
counts only when all its bayts pass; there is no second round, since four other poems stand behind each one.

**Judge** (`tools/llm/claude_judge.py`): Claude Sonnet 5.6, which wrote none of the poems, sees the fourth page's
eight pairs as the friend sees them, with the same tashkīl, and answers his two questions (closer to the subject;
better poetry) and the second one again in its two parts, image and language. It is told not to weigh the meter or the
marks. Each pair is shown in both orders, three times each. Its verdict on a question is the poem it names in at
least four of the six; otherwise it has none.

**The friend's marks** are scored by `tools/measurements/compare_ab_marks.py`, which holds D-0049's rules as code.

## What counts as success, written before the answers

Variety, by counting:
- Usable: every request has at least two poems that pass whole, so the studio can offer a second one.
- Less sameness: over every pair of passing poems from the two requests on one subject, the share that open on the
  same word is at most 30% (today 5 of 8, 62.5%), and the halves they share per pair are fewer than today's 3 in 8.
- Bits per letter against real verse is reported as a distance, with no pass mark.

These say nothing about quality. That is the friend's, on a fifth page after his fourth: today's rewrite against one
of the five, blind, with image and language asked apart. The poem for each pair is the judge's choice if the judge
has earned it below, and otherwise the one drawn by the salt `khalil-variety-1`.

Judge, against the friend's marks on the fourth page:
- It may choose among poems if it names the same better poem as he does in at least six pairs, and in more pairs than
  a judge that always named Claude's poem would.
- If he prefers one writer in nearly every pair, this page cannot tell a judge from a habit, and the answer is "not
  shown". The fifth page, with both poems by Claude, is then the real test.
- How often it names the poem shown first is reported. Eight pairs are few, and every report says so.

## Why

- Whole poems keep the coherence that separate versions of bayts would break, and the request is the paper's own.
- One change at a time: with the drafts and rules unchanged, any difference comes from the asking.
- The judge answers the friend's own questions on his own page, so the comparison costs him nothing.
- Writing his page's scoring as code now means nobody can fit the rules to his answers.

## Why not

- Dropping Fanar's draft at the same time: Claude replaced 46 of the 48 bayts it was given, so whether the draft still
  helps is a fair question, but two changes at once could not be told apart. It is the next thing to test.
- Option 1: five versions of a bayt make a poem of parts that do not follow each other.
- A plan before the poem: a Persian study found it lowers the meter and adds nothing readers count (the review).
- Opus 5.6 as the judge: models rate their own verse differently from others' (Ma et al., arXiv 2510.15313).

## Revisit when

The answers are in: fewer than two passing poems for some request means the asking costs too much meter. The friend's
marks are in: the judge's role is decided by the rules above. After the fifth page: the studio takes up the way of
asking that he prefers.

## Results, 24 December 2026

**Variety: all three tests passed** (`docs/measurements/2026-12-24-claude-variety-3.md`). All 80 poems pass whole, so every
request has five. Of the 200 pairs of poems on one subject 7 open on the same word (3.5%), and they share 2 halves (0.01
per pair). The first assessment, on the first seven answers, failed two poems for the checker's own misreading of «أَنَا»
(P-0074); the count above is with it fixed. A request took 55 to 134 seconds and $0.12 to $0.26.

Against real verse the wording is no longer the more predictable one
(`docs/measurements/2026-12-24-predictability-variety.json`):

| Median bits per letter | Fanar | Today's rewrites | Five unlike | Neoclassical poets | Older poets |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen3-0.6B-Base | 3.55 | 4.06 | 4.30 | 4.23 | 4.27 |
| BLOOM-560m | 4.04 | 4.54 | 4.80 | 4.63 | 4.88 |

The gap to the neoclassical poets is +0.07 (95% interval −0.06 to 0.27) under Qwen and +0.17 (0.00 to 0.28) under
BLOOM. This is a distance, not a mark for quality, which is the friend's to give on the fifth page.

Two things the tests did not ask came out of reading the poems: Fanar's draft leaves nothing in them, and the images
come back from one request to the next. D-0051 takes up both.

**Judge:** it named Claude's poem in all 8 pairs on all four questions, in both orders
(`docs/measurements/2026-12-24-claude-judge-4.json`). By the rule above, the fourth page cannot tell it from a judge that
always names Claude's, so the fifth page is its test.

**The judge has no role.** On the fifth page, both poems by Claude, it names the friend's better poem in 5 pairs of 8, as
many as always naming one way of asking would, and the rule asks for six and for more than that (D-0051,
`docs/measurements/2026-12-24-khalil-review-5.md`). The person at the studio chooses among the five.

# D-0049: Claude rewrites Fanar-2-Diwan's poems on the requested subject, a bayt kept only where the studio's checks pass in Claude's marks; the next page sets it blind beside Fanar's

- Status: accepted
- Date: 24 December 2026
- Decided by: Claude, under Yahia's standing permission to choose; Yahia withdrew the third page at 11:48, so that his friend marks the changed poems instead
- Recorded: 24 December 2026, before any rewrite was answered and before the friend saw the new page

## Context

D-0048's trial (`docs/measurements/2026-12-24-claude-trial-3.md`) had Claude Opus 5.6 read and judge the attempts the
studio's chooser weighed for the third page's poems. In Claude's scores, 92 of the 114 attempts fit the request at
1 of 5 and none above 3. In 35 of the 48 bayts one attempt passed the checker (meter and rawī) and in 4 none did, so
there was rarely anything to choose between; the best fit among the passing attempts was 1 in 35 bayts. The cause is
in the request, not the choice: Fanar is given one of its model card's topics, never the subject, and four of the
eight readiness subjects map to «عام» (`configs/external/fanar-2-diwan.yaml`). Claude's own reading of the kept
bayts scanned, in the verifier with its marks binding, in 34 of the 47 the checker passes.

D-0048 was to be judged against the friend's marks on the third page. At 11:48 Yahia told his friend he need not
mark it: he will send a new page with the new changes. So the test moves to that page.

## Options

1. Choose among Fanar's attempts by Claude's scores (D-0048's judge).
2. Claude writes an opening bayt on the subject, given to Fanar as the hidden prime it continues from.
3. Claude rewrites Fanar's poem on the subject, keeping what serves (D-0048's reviser). Every bayt it writes must
   pass the studio's own chooser in Claude's marks: meter in the family of the bayts kept before it, rawī, a rhyme
   word not used before, no half of real verse. A second round tells Claude what failed in each version; where both
   rounds fail, Fanar's bayt stays.
4. Claude writes the poem from nothing, and the verifier filters it (D-0048's option 1).

## Decision

Option 3, on the third page's 16 poems (draws 0 and 1; no new Fanar run), with the pinned Claude settings
(`configs/external/claude.yaml`): `tools/llm/claude_edit.py` prepares the requests and assesses the answers, and
`tools/llm/ask_claude.py` sends them from Yahia's computer (H-016).

The next page for the friend (the fourth) shows, for draw 0 of each of the eight requests, Fanar's poem and Claude's
rewrite, labelled أ and ب in an order drawn from a fixed salt, without saying which is which. For each bayt he marks
the meter (موزون / مكسور / لا أدري) and whether the tashkīl shown is right (يصحّ / لا يصحّ); for each pair, which poem
is closer to the subject and which is the better poetry (أ / ب / سواء).

The tashkīl shown for a bayt: Claude's reading where the verifier passes it in its marks, the checker's plainest
reading (P-0067) where it scans; where both scan and differ, one of the two drawn from the salt; where neither,
CATT's (D-0040). The page holds no hint of who wrote a poem or a reading; the key is kept in the repository.

The salt is `khalil-page-4`: an item goes first, or takes Claude's reading, when the first byte of
sha256(salt + ":" + its key) is even.

## How his marks decide, written before the rewrites and his marks exist

- Subject, the main question: the pairs where he names Claude's poem closer to the subject, against those where he
  names Fanar's; "same" is counted apart.
- Meter, the safety check: his "broken" marks on Claude's bayts against Fanar's, on the same eight poems.
- The studio takes up the rewrite if he names Claude's poem closer to the subject in more pairs than Fanar's, and
  marks at most one more of Claude's bayts broken than of Fanar's. If the subject wins and the meter loses, the
  broken bayts become a problem entry first.
- Poetry is reported beside the subject, not as a condition.
- Reader (D-0048): among the bayts whose tashkīl was drawn from the salt, the share he marks right, Claude's against
  the checker's. The studio shows Claude's reading where it scans only if its share is higher.
- P-0066's rule, written down before his third-page marks (a checker reading above 36 nats of CATT's surprise), is
  scored on Fanar's bayts that the checker passes, against his meter marks.
- Every report says the judge is one friend, checking informally (D-0034), and gives counts at these sizes.

## Why

- Only writing can bring the subject in, and the chooser the studio already uses keeps only what passes meter, rawī,
  rhyme word and copy, so the rewrite needs no new gate. With Claude's marks binding (D-0027), a pass rests on the
  reading Claude chose, not on any reading of the letters (P-0066).
- Rewriting Fanar's poem rather than starting from nothing keeps its rhyme words and rhythm where they serve. Whether
  that makes the meter easier to keep is not measured; the assessment counts the passes in each round.
- A blind pair on the same request is the smallest test of whether the change helps, and the friend marks about as
  many bayts as on the third page.
- The third page's poems cost no new run, and the friend has not seen them.

## Why not

- Option 1: the attempts miss the subject together, so there is nothing better to choose.
- Option 2: the subject would still rest on Fanar following an opening it did not write, and each variant needs a
  new Fanar run. It can be measured later with Claude's scores alone.
- Option 4: D-0048's baseline, for later; it drops Fanar, whose meter the friend calls very good.
- Claude's rewrite alone on the page: his view of the subject would have nothing beside it. The second page's notes
  speak of most poems in general, and the third page has no marks.

## Revisit when

His marks on the fourth page are in: the rules above decide. Sooner if most rewritten bayts fail both rounds (the
assessment counts them), which would make option 2 or Claude Fable 5.2 (D-0048) the next thing to measure.

## The fourth page's marks, 24 December 2026

Scored by the rules above (`docs/measurements/2026-12-24-khalil-review-4.md`; one reader, informally):

- **The studio takes up Claude's poems.** He names Claude's closer to the subject in 8 pairs of 8 and the better poetry in 6
  (Fanar's in 1, the same in 1). 2 of Claude's 24 bayts are marked broken and 3 of Fanar's.
- **The studio shows Claude's tashkīl.** Of the bayts drawn between two readings that both scan, he marks Claude's right in
  13 of 16 and the checker's in 1 of 18.
- Both of Claude's bayts that he calls broken were shown in the checker's tashkīl («لَقَيْظٌ» for «لِقَيْظٍ», «تَتَشَعْشَعْ»
  for «تَتَشَعْشَعُ»). All 12 shown in Claude's own marks scan, and 10 of the 12 have the right tashkīl.
- P-0066's surprise rule: all 3 of Fanar's broken bayts that the checker passes are above 36 nats, and so are 10 that he
  scans. It is no rule for rejecting a bayt. For the reading it is a good one: he marks wrong all 11 of the checker's
  readings above 36 that the page showed him, and the 2 he marks right are at 7 and 22.

How the studio does both is D-0052's.

# D-0041: In the studio, write each bayt up to four times and keep the attempt the verifier rates best

- Status: accepted
- Date: 23 December 2026
- Decided by: Claude, under Yahia's permission to change whatever makes the results better, from the trial below
- Recorded: 23 December 2026

## Context

The literature review found one method behind most systems with formal control: write several candidates, drop
those that fail rule-based checks, and keep the best of the rest (PoeLM, with 3,000 candidates per poem; Hafez, with
a finite-state acceptor). The design already has the same idea at the poem level, as the `verified` selector (02 §6).
Constraining each token instead keeps the form but damaged the grammar in Sanskrit (Chandomitra), and distorts the
model's distribution (AWRS). Khalīl's meter pass is precise, so choosing by it is safe: 0 wrong-meter passes in the 96
generated bayts and 1 in 1,154 real ones (D-0040). The studio wrote each bayt once.

## Options

1. **One attempt per bayt**, as before.
2. **Whole poems, best of N**: the design's selector. It throws away a whole poem for one bad bayt.
3. **Each bayt up to N times from the same point, keeping the best**, and stopping early when one passes both checks
   in the poem's family.
4. **Token-level constraints**: not possible on bare text without readings, and harmful elsewhere (review §2).

## Decision

Option 3 with N = 4 (`fanar.write_poem(choose=..., bayt_tries=...)`, `Studio.chooser`). Its order, best first:
1. the meter passes in a family every earlier passing bayt of the poem shares;
2. the meter passes in another family;
3. the meter is uncertain;
4. the meter fails.

Ties go to the rawī (pass, then uncertain, then fail), then to the model's own mean log-probability of the bayt, as
PoeLM ranks by fluency. A bayt in its place in the poem gets the first-bayt allowance (taṣrīʿ) only when it is first.
A request may ask for 1 to 8 tries. The page says how many times each bayt was written and which attempt was kept.

## Why

From `docs/measurements/2026-12-23-fanar-trials-2.md`, at temperature 0.55 (D-0042), same requests and seeds:

| | One attempt | Up to four |
| --- | --- | --- |
| Meter passes | 17 of 96 | 41 of 96 (Fisher's exact test, p = 2.6e-04) |
| Meter fails | 44 | 12 (p = 5.0e-07) |
| Rawī passes | 52 | 66 (p = 0.054) |
| Wrong-meter passes | 0 of 96 | 0 of 96 |
| Time, 32 poems on two CPU cores | 733 s | 2,600 s |

Of 323 attempts, 47 passed the meter (about one in seven), so four tries find one in about half the bayts. 27 bayts
stopped early on an attempt that passed both checks in the poem's family.

## Why not

- Option 1 leaves most passes the model can write unchosen.
- Option 2 needs N whole poems for each request, and one bad bayt sinks the other good ones.
- More than four tries: a passing attempt is about one in seven, so eight would find more, at twice the wait. A
  request can ask for up to 8.

## Costs and risks

- **Time:** 3.5 times longer on this CPU: about 80 seconds for a poem of three bayts.
- **Repetition:** words reused within a poem rose from 148 to 187, as the choice favours the model's likelier bayts.
- **Choosing by the verifier also chooses its mistakes.** If a false pass exists among the attempts, it is more
  likely to be kept than written once. The friend marked 06.0.2 broken, a pass under D-0040 (H-009). His marks on
  the second page (H-010, the first two draws of this run) measure how many of the chosen passes he scans.

## Revisit when

- The friend's marks on H-010 come back: if many chosen passes are broken, tighten the meter check before trying
  more attempts.
- A faster machine or a GPU makes more tries cheap.

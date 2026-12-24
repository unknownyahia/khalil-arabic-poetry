# D-0044: Start each studio poem from a real bayt in its meter and rawī, and prefer new rhyme words

- Status: accepted
- Date: 24 December 2026
- Decided by: Claude, under Yahia's permission to change whatever makes the results better, from the trials below
- Recorded: 24 December 2026

## Context

The literature review noted that Shaer's authors prompted Fanar-2-Diwan with the real test poem's first bayt, and
their Fanar numbers come from that prompt. Khalīl had always started the model from nothing but its tags. A real bayt
in the requested meter and rawī shows the model the rhythm and the rhyme before it writes.

## Options

The 32 readiness poems with the final run's seeds, every bayt assessed as the studio checks it with the checker of
D-0043 (`docs/measurements/2026-12-24-fanar-trials-3.md`). The prime is a Wikisource poem's first bayt that passes the
request's meter and rawī as marked (`tools/measurements/choose_primes.py`: the shortest such poem, so a famous long
poem the model may know by heart is not favoured); one request (kāmil, س) had none among the labelled poems, so 28 of
the 32 poems were primed. The prime is fed before the poem and is never part of it.

| Run | Meter pass / fail / uncertain | Rawī pass / fail / uncertain | Wrong-meter passes | Words reused within a poem | Bayts ending on an earlier bayt's rhyme word | Seconds |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| One attempt per bayt | 23 / 46 / 27 | 52 / 41 / 3 | 0 of 96 | 148 | 3 | 733 |
| One attempt, primed | 51 / 31 / 14 | 75 / 14 / 7 | 0 of 96 | 216 | 10 | 416 |
| Four attempts (D-0041) | 57 / 9 / 30 | 62 / 27 / 7 | 0 of 96 | 176 | 5 | 2,214 |
| Four attempts, primed | 85 / 3 / 8 | 78 / 14 / 4 | 0 of 96 | 159 | 9 | 1,034 |
| **Four attempts, primed, new rhyme words preferred** | **87 / 2 / 7** | **77 / 14 / 5** | **0 of 96** | **158** | **7** | **1,124** |

No half of any of these runs repeats a half of the 24,210 Wikisource bayts, exactly or within two letters, marks and
spelling aside, nor a half of its prime (`tools/measurements/copy_check.py`).

## Decision

- The studio starts each poem from a real bayt in the requested meter and rawī, chosen by the request's seed from a
  bank built on the user's machine from the Wikisource pages (`tools/corpus/build_prime_bank.py`, default
  `~/.cache/khalil/prime-bank.json`): every poem's first bayt that passes الطويل or الكامل and a rawī of the studio's
  eight as marked. The bank built here on 24 December has at least one bayt for each of the 16 pairs. Without a bank
  the studio writes as before and says so when it starts.
- The page names the priming bayt and its poet under the poem.
- Among a bayt's attempts, after the meter and the rawī, the studio prefers one whose rhyme word no earlier bayt, nor
  the prime, ended on (īṭāʾ); a bayt stops the tries only when it passes both checks on a new rhyme word.
- The bank stays out of Git, as the Wikisource text has so far; Yahia may decide otherwise (H-013).

## Why

- **Meter:** 85 against 57 bayts passing with four attempts, and 51 against 23 with one; fails 3 against 9.
- **Rawī:** 78 against 62 with four attempts, 75 against 52 with one.
- **Faster:** a primed bayt passes sooner, so the four-attempt run took 1,034 seconds against 2,214.
- **No new false passes and no copying found.**
- **Preferring new rhyme words** cut bayts on a repeated rhyme word from 9 to 7 without losing meter passes (87 against 85).

## Why not

- **Unprimed:** fewer passes of both kinds, and slower.
- **Several real bayts as the prime:** not tried; one already gives most of the gain.
- **Committing the bank:** Yahia agreed on 23 December to the pages as test data with the text kept out of Git.

## Revisit when

- Yahia's friend marks primed poems: the checker's passes are its own judgement, not his.
- Repetition: words reused within a poem rose from 148 to 216 with one attempt (158 with four), and the topic the
  request names was not measured; the prime's own subject may pull the poem away from it.
- Copying: only the Wikisource bayts were searched; the model was trained on AlDiwan's 118K poems, which may hold the
  prime's poem and its continuation.

Amended 24 December 2026 (P-0060): the trials above took one bayt per request from `choose_primes.py`, while the
studio picks any entry of its bank by the request's seed. With the studio's own primes the same 32 requests gave
meter 93 / 1 / 2 and rawī 86 / 5 / 5, and one ʿajuz that repeats the second ʿajuz of the prime's own two-bayt poem.
The studio's chooser now passes over an attempt that repeats real verse the bank knows; with it, meter 92 / 1 / 3,
rawī 86 / 5 / 5 and no repeated half (`docs/measurements/2026-12-24-fanar-trials-4.md`). Trials take their primes
and chooser from the studio's own plan.

# D-0055: Ask Claude for poems in the other classical meters, and let in the ones that hold

- Status: accepted; which meters join waits for the answers (H-023)
- Date: 24 December 2026
- Decided by: Claude, with Yahia's permission to choose
- Recorded: 24 December 2026, before there was an answer

## Context

The verifier weighs verse in every classical meter (D-0054), and the studio writes in two. Claude's 160 poems in ṭawīl and
kāmil all passed whole (D-0050, D-0051). How it does in the others is not known. Some, like basīṭ and wāfir, hold a large
part of classical verse; two, muḍāriʿ and muqtaḍab, have almost none that it could have learnt from.

## Options

1. Offer every meter in the studio now, and let the verdicts show what fails.
2. Offer none until someone who knows ʿarūḍ has marked poems in them.
3. Ask once for each of the 21 meters and short forms, as the studio would, and let in those whose poems pass.
4. Ask Fanar-2-Diwan, whose tags name other meters.

## Decision

Option 3.

- **The request** is the studio's own, word for word (`arabic_poetry.generation.claude`). It names the meter, and for these
  21 it adds the meter's line: its feet, the variations and the endings that the verifier takes, written out from the
  verifier's own rules, so that the two cannot disagree. Al-ṭawīl and al-kāmil are asked for as in their trials.
- **The trial** (`tools/llm/claude_meters.py`): one request for each, five poems of three bayts, a subject of its own and one
  of the studio's eight rhyme letters. Every poem is judged by the studio's chooser in Claude's own marks.
- **What the counts will decide, written before the answers.** A meter joins the studio when at least four of its five poems
  pass whole. With two or three, its failures are read, the request or the verifier is mended, and it is asked once more. With
  none or one, it stays out until somebody wants it.
- **A failure that is the verifier's own**, a form that handbooks allow and the tables leave out, or a word misread, goes into the
  problem log. The counts are then taken again, and both are kept.

## Why

- Three bayts and five poems for a meter are few, and enough to see a meter that Claude cannot hold. The studio shows a
  verdict for every bayt anyway, so a meter let in too early says so itself.
- The line in the request costs about 250 tokens. Without it a poem may take a variation that is sound and that the verifier does
  not know, and fail for that alone.

## Why not

- Option 1: a person who picks a meter in a list expects it to work.
- Option 2: there is one reader, informal and busy with the fifth page. He can mark these when he has time, and a poem that
  does not scan is no use to him.
- Option 4: Fanar needs up to four attempts for a bayt in the two meters it knows best, and it cannot be given a subject.

## Revisit when

- The answers are in: the status above names the meters that joined.
- The friend, or anyone who knows ʿarūḍ, marks poems in one of these meters.

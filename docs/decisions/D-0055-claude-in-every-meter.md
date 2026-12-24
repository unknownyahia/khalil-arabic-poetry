# D-0055: Ask Claude for poems in the other classical meters, and let in the ones that hold

- Status: accepted; all 21 joined on 24 December 2026 (H-023)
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

## Results, 24 December 2026

**Every meter joins** (`docs/measurements/2026-12-24-claude-meters-1.md`). Yahia's run took 21 answers for $3.25, a median of 68
seconds each. All 105 poems pass whole, 315 bayts, in the meter they were asked for in. The verifier, given each poem
without being told the meter, names that very meter or short form for all 105. Nothing had to be mended, and nothing was asked
twice. In each answer the five poems open on five different words.

**Another project's scanner agrees** (`tools/measurements/pyarud_agreement.py`, `docs/measurements/2026-12-24-claude-pyarud.json`).
The verifier's rules went into the request, so its word alone could be a circle. pyarud 2.0.0 was given the same 105 poems, and
the 160 in al-ṭawīl and al-kāmil, without their meter. It names the meter asked for in 263 of the 265 and accepts 792 of the 795
bayts. The three it refuses were read:

- the first bayt of two poems in which that bayt alone shows the meter: a short wāfir with its only mufāʿalatun there, which it
  calls hazaj by the other bayts, and a kāmil with its only mutafāʿilun there, which it calls rajaz. Tradition goes by that bayt;
- «إِذَا بَلَّهُ دَمْعِي» in al-ṭawīl, where it does not draw out the pronoun's hāʾ after a doubled letter (ballahū).

So the studio offers sixteen meters and seven short forms, listed with each one's feet, and `--demo` has a subject in every one.
Fanar keeps the two it was tried in. What a reader thinks of poems in the fourteen new meters is not known: the friend has
read al-ṭawīl and al-kāmil only.

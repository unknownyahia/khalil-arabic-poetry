# D-0046: The architecture figure shows the system that runs today; the study's figure stays in Git history

- Status: accepted
- Date: 24 December 2026
- Decided by: Yahia asked at 08:13 for the architecture figure to be brought up to date; Claude chose what the update covers and how
- Recorded: 24 December 2026

## Context

The figure in `docs/architecture/` (D-0012) was drawn on 21–22 December from the improved design: Qwen3 Base with LoRA,
one sealed candidate pool per request, selection arms compared on it, and blind expert panels. Since then the project
runs differently. It is a personal project checked informally by Yahia's friend (D-0034). Fanar-2-Diwan writes
instead of a fine-tuned Qwen (D-0037), the studio puts it behind a local page (D-0039), the verifier runs under the
personal profile (D-0036, D-0040, D-0043), and the studio keeps the best of several attempts at each bayt (D-0041)
after a real first bayt (D-0044), passing over attempts that repeat real verse (P-0060). Until this change, the figure
showed none of these.

## Options

1. Redraw the figure in place for the system that runs today, with the same build, style and file names, and keep the
   study's figure in Git history.
2. Keep both figures: the running system as the main one, and the study's figure renamed, relabelled and rendered again
   beside it.
3. Leave the figure as it was and describe the running system only in the README.

## Decision

Option 1. The figure now shows the studio page, the studio server, the prime bank, the Fanar-2-Diwan writer, the copy
guard, the chooser and its loop, the verifier's stages under the personal profile, the trials, the real-verse tests,
the review pages and the friend's marks, with one real bayt from the committed run of 24 December as its inset. What
the formal study needs and is built but unused (the CLI, the strict profile, Qwen3 with LoRA, sealed pools and the
artifact store, the Kaggle notebooks) is one dashed panel. The build is unchanged (D-0012): `source/views.py`
rendered by `source/render.py`.

## Why

- A figure that shows a plan as if it ran would mislead a reader, and the figure is the first thing a reader sees.
- The file names stay, so anything that links to them gets the current figure, and `git log` on each file shows
  both versions.
- The study's design stays in `docs/design/` and in the improved design's own diagrams, which D-0034 keeps as the
  reference for a formal study. Its figure is one command away:
  `git show afc837c:docs/architecture/png/arabic-poetry_architecture_expanded_600dpi.png > study-figure.png`
  (any file of `docs/architecture/` as of commit `afc837c`).

## Why not

- Option 2 doubles the figures to keep in step with the code, and a second figure titled like the first invites the
  same misreading. Nothing uses the study's figure now.
- Option 3 leaves the misleading figure where readers look first.

## Revisit when

A formal study starts (bring the study's figure back from Git history beside this one), or the running system changes
enough that the figure no longer matches it: a new stage, a new input, or a change to the chooser's loop.

## Amended 24 December 2026

A new stage, as "Revisit when" names: Claude's reading and rewriting of Fanar's poems (D-0048, D-0049) run from
Yahia's computer and are measured, so the figure shows them beside the package, fed and returned by files Yahia
carries, and marked "not yet in the studio". The formal-study panel is smaller to make room. If the friend's marks on
the fourth page do not support the rewrite under D-0049's rules, the panel goes.

Later the same day the marks came in and Claude became the studio's poet (D-0052). The figure now shows it inside the
main flow, from the subject the person types to five weighed poems. Fanar's loop stays as the way to write without a
key, and the inset shows one subject's five poems instead of one bayt's four attempts.

In the evening the poet became any model a person chooses (D-0058), at Yahia's word. The panel that was Claude's now names who can write, with a
key or free on the person's own computer, and what is known of them; the four doors stand between it and the server. The request panel has a poet to
pick. The pinned inputs, which only Fanar needs, gave up their place: the text beside the figure names them.

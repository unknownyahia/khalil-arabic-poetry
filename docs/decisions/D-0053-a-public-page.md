# D-0053: A public page with forty saved poems, their scansion and their English, that needs no key and no server

- Status: accepted
- Date: 24 December 2026
- Decided by: Claude, with Yahia's permission to choose; sharing it stays his decision
- Recorded: 24 December 2026, while the page was being made

## Context

Khalīl is Yahia's personal project (D-0034). Until now a person who wants to see it work has to clone a private repository
and start a server, and has to read Arabic. Most people do neither.

## Options

1. Put the studio itself on the web, with a key behind it.
2. A page that stands alone: saved poems, already weighed.
3. A film or pictures of the studio.

## Decision

Option 2: `docs/index.html`.

- **The verse**: the second answers of D-0051, five poems on each of the eight subjects. They were written the way the
  studio asks, and none of them is on the page Yahia's friend is marking (H-020), so he may see it too.
- **The scansion** is the verifier's own, made by `tools/studio/build_showcase.py` with the studio's check: each foot with
  the letters heard in it (taqṭīʿ), its beats and its name. A test builds it again, so it cannot fall behind the verifier.
- **The English** is Claude's, one line for each bayt, in `docs/showcase/english.json`. The page says so.
- **A word that breaks the meter**: four words for how a tortoise moves, tried in one place. Two scan and two do not, which
  shows a person without Arabic what weighing is, and that the verifier says no.
- **Two lines in each meter** (added the same evening): beside the line that readers know, one that Claude wrote when it was asked for
  poems in that meter (D-0051, D-0055), with its English. The build weighs both, and refuses a line of Claude's that is in none of
  the trials' answers.
- **The numbers** are the README's, with what they do not say beside them. A test holds each to its measurement.
- It is published as a private page on claude.ai for Yahia to look at and share, or not. In the repository it is one page
  and one data file under `docs/`, the folder that GitHub Pages serves, for the day the repository is public.

The studio gained two things from it: each foot now shows the letters heard in it, and a bayt of Claude's that does not
scan names the word where it breaks (`arabic_poetry.verification.scansion`).

## Why

- It shows the two things that are the project's own, the weighing and the measuring, in the first screen.
- It costs nothing to keep up: no key, no server, no account.

## Why not

- Option 1: anyone could spend the key's money, and a public writing service needs limits, a log and someone to watch it
  (D-0039, D-0052's "Revisit when").
- Option 3: a picture cannot be pressed. Changing the word is what makes the point.

## Revisit when

- The friend's marks on the fifth page are in: the page then says what he thinks of poems written from the subject alone.
  (In on 24 December at 19:18, and the page says it: he would publish 7 of 16 poems as they are.)
- Yahia makes the repository public: the page gets a link to it.

## Amended 25 December 2026

The public repository can serve the page itself: GitHub Pages, from the branch `main` and the folder `/docs`. The empty file `docs/.nojekyll`
tells it to serve the folder as it is. Without it GitHub first runs every text file here through a site builder that this page does not need.

Yahia switched it on at 10:03: the page is at https://unknownyahia.github.io/khalil-arabic-poetry/, and it links to the code, as the last point above asks.

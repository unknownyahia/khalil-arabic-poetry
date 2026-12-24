# D-0056: A visitor weighs verse of their own on the public page, with this project's verifier run by Python in their browser

- Status: accepted
- Date: 24 December 2026
- Decided by: Claude, with Yahia's permission to choose

## Context

The public page (D-0053) shows poems, words and lines that were chosen for it. Nobody can bring a line of their own, which is
the first thing a reader of Arabic verse would want to try, and the studio needs Python and a terminal.

## Options

1. Leave the page as it is.
2. Write the verifier again in JavaScript.
3. Put it on a server and let the page ask.
4. Run the same Python in the visitor's browser with Pyodide, fetched on the first press.
5. The same, and CATT's diacritizer beside it for verse without marks.

## Decision

Option 4.

- `verification/weighing.py` holds what «زِن شعرًا» does, moved out of the studio's server unchanged. `studio/page.py` gives its
  answer the shape and the names the page shows.
- `docs/showcase/verifier.json` holds the 11 Python files that weigh marked verse, the rules and the profile, as text.
  `tools/studio/build_showcase.py` writes it, and its `--check` refuses a page that has fallen behind the code.
- The page fetches Pyodide 314.0.8 from its own address at jsDelivr when the button is first pressed, writes those files into it,
  and calls one function. Nothing is sent anywhere.
- It weighs from the marks alone. A word that has none is named, not guessed.
- Tried in Chrome on 24 December: 6.4 MB over the wire and 3.6 seconds for the first press, 16 to 19 ms for each verse after it, and
  72 verses, among them lines without sukūn, with a word lost and in one piece, answered exactly as the package answers them.
- claude.ai does not let a page fetch Python, so the copy there is made without this part (`build_showcase.py --copy`).

## Why

- There is one verifier. A test runs the shipped files with nothing installed and holds every answer to the studio's.
- Any static host can serve it: no server to pay for, to keep up or to protect.
- What a visitor types stays with them.

## Why not

- Option 2: two verifiers would drift apart, and every fix would be made twice.
- Option 3: it costs money and care, and strangers' text would pass through it.
- Option 5: another 72 MB for the visitor and a second runtime. The studio has it (`--read-bare`).

## Revisit when

- Pyodide moves on: the version is pinned in the page, and the browser check in the history has to be made again with it.
- Visitors mostly paste verse that is marked in part. On printed pages half the bayts have a word with no mark
  (`docs/measurements/2026-12-24-all-meters.md`), and those need a reader.

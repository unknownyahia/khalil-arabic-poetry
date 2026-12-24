# D-0052: The studio's poet is Claude: five poems on the subject a person types, each weighed bayt by bayt

- Status: accepted
- Date: 24 December 2026
- Decided by: the friend's marks on the fourth page, by the rules of D-0049; Claude chose the design, with Yahia's permission to choose
- Recorded: 24 December 2026, before the code

## Context

By rules written before he marked it, Yahia's friend settled two things on the fourth page: the studio takes up Claude's
poems and Claude's tashkīl (D-0049). D-0050 and D-0051 settled how to ask: five unlike poems in one answer, from the
subject alone, naming the images already shown. All 160 poems written that way pass the checker whole. The fifth page
(H-020) still decides between that and this morning's rewrite, by D-0051's rules.

D-0039 had to replace the approved design's subject box with a list of topics, because Fanar reads only a topic tag. With
Claude the box can come back.

## Options

1. Fanar writes and Claude rewrites its poem (D-0049), inside the studio.
2. Claude writes five poems from the subject (D-0051). Fanar stays, for writing without a key or a cost.
3. Claude alone, and Fanar removed.

## Decision

Option 2. `python -m arabic_poetry.studio` now starts with Claude as the poet.

- **Asking** (`arabic_poetry.generation.claude`): the request, the system text and the schema are D-0051's, word for word,
  moved from the tool into the package, so the studio sends what was tested. The subject is a line the person types, up
  to 120 letters. 2 to 6 bayts: the tests held 2 and 4, and a longer poem makes a longer wait.
- **Weighing**: Claude's marks bind (D-0027), so every bayt is read exactly as Claude wrote it, and no analyzer is
  needed. A poem counts as passing by the chooser's own rule, as in the tests: every bayt in the poem's family, on the
  rawī, on a new rhyme word, and no half of real verse the studio knows. A poem that does not pass is still shown, last,
  with what the checker found.
- **New ideas**: a second request for the same subject names every image the page has already shown for it.
- **Waiting**: five poems take one to two minutes. The page asks for them again and again instead of waiting on one silent
  request, so no browser's time limit, reload or closed tab loses an answer that was paid for (P-0079).
- **The key** is asked for once in the terminal, hidden while it is pasted, and never shown, logged or sent to the page
  (P-0073). The person may let the computer's own keychain hold it (the `keyring` package), so it is pasted once.
- **The cost** of each answer and of the session is shown, and the studio refuses a request that could take a session past
  $10 (`configs/external/claude.yaml`).
- **Three ways to start it**: `--writer claude` (the default; needs PyYAML and the anthropic package only), `--writer
  fanar` (as before, with its model and CAMeL Tools), and `--writer both`. `--demo` needs no key and costs nothing: it
  answers the eight subjects of the review pages from the saved answers of D-0050 and D-0051, so anyone can see the
  studio work.

## Why

- It is what the reader chose, asked in the way that passed its tests, with nothing between the two changed.
- Weighing by the written marks takes torch, CAMeL Tools and 3.3 GB of downloads out of the usual way to run the studio.
- What the page says about a poem stays the checker's word, never Claude's: Claude's own scansion (`feet`) is not shown.

## Why not

- Option 1: Fanar's draft leaves nothing in the poems (D-0051), and it needs the heavy environment and a longer wait.
- Option 3: Fanar writes with no key, no account and no internet, and the platform's own measurements rest on it.
- A judge model that picks one of the five: it has earned no role (D-0050), and choosing is the pleasant part.
- Showing poems as they arrive: Claude thinks for most of the wait and writes the five at its end.

## Revisit when

- The fifth page's marks are in. If they choose the rewrite, the studio's request changes to one poem at a time. (In on
  24 December at 19:18: they do not, and the request stays. D-0051 has the counts.)
- A request for 6 bayts is cut off or takes more than five minutes.
- Someone wants it on the web for others to use: then the key, the cost and abuse become a server's problem (D-0039).

## Amended 24 December 2026

D-0058 lets any model write. What is said here holds for each of them: the request, the weighing, the waiting, the key and the cap. Claude Opus 5.6 stays
the one the studio starts with, asked word for word as before. The code that asks is now `arabic_poetry.generation.poet`, the settings are in
`configs/external/models.yaml`, and `--writer` has become `--model`: `--model fanar`, or `--model` twice for two side by side.

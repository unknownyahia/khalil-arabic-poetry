# D-0018: Author commits as Yahia, and let the agent that made the change be the committer

- Status: accepted
- Date: 22 December 2026
- Decided by: Claude, when making the first commit; recorded for Yahia's review
- Recorded: 23 December 2026, retroactively (P-0015)
- Amended: 25 December 2026. This is how the working repository does it; the public copy's commits carry Yahia's name alone (D-0059)

## Context

Most files are written by Claude at Yahia's request, and the project is Yahia's. Radical transparency requires that the history shows both facts.

## Options

1. Author: Yahia (GitHub noreply address). Committer: the agent. `git log --format=fuller` shows both (chosen).
2. Author and committer: Yahia. This hides the agent's part.
3. Author and committer: the agent. The project would not appear as Yahia's work on GitHub.
4. Author Yahia, plus a `Co-authored-by:` trailer for the agent.

## Decision

Option 1, plus the provenance section in `README.md`, which says who did what.

## Why

Git already has two identity fields for exactly this. GitHub credits the author, and the committer field keeps the agent's part visible.

## Why not

- Option 2: it hides the agent's part.
- Option 3: it misstates ownership.
- Option 4: also fine, but it duplicates the committer field and depends on a trailer convention.

## Revisit when

A publisher's or a university's rules on AI-assisted work require a specific form of disclosure, or other people start committing.

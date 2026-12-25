# Principles

Yahia set these principles on 23 December 2026 for every part of Khalīl: the research, the design, the code, the process and the platform itself. His words are quoted with the spelling lightly corrected. Under each one is how this repository applies it and what checks it.

## 1. Problems: the loop, and never the same mistake twice

> "In everything we should consider that mistakes can happen, but the most important is we make the steps: identify and don't tolerate problems, diagnose problems to get at root causes, design plans to get around them, push designs through to results. I mean mistakes here not for design only or building only, but for everything. Also we should never make the same mistake twice."

- Every mistake, including the AI's, goes through the five steps in `docs/problems/PROBLEMS.md`. The fifth step, "never again", is a guard with a negative test that replays the original mistake.
- The platform does the same at run time. A failure writes the "identify" step for you, and no fix lands without a regression case (01 §11).
- Checked by `check:problem-log` and by each problem's own guard.

## 2. Evolution

> "Our work should be evolutionary. Everything should have the ability to evolve, because nothing is constant: everything can be changed, and we evolve."

- Every decision record names when to revisit it. A decision is superseded, never deleted.
- Nothing published changes in place. A change is a new version with a dated reason: protocol amendments (06 §4), versioned names such as `requested_lines_blank_eos_v2`, and parameters that keep their old value and the evidence for the change (01 §11).
- Checked by `check:decision-records` and `check:design-consistency` (versioned names).

## 3. Full history

> "We need the full history of everything, so we really learn from mistakes and keep evolving."

- Git keeps every change. `docs/history/HISTORY.md` keeps the timeline, append-only. The platform's `events.jsonl` keeps every state change of every run (06).
- History that was lost before 23 December is marked as lost, not reconstructed by guesswork (P-0015).
- Checked by `check:history-append-only`.

## 4. Every decision with its why and its why not

> "In every decision we should know why we choose, what the alternatives are and why we didn't choose them, and everything should be part of history to make sure we learn and evolve."

- `docs/decisions/` holds one record per decision, with context, options, decision, why, why not and revisit trigger. The study's own decisions are in the plan and the improved design, with their reasons.
- Checked by `check:decision-records`.

## 5. Open-mindedness

> "We should be open-minded so we can keep learning and never be biased toward something. This applies to everything."

- Records list the options that lost, with fair reasons, so they can come back when the facts change.
- The working rules guard against the biases that have already cost something: a guess dressed up as a diagnosis (P-0009), a negative conclusion drawn from too few configurations (P-0012), and a test chosen to make a guard look good (P-0016).
- The study itself guards against its authors' bias: blind review, an independent prompt custodian, frozen protocols, and the proposed outside pre-registration (D-0019).
- No automatic check. The periodic review asks what we are assuming.

## 6. Radical transparency

> "We need radical transparency."

- Mistakes are logged with who found them. Retroactive records say so. Unknowns are written as unknown. The README says who did what. In the working repository commits show both the author and the agent (D-0018); in the public copy they carry Yahia's name, and the README tells Claude's part (D-0059). The notebook reports what it removed and why. Every skipped check prints its reason.
- Checked in part by `check:problem-log` (every entry complete) and by the reviews.

## 7. Learn from what already exists

> "We should learn from everything that already exists: papers, code, anything, because this can save so much time."

- `docs/PRIOR_ART.md` records the code, data and practices found, with an adopt or skip decision for each. The plan's research review is refreshed at protocol freeze.
- An existing tool's mistake already shaped the training loss (D-0015).
- No automatic check. The working rules ask for a search before building.

## 8. No overengineering, no underengineering

> "No overengineering is very important, and also no underengineering."

- The smallest change that removes the root cause, and never a fix without a guard.
- Decision records name the heavier options and why they are not needed yet. Examples: an automatic figure-layout checker, Jupytext, generating prose from a single source.
- No automatic check. The reviews look for both failures.

## 9. Measure performance objectively

> "Measure performance objectively."

- Device facts come from measurements (`docs/measurements/`), not specifications. Token caps are checked against the corpus and the probe. Estimates are written next to their actuals (`docs/measurements/estimates.md`). The study's outcomes are prespecified, with intervals (plan §7). The reviews count problems by who found them and how.
- Checked by `check:parameters-vs-measurements`.

## How the principles are kept

- `CLAUDE.md` turns them into working rules for people and agents.
- `python tools/check.py` enforces what can be enforced, locally and in CI on every push.
- A review against all nine principles, saved in `docs/reviews/`, runs before each delivery slice and at each freeze point.

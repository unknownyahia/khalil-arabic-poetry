# D-0021: Use existing scansion tools and meter datasets as cross-checks, never as the verifier or its evidence

- Status: proposed
- Date: 23 December 2026
- Decided by: not yet decided. This is a proposal from Claude, from the prior-art review in `docs/PRIOR_ART.md`.
- Recorded: 23 December 2026

## Context

The plan requires a formal verifier whose meter and rawī decisions pass blind expert qualification (plan §4). Several open-source Arabic scansion tools and meter-labelled datasets already exist. Using them could save time, and using them wrongly could contaminate the evidence.

## Options

1. Ignore them.
2. Adopt one as the verifier.
3. Use them only as a differential cross-check during development: run our verifier and an existing tool on the same verses, and send the disagreements to the rule author as triage (chosen).
4. Train a neural meter classifier on a labelled dataset.

## Decision

Proposed: option 3, with `aruudy` (Apache 2.0) or `pyarud` (MIT) as the first cross-check after their licences and coverage are confirmed, and MetRec only for local triage while its licence is unknown. No cross-check output enters qualification evidence or the study's results.

## Why

Disagreements between two independent implementations find bugs cheaply. The plan's qualification stays independent, because cross-checks only point at cases and experts still decide them.

## Why not

- Ignoring them: it wastes free evidence.
- Adopting one as the verifier: none is known to implement the plan's rule of unanimous plausible readings or to abstain under uncertainty (their code has not been read for this yet), and none has been qualified. A labelled dataset's labels come from websites, not experts.
- A neural classifier: it gives a label, not an auditable reason, and Shaer already uses one for evaluation. This study's contribution needs a rule-based, explainable decision.

## Revisit when

Slice 3 (formal verifier) starts. Confirm licences and the meter subforms each tool supports, then decide.

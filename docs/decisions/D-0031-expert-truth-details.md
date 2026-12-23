# D-0031: Fill four gaps in the expert-truth rules as `evaluate score` applies them

- Status: accepted (DRAFT: the prosodist signs off with the reader instructions, 05 §2)
- Date: 23 December 2026
- Decided by: Claude, during slice 5d (`evaluate score`)
- Recorded: 23 December 2026

## Context

05 §2 says when two readers agree, when adjudication is needed and how per-bayt judgments become `expert_meter`
and `expert_rawi`. Writing the code met four points it leaves open: whether a meter-breaking defect is one of the
"per-bayt values" readers must agree on, what "taṣrīʿ allowed in the first bayt" permits, how a family of `other` or
`none` on a bayt of the requested meter counts, and what happens when the readers disagree on `structure_ok`.

## Options

1. Read each point narrowly: agreement on meter, family and rawī only; anything else ignored.
2. Read each point so that a disagreement or doubt that could change the poem's label goes to the adjudicator (chosen).

## Decision

Option 2. Readers agree only when their meter, family, rawī and meter-breaking defects (`broken_foot`,
`mark_breaks_meter`) match for every bayt, neither marks anything `uncertain`, and their `structure_ok` match.
Taṣrīʿ lets the first bayt's family differ from the others; the later bayts must share one family. A bayt in the
requested meter whose family is `other` or `none` makes the meter invalid. Without agreement, the adjudicator's
rating decides; without one, the item is `unresolved` and the row is flagged `formal_unresolved`.

## Why

Each of these points can turn a poem from valid to invalid, so letting one reader's view stand alone would decide
the label without the second look 05 §2 requires.

## Why not

Option 1 would let a broken foot that only one reader saw disappear from the truth, or let a family mismatch pass.

## Revisit when

The prosodist reviews the reader instructions and the rules (03 §1, 05 §2), or the pilot's adjudication rate shows
that defects drive most adjudications.

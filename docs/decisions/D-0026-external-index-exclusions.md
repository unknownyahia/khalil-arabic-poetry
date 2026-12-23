# D-0026: The external reference index drops only clusters joined to training by an accepted edge

- Status: accepted
- Date: 23 December 2026
- Decided by: Claude, during slice 2
- Recorded: 23 December 2026

## Context

04 §4 admits a poem to the external reference index only if its "cluster [is] not linked to any training cluster", and 04 §7 lists every dropped cluster in `exclusions.jsonl` with the edge evidence. "Linked" is not defined. A pair can be accepted (rules A1 to A3), sent to human review (R1: one shared rare bayt, or poem similarity from 0.60 up to 0.90), or rejected.

## Options

1. Accepted edges only (chosen).
2. Accepted edges and R1 review pairs.
3. Any candidate pair (MinHash band or shared rare bayt).

## Decision

Option 1. The reference and training poems are matched with the same profile and rules as the split. A reference cluster is dropped when one of its poems has an accepted edge to a training poem, and its row in `exclusions.jsonl` lists those edges.

## Why

"Linked" then means what "same cluster" means in the split, so one rule decides both. An R1 pair is undecided by definition.

## Why not

- Option 2 drops reference poems on evidence that has not been confirmed, which shrinks the audit set with no measured reason.
- Option 3 drops even more on weaker evidence.

## Revisit when

Calibration, before the split is frozen, measures how many R1 pairs are real copies. If many are, resolve R1 pairs before building the external index, or move to option 2.

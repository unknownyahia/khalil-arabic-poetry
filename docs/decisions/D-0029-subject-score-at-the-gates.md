# D-0029: Give every candidate that reaches the gates a subject score

- Status: accepted
- Date: 23 December 2026
- Decided by: Claude, during slice 4e, from P-0032
- Recorded: 23 December 2026

## Context

03 §2 gave a subject score only to eligible candidates, those that pass every gate. The `verified` arm needs no
more. The ablation arms (02 §6) rank by the same score among candidates that pass a smaller set of gates:
`ablation_no_meter` ranks candidates that may fail the meter, and `ablation_format_only` (without the copy gate in
the pilot) ranks every candidate that reaches the gates. Their candidates had no score, so the selector crashed
(P-0032). `verify` runs without an experiment config, so it does not know which arms will read its output.

## Options

1. Score every candidate that reaches the gates (chosen).
2. Score a candidate only when it is eligible under some arm in the experiment config.
3. Keep scoring only eligible candidates and let the ablation arms complete as `selector_input_failure`.

## Decision

Option 1. After the verifier report, every candidate that parsed with the requested count and stopped normally gets
a `subject_ranker` row, whatever its eligibility. The selectors still rank only the candidates their gates admit.

## Why

It is the one rule that serves every arm, including arms a later `select` adds, and `verify` can follow it without
a config. The cost is small: at most K extra E5-small passes per pool, against the generation of the pool itself.

## Why not

- Option 2 ties the assessment output to one config, so a `select` with another arm list would meet missing
  scores again, and `verify` has no config to read the arms from.
- Option 3 turns a design gap into a recorded outcome that looks like a data problem, and the ablations could never
  be run.

## Revisit when

If ranker time becomes a measurable part of the latency budget (02 §7, the `ranker` deadline in the verifier
profile), score lazily per arm in the scheduled run and keep option 1 for `verify`.

# D-0019: Pre-register the study protocol with a third party before the final test

- Status: proposed
- Date: 23 December 2026
- Decided by: not yet decided. This is a proposal from Claude for Yahia and the supervising faculty.
- Recorded: 23 December 2026

## Context

The plan already freezes the protocol, the request digest and the analysis before the final test opens, and it keeps the final requests with an independent custodian. That freeze is recorded only inside the project, so an outside reader cannot verify when it happened.

## Options

1. Keep the internal freeze only, as the plan stands.
2. Also register the frozen protocol and its SHA-256 on OSF (Open Science Framework), which can be embargoed until publication.
3. Also tag the freeze commit and publish its hash somewhere public.
4. Registered report: a journal reviews the protocol before the results exist.

## Decision

Proposed: option 2 at `final_frozen`, with the protocol's digest. Not decided.

## Why

A third-party timestamp makes the confirmatory claims checkable. The case for pre-registration in NLP is made by van Miltenburg et al. (NAACL 2021). The costs are discussed by Søgaard et al. (2023): pre-registration must leave room for exploratory work, and it should not discourage risk-taking. The plan already separates confirmatory from exploratory analyses, which addresses that concern.

## Why not

- Option 1: honest, but not verifiable from outside.
- Option 3: a public hash of a private repository proves only that some text existed; OSF shows the text when the embargo ends.
- Option 4: slower than the course timeline allows.

## Revisit when

At `final_frozen`, or earlier if the supervisor has a policy.

Sources: [Preregistering NLP research](https://arxiv.org/abs/2103.06944) · [A two-sided discussion of preregistration of NLP research](https://arxiv.org/abs/2302.10086)

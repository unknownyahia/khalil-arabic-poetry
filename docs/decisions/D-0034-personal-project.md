# D-0034: Run Khalīl as a personal project, with results checked informally by Yahia's friend

- Status: accepted
- Date: 23 December 2026
- Decided by: Yahia, at 13:49: the project is personal, his friend can check the results, and the formality is not needed. Asked about the scope, he dropped every formal step
- Recorded: 23 December 2026

## Context

The study protocol in `docs/design/` was written for a formal study. Before qualification, a prosodist who takes no other role signs off the rules (03 §1). Two independent prosody readers and an adjudicator label 244 primary displays (05 §1). Literary raters (three plus a reserve) work under recorded consent (05 §4, D-0030). A rights reviewer clears every source before use (04 §2, D-0033). That is at least six people besides Yahia, and weeks of their time. A friend of Yahia's knows ʿarūḍ well, and the project is his own.

## Options

1. Keep the formal protocol as designed.
2. Skip only the prosodist's sign-off, and keep the panels, the consent workflow and the source approval.
3. A personal project: no formal sign-off, panels or consent workflow. The friend checks results informally, and source approval waits until something is published.

## Decision

Option 3. Every report and summary says that results were checked informally by one reviewer who knows ʿarūḍ and knows the project. No result is called "qualified" or confirmatory in the sense of 05 §1 and §6. The protocol states that wait for human panels (`qualification_frozen`, `qualified`, the final panel) need a personal path before the pilot can run through the CLI; Claude designs that next, as an amendment with its own record. The friend's name stays out of the repository. Texts stay private (D-0002), and D-0033 waits until something is published.

## Why

- It is Yahia's project and his call, and the people and weeks that option 1 needs are not available.
- A knowledgeable friend's checks give useful feedback now, at no cost.
- The formal design stays in the repository, so a formal study can still be run later from the same code.

## Why not

- Option 1: it needs at least six people and weeks of their time before the first result.
- Option 2: the readers, raters and approvals would still block every result.

## Revisit when

Yahia wants to publish results, submit them for a course or a paper, or claim more than "checked informally". The formal steps then come back, starting with the prosodist's sign-off (the review packet is ready in `docs/handoffs/`) and D-0033.

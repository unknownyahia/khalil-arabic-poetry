# D-0030: Keep the rater roster in a private file that the evaluation protocol names

- Status: accepted
- Date: 23 December 2026
- Decided by: Claude, during slice 4e (`evaluate export-review` and `import-review`)
- Recorded: 23 December 2026

## Context

05 §4 asks that consent, access terms, retention and a withdrawal contact be recorded before items go to raters,
and that an import check consent. It does not say where the roster lives or what a consent record holds. Raters are
people, and the repository may become public (the Shawqi permission is pending for the same reason).

## Options

1. Put the roster, with names and contacts, in the evaluation protocol in Git.
2. Keep a private roster file outside Git with pseudonymous rater IDs only; the protocol names its path (chosen).
3. Publish the roster as an artifact in the store.

## Decision

Option 2. The roster lists `rater_id` (`r-` and eight characters), roles, excluded item kinds and a consent block
with four fields. A rater is dispatched only when all four are filled. The review packet records the roster's digest
and the consented IDs at export; `import-review` reads the roster again, so a withdrawal stops later imports. Names
and contacts stay with the coordinator.

## Why

No personal data enters Git or the packets, and consent can be withdrawn without rewriting any published record.

## Why not

- Option 1 puts personal data in a repository that may go public.
- Option 3 adds a publish step to a file that changes whenever consent changes, and a published roster could not
  honour a withdrawal.

## Revisit when

Raters are recruited and the coordinator chooses how ratings arrive (for example a form service, which may hold
the consent records itself).

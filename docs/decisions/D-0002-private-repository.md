# D-0002: Keep the project in a private GitHub repository, without the corpus and the original notebooks

- Status: accepted
- Date: 22 December 2026
- Decided by: Yahia, on Claude's recommendation
- Recorded: 23 December 2026, retroactively (P-0015)

## Context

The work had to move from the Mac's `Downloads/NLP` folder to the Windows laptop, and from then on it needed history and a backup. Two kinds of files carry obligations. The Ahmed Shawqi transcriptions do not have permission for use yet. The two original notebooks contain the original author's Colab account details.

## Options

1. A private GitHub repository holding everything except the corpus and the original notebooks (chosen).
2. A public repository.
3. A private repository with everything, the corpus and notebooks included.
4. No Git: copy the folder by USB or a cloud drive.

## Decision

Option 1. `Poetry/` and the two original notebooks are listed in `.gitignore` and copied by hand, then checked against the SHA-256 digests in the plan's appendix. Scrubbed copies of the notebooks will go under `legacy/` (07 §8).

## Why

Git gives full history, which the principles require. GitHub gives an offsite copy and CI. Keeping the repository private keeps every choice open until the rights review is done.

## Why not

- Public: corpus permission is pending, and one Shawqi bayt is quoted in three fixtures (see the design README, "Before the code can be final").
- Everything in a private repository: GitHub would then hold copies of files whose use is not yet permitted. Being private does not make that distribution permitted.
- USB or a cloud drive: no history, no review and no CI.

## Revisit when

The rights reviewer clears the sources, or a release is prepared (plan §9). Then decide on a public repository or a release bundle.

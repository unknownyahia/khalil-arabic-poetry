# Principles review, 23 December 2026

The first review of every part of Khalīl against the nine principles in `docs/PRINCIPLES.md`, done by Claude on Yahia's instruction. It covers what was found, what was done, and what is still open. The next review comes before slice 1 starts, and then at each freeze point.

## Results by part

| Part | Found | Done | Still open |
| --- | --- | --- | --- |
| Research plan (Revision 5) | Already applies principles 2, 3, 4 and 9 to the study: frozen protocols with dated amendments, custody of the final requests, prespecified estimands and intervals, and a research review that is refreshed at freeze | Linked from D-0013 and D-0019 rather than repeated | Outside pre-registration is proposed (D-0019) and needs Yahia and the supervisor |
| Improved design (Revision 4) | Events, supersession and amendments exist, but nothing said what the platform does with its own failures | 01 §11: failures write a problem stub, no fix without a regression case, change by new version, decisions cite records, estimates sit next to actuals | The stub needs implementing in slice 1 |
| Design package | Restated facts drift (P-0002). Fixtures must not be hand-typed (P-0001). Versioned names (P-0004, P-0016) | The validators, generators and replays now live in `tools/`. A wording error in 08 about Qwen3-1.7B was corrected (microbatch 2 does fit at 256 tokens) | The prosodist's sign-off and the rights review (README, "Before the code can be final") |
| Architecture figure | Defects found after delivery (P-0005). Transfer metadata broke the loader (P-0006) | A checklist in the architecture README. An icon check that replays the original failure | — |
| Repository and setup | The clone failure was not documented (P-0007) | Setup section in the README, "Who did what", pinned requirements for the checks | — |
| Kaggle notebook and measurements | A failure went unseen and was misdiagnosed (P-0008, P-0009). No headroom (P-0010). Cap too small (P-0011). An early "does not fit", plus a near-recurrence found today (P-0012). A resume test that could not fail (P-0013). A replay that had lost its trigger (P-0017). A build that was not deterministic (P-0018) | Guarded sections, the general halving rule, the DDP headroom rule as a tested function, an exact state digest for resume, a Kaggle-version replay that proves its trigger is live, deterministic builds, and corpus-wide token counts | Version 3 has not run on Kaggle. The next run confirms the state digest on a GPU and measures Qwen3-0.6B at 512 tokens below microbatch 4 |
| Tools and process | Checks lived outside the repository (P-0014). Decisions and history were not recorded (P-0015) | `tools/check.py` with 13 checks, CI on Linux and Windows, the problem log, 21 decision records, the history, `CLAUDE.md`, the principles and the prior-art review | CI's first run is checked after the push |

## Objective measures

Problems found so far, by who or what found them:

| Found by | Count | Problems |
| --- | --- | --- |
| Yahia | 3 | P-0007, P-0008, P-0009 |
| A check, a validator or a measurement | 6 | P-0001, P-0002, P-0006, P-0010, P-0011, P-0018 |
| Claude's own review | 6 | P-0012, P-0013, P-0014, P-0015, P-0016, P-0017 |
| Not recorded | 3 | P-0003, P-0004, P-0005 |

The goal is that Yahia finds none: every problem he had to find cost him time that a check could have saved. All three he found were on the path from the repository to a real machine: the clone, the Kaggle packages, and the unseen failure. That is where the new guards concentrate: the setup section, the Kaggle-version replay, and the guarded sections.

Guards:

- 15 of 18 problems are `guarded`: an automatic check fails if the mistake returns. 3 are `fixed` with a written rule: P-0003, P-0005 and P-0007. None is open.
- Each new or changed guard was seen to fail on its original mistake: the stale name in 3 forms (P-0004, P-0016), version 1's DDP rule (P-0010), the old sweep (P-0012), two deliberate restore bugs (P-0013), the live `torchao` trigger (P-0017), random cell IDs (P-0018), an injected section failure (P-0009), and the committed icons with their metadata (P-0006).
- Guards that are only rules a person must follow: P-0003, P-0005 and P-0007. The reviews keep watching these.

Estimates: one estimate was recorded before today, and it was 4 to 8 times too high (`docs/measurements/estimates.md`). From today, estimates are written before the work.

## Assumptions to test next

- That the T4 behaves as the CPU tests do for the state digest. Every tensor is hashed after being copied to the CPU, so device noise cannot change the bytes. This should hold, but it has not been seen on a T4.
- That the Shawqi files are typical of the bayts the models will see. The token caps hold for all 707 of them and for the fully vocalized probe bayt. Other poets and full vocalization could be longer.
- That CI's `torch` 2.11.0 CPU wheel behaves like the local pinned environment. CI's first run will show.

## Addendum, 06:40

The first CI run failed on Linux and Windows (P-0019). The tools had only ever run in Claude's workspace, and `tools/check.py` claimed to work on Windows without having been run there. This repeats the class of P-0008 (test environment against target), and P-0008's guard had covered only the instance. It is fixed and guarded, and `CLAUDE.md` now asks for the class of every mistake to be guarded. The counts above, as of 06:40: 19 problems, 16 guarded automatically, 3 by a written rule, none open. Found by a check or CI: 7.

## Addendum, 06:50

Notebook version 3 ran on Kaggle, and every check passed. The first open assumption holds: the state digest matched on a T4. Qwen3-0.6B at 512 tokens fits at microbatch 2. A new open question: `torchao` was absent at start, although the image is the same, and the cause is unknown. The next notebook records the machine's uptime.

## Addendum, 07:50

Version 4 ran in a fresh session (uptime 308 seconds) and removed `torchao` 0.10.0, so a reused session is the likely explanation for version 3. The P-0021 fix also ran on the GPUs. The `kaggle-t4x2` profile has nothing left open.

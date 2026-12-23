# Estimates and actuals

Every estimate is written down before the work, and the actual goes next to it afterwards. The point is calibration, not blame: a ratio far from 1 means the next estimate should be made differently. Times are Qatar time.

| Date | What | Estimate (by whom, when) | Actual | Actual ÷ estimate | Lesson |
| --- | --- | --- | --- | --- | --- |
| 22 Dec | Kaggle smoke test, one full run of the notebook | 15–20 minutes (Claude, before the first run) | 2.6 minutes (version 1) and 3.9 minutes (version 2), from setup to the end. Session start-up was not measured | about 0.13–0.26: 4 to 8 times too high | Estimate GPU work from measured throughput × the work, and list fixed costs (installs, model downloads) separately. Give a range only when the inputs are uncertain |
| 22 Dec | Training time per 1,000 examples (table in `2026-12-22-kaggle-t4x2-smoke.md`) | 0.8–6.4 minutes depending on model, GPUs and vocalization (Claude, from measured throughput) | not run yet | — | Compare at the first training run |
| 23 Dec | The principles pass (05:41 onwards) | No estimate was written before starting | About 55 minutes, 05:41 to 06:36, including one failed CI run and its fix | — | A miss. Estimates start being recorded with this file |
| 23 Dec | Kaggle run of notebook version 3 | About 4 minutes (Claude, 06:36) | 3.1 minutes of compute (185 s) | 0.77 | Close. Estimates from measured throughput work |
| 23 Dec | Remaining work after 06:25: the review, the notebook tests in the pinned environment, commits, merge, push and checking GitHub | 25 minutes (Claude, written at 06:25) | 11 minutes, to the green CI run at 06:36. This included an unplanned CI failure and its fix (P-0019) | 0.44 | Claude's estimates of its own work run 2 to 3 times high. Estimate from the number of steps, and hold time back only for named risks |

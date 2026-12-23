# Estimates and actuals

Every estimate is written down before the work, and the actual goes next to it afterwards. The point is calibration, not blame: a ratio far from 1 means the next estimate should be made differently. Times are Qatar time.

| Date | What | Estimate (by whom, when) | Actual | Actual ÷ estimate | Lesson |
| --- | --- | --- | --- | --- | --- |
| 22 Dec | Kaggle smoke test, one full run of the notebook | 15–20 minutes (Claude, before the first run) | 2.6 minutes (version 1) and 3.9 minutes (version 2), from setup to the end. Session start-up was not measured | about 0.13–0.26: 4 to 8 times too high | Estimate GPU work from measured throughput × the work, and list fixed costs (installs, model downloads) separately. Give a range only when the inputs are uncertain |
| 22 Dec | Training time per 1,000 examples (table in `2026-12-22-kaggle-t4x2-smoke.md`) | 0.8–6.4 minutes depending on model, GPUs and vocalization (Claude, from measured throughput) | not run yet | — | Compare at the first training run |
| 23 Dec | The principles pass (05:41 onwards) | No estimate was written before starting | — | — | A miss. Estimates start being recorded with this file |
| 23 Dec | Remaining work after 06:25: the review, the notebook tests in the pinned environment, commits, merge, push and checking GitHub | 25 minutes (Claude, written at 06:25) | pending | — | — |

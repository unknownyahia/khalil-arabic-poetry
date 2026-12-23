# Fanar-2-Diwan trials, second round, re-assessed (23 December 2026, D-0041, D-0042)

**Re-assessed after the fixes of 23 December evening (P-0045 to P-0056).** The poems are the second round's, unchanged (`2026-12-23-fanar-trials-2.md`); only the checker is new. The four-try run's choice among attempts was made by the checker before the fixes, so its row shows how the bayts it kept are judged now, not what the fixed chooser would keep.

The eight readiness requests, four draws each (32 poems, 96 bayts), with the final run's seeds, on this workspace's two CPU cores (`tools/measurements/fanar_trials.py`). Every bayt is assessed as the studio checks it: `verifier.verify` under `configs/verification/personal-two-meter.yaml`, with CATT's reading (D-0040), by `tools/measurements/assess_fanar.py --profile=... --catt`. "Wrong-meter passes" checks each bayt against the meter it was not asked for. Counts from `2026-12-23-fanar-trials-2-after-fixes.json`, written by `tools/measurements/fanar_trials2_report.py`.

- **final**: D-0038's settings (temperature 1.0); it wrote the same poems as the final run, 32 of 32
- **final-t0.7**: temperature 0.7
- **final-t0.55**: temperature 0.55
- **final-t0.55-tries4**: bayt_tries 4, temperature 0.55; 323 attempts for 96 bayts, 27 stopped early on a bayt that passed both checks in the poem's family

| Run | Bayts | Meter pass | fail | uncertain | Rawī pass | fail | uncertain | Wrong-meter passes | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| final | 96 | 19 | 45 | 32 | 36 | 51 | 9 | 0 of 96 | 677.1 |
| final-t0.7 | 96 | 22 | 41 | 33 | 42 | 51 | 3 | 0 of 96 | 748.8 |
| final-t0.55 | 96 | 22 | 42 | 32 | 52 | 41 | 3 | 0 of 96 | 732.6 |
| final-t0.55-tries4 | 96 | 45 | 14 | 37 | 66 | 25 | 5 | 0 of 96 | 2600.2 |

| Run | Words | Distinct | Reused within a poem | Bayts ending on a word already used as an ending |
| --- | ---: | ---: | ---: | ---: |
| final | 945 | 722 | 54 | 4 |
| final-t0.7 | 1065 | 621 | 108 | 6 |
| final-t0.55 | 1064 | 586 | 148 | 3 |
| final-t0.55-tries4 | 1075 | 565 | 187 | 8 |

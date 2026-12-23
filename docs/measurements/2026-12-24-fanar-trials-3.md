# Fanar-2-Diwan trials, third round (24 December 2026, D-0043, D-0044)

The eight readiness requests, four draws each (32 poems, 96 bayts), with the final run's seeds, on this workspace's two CPU cores (`tools/measurements/fanar_trials.py`). Every bayt is assessed as the studio checks it: `verifier.verify` under `configs/verification/personal-two-meter.yaml`, with CATT's reading (D-0040), by `tools/measurements/assess_fanar.py --profile=... --catt`. "Wrong-meter passes" checks each bayt against the meter it was not asked for. Counts from `2026-12-24-fanar-trials-3.json`, written by `tools/measurements/fanar_trials2_report.py`.

- **final**: D-0038's settings (temperature 1.0); it wrote the same poems as the final run, 32 of 32
- **final-t0.7**: temperature 0.7
- **final-t0.55**: temperature 0.55
- **final-t0.55-prime**: temperature 0.55; a real first bayt as a hidden prime in 28 of 32 poems
- **final-t0.55-tries4 (round 2, chooser before the fixes)**: bayt_tries 4, temperature 0.55; 323 attempts for 96 bayts, 27 stopped early on a bayt that passed both checks in the poem's family
- **final-t0.55-tries4**: bayt_tries 4, temperature 0.55; 303 attempts for 96 bayts, 38 stopped early on a bayt that passed both checks in the poem's family
- **final-t0.55-prime-tries4**: bayt_tries 4, temperature 0.55; a real first bayt as a hidden prime in 28 of 32 poems; 219 attempts for 96 bayts, 65 stopped early on a bayt that passed both checks in the poem's family
- **final-t0.55-prime-tries4, new rhyme words preferred**: bayt_tries 4, temperature 0.55; a real first bayt as a hidden prime in 28 of 32 poems; 239 attempts for 96 bayts, 60 stopped early on a bayt that passed both checks in the poem's family

| Run | Bayts | Meter pass | fail | uncertain | Rawī pass | fail | uncertain | Wrong-meter passes | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| final | 96 | 18 | 46 | 32 | 36 | 51 | 9 | 0 of 96 | 677.1 |
| final-t0.7 | 96 | 22 | 46 | 28 | 42 | 51 | 3 | 0 of 96 | 748.8 |
| final-t0.55 | 96 | 23 | 46 | 27 | 52 | 41 | 3 | 0 of 96 | 732.6 |
| final-t0.55-prime | 96 | 51 | 31 | 14 | 75 | 14 | 7 | 0 of 96 | 416.2 |
| final-t0.55-tries4 (round 2, chooser before the fixes) | 96 | 46 | 15 | 35 | 66 | 25 | 5 | 0 of 96 | 2600.2 |
| final-t0.55-tries4 | 96 | 57 | 9 | 30 | 62 | 27 | 7 | 0 of 96 | 2213.5 |
| final-t0.55-prime-tries4 | 96 | 85 | 3 | 8 | 78 | 14 | 4 | 0 of 96 | 1033.6 |
| final-t0.55-prime-tries4, new rhyme words preferred | 96 | 87 | 2 | 7 | 77 | 14 | 5 | 0 of 96 | 1123.8 |

| Run | Words | Distinct | Reused within a poem | Bayts ending on a word already used as an ending |
| --- | ---: | ---: | ---: | ---: |
| final | 945 | 722 | 54 | 4 |
| final-t0.7 | 1065 | 621 | 108 | 6 |
| final-t0.55 | 1064 | 586 | 148 | 3 |
| final-t0.55-prime | 1118 | 546 | 216 | 10 |
| final-t0.55-tries4 (round 2, chooser before the fixes) | 1075 | 565 | 187 | 8 |
| final-t0.55-tries4 | 1081 | 571 | 176 | 5 |
| final-t0.55-prime-tries4 | 1095 | 570 | 159 | 9 |
| final-t0.55-prime-tries4, new rhyme words preferred | 1095 | 568 | 158 | 7 |

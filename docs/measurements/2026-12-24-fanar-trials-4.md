# Fanar-2-Diwan trials, fourth round (24 December 2026, P-0060): the studio's own primes and its copy check

The eight readiness requests, four draws each (32 poems, 96 bayts), with the final run's seeds, on this workspace's two CPU cores (`tools/measurements/fanar_trials.py`). Every bayt is assessed as the studio checks it: `verifier.verify` under `configs/verification/personal-two-meter.yaml`, with CATT's reading (D-0040), by `tools/measurements/assess_fanar.py --profile=... --catt`. "Wrong-meter passes" checks each bayt against the meter it was not asked for. Counts from `2026-12-24-fanar-trials-4.json`, written by `tools/measurements/fanar_trials2_report.py`.

- **D-0044's run, one bayt per request from choose_primes.py**: bayt_tries 4, temperature 0.55; a real first bayt as a hidden prime in 28 of 32 poems; 239 attempts for 96 bayts, 60 stopped early on a bayt that passed both checks in the poem's family
- **the studio's primes, picked from its bank by each draw's seed**: bayt_tries 4, temperature 0.55; a real first bayt as a hidden prime in 32 of 32 poems; 222 attempts for 96 bayts, 69 stopped early on a bayt that passed both checks in the poem's family
- **the same, with the copy check in the chooser (P-0060)**: bayt_tries 4, temperature 0.55; a real first bayt as a hidden prime in 32 of 32 poems; 225 attempts for 96 bayts, 67 stopped early on a bayt that passed both checks in the poem's family
- **the studio as committed at 1918362, its bank built by the committed tool (179 first bayts)**: bayt_tries 4, temperature 0.55; a real first bayt as a hidden prime in 32 of 32 poems; 231 attempts for 96 bayts, 64 stopped early on a bayt that passed both checks in the poem's family
- **the same with RW10, a written long ī or ū read as the waṣl (P-0064)**: bayt_tries 4, temperature 0.55; a real first bayt as a hidden prime in 32 of 32 poems; 221 attempts for 96 bayts, 68 stopped early on a bayt that passed both checks in the poem's family

| Run | Bayts | Meter pass | fail | uncertain | Rawī pass | fail | uncertain | Wrong-meter passes | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| D-0044's run, one bayt per request from choose_primes.py | 96 | 87 | 2 | 7 | 77 | 14 | 5 | 0 of 96 | 1123.8 |
| the studio's primes, picked from its bank by each draw's seed | 96 | 93 | 1 | 2 | 86 | 5 | 5 | 0 of 96 | 992.4 |
| the same, with the copy check in the chooser (P-0060) | 96 | 92 | 1 | 3 | 86 | 5 | 5 | 0 of 96 | 972.0 |
| the studio as committed at 1918362, its bank built by the committed tool (179 first bayts) | 96 | 92 | 1 | 3 | 86 | 6 | 4 | 0 of 96 | 1005.3 |
| the same with RW10, a written long ī or ū read as the waṣl (P-0064) | 96 | 92 | 1 | 3 | 90 | 2 | 4 | 0 of 96 | 997.8 |

| Run | Halves repeating a Wikisource half exactly | within two letters | Halves |
| --- | ---: | ---: | ---: |
| D-0044's run, one bayt per request from choose_primes.py | 0 | 0 | 192 |
| the studio's primes, picked from its bank by each draw's seed | 1 | 0 | 192 |
| the same, with the copy check in the chooser (P-0060) | 0 | 0 | 192 |
| the studio as committed at 1918362, its bank built by the committed tool (179 first bayts) | 0 | 0 | 192 |
| the same with RW10, a written long ī or ū read as the waṣl (P-0064) | 0 | 0 | 192 |

| Run | Words | Distinct | Reused within a poem | Bayts ending on a word already used as an ending |
| --- | ---: | ---: | ---: | ---: |
| D-0044's run, one bayt per request from choose_primes.py | 1095 | 568 | 158 | 7 |
| the studio's primes, picked from its bank by each draw's seed | 1101 | 566 | 154 | 2 |
| the same, with the copy check in the chooser (P-0060) | 1099 | 565 | 159 | 2 |
| the studio as committed at 1918362, its bank built by the committed tool (179 first bayts) | 1105 | 536 | 182 | 2 |
| the same with RW10, a written long ī or ū read as the waṣl (P-0064) | 1108 | 539 | 174 | 1 |

The first three runs used the bank built before P-0062 (178 first bayts); the last two use the bank the committed tool builds, with one more ṭawīl bayt on د, so only request 03's primes and poems differ between the third and fourth runs. In the fifth, RW10 (P-0064) changed the rawī verdicts the chooser weighs, and four poems differ from the fourth run's. The draws of one request differ in seed by multiples of 1,000, and the studio picks `entries[seed % n]`, so when a meter and rawī has a number of entries that divides 1,000 (8 for kāmil on م, 2 for kāmil on س, 25 for ṭawīl on د in the last two runs) all four draws start from the same bayt. The studio's own seeds are random, so this limits the trials' variety, not the studio's.

Each run is assessed with the checker of its time: the first four without RW10. `2026-12-24-fanar-trials-4-rw10.md` checks all five again with RW10.

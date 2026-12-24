# The verifier on real verse before and after P-0071's four fixes (24 December 2026)

P-0071 fixed four faults in how the verifier writes marked verse: the article's lām before its proclitic when the
alif is unwritten (لِلْحَقِّ), the waṣl rules PW05 and PW13 applied after a proclitic (بِهِ وَالْفَجْرُ), an alif maqṣūra
after tanwīn counted as a letter (صَدًى), and a mark given to the article's silent lām after لِ (لِلسَّنَابِلِ). This
measures the verifier before them (commit 1e0dbfd) and after, on the Wikisource poems of
`docs/measurements/2026-12-23-wikisource-verifier.md`, with that report's labels, by
`tools/measurements/verify_wikisource.py --catt` and `wikisource_report.py`; the reports below hold counts and page
ids only. "bare, camel+catt" is the studio's kind of input: Fanar's bayts as it writes them.

Poems labelled ṭawīl 111, kāmil 31, neither 176, unclear 133; odd bayts measured: ṭawīl 1195, kāmil 401, neither 2158. Every version was measured on the same poems with the same labels.

| Version | Readings | ṭawīl poems on ṭawīl (pass / uncertain / fail) | kāmil poems on kāmil | ṭawīl poems passing kāmil | kāmil poems passing ṭawīl | 'neither' poems passing ṭawīl | 'neither' poems passing kāmil |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| before P-0071 (1e0dbfd) | marked, camel | 691 / 198 / 306 | 250 / 71 / 80 | 0 | 0 | 30 | 1 |
| before P-0071 (1e0dbfd) | marked, camel+catt | 788 / 151 / 256 | 287 / 44 / 70 | 0 | 0 | 39 | 1 |
| before P-0071 (1e0dbfd) | bare, camel | 351 / 582 / 262 | 120 / 184 / 97 | 1 | 0 | 17 | 2 |
| before P-0071 (1e0dbfd) | bare, camel+catt | 772 / 278 / 145 | 275 / 76 / 50 | 2 | 0 | 40 | 3 |
| after P-0071 | marked, camel | 795 / 181 / 219 | 257 / 71 / 73 | 0 | 0 | 33 | 1 |
| after P-0071 | marked, camel+catt | 915 / 118 / 162 | 297 / 42 / 62 | 0 | 0 | 42 | 1 |
| after P-0071 | bare, camel | 382 / 577 / 236 | 124 / 184 / 93 | 1 | 0 | 17 | 2 |
| after P-0071 | bare, camel+catt | 855 / 238 / 102 | 284 / 74 / 43 | 2 | 0 | 41 | 3 |

- **Every ṭawīl and kāmil measure rises, and no ṭawīl or kāmil poem's bayt starts passing in the other meter.** The
  fails turn into passes; the uncertain ones, which are words the readings cannot settle, change less.
- **The passes in 'neither' poems** rise by 0 to 3 per reading: 7 entries, 3 bayts, on two pages, 65842 and 65912,
  both by al-Farazdaq. The 23 December labels came from the verifier as it was, which missed most of their bayts;
  one bayt of each scanned by hand is ṭawīl, and the fixed verifier passes 2 of the first poem's 4 bayts and 4 of the
  second's 8 as ṭawīl, none as kāmil. The hand scan is Claude's, not a prosodist's.
- Time: the slowest shard took 620.1 seconds, two shards at once on this workspace's two CPU cores.

# The verifier on real verse from 16 poets (Wikisource, 23 December 2026)

The checker had been measured on one poet, Shawqi. This is the first measurement on many: the 1,050 Wikisource pages
fetched to Yahia's Mac on 23 December (classical poems, public domain, marked as Wikisource's editors marked them),
parsed by `tools/corpus/wikisource_bayts.py` into 24,210 bayts in 1,005 poems. The measured set is every poem with at
least four bayts and marks on at least 30% of its letters: 451 poems by 16 poets. The text stays out of Git; the reports below
hold counts and page ids only.

**Method** (`tools/measurements/verify_wikisource.py`). No page says its meter, so the checker labels each poem
from its even bayts (the 1st, 3rd, ...) as marked, under D-0036's rule with CAMeL Tools alone: ṭawīl when at least
half pass ṭawīl and at most 5% pass kāmil, kāmil the other way round, neither when at most 5% pass either, otherwise
unclear. Every count below is taken on the odd bayts, which the labelling did not see, in four ways: as marked and
with every mark removed, each with CAMeL Tools alone and with CATT's reading beside it (D-0040). Bare text with CATT
is how the studio reads Fanar's output. Only a poem's first bayt may have taṣrīʿ (P-0056), and no odd bayt is a
first bayt.

## Tonight's fixes, on the same poems

Both versions use the labels of one run (`--labels`), so they are measured on the same 1,195 odd bayts of ṭawīl poems
and 401 of kāmil poems. The last commit was run through the fixed measurement tool, its meter check given the
`starts_poem` argument by a shim, so its numbers are not inflated by P-0056. Report:
`2026-12-23-wikisource-verifier.json`.

| Version | Readings | ṭawīl poems on ṭawīl (pass / uncertain / fail) | kāmil poems on kāmil | ṭawīl poems passing kāmil | kāmil poems passing ṭawīl | 'neither' poems passing ṭawīl | 'neither' poems passing kāmil |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| last commit (71f96e9) | marked, camel | 502 / 236 / 457 | 174 / 83 / 144 | 0 | 0 | 23 | 0 |
| last commit (71f96e9) | marked, camel+catt | 581 / 199 / 415 | 196 / 66 / 139 | 1 | 0 | 30 | 0 |
| last commit (71f96e9) | bare, camel | 219 / 624 / 352 | 91 / 190 / 120 | 1 | 0 | 11 | 1 |
| last commit (71f96e9) | bare, camel+catt | 517 / 414 / 264 | 203 / 105 / 93 | 3 | 0 | 34 | 1 |
| this commit | marked, camel | 673 / 215 / 307 | 244 / 73 / 84 | 0 | 0 | 29 | 1 |
| this commit | marked, camel+catt | 767 / 166 / 262 | 280 / 47 / 74 | 0 | 0 | 38 | 1 |
| this commit | bare, camel | 337 / 599 / 259 | 121 / 184 / 96 | 1 | 0 | 17 | 2 |
| this commit | bare, camel+catt | 748 / 297 / 150 | 273 / 77 / 51 | 2 | 0 | 42 | 3 |

- **Bare text with CATT** (the studio's readings): ṭawīl bayts passing ṭawīl 517 → 748 of 1,195 (43.3% → 62.6%); kāmil bayts passing kāmil 203 → 273 of 401 (50.6% → 68.1%).
- **As marked, with CATT**: ṭawīl 581 → 767; kāmil 196 → 280.
- **Passes in the wrong meter did not rise**: ṭawīl bayts passing kāmil, bare with CATT, 3 → 2; kāmil bayts passing ṭawīl 0 → 0.

The fixes are P-0045 to P-0056 (`docs/problems/PROBLEMS.md`). The largest came from words the writer misread in every
poem: «كَانَ»، «لَا»، «الَّذِي»، «لَكِنَّهُ»، «بن», and a doubled wāw or yāʾ. Each was found by reading failing
bayts, or by counting a word in the bayts, not guessed.

## With labels from this commit

Relabelled by this commit's checker, 124 poems are ṭawīl (1,357 odd bayts), 32 kāmil
(413), 172 neither and 123 unclear. Report: `2026-12-23-wikisource-verifier-own-labels.json`.

| Version | Readings | ṭawīl poems on ṭawīl (pass / uncertain / fail) | kāmil poems on kāmil | ṭawīl poems passing kāmil | kāmil poems passing ṭawīl | 'neither' poems passing ṭawīl | 'neither' poems passing kāmil |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| this commit, its own labels | marked, camel | 760 / 255 / 342 | 250 / 74 / 89 | 0 | 0 | 22 | 1 |
| this commit, its own labels | marked, camel+catt | 864 / 201 / 292 | 286 / 48 / 79 | 0 | 0 | 25 | 1 |
| this commit, its own labels | bare, camel | 373 / 687 / 297 | 126 / 190 / 97 | 1 | 0 | 14 | 2 |
| this commit, its own labels | bare, camel+catt | 825 / 356 / 176 | 282 / 79 / 52 | 2 | 0 | 29 | 3 |

Bare with CATT, 825 of 1,357 ṭawīl bayts pass (60.8%) and 282 of 413 kāmil bayts (68.3%).

**The passes in poems labelled neither.** Bare with CATT, 29 bayts of poems labelled neither passed ṭawīl.
Claude read each such poem's first bayts by hand (`2026-12-23-wikisource-hand-meters.json`; not a prosodist's
reading): 27 of the passes are in ṭawīl poems the labelling missed, mostly short poems whose few even bayts
all failed, and 2 are in poems of other meters (1 rajaz, 1 wāfir). Of the 3 kāmil passes there, 1 is in a rajaz poem and 2 in a poem that is rajaz or kāmil:
a rajaz bayt is also a kāmil bayt whose every foot is muḍmar, so these are not mistakes of the reading.

## Shawqi's poems, measured again

The same checker on Shawqi's five local poems with every mark removed (`tools/measurements/try_diacritizer.py`,
report `2026-12-23-shawqi-bare-after-fixes.json`), the package's path with CATT: of the 260 bayts of his ṭawīl
poem, 193 pass, 32 fail and 35 are left uncertain (earlier the same evening 151, 60 and 49, measured with
P-0056's mistake). Passes in the wrong meter: 1 of 1,154 checks, as before, but a different bayt: Ahmed 04, bayt 19, a wāfir bayt read with words no reader would choose («تَكَّ» for «تَكُ», «أُشَهَّى»).

## What these numbers do and do not show

- **Recall is measured on poems the checker already recognizes.** A ṭawīl poem it mostly fails is labelled neither or
  unclear and left out, so the true recall on all ṭawīl poems is lower than these figures. The hand reading above
  shows such poems exist.
- **A pass is strong evidence; a fail is weak.** Bare with CATT, 2 of the 1,770 ṭawīl and kāmil bayts passed
  the other meter, and 2 of the 2,139 bayts of poems labelled neither passed ṭawīl in a poem of another meter. Yet
  532 of the 1,357 ṭawīl bayts (39.2%) still fail or are left uncertain.
- The marks are Wikisource's editors', with their typing habits («لاَ» with the fatha after the alif, a lone «و»
  set apart, «ی» for «ي»); the parser counts what it changes (`tools/corpus/wikisource_bayts.py`).
- Time: the slowest of the two shards of this run took 790.4 seconds on this workspace's two CPU cores.

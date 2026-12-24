# D-0054: The verifier knows every classical meter and names the one a bayt is in; the study's two stay as they are

- Status: accepted
- Date: 24 December 2026
- Decided by: Claude, with Yahia's permission to choose
- Recorded: 24 December 2026, after the code; the estimate for it, written at 15:47, came before

## Context

The platform carries the name of the man who described the meters, and it knew two of them: ṭawīl and kāmil, the study's
scope. A person who opened the studio with a bayt of al-Mutanabbī in basīṭ had nothing to do with it. There was also no way
to see how well the verifier reads verse beyond those two meters.

## Options

1. Keep the two meters.
2. Take another project's meter engine: pyarud (MIT) holds all sixteen meters.
3. Train or take a neural classifier: the authors of MetRec report 94.32% of meters right on their test set, and Yousef and
   others 96.38% over sixteen meters.
4. Write the other fourteen meters as rules beside the study's two, and try the verifier's own readings of a bayt against all
   of them at once.

## Decision

Option 4.

- **The rules** are in `rules/meters.more.yaml`: 21 entries, the other fourteen meters and their usual short forms, which have
  names of their own. `meter.load()` still gives the study's two; `load_all()` gives all 23, and refuses a second file that
  changes anything in the first. Every table was compared with pyarud's: none of ours allows a foot or an ending that
  theirs does not, and each thing left out is named in `tests/verification/test_more_meters.py`. They are variations the
  handbooks call rare or ugly, and each would let more wrong readings scan.
- **Naming the meter** (`verification/identify.py`): each half is read once, and for every line that some meter allows the
  plainest reading of it is found, by CATT's surprise at its marks, word by word, so nothing is cut for want of room. The
  bayt's meter is the one whose reading is the plainest. A word may cross from one half into the other (tadwīr); the first
  bayt of a poem may end its first half as its second; several bayts are named together. A kāmil with no mutafāʿilun in it is
  given to rajaz, as tradition has it, unless another bayt of the poem says otherwise.
- **A bayt that fits none** is told which meter it is nearest to, and at which word it breaks where that is one word in a half.
- **Printed verse is read as readers read it** (`configs/verification/any-meter.yaml`): a word marked in part by the habit of
  marked editions (P-0086), rhymes and pronouns with the licences poets take (P-0084), and more than one reading of a word
  (P-0088). Poems written here are still held to `personal-two-meter.yaml`, which allows none of that.
- **In the studio**: «زِن شعرًا» weighs up to twenty bayts that a person pastes, in lines or in one piece. Marked verse needs
  nothing installed. Bare verse needs CATT's diacritizer: it is there wherever Fanar writes, and `--read-bare` brings it to
  the studio with Claude or with the saved poems (72 MB, once).
- **Measured** on the test verse of MetRec, whose pages name the meter. It states no licence, so only counts are kept, as
  `docs/PRIOR_ART.md` has said since the 23rd. Until now it was to be used for the study's two meters alone; this is for the
  personal project (D-0034), and it is no evidence for the study.
- **On the public page** (D-0053): one famous line in each of the sixteen meters, named and cut by the verifier when the page
  is built. The build stops where it names another.

- **A second round** (the same evening): reading where the bayts that still fit no meter break showed five more habits of verse and of
  typing (P-0089 to P-0093). Among them: a noun such as «الِانْتِظَار», which poets say with its hamza or without it, and a bayt that its
  page divides one word off. On 2,100 bayts that nobody had looked at, 1,840 are named as their page names them, where the verifier
  of the afternoon named 1,826 (`docs/measurements/2026-12-24-all-meters-2.md`).

## Why

- A rule names the meter and shows why: the reading, the feet, and the letters heard in each. A classifier gives a name.
- It says nothing where nothing scans, and points at the word. On published pages that word is often a misprint.
- Reading labelled verse in fourteen meters found nine mistakes that no test on two meters had shown (P-0080 to P-0088). Six
  of them are in any text that people type and mark, ṭawīl and kāmil included
  (`docs/measurements/2026-12-24-verifier-typed-text.md`).

## Why not

- Option 2: pyarud reads only what is fully marked, and always names the likeliest meter. Its tables are the cross-check
  D-0021 meant them to be.
- Option 3: trained on pages like these, a classifier learns their labels, mistakes included (the report counts some), and
  cannot say where a bayt breaks. It names more bayts, and that is the price paid here.
- Claude writing in the new meters: that needs a paid trial and a reader, so it waits.

## Revisit when

- Someone who knows ʿarūḍ reads the tables: no prosodist has.
- Claude is asked for poems in another meter: `METERS` in the studio, the request and the trials then grow with it.
- Verse that scans to a reader is told it does not, in a way that is not on the report's list of known gaps.

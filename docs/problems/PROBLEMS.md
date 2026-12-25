# Problem log

Every mistake that produced, or could have produced, a wrong result, a wrong decision or lost time goes here, whoever made it. That includes Claude's mistakes. A typo that changes nothing is fixed without an entry.

Each entry runs the loop to the end:

1. **Identify.** What happened, with the evidence. Don't tolerate it, even if it looks small.
2. **Diagnose.** The root cause: why it happened, not just what broke.
3. **Design.** The plan that removes the cause, and the alternatives.
4. **Push through.** What was done, and the result that shows it worked.
5. **Never again.** The guard that makes the same mistake fail loudly next time. A guard needs a negative test that replays the original mistake, not a convenient variant of it (P-0016).

Status:
- `open`: not fixed yet.
- `fixed`: the guard is a written rule or checklist that a person or agent follows.
- `guarded`: an automatic check in `tools/check.py` fails if the mistake comes back.
- `accepted`: a known limit that was kept on purpose, with the reason.

`python tools/check.py` refuses an entry without all five steps. For a fixed or guarded entry, it also refuses any guard that does not exist or does not mention the entry's ID. Entries are never deleted. A wrong entry gets a dated correction inside it.

| ID | Problem | Status | Found by |
| --- | --- | --- | --- |
| P-0001 | A digest in the design package was typed by hand, not computed | guarded | Claude, own validation |
| P-0002 | The design documents disagreed with each other | guarded | Claude's validator |
| P-0003 | A claim about tadwīr in the Shawqi files was not counted in the files | fixed | not recorded |
| P-0004 | The improved design kept a stale stop-policy name | guarded | not recorded |
| P-0005 | Figure defects were found after delivery, not before | fixed | not recorded |
| P-0006 | Metadata added in transfer broke the figure's icon loader | guarded | the figure build |
| P-0007 | `git clone` failed on the shared laptop | fixed | Yahia (clone output) |
| P-0008 | The notebook failed on Kaggle: old `torchao` versus PEFT | guarded | Yahia (Kaggle traceback) |
| P-0009 | A failed cell went unseen, and Claude misdiagnosed it | guarded | Yahia |
| P-0010 | DDP ran out of memory: no headroom in the microbatch choice | guarded | the notebook's report |
| P-0011 | The generation cap of 256 tokens was below the measured need | guarded | the notebook's token probe |
| P-0012 | "Does not fit" was concluded before microbatch 1 was tried | guarded | Claude (v2 design; recurrence on 23 Dec) |
| P-0013 | The GPU resume test could not detect a broken restore | guarded | Claude (negative control) |
| P-0014 | The checks lived outside the repository | guarded | Claude (23 Dec review) |
| P-0015 | Decisions, alternatives and early history were not recorded | guarded | Claude (23 Dec, prompted by Yahia's principles) |
| P-0016 | The first P-0004 guard missed the real mistake, and its test was built to pass | guarded | Claude (replaying P-0004) |
| P-0017 | The P-0008 replay environment lost its own trigger | guarded | Claude (writing this log) |
| P-0018 | The notebook build was not deterministic, so its check could never pass | guarded | `tools/check.py`, on its first full run |
| P-0019 | The checks only worked in Claude's Linux workspace, not on Windows or a fresh machine | guarded | CI's first run |
| P-0020 | Claude asked for a Kaggle run without handing over the notebook, and the wrong file was imported | guarded | Yahia (Kaggle import error) |
| P-0021 | The DDP benchmark could hang at exit and block the notebook for up to 30 minutes | guarded | Claude (a local test that never finished) |
| P-0022 | The CLI spec gave `--role` two meanings | guarded | building the CLI (slice 1) |
| P-0023 | Integer fields accepted `2.0`: untyped integer enums, and a validator that lost its strictness behind `$ref` | guarded | slice 1's schema tests |
| P-0024 | Times were typed into the records instead of read from the clock, twice in minutes | guarded | Claude (reading the clock before committing) |
| P-0025 | The Shawqi adapter derived every poem ID from `shawqi-local`, whatever the source | guarded | slice 2's end-to-end CLI test |
| P-0026 | 04 §3 and 08 §2 gave a digest mismatch in `data prepare` different exit codes | guarded | Claude (reading 08 §2 while wiring the command) |
| P-0027 | A half trimmed at both ends got one repair row whose spans covered the whole half | guarded | slice 2's prepare test |
| P-0028 | Two fixtures said their values were computed, but the scansion segments and rawī answers were typed by hand, and two rule lists broke their own convention | guarded | building the prosodic writer (slice 3) |
| P-0029 | The verifier was designed and tested only on full, hand-written readings; the real provider's readings leave positions unmarked | guarded | the first run with CAMeL Tools (slice 3b) |
| P-0030 | The `.gitignore` rule `models/` also hid `configs/models/`, so the model configs would never have been committed | guarded | Claude, checking `git status` after a restart |
| P-0031 | The survey notebook embedded a DEFLATE zip, whose bytes depend on the zlib build, so CI's builds differed from the committed notebook | guarded | CI (`check:notebook-build` on all three jobs) |
| P-0032 | The selectors read scores that the assessment step did not always write, and crashed on the gap instead of completing the row as `selector_input_failure` | guarded | slice 4e's `verify` and `select` test, 23 Dec |
| P-0033 | Command tests wrote their runs into the working copy's `store/`, because the CPU test profile named it as the store root | guarded | Claude, listing `store/` while writing the review commands, 23 Dec |
| P-0034 | The ranker test emulated the Hugging Face cache offline, which huggingface_hub 2.8.0 here accepts and Kaggle's 1.33.0 refuses; it was pushed without running in the pinned environment | guarded | CI's notebook job for `3473f51`, 23 Dec |
| P-0035 | A commit went through with `check:problem-log` failing, because the command piped the checks' output into `grep` and `tail`, whose exit status hid the failure | guarded | Claude, reading the output after the commit, 23 Dec |
| P-0036 | 08 §2 had `evaluate qualify` refuse a protocol that is not `qualification_frozen` while giving it no protocol option, and left `verify`'s `--fixture` out of the options; nothing compared the table with the CLI | guarded | Claude, implementing `evaluate qualify`, 23 Dec |
| P-0037 | The training code imported PEFT with Kaggle's torchao 0.10.0 installed, which PEFT 0.21.2 refuses; the local copy of CI's environment had lost torchao to an earlier notebook test, so the run before pushing passed | guarded | CI's notebook job for `4863e22`, 23 Dec |
| P-0038 | Stopping a run by a process pattern matched the shell that ran the stop command | guarded | Claude (the stop command's exit status 143) |
| P-0039 | The tag-order probe read kinds only from the example line's own tags, so it could not find an order | guarded | Claude (the first CPU run's report) |
| P-0040 | Told Yahia the verifier's fails were reliable, from four hand-checked bayts, against a recorded count that says otherwise | guarded | Claude (Yahia's friend's marks, H-006) |
| P-0041 | Blamed a wrong-meter pass on one suspicious reading without looking at the reading that passed | guarded | Claude, rerunning a measurement |
| P-0042 | Reported a half the friend quoted as a half he had corrected | guarded | Claude, reading the whole poem |
| P-0043 | A notebook builder wrote a notebook over an experiment config | guarded | Claude, `git status` before a commit |
| P-0044 | Quoted a UTC time as Qatar time in a history line | guarded | Claude, rereading before a commit |
| P-0045 | Two sākins left together before hamzat al-waṣl, so such halves could never scan | guarded | Claude, measuring real verse |
| P-0046 | The plural wāw after fatha read as a consonant before ā | guarded | Claude, checking PW13 |
| P-0047 | Words like «كَانَ» and «لَا» read as a proclitic plus hamzat al-waṣl, dropping their ā | guarded | Claude, tracing verdict changes |
| P-0048 | «لاَ» typed with its fatha on the alif read as لْاَ | guarded | Claude, tracing verdict changes |
| P-0049 | The long ā of «الله» lost after a proclitic and waṣl | guarded | Claude, checking P-0047's fix |
| P-0050 | An alif before a doubled letter not taken for hamzat al-waṣl, so «الَّذِي» never scanned | guarded | Claude, counting words in real verse |
| P-0051 | A doubled wāw or yāʾ taken for a long vowel, so «العَدُوّ» was read without its vowel | guarded | Claude, reading a poem bayt by bayt |
| P-0052 | The mark-led expansion gave sukūn to a word's first letter and to a doubled letter inside it | guarded | Claude, listing readings |
| P-0053 | PW07 missed the unwritten long ā of «لَكِنَّهُ», «إِلَهِي», «هَكَذَا» and others | guarded | Claude, reading failing halves |
| P-0054 | «بن» between two names read «بِن», and a word-initial sukūn written as it stands | guarded | Claude, reading a poem bayt by bayt |
| P-0055 | The mark-led expansion gave a consonant before a long ā a mark other than fatha | guarded | Claude, reading a poem bayt by bayt |
| P-0056 | Every bayt checked alone was taken for the poem's first bayt, so taṣrīʿ was allowed in every bayt | guarded | Claude, asking why wāfir bayts passed ṭawīl |
| P-0057 | A Fanar run started beside two measurement runs on two cores, and wrote nothing in 28 minutes | guarded | Claude, checking a run |
| P-0058 | The stamp tool could not cross midnight | guarded | Claude, filling estimates after midnight |
| P-0059 | CI stopped running on 23 December, and eight hours of pushes went unchecked by it | guarded | Claude, listing CI runs |
| P-0060 | D-0044's trials measured primes the studio does not use, and the studio kept a real ʿajuz as its own | guarded | Claude, comparing the bank with the trials' primes |
| P-0061 | Bare «لئن» was read only as «لَئِنَّ», and bare «أما» never as «أَمَا» | guarded | Claude, reading a failed attempt that scans |
| P-0062 | A ḍamma written on mīm al-jamʿ was read short, never with its ṣila | guarded | Claude, reading the coverage measurement's blamed words |
| P-0063 | A question Yahia had answered was opened again as a new hand-off | fixed | Claude, listing open hand-offs |
| P-0064 | A long ī or ū written at the end of the ʿajuz was taken for the rawī | guarded | Claude, reading the studio's rawī failures |
| P-0065 | P-0063 was committed without its row in the problem index, and the check passed | guarded | Claude, adding the next row |
| P-0066 | On the second page, the checker passed 13 bayts that Yahia's friend calls broken, against 7 he scans | guarded | Claude, comparing page 2's marks |
| P-0067 | The studio showed the first reading that scans, often a strained one, where a plain reading also scans | guarded | Claude, after the friend said the tashkīl is the problem |
| P-0068 | The ask script was silent until its last request, so a run of many minutes looked stopped | guarded | Yahia, asking whether his run was running |
| P-0069 | The ask script told Yahia to install the package into whatever Python ran it, when the environment it needed was in the folder, inactive | guarded | Yahia's run of the rewrite requests |
| P-0070 | Claude's chat steps used «your-key» as the key's placeholder, and the command was run with it as written | guarded | The run: the API refused the key |
| P-0071 | The verifier misreads five constructions in fully marked verse, and fails correct bayts on them | guarded | Claude, reading why rewritten bayts failed |
| P-0072 | A guard broken on purpose, then restored, went on running broken from Python's cache | guarded | The pre-commit hook, refusing a commit |
| P-0073 | An API key reached the chat inside copied terminal output | guarded | Claude, in the pasted output |
| P-0074 | The verifier read «أَنَا» with its final ā everywhere, and failed correct bayts on it | guarded | Claude, on Claude's first unlike poems |
| P-0075 | Three habits of typed verse were misread: «إلاّ», «الّذي» and «امرىء» | guarded | Claude, asking after P-0074 which other words are misread |
| P-0076 | «فيك» was read as fāʾ and «يَكُ», «عمرو» without its tanwīn, and «وكائن» only as a noun | guarded | Claude, searching bare verse for misread words |
| P-0077 | A plural pronoun at the end of a half was always read sākin, and one typed with its mark agreed with no analysis | guarded | Claude, reading the halves no single change frees |
| P-0078 | Words with every mark written were taken for unmarked ones: «وَبِالنُّجُومِ» and «الْمَآذِنُ» | guarded | Claude, reading 160 poems from their marks alone |
| P-0079 | The page waited for its poems in one silent request, which a browser may close before they come | guarded | Claude, reading the studio before its first run on a Mac |
| P-0080 | The verifier read the wāw of every plural verb as a consonant: «قَالُوا» as «قَالُوَا» | guarded | Claude, reading labelled verse that fits no meter |
| P-0081 | A mark typed on the letter beside its own, or under hamzat al-waṣl, made the right reading disagree with the text | guarded | Claude, reading labelled verse that fits no meter |
| P-0082 | A yāʾ or wāw before a long alif was taken for a long vowel, and «الدِيارِ» for a word with all its marks | guarded | Claude, reading labelled verse that fits no meter |
| P-0083 | «وَهُوَ» typed with its vowels could not be said «وَهْوَ» | guarded | Claude, reading labelled verse that fits no meter |
| P-0084 | The verifier knew none of the licences a rhyme takes | guarded | Claude, reading labelled verse that fits no meter |
| P-0085 | Marked text was diacritized as if it were bare, and the reading was then thrown away for contradicting the marks | guarded | Claude, looking at words with no reading |
| P-0086 | What marked editions leave unmarked was looked up in a lexicon that lacks the words | guarded | Claude, reading where labelled bayts break |
| P-0087 | «الى» and «الا», written without their hamza, were taken for words with all their marks | guarded | Claude, reading where labelled bayts break |
| P-0088 | A word the analyzer does not know could be weighed in one way only, and one wrong mark failed its bayt | guarded | Claude, reading where labelled bayts break |
| P-0089 | «الِانْتِظَار», «يَكْرَهُ» and «وَتَاللَّهِ» were written as nobody says them | guarded | Claude, reading where labelled bayts break |
| P-0090 | A mark typed by habit on a pronoun's end decided the meter | guarded | Claude, reading where labelled bayts break |
| P-0091 | A rhyme on a doubled letter, or on «الْحَيَاةِ», was said in a way that no rhyme is | guarded | Claude, reading where labelled bayts break |
| P-0092 | A bayt divided one word off fit no meter, and nothing said why | guarded | Claude, reading where labelled bayts break |
| P-0093 | «قاريء», «وَالَمَنزِلُ» and «تُحدِثُه» had no reading that a reader would give them | guarded | Claude, reading where labelled bayts break |
| P-0094 | The studio asked Ollama for a model by its own name for it, and every test passed | guarded | Claude, on the first real request to another model |
| P-0095 | The copy for the public would have shown what Yahia had typed in a chat | guarded | Claude, reading the records once more before the first push |
| P-0096 | Files that the tools write took each platform's line endings again, and nothing here could see it | guarded | Claude, on the first run on GitHub's Windows machine in two days |
| P-0097 | The studio's $10 limit was one for each model, and three side by side could spend $30 | guarded | Claude, reading the writer to give one poet many models |
| P-0098 | The page offered models that answer hours later, because their list was read only as its documentation shows it | guarded | Claude, reading OpenRouter's real list before the public push |

## P-0001: A digest in the design package was typed by hand, not computed

- Status: guarded
- Found: 21–22 December 2026, before the first commit, by Claude's own validation
- Area: `docs/design`

**Identify.** A SHA-256 value in the design package was typed rather than computed from bytes. It looked like a digest but matched nothing. Which file and value it was is not recorded (P-0015).

**Diagnose.** The value was written into a document by hand while the surrounding values came from code. Nothing required each expected value to be produced by a script, so a plausible-looking value could not be told apart from a real one.

**Design.** Every fixture and expected value comes from a script in `tools/design/`. Changing a fixture means changing the script, regenerating, and recording a new manifest. A check regenerates everything and compares bytes. The alternative, reviewing values by eye, cannot catch a plausible fake.

**Push through.** The value was replaced by a computed one before the first commit. On 23 December the generator scripts moved into the repository. Regeneration matches the committed fixtures byte for byte: 20 of 20 with the corpus, and 18 of 18 without it (the 2 corpus fixtures are skipped).

**Never again.** `check:fixtures-reproduce` regenerates every fixture and fails on any byte difference.

## P-0002: The design documents disagreed with each other

- Status: guarded
- Found: 21 December 2026, by the validator Claude wrote for the design package
- Area: plan, improved design, `docs/design`

**Identify.** The validator found disagreements between documents: schemas against their examples and the specs, broken cross-references, and code printed in 02 against the fixtures. Each one was fixed before the first commit. The individual findings were reported in the conversation but not kept in the repository (P-0015).

**Diagnose.** About 60 files restate the same facts: names, fields, section numbers and values. A change in one place does not reach the others, and a human reader does not notice.

**Design.** Machine checks for every restated fact: the manifest, schema validation of every example, cross-reference and link resolution, and running the printed code against the fixtures. A single source of truth for each fact would be stronger but would mean generating the prose, which is overengineering for a package this size.

**Push through.** The validator and the spec-code harness moved into `tools/design/` on 23 December and run from `tools/check.py`. Today they report no errors, and the harness reports 30 comparisons with 0 failures.

**Never again.** `check:design-manifest`, `check:design-consistency` and `check:spec-code`.

## P-0003: A claim about tadwīr in the Shawqi files was not counted in the files

- Status: fixed
- Found: before the first commit (22 December 2026); the finder was not recorded
- Area: design statements about the corpus

**Identify.** A statement about tadwīr (a word split across the two halves of a bayt) in the Shawqi files was written from general knowledge without being counted in the files. The exact sentence was not kept (P-0015).

**Diagnose.** The corpus was on hand and a count would have taken a minute, but nothing required a claim about data to come from the data.

**Design.** A rule: any claim about a dataset is counted in that dataset first, and the count is written next to the claim with the date. A claim that cannot be counted mechanically says so and names who must check it.

**Push through.** The statement was corrected before the first commit. Counted again on 23 December: the 5 files hold 707 bayts, and none has a source split marker (tatwīl or a hyphen at the edge of a half). Unmarked tadwīr cannot be counted mechanically and needs a reader.

**Never again.** The evidence rule in `CLAUDE.md`.

**Recurrence, 23 December 2026, 08:53.** In `docs/measurements/estimates.md`, the lesson for slice 3 said the estimate was close, while the same row's ratio was 0.43. The lesson was written in the same edit that computed the ratio, before the ratio was read. Corrected in place with a note. Design: write a conclusion about a measurement only after printing the measurement.

## P-0004: The improved design kept a stale stop-policy name

- Status: guarded
- Found: before the first commit (22 December 2026); the finder was not recorded
- Area: `docs/ARABIC_POETRY_IMPROVED_DESIGN.md`

**Identify.** The YAML block in the improved design named a stop policy that the design package had already replaced with `requested_lines_blank_eos_v2`. The stale name appeared as a bare word, without backticks.

**Diagnose.** The package versions names (`_v1`, `_v2`), but nothing checked that every document uses the current version.

**Design.** Any name the package versions must appear everywhere with a version the package defines. Bare words count as well as backticked ones.

**Push through.** The YAML block was fixed. The validator now checks every versioned name across the package, the plan and the improved design (3 versioned names today).

**Never again.** `check:design-consistency` runs the check, and `check:versioned-names-replay` puts the stale name back as a bare word and requires the validator to fail.

## P-0005: Figure defects were found after delivery, not before

- Status: fixed
- Found: 21–22 December 2026, while the architecture figure was being built
- Area: `docs/architecture`

**Identify.** Defects in the architecture figure were found after a version had been shown, not by a check before it was shown. The individual defects were not recorded (P-0015).

**Diagnose.** A figure was considered finished when it rendered. Nobody reviewed the output at print size against a list.

**Design.** A short checklist run on the rendered PNG and PDF at print size before any version is shown. An automatic layout checker for overlaps and clipping is possible, but it would cost more than the figure is worth while there is one figure.

**Push through.** The checklist is in the architecture README. The figure in the first commit was produced after these defects were fixed.

**Never again.** The "Before delivering a figure" checklist in `docs/architecture/README.md`.

## P-0006: Metadata added in transfer broke the figure's icon loader

- Status: guarded
- Found: 22 December 2026, by the figure build
- Area: `docs/architecture/source/diagram.py`

**Identify.** After the source folder was transferred, the 24 Lucide icons carried a `<metadata>` block with content credentials (C2PA). The loader pasted each icon's inner SVG into the figure, so the metadata went with it and broke the output.

**Diagnose.** The loader assumed that the icon files were exactly as published. A transfer step can change a file's bytes without changing what it shows.

**Design.** Make the loader strip metadata, and read files as UTF-8 on every platform. Re-downloading clean icons would only fix it until the next transfer.

**Push through.** `diagram.py` strips the metadata and reads with `encoding="utf-8"`. All 24 icons load into valid SVG.

**Never again.** `check:figure-icons` loads every committed icon through the real loader. The committed icons still carry the metadata, so the check replays the original failure on every run.

## P-0007: `git clone` failed on the shared laptop

- Status: fixed
- Found: 22 December 2026, by Yahia (PowerShell output)
- Area: setup on Windows

**Identify.** `git clone https://github.com/unknownyahia/khalil.git` on the Windows laptop said "Repository not found" for a private repository that exists.

**Diagnose.** Git Credential Manager on the shared laptop offered a stored login for a different GitHub account. That account cannot see the private repository, and GitHub answers "not found" rather than "forbidden".

**Design.** Put the username in the URL, so the credential manager picks Yahia's account. Removing the other stored login would break that account's owner.

**Push through.** `git clone https://unknownyahia@github.com/unknownyahia/khalil.git C:\nlp` worked, and the manifest check printed "all 58 files OK".

**Never again.** `docs/runbooks/new-machine.md`, the README's setup section until 24 December, gives the clone command with the username.

## P-0008: The notebook failed on Kaggle: old `torchao` versus PEFT

- Status: guarded
- Found: 22 December 2026, by Yahia (Kaggle traceback)
- Area: `notebooks/kaggle_t4x2_smoke_test.ipynb`

**Identify.** The first run on Kaggle failed when PEFT built the LoRA layers. The Kaggle image ships `torchao` 0.10.0, and PEFT 0.19–0.21 refuse to work while an older `torchao` is installed. The local tests had passed.

**Diagnose.** The local tests ran with newer packages (PEFT 0.22, no `torchao`) than the target. A test environment that differs from the target tests something else.

**Design.** Remove `torchao` before importing PEFT, because nothing in the notebook uses it, and record the removal in the report. Alternatives are in D-0011. To make local tests meaningful, pin Kaggle's exact versions in a requirements file and run the notebook in that environment.

**Push through.** Version 1 ran on Kaggle with the fix and listed `torchao==0.10.0` under removed packages. The behaviour was reproduced locally: PEFT 0.19–0.21 fail with `torchao` 0.10.0, 0.18 works, 0.22 only warns.

**Never again.** `tools/notebooks/requirements-kaggle-2026-12-22.txt` pins Kaggle's versions. `check:notebook-tests` runs `tools/notebooks/test_kaggle_versions.py`, which shows that the trigger still breaks PEFT and that the notebook removes it and passes (see P-0017).

## P-0009: A failed cell went unseen, and Claude misdiagnosed it

- Status: guarded
- Found: 22 December 2026, by Yahia
- Area: notebook design, and Claude's diagnosis

**Identify.** The P-0008 error stopped "Run All". Yahia saw an idle session and sent the last cell that had output. Claude said the run had probably stopped quietly or been interrupted by the browser, and advised "Save Version", which would have failed on the same error. Yahia then found the traceback himself.

**Diagnose.** Two causes. In the notebook, an exception in one cell stopped all later cells, and no final cell reported what had happened. In Claude's reasoning, a diagnosis was given without the evidence (the error output). It should have asked for the traceback first, or said that the cause was not yet known.

**Design.** Each notebook section runs inside a guard that records its error and continues. Sections that depend on a failed one are skipped with the reason. The last cell always prints every section's status and every error. For Claude, an evidence-first rule: get the error output or logs before naming a cause, and say "not known yet" otherwise.

**Push through.** The notebook builder wraps all ten sections (`guard`, `section`, `require`). A local test injects a failure into the training core. The report records the error, skips the four dependent sections with reasons, and is still written.

**Never again.** `check:notebook-build`, `check:notebook-tests` (`tools/notebooks/test_failure_is_reported.py`), and the evidence rule in `CLAUDE.md`.

## P-0010: DDP ran out of memory: no headroom in the microbatch choice

- Status: guarded
- Found: 22 December 2026, by the version 1 report (DDP check `check`)
- Area: notebook, two-GPU section

**Identify.** Version 1 ran DDP at microbatch 8 and ran out of memory. On one T4, microbatch 8 at 256 tokens peaked at 14.4 GB, 92% of the GPU.

**Diagnose.** The microbatch was the largest that fitted one GPU alone. DDP adds gradient buckets, and the notebook kernel still held 788 MiB on GPU 0. The rule left no headroom for either.

**Design.** Pick the largest microbatch whose single-GPU peak is at most 70% of the GPU, and turn on PyTorch's expandable memory segments. Gradient checkpointing would fit more but costs about a third of the speed. A fixed microbatch would stop adapting to the model.

**Push through.** Version 2 picked microbatch 4 (58% of the GPU), and DDP passed at 3,718 tokens/s, 1.86 times one T4.

**Never again.** `check:rules-replay` feeds version 1's measured rows to the notebook's own `pick_ddp_microbatch` and requires headroom. With the old rule restored, the replay fails.

## P-0011: The generation cap of 256 tokens was below the measured need

- Status: guarded
- Found: 22 December 2026, by the notebook's token probe
- Area: `docs/design/parameters.yaml`

**Identify.** The Qwen3 tokenizer needs 307 tokens for 4 fully vocalized bayts, plus 1 for EOS. The cap per candidate was 256, so every 4-bayt vocalized poem would have been cut off and counted as a format failure.

**Diagnose.** The cap was set before anything was measured with the real tokenizer.

**Design.** Set the cap from the measurement with margin: 384 per slot and 1,536 per request (3,072 at K = 8). A check ties the parameters to the latest measurement.

**Push through.** `parameters.yaml` holds 384 and 1,536, with the old values and the evidence in the notes. `max_train_context` was checked the same way: 512 holds the longest example (381 tokens).

**Never again.** `check:parameters-vs-measurements` fails if a cap drops below the longest measured text.

## P-0012: "Does not fit" was concluded before microbatch 1 was tried

- Status: guarded
- Found: 22 December 2026, by Claude while designing version 2; a near-recurrence was found on 23 December
- Area: notebook speed sweep, compute decisions

**Identify.** After version 1, Claude concluded that Qwen3-1.7B does not fit a T4 for training at 512 tokens. Version 1 had tried only microbatch 2 at 512. Version 2 tried microbatch 1, and it fits: 964 tokens/s at 13.2 GiB. On 23 December the same pattern turned up for Qwen3-0.6B. At 512 tokens the sweep started at microbatch 4, ran out of memory and stopped, in both runs. `parameters.yaml` then said "else 2" for that case, which had never been measured.

**Diagnose.** A negative result was drawn from a configuration that was not the smallest. The version 2 fix changed one model's grid instead of the rule, so the same gap stayed open for the other model.

**Design.** A general rule in the sweep: at a length where nothing has fitted yet, halve the microbatch down to 1 before recording "does not fit". The same rule holds for any negative conclusion: try the smallest configuration first. Trying every microbatch on every model would cost Kaggle time for no information.

**Push through.** The sweep follows the rule (notebook builder, `sweep`). The "else 2" note in `parameters.yaml` is now marked untested until the next notebook run.

**Never again.** `check:rules-replay` runs the notebook's own `sweep` on a fake device. At 512 tokens it must step down to the microbatch that fits, and it must try microbatch 1 before giving up. With the old rule restored, the replay fails. The general rule is in `CLAUDE.md`.

## P-0013: The GPU resume test could not detect a broken restore

- Status: guarded
- Found: 23 December 2026, by Claude while adding a negative control
- Area: notebook resume test (07 §7)

**Identify.** On the T4s, two identical runs differ by up to 2.8e-4 (fp16 kernel noise), so the resume tolerance is 3e-3. With the RNG restore skipped on purpose, the parameters differed by only 1.1e-4. Skipping the optimizer restore gave 4.0e-4. Both are far inside the GPU tolerance, so the GPU test would have passed a broken resume.

**Diagnose.** The test compared outputs, and noise covers a whole class of bugs in outputs. A missed restore is a fact about the state, and the test never looked at the state.

**Design.** Make the primary check exact and independent of noise. A SHA-256 over everything a resume must restore (LoRA weights, optimizer, scheduler, scaler, every RNG and the data cursor), taken at save and again after restore, must match. The example IDs of every update must match too. The parameter tolerance stays as a second check. A tighter tolerance cannot work, because the noise is larger than the bug.

**Push through.** The notebook's resume test reports `state_equal`, `example_ids_equal` and `within_tolerance`, and it passes only when all three hold. With either deliberate bug, `state_equal` is false and the test reports `check`. In both cases the old tolerance-only check would have passed. On CPU the correct resume stays exact (difference 0.0). 07 §7 already requires identical example IDs. The state digest should be added there when the trainer is built.

**Never again.** `check:notebook-tests` runs `tools/notebooks/test_resume_detects_broken_restore.py`, which plants both bugs and requires the test to catch each one.

## P-0014: The checks lived outside the repository

- Status: guarded
- Found: 23 December 2026, by Claude
- Area: tooling

**Identify.** The design validator, the spec-code harness, the fixture generators and the notebook tests lived in Claude's scratch folders. Nobody else could run them, and they would have been lost with the workspace.

**Diagnose.** Checks were written to answer "is this right now?", not to keep it right. Nothing ran them after the moment they were written.

**Design.** All checks go in `tools/`, one runner (`tools/check.py`) that works on Windows, macOS and Linux, and a CI workflow that runs it on every push. A pre-commit hook was considered, but CI also covers pushes made from the GitHub website and other machines.

**Push through.** On 23 December everything moved into `tools/`, and `tools/check.py` runs it all. The CI workflow is in `.github/workflows/checks.yml`.

**Never again.** `check:problem-log` keeps this log honest, and `.github/workflows/checks.yml` runs every check on every push.

## P-0015: Decisions, alternatives and early history were not recorded

- Status: guarded
- Found: 23 December 2026, by Claude, prompted by Yahia's principles
- Area: process

**Identify.** Many decisions were made in conversation and only their outcome survives. Examples: the other names offered before Yahia chose Khalīl, the timings behind choosing the Windows laptop over the Mac, the individual design and figure defects, and the exact stale text of P-0004. Several entries in this log say "not recorded" because of it.

**Diagnose.** There was no place to put a decision or an event, so they stayed in the chat, which is not part of the project.

**Design.** Decision records in `docs/decisions/` (context, options, decision, why, why not, revisit trigger) and an append-only timeline in `docs/history/HISTORY.md`. Retroactive records say they are retroactive and which parts could not be recovered. GitHub Issues were considered, but they live outside the repository and need the network (D-0020).

**Push through.** 21 decision records and the history from the first review to today were written on 23 December. What was lost stays marked as lost.

**Never again.** `check:decision-records` requires every section in every record. `check:history-append-only` refuses any edit to existing history text.

## P-0016: The first P-0004 guard missed the real mistake, and its test was built to pass

- Status: guarded
- Found: 23 December 2026, by Claude
- Area: `tools/design/validate_design.py`

**Identify.** The first versioned-name check matched only names in backticks. P-0004 was a bare word in a YAML block, so the check would not have caught it. Its negative test planted a backticked name, so the test passed and the gap stayed hidden.

**Diagnose.** The guard was written from a memory of the mistake, not from the mistake itself, and the test was chosen to suit the guard.

**Design.** A guard's negative test replays the original mistake exactly: same file, same place, same form. Where the exact text was lost, replay every form it could have had.

**Push through.** The check matches bare words as well. The replay puts the stale name back into the improved design's YAML line in three forms (unversioned, version 1, and version 1 in backticks), and the validator fails on each. The unchanged design passes, so the replay can tell a pass from a fail.

**Never again.** `check:versioned-names-replay` and the replay rule in `CLAUDE.md`. The same rule was applied on 23 December to the guards of P-0010 and P-0012: each replay was run with the old rule restored, and each failed.

## P-0017: The P-0008 replay environment lost its own trigger

- Status: guarded
- Found: 23 December 2026, by Claude while writing this log
- Area: `tools/notebooks`

**Identify.** The local environment pinned to Kaggle's versions included `torchao` 0.10.0 so that it would reproduce P-0008. The notebook removes `torchao`, though, so the first local run deleted the trigger. Every later run passed without testing anything. On 23 December the environment no longer had `torchao`.

**Diagnose.** The test depended on a piece of state that the code under test destroys, and nothing checked that the state was still there.

**Design.** Before each replay, reinstall the trigger and prove that it still breaks PEFT. Only then run the notebook and require that it removes the trigger and passes. A throwaway environment per run would also work but takes minutes.

**Push through.** `test_kaggle_versions.py` reinstalls `torchao==0.10.0`, shows that PEFT fails with it, runs the notebook, and confirms the removal. It passes in the pinned environment and skips, with the reason, anywhere else.

**Never again.** `check:notebook-tests` runs `tools/notebooks/test_kaggle_versions.py`. CI builds the pinned environment fresh on every push.

## P-0018: The notebook build was not deterministic, so its check could never pass

- Status: guarded
- Found: 23 December 2026, by the first full run of `tools/check.py`, before any of it was committed
- Area: `tools/notebooks/build_kaggle_smoke.py`, `tools/check.py`

**Identify.** `check:notebook-build` compares the committed notebook with a fresh build. nbformat gives every new cell a random ID, so two builds never match, and the check could never pass. It had been written earlier the same day but not yet run.

**Diagnose.** The check was written on the assumption that the builder's output is deterministic, and it was not run before it was relied on.

**Design.** Give cells fixed IDs (`cell-00`, `cell-01` and so on), and make the check build twice and require identical bytes before comparing with the committed file. Comparing while ignoring IDs would also pass, but it would hide any other source of nondeterminism.

**Push through.** Builds are byte-identical, including between the two local environments, and the check passes. With the random IDs put back, it fails with "two builds differ".

**Never again.** `check:notebook-build` builds twice. The rule to see every check both pass and fail before relying on it is in `CLAUDE.md`.

## P-0019: The checks only worked in Claude's Linux workspace, not on Windows or a fresh machine

- Status: guarded
- Found: 23 December 2026, by the first CI run (Linux and Windows), minutes after the push
- Area: `tools/`, `docs/architecture/source/diagram.py`

**Identify.** The first CI run failed. On Linux, the icon check could not import the figure code, which loads the Inter font from `/usr/share/fonts/opentype/inter` at import time. Claude's workspace has that font; a fresh machine does not. On Windows, two more failures. The spec-code harness read JSON with the platform's default encoding (cp1252) and failed on Arabic. The fixture generators wrote CRLF line endings, so 0 of 18 fixtures matched. `tools/check.py` had claimed to work "the same on Windows, macOS and Linux" without ever being run on Windows. Windows is the machine Yahia works on (D-0004).

**Diagnose.** The tools were written and run in one environment only. Defaults that differ between platforms (text encoding, newline translation) and files that exist only in one workspace (fonts) were never made explicit. This is the root cause of P-0008, test environment against target, in a new place, together with a claim that was never checked (P-0003). P-0008's guard covered package versions only, the instance and not the class.

**Design.** Make every file read and write explicit: UTF-8 always, and `\n` newlines for anything compared byte for byte. Load the figure's fonts on first use, so importing the figure code needs none. Run every check on Windows and Linux from a fresh checkout. The alternatives were weaker. Skipping the icon check when fonts are missing would mean it never runs in CI. Setting `PYTHONUTF8=1` in CI would hide the problem from Yahia's laptop.

**Push through.** Reads and writes in `tools/` now name their encoding and newlines, and the figure's fonts load lazily. The figure's layout files are byte-identical to before. All checks pass locally with no Inter font present. The CI result is in the history.

**Never again.** `.github/workflows/checks.yml` runs every check on Windows and Linux from a fresh checkout, on every push. `CLAUDE.md` rule 4 now covers the platform as well as versions, and a new rule asks for the class of a mistake to be guarded, not just the instance.

**Recurrence, 25 December 2026.** The run on Windows had stopped, and 56 more such places came in unseen (P-0096). `check:text-files` now finds them on any platform.

## P-0020: Claude asked for a Kaggle run without handing over the notebook, and the wrong file was imported

- Status: guarded
- Found: 23 December 2026, 06:39, by Yahia (screenshot of Kaggle's import error)
- Area: hand-offs from Claude to Yahia

**Identify.** Claude's summary said the version 3 notebook should run on Kaggle next, but it did not send the notebook or name the file. Yahia picked `2026-12-22-kaggle-t4x2-smoke.md`, the results write-up, whose name is close to `kaggle_t4x2_smoke_test.ipynb`. Kaggle rejected it as "Invalid file extension", with a misleading "exceeds our 1 MB limit" message for a 7.86 KB file. The clone on the laptop was also still at the first commit, which has no notebook at all.

**Diagnose.** The request named a task instead of handing over the thing needed to do it. With two similar names and an old clone, guessing was the only option left.

**Design.** Every hand-off carries the exact file, sent directly, and numbered steps. The README gets a section on running the notebook on Kaggle. Renaming the files was considered and rejected: the names are accurate, and the history, decisions and problems refer to them.

**Push through.** At 06:41 Claude sent the notebook and four steps. The README now has the "Run the smoke test on Kaggle" section (`docs/runbooks/kaggle.md` since 24 December).

**Never again.** Rule 13 in `CLAUDE.md`, and `docs/runbooks/kaggle.md`, a section of the README until 24 December; since the recurrence below, `check:handoffs` (the register `docs/handoffs/README.md`) and `tests/test_handoffs.py`.

**Recurrence, 23 December 2026, found 13:07 (the time of Yahia's message).** Claude's closing message of the previous run (about 12:09) asked Yahia for "a prosodist", "the raters", "the Shawqi permission, and a decision on who labels meter and rawī", and whether the rename was intended: four names, with no file, no steps and, for the rename, no question to answer. At 13:07 it was still not clear what to do with them. Diagnose: rule 13 lived only in memory, and the things to hand over did not exist yet (no review packet, no message, no question), so the summary at the end of the run could only name them; nothing listed the open requests with what each needs. One of the four also asked for a decision the design already makes: 04 §3 has a prosodist confirm the corpus labels. Design: every request to Yahia lives in `docs/handoffs/README.md` with its file, commands or question and numbered steps, and an agent asks only from its open entries; `check:handoffs` refuses an open entry that hands over nothing. The prosodist's request now has its packet, built from the rule sources by `tools/handoffs/prosodist_packet.py` (the rules, the PW and RW tables, the reader instructions, nine questions and a sign-off sheet, with Arabic renderings tied by digest to the English they render), and its message. Replayed: each of the four asks, as an open entry in the same words, is refused (`tests/test_handoffs.py`); the register with H-001 reduced to its name fails `check:handoffs`, and passes with the packet and the message restored.

## P-0021: The DDP benchmark could hang at exit and block the notebook for up to 30 minutes

- Status: guarded
- Found: 23 December 2026, 06:49, by Claude, when a local notebook test never finished
- Area: notebook, two-GPU section

**Identify.** A local run of the notebook (CPU, two ranks over Gloo) wrote the DDP result and then never finished: one rank stayed alive for more than five minutes. The notebook would have waited out its 30-minute limit. When that limit is reached it kills only the launcher and leaves the ranks running. In a loop, 1 of 4 notebook runs hung, while 11 standalone runs of the same script did not. Kaggle (3 runs, NCCL) and CI (6 runs) have not shown it.

**Diagnose.** A native stack dump of the stuck rank (py-spy) showed it in interpreter shutdown. Python was freeing DDP's Reducer, which released the Gloo process group, and the group's destructor waited forever on a mutex. The script destroyed the process group while DDP still held a reference to it, so the real teardown ran during interpreter exit, as a race that the notebook's timing exposed. The class behind it: the notebook gave a child process 30 minutes, and on time-out killed the launcher but not the ranks under it.

**Design.** Tear down in order: a barrier so that every rank is done, then free DDP, then destroy the group. Bound every launched process group: 180 seconds locally and 600 seconds on Kaggle, against a normal duration under 30 seconds. On time-out, kill the whole group and report it. `os._exit(0)` at the end of the script was rejected: it would skip the race, but it skips every other cleanup too and hides the cause.

**Push through.** After the fix, 12 of 12 local notebook runs finished, with no hang. At the old rate of 1 in 4, the chance of 12 clean runs is about 3%. Notebook version 4 carries both changes.

On Kaggle, version 4 ran the fixed DDP section over NCCL in 26 seconds (07:42), at 1.94 times one T4.

Correction, 23 December 2026, 07:20: the first fix had a Windows fallback that killed only the launcher, and it had never been run on Windows. CI's Windows job caught it at once: the replay blocked for 120 seconds. On Windows, `run_group` now kills the whole process tree (`taskkill /T`), and the final read has its own limit.

**Never again.** `check:rules-replay` runs, through the notebook's own `run_group`, a process that never exits and has a child under it. The call must return within its limit and leave no child running. With the group kill replaced by killing only the launcher, it blocks for 120 seconds and fails. `CLAUDE.md` rule 14 covers the class: every wait has a limit, and reaching it stops everything it started.

## P-0022: The CLI spec gave `--role` two meanings

- Status: guarded
- Found: 23 December 2026, during slice 1 (between 07:56 and 08:04; the exact minute was not read), by building the CLI: argparse refused the conflicting option
- Area: `docs/design/08-cli-and-configs.md`, `src/arabic_poetry/cli.py`

**Identify.** 08 §1 made `--role <role>` the access role for every command, while 08 §2 and DES §15 also use `data index --role {training,external_reference}`. A single parser cannot hold both, and argparse refused to build.

**Diagnose.** The two meanings were written in different sections, and no check looked at the CLI as a whole. The validator checks cross-references and names, not command options. This is the class of P-0002: documents disagreeing.

**Design.** Rename the access role to `--access-role`, which changes one line of 08. DES takes precedence over 08 when they conflict (01), and DES uses `data index --role`. Renaming the index option instead would have meant changing DES and 08 together.

**Push through.** 08 §1 now says `--access-role`. The parser builds with all 16 commands, and every one of them refuses with a valid terminal summary.

**Never again.** `tests/test_cli.py` builds the full parser, so any option conflict fails, and it runs every command. `check:unit-tests` runs it on every push.

## P-0023: Integer fields accepted `2.0`: untyped integer enums, and a validator that lost its strictness behind `$ref`

- Status: guarded
- Found: 23 December 2026, during slice 1 (between 07:56 and 08:04; the exact minute was not read), by slice 1's schema tests
- Area: `docs/design/schemas`, `src/arabic_poetry/records.py`

**Identify.** 01 §1 requires integer fields to come from JSON integer tokens, so `2.0` must be refused. The platform accepted it in two ways. First, four schema fields were integer `enum`s or `const`s without `"type": "integer"`: `bayt_count`, `line_guard_offset` and `exit_code` in two forms. JSON Schema compares numbers by value, and `2.0 == 2`. Second, the strict validator lost its integer check behind any `$ref` to a whole schema document, such as a request manifest row's `request`. jsonschema switches to its stock validator class for a referenced document that declares `$schema`.

**Diagnose.** The rule was written in 01, but nothing tested it against every integer field. The design package's validator used stock jsonschema, which accepts `2.0` as an integer, so it could not see either gap.

**Design.** Type every integer `enum` and `const` as `"type": "integer"`. Register the schemas without their `$schema` key, with the 2020-12 dialect given explicitly, so the strict class carries through every reference. Checking the type in code beside each schema was rejected: it would duplicate the schemas and drift from them.

**Push through.** The three schemas are fixed in the design package and the manifest is refreshed. A test puts a float token at every integer position of every valid example: all 228 tests pass. With the untyped `enum` restored, 4 tests fail. With the `$schema` switch restored, 1 fails.

**Never again.** `tests/contracts/test_schemas.py` (`test_every_integer_field_refuses_a_float_token`), run by `check:unit-tests` on every push. When a new schema or example is added, it is covered automatically.

## P-0024: Times were typed into the records instead of read from the clock, twice in minutes

- Status: guarded
- Found: 23 December 2026, 08:05, by Claude, reading the clock before committing
- Area: `docs/problems/PROBLEMS.md`, `docs/history/HISTORY.md`, `docs/measurements/estimates.md`

**Identify.** Claude wrote that P-0022 and P-0023 were found at 08:05 and 08:15, when the clock said 08:04. After correcting them, it wrote that slice 1 ended at 08:08, still with the clock at 08:04. All of this was in the history, the problem log and the estimates, and none of it was committed.

**Diagnose.** The same root cause as P-0001, a value typed instead of produced from its source, applied this time to times. P-0001's guard covered only fixture values. The records had no check on their times at all.

**Design.** Every time comes from the clock or from the evidence (a report or a commit), never from memory. A check refuses any recorded time later than the present. That catches a typed time only while it is still in the future, as both of these were, so the rule matters more than the check.

**Push through.** The times were corrected from the clock before the commit. The check runs on every push, and it refused the original entries when they were put back.

**Never again.** `check:times-not-in-future` (dates and times in the history and in the problem log's "Found" lines must not be later than now, in Qatar time), and rule 15 in `CLAUDE.md`.

**Recurrence, 23 December 2026, 08:32.** Claude wrote slice 2's end time into the history as 08:33 before the work had ended, at 08:32 by the clock. `check:times-not-in-future` failed on that run; the only change before the next run, which passed, was replacing that time with a clock reading. A replay with a future end time fails the check in the same way. Cause: the end time was written ahead of the event, so rule 15 alone did not stop it. Design: an end time is written by the same command that reads the clock (for example `$(date)` substituted into the line), never typed beforehand. Rule 15 in `CLAUDE.md` now says so.

**Recurrence, 23 December 2026, 10:36.** Claude wrote slice 5a's estimate as "written at 10:38" in the same command whose clock reading, printed just before, said 10:36. The first recurrence's design was followed for history lines (the time substituted by the command) but not for the estimate, where the time was typed; and `check:times-not-in-future` never read the estimates' "written at" times, so nothing would have caught it. Corrected from the clock before any commit. Design: `tools/stamp.py` appends history lines and estimate rows and fills in their actuals, putting the clock's time wherever the text says `{now}` and refusing any other time later than the clock at the moment of writing, the only moment a typed time can be caught. The check now also reads every "written at" time in the estimates. Replayed: the typed row is refused by `tools/stamp.py` (`tests/test_stamp.py`), and the check fails with a future "written at" time put back into the estimates.

**Recurrence, 23 December 2026, 11:00.** P-0036's "Found" line said "between 11:01 and 11:12" when the clock, read in the same command that ran the checks, said 11:00. The entry was written by a script, not through `tools/stamp.py`, and `check:times-not-in-future` read only a time placed right after the date, so "between ..." slipped past it. Corrected from the evidence before any commit. Design: `tools/stamp.py problem` appends a problem entry with `{now}` filled from the clock and refuses any later time, and the check now reads every time in a "Found" line. Replayed: the check fails with the typed line put back (`tests/test_stamp.py` covers the tool).

**Recurrence, 23 December 2026, 11:25.** Slice 5d's history line started at a typed 11:20; its estimate row says it was written at 11:19. A typed time in the past passes every check, so Claude compared the two before committing and corrected the line. Design: `{since:<What>}` in `tools/stamp.py` takes a start time from the estimate row, so no time in a line needs typing.

## P-0025: The Shawqi adapter derived every poem ID from `shawqi-local`, whatever the source

- Status: guarded
- Found: 23 December 2026, during slice 2 (between 08:17 and 08:28; the exact minute was not read), by slice 2's end-to-end CLI test
- Area: `src/arabic_poetry/data/shawqi.py`, `docs/design/04-data-pipeline.md` §3

**Identify.** The end-to-end test looked up a poem of the test source `authored-fixture` by its expected ID and found nothing. The adapter computed `poem_id("shawqi-local", name)` for every file it read. Any other source using the same adapter got IDs in the Shawqi namespace, and two sources holding a file with the same name would have produced the same poem ID for different poems.

**Diagnose.** 04 §3 says "`poem_id` uses `source_id = "shawqi-local"`", which is true for the Shawqi files. The code turned that sentence into a constant instead of reading the source ID from the registry entry it was given. The same class as P-0001 and P-0024: a value typed where it should come from its source.

**Design.** The adapter takes the source ID from the registry entry. The spec sentence now says so, with `shawqi-local` as the value for these files. Alternatives: a separate adapter per source (more code, same bug possible), or a check that refuses a second source using this adapter (hides the bug instead of removing it).

**Push through.** `split_file` takes `source_id`, and `prepare` passes the entry's. The Shawqi fixture test still gives the expected IDs for all five files (run on the files on 23 Dec). The end-to-end test passes.

**Never again.** `tests/data/test_prepare.py` (`test_two_sources_with_the_same_file_name_get_different_poem_ids`), run by `check:unit-tests`. With the constant put back, it fails; with the fix, it passes (replayed 23 Dec). Where else the cause could strike: every place an ID is derived. Request, cluster, pool and schedule IDs are computed from their fields in the package's domain module, and the seed and schema fixtures check them. Searching `src/` for `shawqi-local` now finds only the adapter's docstring, which explains this entry.

## P-0026: 04 §3 and 08 §2 gave a digest mismatch in `data prepare` different exit codes

- Status: guarded
- Found: 23 December 2026, during slice 2 (between 08:17 and 08:28; the exact minute was not read), by Claude, reading 08 §2 while wiring the command
- Area: `docs/design/04-data-pipeline.md` §3, `src/arabic_poetry/data/commands.py`

**Identify.** 04 §3's pseudocode fails a file whose digest differs with exit 3. 08 §2 lists "a file digest differs" among the reasons `data prepare` refuses with exit 2, and 08 §1 says digests are checked before work. Code following 04 alone would create a run directory and a problem stub for what is only a bad input.

**Diagnose.** 04 described the check where the bytes are read, inside the work. 08 was written from the command's point of view, where inputs are checked first. Neither document named the other's case, and the design validator compares names and values, not exit codes.

**Design.** Both checks. The preflight reads every file and refuses a differing one with exit 2 before a run directory exists. The check inside the work stays, for a file that changes after the preflight, and that is exit 3. Rejected: only the preflight (a file can change between the two reads), or only the in-work check (contradicts 08 and 01 §9).

**Push through.** `plan_prepare` checks every digest first, and 04 §3 now describes both cases. The design manifest is refreshed.

**Never again.** `tests/data/test_data_cli.py` (`test_prepare_refuses_a_changed_file_before_any_run`: exit 2, no run directory) and `tests/data/test_prepare.py` (`test_digest_change_after_preflight_is_exit_3_material`), run by `check:unit-tests`. With the preflight check removed, the first test fails with exit 3 (replayed 23 Dec).

## P-0027: A half trimmed at both ends got one repair row whose spans covered the whole half

- Status: guarded
- Found: 23 December 2026, during slice 2 (between 08:17 and 08:28; the exact minute was not read), by slice 2's prepare test
- Area: `src/arabic_poetry/data/text.py`, `docs/design/04-data-pipeline.md` §3

**Identify.** The prepare test expected three repairs for a half with spaces at both ends and a run of spaces inside, and got two. The trim was one row, with the before span set to the whole half and the after span to the whole result. The row did not say which end was trimmed or how much, so canonical text could not be mapped back to the raw spans it came from.

**Diagnose.** 04 §3 asks for "before/after code-point spans" for each change, which only makes sense if the span is the changed text. The first implementation recorded where the operation applied (the whole half) instead of what changed. The slice 2 text test had been written to that implementation and checked kinds only, not spans, so it could not see the gap (the P-0016 pattern: a test fitted to the code).

**Design.** One row per trimmed end, with the removed span in the text just before that change and an empty span where it was. 04 §3 now says this. Rejected: a whole-half row plus offsets in another field (two ways to say one thing).

**Push through.** `canonical_half` records each end separately. The text test now checks exact spans, counted from the code points of the test string (18 code points; spaces at 0, 1, 6, 7, 8 and 17).

**Never again.** `tests/data/test_text.py` (`test_canonical_trims_collapses_and_records_repairs`) and `tests/data/test_prepare.py` (`test_poems_repairs_and_reconciliation`), run by `check:unit-tests`. With the single-row trim put back, both fail (replayed 23 Dec).

## P-0028: Two fixtures said their values were computed, but the scansion segments and rawī answers were typed by hand, and two rule lists broke their own convention

- Status: guarded
- Found: 23 December 2026, during slice 3 (between 08:37 and 08:51; the exact minute was not read), by Claude, building the prosodic writer
- Area: `tools/design/make_fixtures_more.py`, `docs/design/fixtures/scansion_examples.json`, `docs/design/fixtures/rawi_cases.draft.json`, `docs/design/03-verifier.md` §4

**Identify.** `scansion_examples.json` opened with "Expected values were computed by a throwaway reference implementation". Only the verdicts, families and feet were computed. The readings, their prosodic writing, the patterns and the rule lists were typed into the generator by hand, and so were all the answers in `rawi_cases.draft.json`. The new prosodic writer reproduced all 13 typed segments' writing and patterns exactly, but two rule lists differed: `وَالْحَقُّ` listed PW04 although its lām already carries the sukūn and nothing changes, while `دِينُ اللَّهِ` omitted PW04 although the article's lām is dropped there.

**Diagnose.** The design package had no prosodic writer, so these values could only be typed, and the note did not say so. Nothing defined what a rule list should contain, so two hand-written lists followed two conventions. The same class as P-0001 and P-0025: values typed where they look computed. `check:fixtures-reproduce` cannot see it, because it only compares the fixtures with their generator.

**Design.** Define the convention in 03 §4: a rule list names, in the order applied, the rules that changed the reading's text. Correct the two lists in the generator with dated comments, say in both notes which values were typed, and let the real code reproduce every typed value. Rejected: comparing rule lists as subsets (it would hide the inconsistency instead of settling it), and dropping the rule lists (they are evidence the prosodist reviews).

**Push through.** The generator is corrected and both fixtures regenerated; only those two files changed, and the manifest is refreshed. All 13 segments, the 20 rule examples from 03 §4's table and all 10 rawī cases pass. Where else typed expectations live, from a read of the generators on 23 Dec: `attempt_inclusion_cases.json` (descriptive), `subject_review_cases.json` (two counts against a fixed rule), the negative cases of `canonical_json.json`, and `reliability_suite.json` (codes from 08 §3). Each is checked by its slice 1 or 2 tests.

**Never again.** `tests/verification/test_prosody.py` (`test_fixture_segments`: writing, pattern and rule list of every segment) and `tests/verification/test_rawi.py` (every binding field of every rawī case), run by `check:unit-tests`. With the old rule list for `وَالْحَقُّ` restored in the fixture, the first fails (replayed 23 Dec).

## P-0029: The verifier was designed and tested only on full, hand-written readings; the real provider's readings leave positions unmarked

- Status: guarded
- Found: 23 December 2026, between 08:48 and 08:51 (clock readings before and after the run), by the first run of the verifier with CAMeL Tools
- Area: `docs/design/03-verifier.md` §5, `src/arabic_poetry/verification/`

**Identify.** With CAMeL Tools 1.6.0 (calima-msa-r13, MLE), the worked example came out `uncertain` from its vocalized text and `fail` from its bare text, although 03 §13 scans it as الطويل. The provider's `diac` leaves the article's lām unmarked and the sun letter after it without shadda, drops the fatha before a long alif, and gives no case or mood ending where the analysis leaves them undefined. Unknown words come back with no marks at all. Its analyses also lack forms the poet wrote: only يَنْصُر and يُنَصِّر for ينصر, not the passive يُنْصَرُ, and only proper-noun readings for أيان. The binding-mark rule then refused every analysis of fully vocalized words, and the writer read unmarked letters as sākin. The first full run over the Shawqi files then showed two more writer gaps: a wāw or yāʾ before a long alif was read as a diphthong, and a waṣl alif whose vowel the provider wrote was not dropped.

**Diagnose.** 03 §5 and 03 §6 were written from the provider's documentation, and every test used readings typed by hand in full (P-0028). Nothing ran the real provider before the design was relied on. The class: a component specified and tested against an imagined input instead of the real one, which rule 4 in `CLAUDE.md` exists to prevent.

**Design.** Complete each provider reading from the analysis's own features before the binding-mark rule, and read a fully marked word as written (D-0027). Fix the two writer gaps. Measure on real verse and record the result, rather than tune rules that a prosodist must sign off. Rejected: keeping 03 §5 strict (abstains on correct verse) and expanding every unmarked position (too many readings).

**Push through.** `camel.complete` and `readings.fully_marked` are in place, and 03 §5 describes both. The worked example passes with the real provider. Over the Shawqi files, Ahmed02 under الطويل went from 1 pass, 42 fails and 217 uncertain to 2, 28 and 230 (`docs/measurements/2026-12-23-verifier-shawqi-camel-mle.md`). The verifier is still far from the 0.80 gate; that is open calibration work, not part of this fix. Where else the class could strike: the model runner and the parser will meet real model output in slice 4; the Kaggle notebook already measures real training on the target GPUs.

**Never again.** `tests/verification/test_camel_completion.py` (recorded CAMeL outputs, run on every push; and the worked example with the real provider wherever it is installed) and `tests/verification/test_prosody.py` (the two writer gaps), run by `check:unit-tests`. With the old diphthong rule restored, the prosody test fails (replayed 23 Dec).

## P-0030: The `.gitignore` rule `models/` also hid `configs/models/`, so the model configs would never have been committed

- Status: guarded
- Found: 23 December 2026, 09:12 (clock), by Claude, checking `git status` after the session's worker restarted
- Area: `.gitignore`, `configs/models/`

**Identify.** The three model configs written for slice 4b were on disk but missing from `git status`. `git check-ignore -v` named the rule: line 20, `models/`, meant for downloaded model files at the top of the repository, matched any folder called `models`. Committed as it was, the Kaggle run would have failed for want of its model configs, and so would any fresh checkout.

**Diagnose.** An ignore pattern without a leading slash matches at every depth. Nothing checked that the files the platform reads are tracked, so a hidden file is noticed only when someone looks for it. The class: a file the code needs is silently left out of Git.

**Design.** Anchor the rule (`/models/`) and add a check that nothing under the source folders (`configs`, `data`, `src`, `tests`, `tools`, `docs`, `notebooks`, `.github`) is ignored, apart from the intended ignores (Python caches, the figure's preview and font folders). Rejected: anchoring the rule alone, which guards only this instance.

**Push through.** With the anchored rule, the check reports nothing hidden and `git status` lists the model configs.

**Never again.** `check:no-ignored-sources`, run on every push. With the old rule restored, it fails and names all three model configs (replayed 23 Dec).

## P-0031: The survey notebook embedded a DEFLATE zip, whose bytes depend on the zlib build, so CI's builds differed from the committed notebook

- Status: guarded
- Found: 23 December 2026, 09:26 (clock), by CI: `check:notebook-build` failed on Linux, on Windows and in the notebook job for commit `2b86d90`
- Area: `tools/notebooks/build_kaggle_survey.py`, `notebooks/kaggle_vocalization_survey.ipynb`

**Identify.** In Claude's workspace two builds of the survey notebook were byte-identical and equal to the committed file; on all three CI machines the build differed from it. CI's log names only the notebook, not the bytes that differ.

**Diagnose.** Most likely the embedded package zip, the only part of the notebook that depends on the machine. It was compressed with DEFLATE, and the workspace's Python uses zlib-ng (`zlib.ZLIB_RUNTIME_VERSION` is `1.3.1.zlib-ng`), whose compressed output differs from classic zlib's. On Windows, `zipfile` also marks each entry as made on Windows. Not yet confirmed by comparing the bytes from CI; the fix removes both causes, so a green CI run after it is the confirmation. The class: a generated file whose bytes depend on the build machine, which P-0018 met once already as random cell IDs.

**Design.** Store the files uncompressed, mark them as made on Unix, and sort them by their POSIX path, so the zip depends only on the package's bytes. The notebook grows from 166 to 398 kB, which Kaggle accepts. Rejected: pinning one zlib (CI and Kaggle cannot be made to share it) and dropping the check (it found the problem).

**Push through.** The builder is changed and the notebook rebuilt. Confirmed at 09:31: with only this change, `check:notebook-build` passed on all three CI machines for `c104f9a`, so the zip was the difference.

**Never again.** `tests/test_survey_notebook.py` checks that every entry of the embedded zip is stored, Unix-made and fixed in time, and that the zip holds exactly the package's files; with the DEFLATE builder restored, it fails (replayed 23 Dec). `check:notebook-build` compares the committed notebook with a fresh build on every CI machine.

## P-0032: The selectors read scores that the assessment step did not always write, and crashed on the gap instead of completing the row as `selector_input_failure`

- Status: guarded
- Found: 23 December 2026, between 09:58 (the slice's estimate) and 10:06 (the next clock reading; the clock was not read at the failure), by slice 4e's first `select` test, which exited 1 with `TypeError: bad operand type for unary -: 'NoneType'`
- Area: `src/arabic_poetry/generation/selection.py`, `pipeline._assess`, `generation/evaluate_cmds.py`

**Identify.** The `select` command ran the `verified` arm over a pool whose eligible candidate had no subject score. `verified()` ranked by `-subject_score`, so it raised `TypeError` and the command exited 1 with a traceback. `likelihood()` had the same gap: a candidate with tokens but no likelihood score divides `None` in `mean_logprob`. Reading the code for the class found a third case that no test had reached: `pipeline._assess` gave a subject score only to candidates that pass every gate, but the ablation arms (02 §6) rank candidates that fail the gate they leave out, so `ablation_no_meter` would have crashed on the first candidate that fails only the meter.

**Diagnose.** 06 §3 says a selector whose required input is absent completes the row as `selector_input_failure`. `missing_assessment` checked only the gate outcomes, not the two scores the selectors rank by, and the assessment step was written from the `verified` arm's needs alone (03 §2 said "subject score for eligible candidates"). The class: a reader that assumes every input it needs exists because the one writer it was tested with always wrote it.

**Design.** The selectors check every input they rank by: an eligible candidate without a subject score, or a scorable candidate without its likelihood score, completes the row as `selector_input_failure`. The assessment step scores every candidate that reaches the gates (D-0029). `select` takes the scored span from the slot row, so an absent likelihood row stays absent instead of looking like an empty span, and it refuses a likelihood row over a different span. Rejected: skipping candidates without a score (it would serve a lower-ranked poem and hide the gap).

**Push through.** Fixed in slice 4e. With the fixes removed, four tests fail (replayed 23 Dec): the two selector tests below, `test_pipeline` (`TypeError` in the ablation arm) and the command test that drops the subject rows; with them, all pass.

**Never again.** `tests/generation/test_selection.py` replays both crashes (`test_an_eligible_candidate_without_a_subject_score_is_selector_input_failure`, `test_a_likelihood_candidate_without_its_score_is_selector_input_failure`). `tests/generation/test_pipeline.py` runs `ablation_no_meter` on a candidate that fails only the meter. `tests/generation/test_select_verify_commands.py` removes the subject rows from a real `verify` output and expects `selector_input_failure`. All run under `check:unit-tests` (P-0032).

## P-0033: Command tests wrote their runs into the working copy's `store/`, because the CPU test profile named it as the store root

- Status: guarded
- Found: 23 December 2026, between 10:09 and 10:20 (clock readings before and after), by Claude, checking where the review commands would find a run
- Area: `configs/hardware/cpu-test.yaml`, `tests/conftest.py`

**Identify.** The working copy's `store/runs/` held 53 runs (counted 23 Dec), all `select` and `verify` runs from this slice's tests. Git ignores `store/`, so nothing was committed, but every test run left runs behind, and the review commands look runs up in the store.

**Diagnose.** `cpu-test.yaml` set `store_root: store`, a path relative to wherever the tests run, and the store root from `--env` wins over `KHALIL_STORE`. The data command tests set `KHALIL_STORE` to a temporary folder and pass no `--env`, so they never met it; the slice 4e tests were the first to pass `--env cpu-test.yaml` to commands that create runs. The class: test state that outlives the test, where a later test can read a leftover instead of what it made.

**Design.** `cpu-test.yaml` names no store root, and `tests/conftest.py` sets `KHALIL_STORE` to a fresh temporary folder before any test module builds its subprocess environment. Rejected: deleting `store/` after each session (a crashed session still leaves state, and tests could still read each other's runs within one).

**Push through.** Done in slice 4e; `store/` and its 53 runs were deleted (all test output, every one a `select` or `verify` run). With `store_root: store` restored, the guard fails (replayed 23 Dec); without it, it passes.

**Never again.** `tests/test_runtime.py::test_test_runs_go_to_a_temporary_store` checks that the CPU test profile's store root is the temporary `KHALIL_STORE` and lies outside the working copy, under `check:unit-tests` (P-0033).

## P-0034: The ranker test emulated the Hugging Face cache offline, which huggingface_hub 2.8.0 here accepts and Kaggle's 1.33.0 refuses; it was pushed without running in the pinned environment

- Status: guarded
- Found: 23 December 2026, 10:27 (clock), by CI: the notebook job failed `check:unit-tests` for commit `3473f51` with `OfflineModeIsEnabled` in `test_verify_then_select_serves_the_eligible_candidate`; the fast jobs, which have no torch and skip it, passed
- Area: `tests/generation/test_select_verify_commands.py`, `src/arabic_poetry/runtime.py`

**Identify.** The job log (read through `gh api repos/unknownyahia/khalil/actions/jobs/<id>/logs`, since `gh run view` is refused after the repository's rename) shows `verify` exiting 3 with `OfflineModeIsEnabled`. Replayed here with huggingface_hub 1.33.0 alone: `snapshot_download` with a commit-hash revision under `HF_HUB_OFFLINE=1` raises it, with or without `allow_patterns`; 2.8.0 returns the cached folder.

**Diagnose.** The test built a fake cache folder and relied on `snapshot_download`'s offline lookup, an internal behaviour that changed between the two versions (1.33.0 lists the remote tree for a commit hash unless `local_files_only` is set, and then wants a cached tree listing). Claude ran the test only in the workspace's own environment (torch 2.16, transformers 5.27, huggingface_hub 2.8.0), not in the pinned Kaggle versions that CI's notebook job uses, which is rule 4 broken. The class: a test that leans on a library's internals and is run only on versions other than the target's.

**Design.** Add a supported way to use pinned files without a download: `fetch` uses `$KHALIL_MODELS/<model_id>/` when it exists and checks every listed file against its digest, exactly as for a download (08 §4). It also serves the Modal plan (D-0022: models prepared on a volume before the paid GPU starts), Kaggle datasets and an offline laptop. The test uses that folder. Before pushing, a change that touches model loading now runs in a local copy of CI's notebook environment (`tools/requirements-checks.txt` with `tools/notebooks/requirements-kaggle-2026-12-22.txt`). Rejected: pinning huggingface_hub in the test environment to 2.8.0 (the target is Kaggle's version) and passing `local_files_only` (1.33.0 then demands a cached tree listing, another internal).

**Push through.** The test and `check.py --notebook` pass in that local copy (torch 2.11.0+cpu, transformers 5.20.2, peft 0.21.2, huggingface_hub 1.33.0). CI's result for the fix is the confirmation.

**Never again.** The test now runs on the local-folder path in CI's notebook job with Kaggle's pins; `tests/test_runtime.py::test_fetch_uses_a_pinned_local_folder_and_still_checks_digests` checks that the folder is used without a download and that a changed file is still refused. Both run under `check:unit-tests` (P-0034).

## P-0035: A commit went through with `check:problem-log` failing, because the command piped the checks' output into `grep` and `tail`, whose exit status hid the failure

- Status: guarded
- Found: 23 December 2026, 10:38 (the clock read in the command before), by Claude, reading the command's output after the commit had been made; it was not pushed
- Area: Claude's commit commands, `tools/hooks/pre-commit`

**Identify.** The output said `1 check(s) failed` (`problem-log`: the P-0024 recurrence note named `stamp.py` where the check expects the path `tools/stamp.py`), and the next command in the chain, `git commit`, ran anyway.

**Diagnose.** The command was `python3 tools/check.py | grep ... | tail -2 && git commit ...`. A pipeline's status is its last command's, so `tail` returned 0 and `&&` let the commit through. Every earlier commit today was gated the same way; they passed only because the checks did. The class: a gate that reads a status which a later command has replaced.

**Design.** A versioned pre-commit hook, `tools/hooks/pre-commit`, runs `tools/check.py` and refuses the commit when it fails (about 30 seconds, measured 23 Dec). It is enabled with `git config core.hooksPath tools/hooks` in Claude's working copy, and `CLAUDE.md` asks every clone to enable it. Commands that gate on the checks also run with `set -o pipefail`. Rejected: relying on CI alone (a failing commit would already be on `main` before CI says so).

**Push through.** The path in the note was corrected and the commit amended before any push. Replayed with the hook enabled: with the wrong path put back, `git commit` was refused; with the fix, it went through.

**Never again.** `tools/hooks/pre-commit` refuses any commit while the checks fail (P-0035), and CI runs the same checks on every push.

## P-0036: 08 §2 had `evaluate qualify` refuse a protocol that is not `qualification_frozen` while giving it no protocol option, and left `verify`'s `--fixture` out of the options; nothing compared the table with the CLI

- Status: guarded
- Found: 23 December 2026, between 10:57 (the slice's estimate) and 11:00 (the clock read before this entry was written), by Claude, implementing `evaluate qualify`; the second instance by the new guard on its first run
- Area: `docs/design/08-cli-and-configs.md` §2, `src/arabic_poetry/cli.py` (`COMMANDS`)

**Identify.** The qualify row listed `--profile --fixtures --ratings --out` and refused a protocol that is not `qualification_frozen`, so the command could not enforce its own refusal. The first run of the new table test found a second difference: the `verify` row named `--fixture` only in its refusal text, while the CLI has it as an option.

**Diagnose.** The same class as P-0026: two places state one contract (08 §2 and `cli.COMMANDS`), and nothing compared them. `cli.COMMANDS` was copied from 08 §2 once, and later edits went to one side only.

**Design.** The qualify row and `cli.COMMANDS` take `--protocol`, and the verify row lists `[--fixture]`. A test parses 08 §2's table and requires the same commands with the same required and optional options as `cli.COMMANDS`. Rejected: generating one from the other (the table also carries the refusals, which are prose).

**Push through.** Both rows fixed in slice 5c. Replayed: with the original qualify row put back, the test fails; with the fix, it passes.

**Never again.** `tests/test_cli.py::test_the_command_table_matches_08` (P-0036), under `check:unit-tests`.

## P-0037: The training code imported PEFT with Kaggle's torchao 0.10.0 installed, which PEFT 0.21.2 refuses; the local copy of CI's environment had lost torchao to an earlier notebook test, so the run before pushing passed

- Status: guarded
- Found: 23 December 2026, after 11:04 (the slice 5c commit, when `gh run list` showed it), by CI: the notebook job for commit `4863e22` failed `check:unit-tests` at 10:58 (07:58 UTC in its log) with six training tests failing
- Area: `src/arabic_poetry/training/loop.py`, `tools/check.py`, the local copy of CI's notebook environment

**Identify.** The job log, read through `gh api .../actions/jobs/<id>/logs`, shows `ImportError: Found an incompatible version of torchao. Found version 0.10.0+cpu, but only versions above 0.16.0 are supported`, raised by PEFT 0.21.2 while building LoRA layers. The same tests had passed in Claude's local copy of that environment, which turned out to have no torchao at all.

**Diagnose.** Two causes. First, P-0008's class in a new place: the Kaggle image's torchao makes PEFT refuse LoRA, and only the smoke notebook handled it, by uninstalling torchao; the package's training code did nothing. Second, the smoke notebook's local test runs that uninstall against the interpreter that runs the checks, so after the first `check.py --notebook` run the local copy no longer matched the pins, and every later run passed without torchao. P-0034's guard (run in a copy of CI's environment) was only as good as the copy. Reproduced here after reinstalling torchao 0.10.0: the same `ImportError` in `tests/training/`.

**Design.** `wrap_lora` hides an installed torchao that nothing has imported yet (`sys.modules["torchao"] = None`, so `importlib.util.find_spec` returns None and PEFT sees no torchao); nothing in the package uses it, and on Kaggle this removes the need to uninstall it. `check:environment-pins` runs first with `--notebook` and fails when any pinned package is missing or at another version, naming the reinstall command. Rejected: uninstalling torchao from library code (a side effect on the user's environment) and pinning PEFT below 0.21 (Kaggle's image has 0.21.2).

**Push through.** With torchao 0.10.0 reinstalled locally, the training tests fail without the fix and pass with it; `check.py --notebook` passes on the pinned copy, and a second run right after reports `torchao missing` from `check:environment-pins` (replayed 23 Dec).

**Never again.** The training tests run in CI's notebook job with torchao 0.10.0 installed, which is the original failure; `check:environment-pins` refuses a drifted copy of that environment (P-0037).

## P-0038: Stopping a run by a process pattern matched the shell that ran the stop command

- Status: guarded
- Found: 23 December 2026, just after Yahia's message of 15:22 asking to stop, by Claude, from the stop command's exit status 143
- Area: stopping background runs (here the Wikisource fetch on Yahia's Mac workspace), `tools/corpus/fetch_wikisource.py`

**Identify.** To stop the detached fetch, Claude ran `pids=$(pgrep -f "fetch_wikisource.py --out"); kill $pids` through `bash -c`. The pattern was also in that shell's own command line, so pgrep returned the shell's PIDs (1 and 2 in the workspace's process namespace) and the kill ended the stop command itself (exit 143). The fetch was not running any more, and the workspace answered the next command, so nothing else was hit. On a machine with other processes, the same command could have killed the wrong one.

**Diagnose.** A process was chosen by a text pattern instead of by the identity recorded when it started. `pgrep -f` searches every command line, including the one of the shell that runs it whenever the pattern is written there. The fetcher recorded no PID, so a pattern was the only handle left.

**Design.** A program that may run in the background writes its PID to a file while it runs, and a stop uses that PID. Rule 16 in `CLAUDE.md`: never stop a process by a `pgrep`/`pkill` pattern. Rejected: the `[f]oo` bracket trick, which avoids the self-match but still picks processes by text.

**Push through.** `tools/corpus/fetch_wikisource.py` writes `fetch.pid` with its own PID for the length of a run and removes it at the end. The test reproduces the original command's form, `bash -c 'pids=$(pgrep -f "<pattern>"); ...'`, and shows that it lists the searching shell even when nothing else matches.

**Never again.** `tests/test_fetch_wikisource.py` (the PID file, and the replay of the self-matching pattern), run by `check:unit-tests`, and rule 16 in `CLAUDE.md`.

## P-0039: The tag-order probe read kinds only from the example line's own tags, so it could not find an order

- Status: guarded
- Found: 23 December 2026, by Claude, reading the first CPU run's report (written 12:48 UTC, 15:48 in Qatar)
- Area: the Fanar-2-Diwan notebook's probe (D-0037), now `src/arabic_poetry/generation/fanar.py`

**Identify.** The probe continues the model card's two example lines and counts the order in which the model writes the meter, era, topic and poet tags. The report said `"orders": {}` and `"order_from": "default"`: no order found, and the notebook fell back to the configured order without saying why. The samples in the same report show 15 complete four-tag runs, every one in the order meter, era, topic, poet.

**Diagnose.** The probe knew a tag's kind only if the tag appeared in the example line. Continuing freely, with the card's repetition penalty, the model writes new tags on every line (another meter, era, topic and poet each time), so no run matched. The check had never been seen to succeed before it was relied on: the class of P-0018.

**Design.** Read each tag's kind from the model's own lists (`poem_generation_metadata.py`: meters, topics, and the eras of `era_map`), copied by script into `configs/external/fanar-2-diwan.yaml`, and count every run of four tags that are one of each kind. Rejected: dropping the probe and keeping only the configured order, because each run's report would then carry no evidence of the order.

**Push through.** `fanar.tag_kind` and `fanar.tag_orders` read the run's four samples as 15 runs of meter, era, topic, poet. The configured order is unchanged, since it was already that one.

**Never again.** `tests/generation/test_fanar.py::test_order_is_read_even_when_every_line_changes_its_tags` replays the case: a continuation whose lines change their tags. It shows that the first probe's reading finds nothing there and that `tag_orders` finds both runs. It runs in `check:unit-tests` where torch is installed, and in CI's notebook job.

## P-0040: Told Yahia the verifier's fails were reliable, from four hand-checked bayts, against a recorded count that says otherwise

- Status: guarded
- Found: 23 December 2026, by Claude, at 18:36, reading Yahia's friend's marks (H-006) against the verifier's verdicts
- Area: how the verifier's verdicts are described in reports and messages (D-0036, D-0038)

**Identify.** After the final Fanar run, Claude wrote to Yahia that the verifier's broken verdicts are reliable, because it had scanned by hand the 4 fails in the model card's sample and all 4 were broken. The trials report said a fail "means no reading of the bayt scans". The friend's marks contradict both. Of the bayts he marked as scanning, the verifier failed 5. Two of those he scans only in the first half, but three scan as whole bayts by Claude's hand scansion: 04.0.3, 04.1.4 and 07.0.3. Each needs a reading CAMeL Tools does not propose, such as «وَرَوَّى» with its shadda. D-0036's own measurement already said so: on Shawqi's ṭawīl poem without marks, the same rule fails 82 of 260 bayts, every one of them real verse.

**Diagnose.** A claim about the verifier's error rate rested on 4 bayts (rule 2: count before you claim). A recorded count that answered the question better was not consulted. "Fail" means that no reading the provider proposed scans, not that no reading scans. That holds on bare text above all, where the provider's analyses often lack the poetic form.

**Design.** Every report that explains the verdicts gives the measured rates next to them, read from the measurement file, not typed. On real verse without marks the rule passes 88, fails 82 and abstains on 90 of 260 bayts, and passed 0 of 1,154 checks in the wrong meter (D-0036). So a pass is strong evidence and a fail is weak. The friend's marks are now a measurement of their own (`2026-12-23-friend-vs-verifier.md`). Rejected: dropping "fail" from the reports, because it still means that every proposed reading was tried and none scans, and that is worth showing.

**Push through.** `fanar_trials_report.py` now reads the 88, 82 and 90 from `2026-12-23-reading-rules-shawqi.json`. Its guidance says a fail is weak evidence, and it gives the friend's counts. The README's results say the same. Claude corrected its message to Yahia.

**Never again.** `tests/test_fanar_outputs.py` (`test_reports_give_the_measured_rates_with_the_verdicts`, run by `check:unit-tests`) rebuilds the trials report from its committed counts. It fails if the guidance explains a fail without the false-rejection count read from D-0036's measurement, and it replays the original sentence to show that sentence alone fails.

## P-0041: Blamed a wrong-meter pass on one suspicious reading without looking at the reading that passed

- Status: guarded
- Found: 23 December 2026, by Claude, a few minutes after 19:00 (the rerun's report file is stamped 19:00; the entry was written at 19:20), rerunning the measurement with CATT's unmarked readings dropped
- Area: measurements of the diacritizer (D-0040)

**Identify.** In the first CATT run, one wāfir bayt by Shawqi (bayt 47 of «أنادي الرسم») passed as ṭawīl. CATT had left the final kāf of «عبادك» without a mark, and the prosodic writer reads an unmarked letter as sākin. Claude took that for the cause and wrote it into a test docstring as the replay of the mistake. Dropping CATT's unmarked readings left the pass in place: it came from other readings. The docstring was corrected before any commit.

**Diagnose.** A cause was named from a plausible mechanism, not from the reading that actually scanned (rule 1). The measurement reported only counts, so the evidence that would have shown the cause was never printed.

**Design.** For every wrong-meter pass, the measurement reports how the diacritizer took part: the words it alone could read, and how many of its readings are inside the reading that scans. Rejected: printing the passing text, because the Shawqi files stay out of Git (D-0002).

**Push through.** `try_diacritizer.attribution()` adds both counts to each pass in `2026-12-23-catt-readings-shawqi.json`. For bayt 47: one word read only by CATT, and two of CATT's readings in the reading that scans. So CATT took part, and the unmarked kāf did not. The measurement report and D-0040 say so.

**Never again.** `tests/verification/test_diacritizer.py` (`test_a_wrong_meter_pass_is_blamed_on_the_reading_that_scans`, run by `check:unit-tests`) builds a pass with a suspect diacritizer reading present but unused and checks that it is not blamed, then one where the diacritizer supplies the scanning word and checks that it is counted.

## P-0042: Reported a half the friend quoted as a half he had corrected

- Status: guarded
- Found: 23 December 2026, by Claude, at 19:22, reading the whole poem around bayt 06.0.2 for D-0040
- Area: reports of Yahia's friend's marks (H-006)

**Identify.** The friend-vs-verifier report said he "corrected some first halves so that they scan", and listed «ما مثله إن كان حظي نافعي» (06.0) with two real corrections. That half is the model's own first half of bayt 06.0.1, letter for letter. His note names it as the only part of that poem that scans. The same misreading was about to go into D-0040 and H-009, as "a full ʿajuz offered in place of" bayt 06.0.2.

**Diagnose.** The notes were read and sorted by eye, and the quotes were not compared with the poems they came from (rule 2: count before you claim).

**Design.** The comparison tool sorts every line of his notes by comparing it with the halves of that poem: the same letters is a quote, at least 0.6 similar is a rewrite, anything else is a comment. The report prints both lists from that.

**Push through.** `compare_friend_marks.note_halves()` writes them into the JSON and the report. It finds two rewrites, 05.1 and 08.1, and one quote, 06.0. The three friend reports were rebuilt, and the history has a correction line.

**Never again.** `tests/test_friend_notes.py` (run by `check:unit-tests`) replays the original claim against the committed marks and poems: the 06.0 half must come out as a quote, not a correction, and the rebuilt report must list it as a quote.

## P-0043: A notebook builder wrote a notebook over an experiment config

- Status: guarded
- Found: 23 December 2026, by Claude, at 19:25, in `git status` before a commit
- Area: the notebook builders (D-0017)

**Identify.** To rebuild the one-example notebook, Claude ran `build_kaggle_survey.py configs/experiments/one-example-survey.yaml`. The builder's usage is `[output.ipynb] [config]`, so it wrote the notebook over the config (446 lines changed). `git status` showed the change before any commit, and `git checkout` restored the file.

**Diagnose.** The builders took any first argument as the output path and wrote to it without a check. A positional output path that can silently overwrite a tracked file is the cause; the slip in the arguments only triggered it.

**Design.** Every builder takes its output path from one helper that refuses anything not ending in `.ipynb`, before writing. Rejected: named arguments, because `tools/check.py` and the runbooks call the builders positionally and would all change.

**Push through.** `tools/notebooks/nb_output.py` (`output_path`) is used by the survey, Fanar and smoke builders. The same command now exits with "refusing to write a notebook" and leaves the file as it was. All four notebooks were rebuilt the right way.

**Never again.** `tests/test_notebook_output.py` (run by `check:unit-tests`) runs each builder with a copy of the one-example survey's config as its only argument, the exact mistake, and checks that it is refused and the copy unchanged.

## P-0044: Quoted a UTC time as Qatar time in a history line

- Status: guarded
- Found: 23 December 2026, by Claude, at 21:19, rereading the line before committing it
- Area: times in the records (rule 15, P-0024)

**Identify.** A history line said the studio was checked on "the studio's poem of 18:04". The poem was written at 18:04:40 by `date -u`, which is 21:04 in Qatar, the zone of every time in the records. The line was corrected before the commit.

**Diagnose.** `stamp.py` writes `21:19` in Qatar time and refuses a typed time later than the clock, but a time quoted in the text from another clock passes that check when it is earlier. The shell commands read the clock with `date -u`, so a time copied from their output is UTC.

**Design.** Any time quoted in prose comes from `stamp.py` too: `stamp.py now` prints the Qatar clock, and `stamp.py now <HH:MM[:SS]>Z` converts a UTC time from a log or `date -u`, with the Qatar offset, not the machine's zone. A time without its zone is refused. Rejected: guessing from the text which times are UTC.

**Push through.** `tools/stamp.py` has `now` and `qatar()`. Converting 18:04:40Z gives 21:04 under UTC, Los Angeles and Qatar machine zones. Rule 15 in `CLAUDE.md` says to quote times through it.

**Never again.** `tests/test_stamp.py` (`test_a_utc_time_is_quoted_as_qatar_time_whatever_the_machines_zone`, run by `check:unit-tests`) converts the original 18:04:40Z under three machine zones and refuses a time given without its zone.

## P-0045: Two sākins left together before hamzat al-waṣl, so such halves could never scan

- Status: guarded
- Found: 23 December 2026, by Claude, by 21:47 (its estimate's time; this entry at 21:59), testing the prosodic writer while measuring real verse from the Wikisource pages
- Area: prosodic writing (03 §4, PW03)

**Identify.** After a word ending in a sākin, PW03 dropped the next word's hamzat al-waṣl and left the two sākins together: «مِنْ + الْبَيْتِ» was written مِنْلْبَيْتِ (100101), «قَدْ + انْتَهَى» قَدْنْتَهَى, «رَجُلٌ + الْيَوْمَ» with tanwīn's nūn sākin before the lām. No foot has two sākins in a row, so any reading with such a junction failed. CAMeL Tools gives «مِنْ» with its sukūn, and poets often leave the sukūn unwritten, so this struck bare and marked text alike.

**Diagnose.** The rule table had PW05 for a long vowel before waṣl but nothing for a final sākin consonant: the design's table missed the rule that Arabic never lets two sākins meet across words, and the code followed the table.

**Design.** PW13: the final sākin takes a short vowel, kasra by default, fatha for مِنْ before the article, ḍamma for mīm al-jamʿ and a plural wāw after fatha. Only that letter's 0 becomes 1. The vowel shown in the prosodic writing follows the same choice.

**Push through.** `prosody.write_word` sets `vocalize_prev` and the junction carries the word's `tail`; `readings.half_patterns` and `write_words` apply it. The design table (03 §4) has PW13, with its Arabic rendering in the review packet.

**Never again.** `tests/verification/test_prosody.py` (`test_a_final_sakin_takes_a_vowel_before_hamzat_al_wasl`, run by `check:unit-tests`) replays the six original junctions and checks that no pattern has two sākins in a row.

## P-0046: The plural wāw after fatha read as a consonant before ā

- Status: guarded
- Found: 23 December 2026, by Claude, between 21:47 and 21:59 (this entry), checking PW13 on «اشْتَرَوْا»
- Area: prosodic writing (PW06, PW10)

**Identify.** A consonant before a long ā takes fatha, and the alif fāriqa after a plural wāw was taken for that ā: «رَمَوْا» was written رَمَوَ (111) instead of the diphthong رَمَوْ (110), even with the sukūn written on the wāw.

**Diagnose.** The "consonant before ā" branch ignored both a written sukūn and the fact that a final alif after wāw is PW06's silent alif.

**Design.** The branch skips a wāw or yāʾ with a written sukūn, and a wāw whose following alif is the word's final alif after it (PW06 drops it). A wāw with its own written fatha before a dual alif («دَعَوَا») is unchanged.

**Push through.** `prosody.write_word`; «رَمَوْا» is 110, «اشْتَرَوْا الضَّلَالَةَ» takes ḍamma on the wāw by PW13.

**Never again.** `tests/verification/test_prosody.py` (`test_the_plural_waw_after_fatha_is_a_diphthong_and_takes_damma_before_wasl`, run by `check:unit-tests`) replays «رَمَوْا» and «اشْتَرَوْا».

## P-0047: Words like «كَانَ» and «لَا» read as a proclitic plus hamzat al-waṣl, dropping their ā

- Status: guarded
- Found: 23 December 2026, by Claude, between 21:53 (the run after PW13) and 21:57 (the run with its fix); this entry at 21:59, tracing why PW13 changed verdicts on real verse
- Area: prosodic writing (PW03), every meter verdict before this fix

**Identify.** A word starting with و ف ب ك ل and a fatha before an alif was read as a proclitic followed by hamzat al-waṣl, and PW03 dropped the alif: «كَانَ» was written كَنَ (11 instead of 101), «بَابُ» بَبُ, «فَازَ» فَزَ, «لَا» لَ. These are among the commonest words in verse. Some bayts passed through readings this misreading made fit, which is how it was noticed: PW13 changed 47 of 120 poems' even-bayt verdicts from pass, and the passes it removed were built on such readings.

**Diagnose.** `_wasl_index` checked, for a word-initial alif, that the next letter has no vowel (the mark of hamzat al-waṣl), but not for an alif after a proclitic.

**Design.** After a proclitic, the alif is hamzat al-waṣl only when another letter follows it and that letter has no vowel (بِاسْمِ، كَالْبَدْرِ، فَاسْتَقِمْ). Before a vowelled letter, or at the end of the word, it is a long ā.

**Push through.** `prosody._wasl_index`. The earlier verdicts and measurements were made with the misreading; the measurements after this fix say so.

**Never again.** `tests/verification/test_prosody.py` (`test_a_long_a_after_a_proclitic_letter_is_not_hamzat_al_wasl` and `test_hamzat_al_wasl_after_a_proclitic_is_still_dropped`, run by `check:unit-tests`) replays «كَانَ», «بَابُ», «لَا» and «وَادٍ», and keeps the true waṣl cases.

## P-0048: «لاَ» typed with its fatha on the alif read as لْاَ

- Status: guarded
- Found: 23 December 2026, by Claude, between 21:53 and 21:57, as P-0047 (this entry at 21:59), tracing the same verdict changes as P-0047
- Area: reading the written marks (prosody.units)

**Identify.** Poets' and editors' text types the lām-alif ligature's fatha after the alif («لاَ», 333 times in the Wikisource bayts). It was read as a bare lām and an alif with a vowel, لْاَ (01), so the word never scanned, and the written fatha conflicted with every provider reading «لَا».

**Diagnose.** `units()` attached each mark to the letter before it in the text, and a plain alif cannot carry a vowel of its own except at the start of a word.

**Design.** A fatha on a plain alif after a bare letter moves to that letter. A word-initial alif keeps what was written (PW03 and hamza handling decide it).

**Push through.** `prosody.units`; «لاَ» is لَا (10), «وَلاَ» وَلَا.

**Never again.** `tests/verification/test_prosody.py` (`test_a_fatha_typed_on_the_alif_of_la_belongs_to_the_lam`, run by `check:unit-tests`) replays «لاَ» and «وَلاَ».

## P-0049: The long ā of «الله» lost after a proclitic and waṣl

- Status: guarded
- Found: 23 December 2026, by Claude, at 21:59, checking P-0047's fix on «وَاللَّهِ»
- Area: prosodic writing (PW07)

**Identify.** PW07 adds the unwritten long ā of «الله», «الرحمن», «هذا» and others. It matched the word list only at the start of the word or after a proclitic without waṣl, so «وَاللَّهِ», «بِاللَّهِ» and «فَاللَّهُ» lost the ā: وَلْلَهِي (10110) instead of وَلْلَاهِ (10101).

**Diagnose.** The match did not start at the waṣl alif when a proclitic came before it.

**Design.** The list is also matched from the waṣl alif.

**Push through.** `prosody.write_word`; the three words now carry PW07.

**Never again.** `tests/verification/test_prosody.py` (`test_the_long_a_of_allah_after_a_proclitic`, run by `check:unit-tests`) replays «وَاللَّهِ» and «بِاللَّهِ».

## P-0050: An alif before a doubled letter not taken for hamzat al-waṣl, so «الَّذِي» never scanned

- Status: guarded
- Found: 23 December 2026, by Claude, at 22:03, counting in the Wikisource bayts which words P-0047's first fix changed
- Area: prosodic writing (PW03), every bayt with «الَّذِي»، «الَّتِي»، «اتَّقَى» and similar words

**Identify.** The writer took a word-initial alif for hamzat al-waṣl only when the next letter has no vowel. A doubled letter carries one, so «الَّذِي» was written اْلْلَذِي (00110), and «اتَّقَى»، «اتِّقَاءُ»، «ادِّكَارٌ» the same way: two sākins at the start of the word, which no foot allows. The relative pronouns are among the commonest words in verse: 299 word-initial occurrences in the marked Wikisource bayts, 290 of them «الَّذِي»، «الَّتِي»، «الَّذِينَ» and their spellings (counted 23 Dec). P-0047's first fix, not yet committed, carried the same test to the alif after a proclitic, so «وَالَّذِي» and «وَاتَّقُوا» lost the waṣl reading they had.

**Diagnose.** The first half of a doubled letter is sākin, which is exactly what follows hamzat al-waṣl. The test looked only at the written vowel.

**Design.** The letter after a waṣl alif starts sākin when it has no vowel or has a shadda. After a proclitic with fatha (وَ، فَ، كَ) an alif before a doubled letter is therefore waṣl: 37 of the 38 such words in the marked bayts are (the other is «وَانّا», with an unwritten hamza). Rarer root words with a long ā before a doubled letter after the same letters, such as «كَافَّة», are now misread; the proclitic بِ always has kasra, so ب with fatha («بَارٌّ») keeps its ā. The merged lām of «الَّذِي» counts as the article for the vowel of a pronounced waṣl (أَلْلَذِي) and for PW13 after «مِنْ» (مِنَلْلَذِي).

**Push through.** `prosody._wasl_index` and `prosody._starts_sakin`, and the `article` test in `prosody.write_word`.

**Never again.** `tests/verification/test_prosody.py` (`test_hamzat_al_wasl_before_a_doubled_letter` and `test_min_takes_fatha_before_the_merged_article_lam`, run by `check:unit-tests`) replays «الَّذِي» in the middle and at the start of a half, «اتَّقَى», «وَالَّذِي», «وَاتَّقُوا» and «بَارٌّ»; each failed with the fix removed.

## P-0051: A doubled wāw or yāʾ taken for a long vowel, so «العَدُوّ» was read without its vowel

- Status: guarded
- Found: 23 December 2026, by Claude, at 22:21, reading bayt by bayt a ṭawīl poem of al-Aʿshā that the checker labelled "neither"
- Area: reading the written marks (readings.fully_marked, the mark-led expansion)

**Identify.** A word whose every consonant carries a mark is read as written, without the provider (D-0027). A wāw after ḍamma and a yāʾ after kasra need no mark, as long vowels, and the test let them go unmarked also when they carry a shadda. A doubled wāw or yāʾ is a consonant, and editors often write its shadda without the vowel, so «العَدُوّ» and «قُضَاعِيّةً» counted as fully marked and the doubled letter was written with no vowel: وْوْ، يْيْ, two sākins that never scan.

**Diagnose.** The long-vowel exemption did not look at the shadda.

**Design.** The exemption holds only without a shadda. Such a word now takes the provider's agreeing readings, or the mark-led expansion when it has none.

**Push through.** `readings._needs_mark`, used by `fully_marked` and the expansion's slots.

**Never again.** `tests/verification/test_lenient_rule.py` (`test_a_doubled_waw_or_ya_needs_its_vowel`, run by `check:unit-tests`) replays «العَدُوّ» and «قُضَاعِيّةً» and keeps a long ū and ī exempt; it failed with the fix removed.

## P-0052: The mark-led expansion gave sukūn to a word's first letter and to a doubled letter inside it

- Status: guarded
- Found: 23 December 2026, by Claude, at 22:21, listing the readings of the words in P-0051's poem
- Area: readings (the mark-led expansion, D-0036)

**Identify.** For a word with no agreeing analysis, the expansion gives each unmarked letter every short vowel and sukūn. It gave sukūn also to the word's first letter («أْبَكْرَ») and to a doubled letter inside the word («النّْاكُو»). No Arabic word starts with a sākin, and the second half of a doubled letter always has a vowel. The first kind adds a pattern that a wrong reading can make fit (a lone 0 after a word ending in a vowel), so it can let a wrong half pass.

**Diagnose.** The expansion treated all unmarked letters alike.

**Design.** Those two positions take a short vowel only. A doubled letter at the end of a word still may take sukūn (the pause at the end of a half).

**Push through.** `readings._slots` gives each slot its allowed marks; `expansions` uses them.

**Never again.** `tests/verification/test_lenient_rule.py` (`test_the_expansion_never_makes_the_first_letter_or_an_inner_doubled_letter_sakin`, run by `check:unit-tests`) replays «أبَكْرَ» and «النّاكُو»; it failed with the fix removed.

## P-0053: PW07 missed the unwritten long ā of «لَكِنَّهُ», «إِلَهِي», «هَكَذَا» and others

- Status: guarded
- Found: 23 December 2026, by Claude, at 22:21, reading the failing halves of the same poem («وَلكِنّهُمْ»)
- Area: prosodic writing (PW07)

**Identify.** PW07 adds the long ā that is pronounced but not written. Its word list matched only a whole word, so a pronoun suffix lost the ā: «لَكِنَّهُ» was written لَكِنْنَهُو (110110) instead of لَاكِنْنَهُو. Two proclitics hid the word (وَلَكِنَّهُمْ). هذي، هكذا، هؤلاء، أولئك، إله and اللهم were not on the list. Counted in the Wikisource bayts (23 Dec): 79 suffixed لكنّ, 71 forms of إله, 31 هذي, 11 هكذا, 10 أولئك, 8 ذلكم, 2 اللهم.

**Diagnose.** The list was written from the design's examples and never counted against real verse.

**Design.** The missing words, and لكنّ، ذلك and إله with their pronoun suffixes, as exact forms (so «إِلْهَامٌ» and «لُكْنَةٌ» are untouched); the list is also matched after one of two proclitics.

**Push through.** `prosody.PW07_WORDS` and its match in `prosody.write_word`. The design's PW07 row names the words.

**Never again.** `tests/verification/test_prosody.py` (`test_unwritten_long_a_in_words_the_list_missed` and `test_words_that_only_start_like_the_list_keep_their_letters`, run by `check:unit-tests`) replays ten forms; each failed with the fix removed.

## P-0054: «بن» between two names read «بِن», and a word-initial sukūn written as it stands

- Status: guarded
- Found: 23 December 2026, by Claude, at 22:24, reading bayt by bayt a ṭawīl poem of al-Farazdaq that the checker labelled "neither" («يَزِيدُ بنُ المُهَلّبِ»)
- Area: readings (the analyzer's readings of «بن») and prosodic writing (PW03)

**Identify.** Between two names «ابن» is written without its alif and read with its bāʾ sākin: «يَزِيدُ بْنُ الْمُهَلَّبِ». CAMeL Tools reads «بن» as Modern Standard Arabic does, «بِنُ», or «بُنّ», so every half with it failed. When a poet wrote the sukūn («بْنِ»), the writer kept the word-initial sākin as it stands, so after a long vowel or a sākin the half still could not scan. Counted in the Wikisource bayts (23 Dec): «بن» 249 times.

**Diagnose.** The analyzer follows modern usage, and the writer assumed every word starts with a vowelled letter or a written alif.

**Design.** «بن» takes the readings «بْنُ، بْنَ، بْنِ» in place of the analyzer's. No word starts with a sākin, so a written sukūn on a word's first letter means an unwritten hamzat al-waṣl, and the writer treats it as one: dropped after a word (with PW05 and PW13), pronounced with kasra at the start of a half (إِبْنُ).

**Push through.** `readings.CLASSICAL` in `readings.propose_readings`, and `prosody.write_word`.

**Never again.** `tests/verification/test_lenient_rule.py` (`test_ibn_between_two_names_has_a_sakin_ba`, run by `check:unit-tests`) replays «بنُ» with a provider that reads it as CAMeL Tools does, and «يَزِيدُ بْنُ الْمُهَلَّبِ», «عِيسَى بْنُ مَرْيَمَ» and «بْنُ» at a half's start; it failed with the fix removed.

## P-0055: The mark-led expansion gave a consonant before a long ā a mark other than fatha

- Status: guarded
- Found: 23 December 2026, by Claude, at 22:24, reading the same poem («فَتُخاءٌ» read فَتُخْاءُنْ)
- Area: readings (the mark-led expansion, D-0036)

**Identify.** A consonant before a long ā always has fatha, but the expansion offered every mark, so «فَتُخاءٌ» gave فَتُخْاءٌ with a sākin before the ā, and kasra and ḍamma readings that no word has.

**Diagnose.** The same gap as P-0052: the expansion did not use what the letters around a slot fix.

**Design.** Before an alif that is surely a long ā (the word's last letter, or before a vowelled letter) the slot takes fatha only. Before a letter that may start sākin the alif may be hamzat al-waṣl (بِاسْمِ), so the slot keeps every mark.

**Push through.** `readings._slots`.

**Never again.** `tests/verification/test_lenient_rule.py` (`test_a_consonant_before_a_long_a_takes_fatha_in_the_expansion`, run by `check:unit-tests`) replays «فَتُخاءٌ» and keeps «بِاسْمِ»; it failed with the fix removed.

## P-0056: Every bayt checked alone was taken for the poem's first bayt, so taṣrīʿ was allowed in every bayt

- Status: guarded
- Found: 23 December 2026, by Claude, at 22:34, asking why bare wāfir bayts of al-Mutanabbī and Jarīr passed ṭawīl in the Wikisource measurement
- Area: the studio's per-bayt verdicts and its choice among attempts (D-0041), the Fanar assessment, and the Shawqi and Wikisource measurements

**Identify.** Only the first bayt of a poem may have taṣrīʿ, its ṣadr ending like the ḍarb (03 §7), and the meter checks allow it for the first bayt of the list they are given. The studio, `assess_fanar.py`, `try_diacritizer.py`, `verify_shawqi.py`, `try_reading_rules.py`, `assess_one_example.py` and `verify_wikisource.py` checked each bayt alone, as a list of one, so every bayt was a first bayt. A wāfir bayt read with a stray tanwīn and «بلا» as «بِلًّا» then passed ṭawīl through its maḥdhūf ḍarb, which the ṣadr may copy only in a first bayt. The precision and recall figures in the README (1 wrong-meter pass in 1,154 checks on Shawqi; 151 of 260 ṭawīl bayts passing) were measured this way.

**Diagnose.** A one-bayt list cannot say where the bayt stands in its poem, and the checks had no way to be told.

**Design.** `meter.check_meter`, `meter.check_meter_existential` and `verifier.verify` take `starts_poem`: False checks the given bayts as later bayts. Every caller that checks one bayt passes it from the bayt's place. The studio's chooser and the measurements are rerun.

**Push through.** `meter.py`, `verifier.py`, `studio/app.py` and the seven tools.

**Never again.** `tests/verification/test_meter.py` (`test_tasri_counts_only_in_the_poems_first_bayt` and, for the class of the mistake, `test_every_single_bayt_check_says_whether_the_bayt_starts_the_poem`, which fails on any call in `src/` or `tools/` that checks a one-bayt list without `starts_poem`; both run by `check:unit-tests`). Each failed with the fix removed.

## P-0057: A Fanar run started beside two measurement runs on two cores, and wrote nothing in 28 minutes

- Status: guarded
- Found: 23 December 2026, by Claude, at 23:57, checking the four-attempt trial started at 23:27
- Area: running torch on this workspace (`tools/measurements/fanar_trials.py`)

**Identify.** The trial was started while two `verify_wikisource.py` runs held the two cores (load average 7.45). In 28 minutes it used 27 minutes of CPU and wrote no poem; alone, the same run writes a poem every 81 seconds on average (2,600 seconds for 32). It was stopped by its recorded PID.

**Diagnose.** Torch was set to two threads, one per core; beside other busy processes its threads wait for each other and spin, so the CPU it used did almost no work. Starting it then was a scheduling mistake: the cost of sharing the cores was assumed to be a slowdown in proportion, not a near stop.

**Design.** A run that uses torch refuses to start while the load average is above the cores less a half, unless told `--share-cpu`, which runs it on one thread.

**Push through.** `tools/measurements/cpu_guard.py`, called by `fanar_trials.py`.

**Never again.** `tests/test_cpu_guard.py` (run by `check:unit-tests`) replays the load and cores of the stopped run; it fails without the guard.

## P-0058: The stamp tool could not cross midnight

- Status: guarded
- Found: 24 December 2026, by Claude, at 00:08, about to fill the two estimates written the evening before (their rows say when)
- Area: `tools/stamp.py` (rule 15), the estimates' actuals and the history

**Identify.** `stamp.py actual` looked only for a pending row dated today, and its minutes were today's clock less the row's `written at`, so a row written before midnight could not be filled after it, or would have had negative minutes. Its clock check also refused any time of the evening before written after midnight: a bare 23 Dec 23:31 read as later than 24 Dec 00:31. The history had the same gap: `history` appended under the last day's heading whatever the date, and refused the evening's last events, because their times of day were later than the clock's.

**Diagnose.** The tool compared times of day without their dates; work overnight had never crossed midnight before.

**Design.** `actual` also finds a pending row dated yesterday and counts minutes from that row's date and time. A time filled from the since placeholder (the row's own `written at`) comes from evidence, and a time written after its day and month names its day, so neither is checked against today's clock; a bare typed time still is. `history` opens a new day's section by itself, and `history --yesterday` appends an event of the evening before, its times from evidence, while that day's section is still the last.

**Push through.** `tools/stamp.py` (`actual`, `fill`, `history`).

**Never again.** `tests/test_stamp.py` (`test_an_estimate_written_before_midnight_is_filled_after_it`, run by `check:unit-tests`) replays a 23 December row filled at 24 Dec 00:31, and keeps refusing a bare time of the evening before; `test_the_history_opens_a_new_day_and_takes_yesterdays_events_only_before_it` replays the history after midnight. Both fail without the fix.

## P-0059: CI stopped running on 23 Dec 16:56, and eight hours of pushes went unchecked by it

- Status: guarded
- Found: 24 December 2026, by Claude, at 00:13, listing the CI runs of the last push
- Area: CI (`.github/workflows/checks.yml`), every push since commit 57e661f

**Identify.** Every CI run since commit 57e661f (23 Dec 13:56 UTC, 23 Dec 16:56 in Qatar) failed within ten seconds: thirty runs, among them a99cc9d's. Each run's annotation says "The job was not started because recent account payments have failed or your spending limit needs to be increased". The commits were checked only locally, on Linux, so tonight's changes have not been tested on Windows (rule 4, P-0019). The last successful run is 03f4113's (23 Dec 12:05 UTC).

**Diagnose.** The pushes never looked at CI's result: a failure that took seconds looked the same as no news. Each commit was also pushed to two branches, and each push ran the whole matrix, so the account's minutes went twice as fast (cause of the limit not shown; the account's billing page would say).

**Design.** `tools/ci_status.py <commit>` waits, bounded, for the commit's check runs and prints each conclusion with the annotation of any failure; CLAUDE.md says to run it after every push. CI runs on pushes to `main` only, since the working branch is pushed with the same commit. The account's limit is Yahia's to change (H-012).

**Push through.** `tools/ci_status.py`, `CLAUDE.md`, `.github/workflows/checks.yml`, and hand-off H-012.

**Never again.** `tests/test_ci_status.py` (run by `check:unit-tests`) replays the response for a99cc9d, whose runs never started, and checks the reason is reported.

## P-0060: D-0044's trials measured primes the studio does not use, and the studio kept a real ʿajuz as its own

- Status: guarded
- Found: 24 December 2026, by Claude, comparing the studio's prime bank with the poems the trials' primes came from
- Area: generation: the studio's priming (D-0044, `Studio.write`), `tools/measurements/fanar_trials.py`, `tools/corpus/build_prime_bank.py`

**Identify.** D-0044's trials primed each request with one bayt from `tools/measurements/choose_primes.py`: the first bayt of the shortest poem that the checker labels in the request's meter (28 of the 32 poems had one). The studio instead picks any of the 178 first bayts in its bank by the request's seed (`primes.pick`), labelled or not; 29 of them come from poems of 30 bayts or more, among them the muʿallaqa of Imruʾ al-Qays (78 bayts) and Lāmiyyat al-ʿArab (69), which `choose_primes.py` kept out on purpose. So D-0044's numbers were not the studio's. Measured: after each of the 29 long-poem entries, written as the studio writes, none of the 116 halves repeated its poem or any Wikisource half (`tools/measurements/prime_copy_risk.py`, 590 s). Then the primed four-attempt trial with the studio's own primes: meter 93 / 1 / 2 and rawī 86 / 5 / 5 of 96 bayts, but one ʿajuz of 192 halves repeats a real one word for word. In request 07, draw 2, after the first bayt of a two-bayt poem (Wikisource page 64395), the model wrote that poem's second ʿajuz, «إن المحب لمن يحب مطيع», and the chooser kept it on the first try, since a real bayt passes both checks.

**Diagnose.** Two tools chose primes by two rules, written an hour apart, and D-0044 was recorded from the first while the studio shipped the second; nothing tied the trials to the studio's choice. The chooser rewards bayts that pass, and nothing in the studio knew real verse, so a remembered bayt was the easiest pass. Length was the wrong guard against remembered verse: the copy came after a two-bayt poem.

**Design.** One plan for both: `Studio.plan` picks the bank's bayt with `primes.pick` and builds the chooser, and `Studio.write` and `fanar_trials.py` both take them from it (`--primes=` is gone). The bank, now format 2, keeps every half of the pages it was built from and each entry's own poem, folded (`arabic_poetry.generation.copies`, which `copy_check.py` now uses too). The chooser ranks an attempt that repeats one of those halves, or comes within two letters of a half of the prime's own poem, below every other, and never stops on it; a kept copy is flagged in the answer and on the page. A bank of the old format is refused with the command to build it again. Not chosen: keeping long poems out of the bank (the copy came after a short one), or famous poems (no measure of fame).

**Push through.** `Studio.plan`, `Studio.copied`, the chooser's copy rank, the `copied` flag and the page's line for it (`studio/app.py`, `studio/static/studio.js`); `generation.copies`; the bank's format 2 (`primes.py`, `build_prime_bank.py`); `fanar_trials.py --prime-bank=`. The bank built again here has the same 178 entries and 39,937 folded halves (2.2 MB). The primed four-attempt trial with the copy check (`docs/measurements/2026-12-24-fanar-trials-4.md`, 972 s): meter 92 / 1 / 3 and rawī 86 / 5 / 5 of 96 bayts, no wrong-meter pass; the chooser passed over one of 225 attempts as a copy, request 07's, the same attempt as before, and no half of the 192 repeats a Wikisource half, exactly or within two letters. The marking page for Yahia's friend (H-014) now holds this run's poems.

**Never again.** `tests/test_trial_primes.py` (run by `check:unit-tests`): the studio writes from its plan, its plan picks from the bank, and the trial tool takes its primes and chooser from the plan; the trial tool of commit d23ba63 fails it. `tests/studio/test_studio.py` replays request 07's attempt against the bank's halves of page 64395 (`test_an_attempt_that_repeats_real_verse_is_never_kept_while_another_is_left`, seen failing with the check removed), flags a kept copy (`test_a_kept_copy_is_flagged_in_the_answer`) and refuses an old bank (`test_a_bank_without_the_copy_checks_halves_is_refused`). `tests/test_copy_check.py` checks that `tools/measurements/prime_copy_risk.py` sees a poem continued from its prime.

## P-0061: Bare «لئن» was read only as «لَئِنَّ», and bare «أما» never as «أَمَا»

- Status: guarded
- Found: 24 December 2026, by Claude, reading why the checker failed one of the chooser's attempts that scans by hand, while measuring D-0045
- Area: readings of bare words (`readings.FUNCTION_WORDS`, D-0043): the studio's checks and chooser, and every bare-text measurement

**Identify.** The chooser's attempt 04.0, bayt 1, in the primed four-attempt run («أما لك يا ابن الجد من قبل هذه / على الناس من بعد النبي احتلالها», ṭawīl) failed the meter, yet the verifier passes it when «أَمَا لَكَ» is typed in with the other words as it read them. CAMeL Tools gives bare «أما» only «أَمَّا», «إِمَّا» and «أُمًّا», and bare «لئن» only «لَئِنَّ» (listed from `camel.CamelMLE` with 30 other particles). In the Wikisource verse, alone or after وَ or فَ, the editors put a sukūn on the nūn of «لئن» 60 times and a shadda never, and marked «أَمَا» at least 12 times beside «أَمَّا» 26 times and «أُمًّا» 4 times. So every bare «لئن» was read with a syllable too many, and «أَمَا» was never read.

**Diagnose.** D-0043's table took its words from the passes that rested on wrong readings. Nobody had listed what the analyzer gives the other common particles, so its gaps there were never seen. Of the 30 others, «إذن» also lacks the particle «إِذَنْ», which the editors marked 4 times; «أنى», «كلا» and «أنما» lack a reading that weighs the same as one they have, which the meter cannot tell apart.

**Design.** Add «لئن» → «لَئِنْ» and «أما» → «أَمَا», «أَمَّا», «أُمًّا» to the table, with وَ and فَ as before. «إذن» waits: four marked cases, and the noun «إِذْن» would need its forms listed too. For the class, measure over every word the editors marked in full how often the profile's readings of its bare letters hold one that agrees with every mark (`tools/measurements/analyzer_coverage.py`), and read the words it misses most.

**Push through.** `readings.FUNCTION_WORDS` has «لئن» → «لَئِنْ» and «أما» → «أَمَا», «أَمَّا», «أُمًّا». Measured as D-0043 was (`docs/measurements/2026-12-24-function-words-p0061.json`): the Wikisource ṭawīl bayts, bare with CATT, 848 → 849 passing of 1,357, kāmil 284 of 413 and the two wrong-meter passes unchanged; Shawqi's ṭawīl poem (194 of 260) and his wrong-meter passes (1 of 1,154) unchanged; the friend's bayts unchanged (6 of 11 scanning and 2 of 36 broken pass). For the class: of the 598 Wikisource halves whose every word the editors marked in full, the bare half can give the editors' pattern in 447; in 137 the editors' reading of one word would be enough, and in 14 more than one (`docs/measurements/2026-12-24-analyzer-coverage.json`). The words to blame are mostly single names and rare words; the one repeated kind is mīm al-jamʿ read with its ṣila («فِيهِمُ», «وَهُمُ», «سَقَاهُمُ» and six more), which became P-0062.

**Never again.** `tests/verification/test_lenient_rule.py` (`test_laain_and_ama_are_read_as_verse_reads_them`, run by `check:unit-tests`) replays attempt 04.0's bayt and a «لئن» bayt with CAMeL Tools' readings as listed: both fail without the table's two entries and pass with them. It was seen failing with the entries removed.

## P-0062: A ḍamma written on mīm al-jamʿ was read short, never with its ṣila

- Status: guarded
- Found: 24 December 2026, by Claude, reading the words that the coverage measurement of P-0061 blamed
- Area: prosodic writing (PW08), text with written marks: the measurements on marked verse and the prime bank, which keeps first bayts that pass as their editors marked them

**Identify.** The coverage measurement blamed nine words ending in mīm al-jamʿ that the editors wrote with a ḍamma («فِيهِمُ», «وَهُمُ», «سَقَاهُمُ» and six more). Read by hand, the editors' readings were right and the verifier's writing of them was wrong: a written «هُمُ» before a consonant was read as a short «mu», where verse reads its ṣila, «هُمُو». «كَأَنَّهُمُ مِمَّا تَنَازَعْنَ أَكْلُبٌ / طُرِقْنَ عَلَى حِينِ الْمَسَاءِ بِرِئْبَالِ» (Imruʾ al-Qays, ṭawīl) failed as marked and scans with the ṣila.

**Diagnose.** PW08 says that mīm al-jamʿ may be read with or without its ṣila. The code applied that only to a mīm that is sākin or unmarked, and read a written ḍamma, the editors' usual sign of the ṣila, as the vowel alone. Bare text was not affected: the provider's «هُمْ» already gets both readings.

**Design.** When the text itself writes the ḍamma on a final mīm after هُ, هِ, كُ or تُ, give the reading with its ṣila beside the short one. The short one stays, because a verb ends the same way («يَحْكُمُ»). A ḍamma that only a provider's reading gives a bare word adds nothing, so the studio's readings of generated text are unchanged. Before hamzat al-waṣl, PW05 shortens the ṣila again («هُمُ الْقَوْمُ»).

**Push through.** `prosody._sila`. On the odd bayts of the Wikisource poems as their editors marked them, with CAMeL Tools alone (`docs/measurements/2026-12-24-mim-al-jam-sila-p0062.json`): ṭawīl passes 770 → 782 of 1,357 and fails 350 → 339; kāmil 250 → 256 of 413 and fails 91 → 85; the 40 passes in the wrong meter or in poems labelled neither are the same ones. Bare text: every count the same.

**Never again.** `tests/verification/test_prosody.py` (`test_mim_al_jam_written_with_its_damma_has_its_sila`, run by `check:unit-tests`) replays Imruʾ al-Qays's bayt as marked: it fails without the fix and passes with it. The test also checks that a bare word's reading from a provider is unchanged.

## P-0063: A question Yahia had answered was opened again as a new hand-off

- Status: fixed
- Found: 24 December 2026, by Claude, at 04:14, listing the open hand-offs for the morning summary
- Area: the hand-off register (`docs/handoffs/README.md`, rule 13)

**Identify.** H-012 asked Yahia to choose between waiting for GitHub's free minutes, making the repository public, or fixing the payment. H-007 had asked the same, and he had chosen on 23 Dec 20:49 to wait. H-012 was opened after midnight and listed for the morning summary; it was caught before the summary was sent.

**Diagnose.** H-012 was written from the CI failure (P-0059) without reading the done entries, and the register only told agents to list open entries, which made the done ones easy to pass over.

**Design.** Drop H-012 with the reason, and say in the register that a request is opened only after reading the done and dropped entries too. No check can tell two questions apart by their wording, so the guard is the written rule.

**Push through.** H-012 is dropped, pointing to H-007's answer; the register's opening paragraph has the rule.

**Never again.** `docs/handoffs/README.md`, whose opening paragraph says to read the done and dropped entries before opening a request (P-0063).

## P-0064: A long ī or ū written at the end of the ʿajuz was taken for the rawī

- Status: guarded
- Found: 24 December 2026, by Claude, reading the rawī verdicts of the studio's run that did not pass
- Area: the rawī rules (`verification.rawi`, 03 §9): every rawī verdict, the studio's chooser and its page, and the prime bank

**Identify.** In the studio's run, «...لك في قلبي مكانك عندي» (rawī د) and «...منقبضا على أنفاسي» (rawī س) failed the rawī: the rules gave «عِنْدِي» and «أَنْفَاسِي» the rawī ي. Counted on the Wikisource verse (`tools/measurements/rawi_wikisource.py`): in the 688 poems whose rawī is clear (one letter in at least 60% of their bayts), 108 bayts end in a long ī or ū written out after its short vowel, and the rules graded 6 of them as the poem's rawī; in the muʿallaqa of Imruʾ al-Qays, «مِحْمَلِي», «مُرْجِلِي» and «تَنْجَلِي» were given ي instead of ل.

**Diagnose.** The table of 03 §9 has the written alif of iṭlāq (RW02) but not its two siblings, the written yāʾ and wāw of a long vowel at the end, so such an ending fell to RW01, which takes the last letter. Nothing had compared the rules with real rhymes.

**Design.** RW10: a consonant with kasra followed by a written ي, or with ḍamma followed by a written و, unmarked or with a sukūn, has that consonant as its rawī and the long vowel as its suffix, as RW02 has for the alif. A yāʾ or wāw that carries its own vowel or a shadda, or follows a fatha (a diphthong), keeps the rules it had. The design table, its fixture (from `tools/design/make_fixtures_more.py`) and the Arabic packet carry the new row.

**Push through.** RW10 in `rawi.rawi_of`, the design's table (03 §9) and its fixture, and the Arabic packet. On the Wikisource rhymes: 104 of the 108 endings in a written long vowel are now graded as their poem's rawī, and 16,617 of the 17,316 bayts of those 688 poems against 16,518 (`docs/measurements/2026-12-24-rawi-written-long-vowel-p0064.json`). On generated text: the final run's rawī passes 36 → 37 and fails 51 → 48 («الجاني» now passes on ن, and «وحدي» and «شمسي» are uncertain, because a reading with a fatha on the yāʾ still competes); the studio's run of 1918362 rechecked, 86 → 88 passing of 96; and the studio run again with RW10 in its chooser, 90 passing, 2 failing and 4 uncertain, with the meter as before (92 / 1 / 3), no wrong-meter pass and no copy (`docs/measurements/2026-12-24-fanar-trials-4-rw10.md`). The friend's rawī marks were unchanged except one bayt he calls wrong that moved from fail to uncertain («وحدي»; his notes judge the rhyme's vowel too, which the rules record but do not grade). His «العربي» (rawī ب right, the rules fail it) is a different case: the analyzer reads the nisba yāʾ with a shadda, and only a reading «الْعَرَبِي» would end in a written long ī.

**Never again.** `tests/verification/test_rawi.py` (run by `check:unit-tests`) runs the fixture's two new cases, «مِحْمَلِي» from the muʿallaqa and «يَدْعُو»; both failed with the rule removed. `tools/measurements/rawi_wikisource.py` measures the rules on real rhymes again whenever they change (P-0064).

## P-0065: P-0063 was committed without its row in the problem index, and the check passed

- Status: guarded
- Found: 24 December 2026, by Claude, at 05:13, adding P-0064's row next to it
- Area: the problem log's index (`docs/problems/PROBLEMS.md`) and `check:problem-log`

**Identify.** Commit db685f0 added P-0063's entry but not its row in the index at the top of the log. `check:problem-log` passed, and the row was missing until P-0064's was added.

**Diagnose.** P-0063's entry was appended with `tools/stamp.py problem`, which refused the first attempt (a time of the day before without its date), and the index row was to be added by the next command in the same chain, which never ran; the retry appended the entry alone. The check compared each entry with its five steps and its guards, never with the index, so nothing noticed.

**Design.** The check also compares the index with the entries: every entry has one row, with the entry's status, and every row has an entry.

**Push through.** `index_errors` in `tools/check.py`, called by `check:problem-log`. The log of db685f0 fails it ("P-0063 is not in the index"); the current log passes.

**Never again.** `check:problem-log` and `tests/test_problem_index.py` (run by `check:unit-tests`), which removes P-0063's row from the current log and changes its status, and expects both to be refused.

## P-0066: On the second page, the checker passed 13 bayts that Yahia's friend calls broken, against 7 he scans

- Status: guarded
- Found: 24 December 2026, by Claude, at 07:46, comparing the friend's marks on the second page (H-010) with the checker
- Area: the lenient rule on generated text (D-0036) and the studio's chooser (D-0041): every meter number for the studio's poems

**Identify.** The second page held the first two draws of each request in the four-attempt run of 23 December (the chooser before the night's fixes), with CATT's tashkīl. The friend marked the meter of 47 bayts: 8 scan and 39 are broken. Today's checker passes 20 of them: 7 that he scans and 13 that he calls broken; the page's own verdicts passed 6 and 11 (`docs/measurements/2026-12-24-friend2-vs-verifier.md`, `-page.md`). On the rawī they agree on 46 of 48. Read by hand by Claude, the 13 fall into three groups. Six pass only through readings that no reader would choose («فَضْلً … لِمَ يُوجَدْ» where the verse needs «فَضَّلَ … لَمْ», «يَتَقَدَّ» for «يَتَّقِدْ», «جَرْيٌ» for «جَرَى», «أَنَّ يُخَلِّقُ», «يُحَمِّدْ», and a tanwīn put on «كُلٍّ»). Six scan with ordinary readings by Claude's reading, «فِي كُلِّ مَكْرُمَةٍ» in 05.0.2 for one. There the friend may have judged the page's tashkīl, which his notes say breaks the meter and the meaning, or rejected a ḍarb that the checker allows (a maḥdhūf ṭawīl, a ḥadhdhāʾ kāmil). One (06.1.2) may pair a full kāmil ʿarūḍ with a ḥadhdhāʾ ḍarb. His notes also say that most poems do not keep to the requested meaning and lack poetic imagery, which nothing in the project measures.

**Diagnose.** D-0036's rule passes a bayt when any reading of its letters scans, however unlikely the reading. The chooser keeps a passing attempt of the four, so it selects the bayts that scan only under strained readings, and the studio's meter numbers count them. The first page, without a chooser, had 2 such passes among 36 broken bayts; the second, with one, 13 among 39. The two pages differ in more than the chooser (the temperature, the checker), so the chooser's share is not measured. The page's tashkīl is a second cause of disagreement: the friend judged CATT's marks, not the checker's reading.

**Design.** Not chosen yet; measure first. The third page (H-014) now shows, with the hidden verdicts of every bayt the checker passes, the reading it scanned the bayt with, chosen as the closest to CATT's reading, and asks whether that reading is right (`tools/handoffs/fanar_review_page.py --checker-reading`, the assessment's `reading`). Once his answers are in: rank a pass by how plausible its reading is (how far it departs from CATT's reading, or from the analyzer's first reading) and let the chooser prefer plain passes; and check the ḍarb against the rest of the poem. Written at 09:58 on 24 December, before his answers on the third page: the measure to test is CATT's surprise at the checker's reading, the log-probability of CATT's own best reading of the bare halves less that of the checker's reading, letter by letter, in nats (`tools/measurements/reading_plausibility.py`). On the second page, every bayt the friend scans is at 35.3 or below and four of the five strained readings found by hand that this assessment still shows are above 40 (the sixth, the tanwīn on «كُلٍّ», is not among its readings), so the rule to test is: a pass whose reading scores above 36 is one a reader may reject. It flags 6 of the second page's 20 passes, all six on bayts he calls broken (`2026-12-24-reading-surprise-page2.json`), and 24 of the third page's 47 (`2026-12-24-reading-surprise-page3.json`, scored before his answers). The prediction: of the readings he calls wrong, a larger share scores above 36 than of those he calls right.

**Push through.** Yahia withdrew the third page at 11:48 on 24 December (H-014 dropped), so the rule written down before its marks is scored on the fourth page instead, on Fanar's bayts that the checker passes (D-0049). Scored there on 24 December: the prediction holds. Of the checker's readings that the page showed him, 11 of the 14 he marks wrong are above 36 nats and neither of the 2 he marks right is. As a rule for the meter it is too strict: above 36 stand all 3 bayts he calls broken and 10 that he scans, below it 11 that he scans and none that he does not. So a surprise above 36 says that the reading is not the poem's, and not that the bayt is broken. Built on 24 December from 15:26: the chooser ranks a pass by a reading above 36 nats below a plain pass and goes on trying (`Studio.chooser`), and the page calls such a pass «الوزن بقراءةٍ بعيدة» and says that a reader may find the bayt broken. A bayt whose marks the poet wrote is never called strained. Measured on the 32 requests, on the same seeds, beside the chooser before it (`docs/measurements/2026-12-24-plain-readings.md`): bayts that scan only by a strained reading fall from 40 to 22 of 96, those that scan plainly and end on the rawī rise from 49 to 68, for 270 attempts instead of 221. The studio's poems by Claude carry their own marks, so none of this touches them.

**Never again.** `tests/studio/test_p0066_strained.py` (run by `check:unit-tests`): a strained pass ranks below a plain one and does not stop the tries, the answer says which passes are strained, and what the poet marked never is. Seen failing with each part of the fix removed.

## P-0067: The studio showed the first reading that scans, often a strained one, where a plain reading also scans

- Status: guarded
- Found: 24 December 2026, by Claude, at 10:09, after Yahia's friend said of the third page that the tashkīl, not the meter, is its problem
- Area: the tashkīl the studio shows for a bayt that scans (`Studio.check`), and the reading the review pages show

**Identify.** For a bayt that scans, the studio shows the reading the verifier scanned it with, taken from the verifier's first match (`ev["matches"][0]`). Matches come in the order of their pattern strings, which says nothing about how a reader would read the bayt. On the third page's 47 bayts that scan, the reading of the first match is not the plainest in 21 (`docs/measurements/2026-12-24-studio-shown-reading.json`). 03.0.1 was shown as «وَأَيٌّ حَبِيبً لَا يُكَوِّنْ لَهُ هَوَّى» where «وَأَيُّ حَبِيبٌ لَا يَكُونَ لَهُ هُوَى» scans as well; likewise «فَلِيسٌ» for «فَلَيْسَ» (01.1.2) and «أُكَوِّنْ» for «أَكُونُ» (04.0.2).

**Diagnose.** Nothing in the studio chose among the readings that scan; the review pages' assessment chose the one whose words agree most with CATT's (P-0066), but the studio did not. By CATT's surprise at the reading (`CattEO.surprise`: how much less likely CATT's model finds it than its own reading, in nats), the first match has a median of 39.1 on those 47 bayts, and 27 of them score above 36; the reading CATT finds least surprising has 34.7, and 21.

**Design.** Show the match whose readings CATT finds least surprising, the first of equals, and the first match when there is no diacritizer or no score (`verifier.plainest_match`). The verdicts do not change: only which of the readings that scan is shown, with its feet and families. The scorer moved from the measurement tool into the package unchanged (`CattEO.surprise`); the committed scores of P-0066 rebuild byte for byte with it. The review pages' assessment uses the same choice from now on (`tools/measurements/assess_fanar.py`, `passing_reading`). Case endings are still often wrong in every reading that scans («حَبِيبٌ» after «أَيُّ»); whether to take them from CATT waits for the friend's notes on the third page.

**Push through.** `verifier.plainest_match` and `CattEO.surprise`; `Studio.check` and `assess_fanar.passing_reading` call it. Measured with the package's own function by `tools/measurements/studio_shown_reading.py`.

**Never again.** `tests/verification/test_shown_reading.py` (run by `check:unit-tests`): the choice on 03.0.1's two readings, the fall-backs, and a check that `Studio.check` takes its reading from `plainest_match` and never from the first match, which fails on the studio as it was.

## P-0068: The ask script was silent until its last request, so a run of many minutes looked stopped

- Status: guarded
- Found: 24 December 2026, by Claude, at 11:38, when Yahia asked during his first run whether it was running
- Area: `tools/llm/ask_claude.py`, the script Yahia runs with his key (H-015)

**Identify.** The first version printed a line only when it stopped or finished. With 48 requests, each answered after the model's thinking, a run takes many minutes, and Yahia, seeing only the package's install log, asked whether it was running.

**Diagnose.** The script was written for its records (the responses file, one line per answer, which lets a run resume) and not for the person watching it. Nothing told him how far it had got.

**Design.** A line when the run starts (how many requests are left, the model, the spend so far) and one per answer (its stop reason, seconds and cost, how many are done, the spend in all), each flushed at once.

**Push through.** `tools/llm/ask_claude.py`. The run already started with the silent version still writes its responses file, so its progress shows as the file's line count.

**Never again.** `tests/llm/test_claude_trial.py` (run by `check:unit-tests`), which checks the start line and a line per answer, and fails on the silent version.

## P-0069: The ask script told Yahia to install the package into whatever Python ran it, when the environment it needed was in the folder, inactive

- Status: guarded
- Found: 24 December 2026, by Yahia, at 12:09, running the rewrite requests (H-016) in a terminal where the folder's `.venv` was off
- Area: `tools/llm/ask_claude.py`, the script Yahia runs with his key

**Identify.** In a terminal without the environment made for H-015, the script refused with "the anthropic package is not installed: pip install anthropic==2.25.0". Following it would have put the package into his conda base Python rather than turning on the folder's environment, and the key would still have been unset.

**Diagnose.** The message named the general cure, not his case. The script took the package to be either installed or not, but a new terminal starts with the environment off, and nothing looked for the environment beside the script.

**Design.** When the package is missing and a `.venv` sits in the folder the command runs in, or beside the script, and this Python does not run from it, the refusal says to turn that environment on and to set the key again if the terminal is new; otherwise, as before, how to install the package.

**Push through.** `tools/llm/ask_claude.py` (`missing_sdk`), copied to Yahia's folder once his running round has finished. He was told the same in chat at 12:10.

**Never again.** `tests/llm/test_claude_trial.py` (run by `check:unit-tests`): the requests in a folder holding a `.venv`, the package missing; the test fails on the old message.

## P-0070: Claude's chat steps used «your-key» as the key's placeholder, and the command was run with it as written

- Status: guarded
- Found: 24 December 2026, by Yahia's run at 12:10: the API answered 401 (invalid bearer token) to the first request; nothing was spent
- Area: hand-offs that need Yahia's key: the steps Claude writes in chat, and `tools/llm/ask_claude.py`

**Identify.** To set the key again in a new terminal, Claude's message gave `export ANTHROPIC_API_KEY="your-key"` in a block of commands. The block was run as written, and the API refused "your-key" as a key: 401 on the first request, $0.00 spent.

**Diagnose.** A placeholder inside a copyable block reads as part of the command. H-015's steps used a placeholder that says what to do ("paste-the-key-here-in-your-terminal-only"); the chat message did not, and nothing in the script recognised a placeholder. The API's message ("Invalid bearer token") does not say where the key goes.

**Design.** The script refuses, before any request, a key that is one of the placeholders the steps and messages have used, or too short or spaced to be a key, and says to put the real key between the quotes of the export line. On a 401 it says the same after the API's message. In chat, a value only Yahia has is asked for in words beside the block, and the block's placeholder says what to paste.

**Push through.** `tools/llm/ask_claude.py` (`looks_like_a_key`, and the line after a 401), copied to Yahia's folder once his running round has finished. Claude's next message asked for the real key in words.

**Never again.** `tests/llm/test_claude_trial.py` (run by `check:unit-tests`): the placeholders refused before any request is sent, and a 401 explained; the test fails on the old script.

## P-0071: The verifier misreads five constructions in fully marked verse, and fails correct bayts on them

- Status: guarded
- Found: 24 December 2026, by Claude, at 12:24, reading why seven of Claude's rewritten bayts failed every first-round version (D-0049)
- Area: the verifier's readings and prosodic writing (`src/arabic_poetry/verification/`), with the marks binding (D-0027): every meter verdict, since bare text is read through marked readings too

**Identify.** In the first round of Claude's rewrite, no version passed for 7 of the 48 bayts. Claude's feet scanned each in the meter. The verifier's prosodic writing of the failing halves departs from Claude's marks in five ways:
- «لِلْ» (the preposition and the article) written «لْلِ», the marks swapped, in 4 bayts («يَهْمِسُ لِلْبُذُورِ», «قَطْرٍ لِلْأَشِعَّةِ», «يَهْمِسُ لِلسَّنَابِلِ», «الْفَتَيَاتُ لِلْأَعْرَاسِ»);
- the hāʾ of «بِهِ» left short before a moving letter («بِهِ وَالْفَجْرُ»), although it lengthens «أَعْتَابِهِ لَا» in a passing bayt;
- the long ā of «النَّدَى» dropped before «وَالْحَقْلُ»;
- the ى of «جَنًى» kept after the tanwīn;
- a kasra put on the sākin tāʾ of «تَوَضَّأَتْ» before «بِالنُّورِ».
Each comes from `claude_edit.py assess` on `docs/measurements/2026-12-24-claude-edit-3-responses.jsonl`.

**Diagnose.** Four faults, found by writing each construction alone with `prosody.write_words` and by reading the readings of the one bayt that still failed:
1. `prosody.write_word`: with the article's alif unwritten after لِ (لِلْحَقِّ), the moon-letter branch wrote the article's sākin lām before the proclitic letters were added, so «لِلْ» became «لْلِ» (and «وَلِلْ» «لْوَلِ»).
2. `prosody.write_word`: PW05 (drop the word before's final long vowel) and PW13 (give the word before's final sākin a vowel) fired whenever a word held a waṣl alif, also after a proclitic. Such a word starts with the proclitic's vowel (وَالْحَقْلُ، بِالنُّورِ), so the word before keeps its long vowel (the lengthened hāʾ of «بِهِ», the ā of «النَّدَى») or its sukūn («تَوَضَّأَتْ»). `_wasl_index` returns 0 only for a word-initial waṣl alif; the two rules now need that.
3. `prosody.write_word`: the seat of tanwīn fatḥ was an alif only; an alif maqṣūra after it (جَنًى، هُدًى) was written as a letter.
4. `readings._needs_mark`: the article's lām after an alif needs no mark, but after لِ, its alif unwritten, it did, so the mark-led expansion gave the silent lām of «لِلسَّنَابِلِ» a vowel or a sukūn and never its true reading, no mark.
With the four fixed, all 56 first-round and all 15 second-round versions pass the studio's whole chooser (`docs/measurements/2026-12-24-claude-edit-3-after-p0071.json`, the same answers assessed again): the first round's failures were the verifier's, not Claude's, and the second round was not needed. All 48 bayts kept for the fourth page are among them.

**Design.** The smallest change for each fault, where it sits: the proclitics written before the article's lām; PW05 and PW13 only when the waṣl alif begins the word; ى beside ا as the tanwīn's seat; the lām after لِ exempt from a mark as the lām after an alif is. Then the checker measured on the Wikisource verse before and after, on the 23 December labels, for recall and for passes in the wrong meter.

**Push through.** `src/arabic_poetry/verification/prosody.py` (faults 1 to 3) and `readings.py` (fault 4); the notebooks that embed the package rebuilt. On the Wikisource verse (`docs/measurements/2026-12-24-verifier-marked-constructions.md`), ṭawīl bayts passing ṭawīl rise from 772 to 855 of 1,195 as the studio reads bare text, and from 788 to 915 fully marked; kāmil from 275 to 284 and 287 to 297 of 401; no ṭawīl or kāmil poem's bayt starts passing in the other meter. The fourth page does not change: it was built before, and its bayts pass with the fixed verifier too.

**Never again.** `tests/verification/test_p0071_marked_constructions.py` (run by `check:unit-tests`): the seven bayts as Claude marked them and each construction's prosodic writing, with the rules these faults sat in where they do apply; the old code fails them.

## P-0072: A guard broken on purpose, then restored, went on running broken from Python's cache

- Status: guarded
- Found: 24 December 2026, by the pre-commit hook, at 13:36, refusing the commit of D-0050's tools
- Area: how a guard is seen to fail (CLAUDE.md, rule 5); here `tools/measurements/compare_ab_marks.py`, which scores the friend's marks

**Identify.** To see five guards bite, Claude broke each in the working tree, ran its test and restored the file. The rule "at most one more broken bayt" had been changed to nine and back. The source was right again, but its test then failed as if the break were still there, and the hook refused the commit.

**Diagnose.** Python decides whether its compiled copy is current by the source's time in whole seconds and its size. The restore came within the second in which the broken file had been compiled (both 13:36:17), and `+ 1` and `+ 9` are the same size, so Python went on running the break. Had no test covered that rule, tonight's marks would have been scored by it.

**Design.** Breaking code in the working tree is the cause, not the cache alone: a stopped run would leave a break behind in the source as well. So a guard is broken only in a temporary copy of the repository, with Python's cache off, and the tool also runs the tests intact first, since a test that fails anyway proves nothing.

**Push through.** `tools/break_test.py`; every cached file in the repository deleted; rule 5 names the tool. The five guards of D-0050's tools were seen to fail by hand before; two of them were run again with it.

**Never again.** `tests/test_break_test.py` (run by `check:unit-tests`): the trap replayed as it happened, and the tool held to leaving the working tree unchanged, with a guard that bites and a test that guards nothing told apart.

## P-0073: An API key reached the chat inside copied terminal output

- Status: guarded
- Found: 24 December 2026, by Claude, at 13:42, in the pasted output of H-018's run
- Area: every hand-off that needs his key: the steps in chat and in `docs/handoffs/README.md`, and `tools/llm/ask_claude.py`

**Identify.** The terminal's output was copied into the chat to show the run. The `export` line with his real key was on the screen and came along. The key was not used or stored by Claude, and is in no file of the repository (`check:no-keys`). Claude said at once to delete it and make a new one, without repeating it.

**Diagnose.** Claude's steps put the key on the screen: an `export` line holds it in plain sight, and in the terminal's history. Asking him for the output of a run, or him offering it, then carries the key along. P-0070 had already shown that a key in a copyable block goes wrong, and its fix kept the block. The pasted key had also lost its first letter, which nothing would have said before a request.

**Design.** The key is never on the screen. The script asks for it with a hidden prompt, once for all the files of a command, and does not use a key already set in the terminal, which may be a deleted one. A key without its beginning is refused before any request, without showing it, and an error message that quotes the key is printed without it. No open hand-off may tell him to set a key on the command line.

**Push through.** `tools/llm/ask_claude.py` (`get_key`), run in a terminal session here with a made-up key: nothing echoed. Not run on a Mac by Claude. H-018's steps rewritten; the script copied to his folder.

**Never again.** `tests/llm/test_claude_trial.py` and `tests/test_handoffs.py` (run by `check:unit-tests`) replay the leak: one hidden prompt, the key in no output and no answers file, a cut key refused, and steps with an `export` line refused. `check:no-keys` refuses a commit that holds anything shaped like a key.

## P-0074: The verifier read «أَنَا» with its final ā everywhere, and failed correct bayts on it

- Status: guarded
- Found: 24 December 2026, by Claude, at 13:55, reading why two of Claude's first 35 unlike poems failed (D-0050)
- Area: the prosodic writing (`src/arabic_poetry/verification/prosody.py`, PW06): every bayt with «أنا» before another word

**Identify.** Two poems failed, each on one half: «صَدِئْتُ وَلَمْ يَصْدَأْ وَمَا أَنَا صَابِرُ» and «فَمَا أَنَا مِمَّنْ يَنْحَنِي وَيَمِيلُ». Both hold «أَنَا» before another word, and the verifier wrote it «أَنَا», short and long. Read «أَنَ», two shorts, both halves are ṭawīl. The word stands in 246 of the 24,210 Wikisource bayts, 251 times inside a half and 4 times at its end (counted on 24 December).

**Diagnose.** The rule for letters written and not pronounced (PW06) lists the wāw of عمرو and the alif of مائة, and not the alif of أنا, which verse drops when the word is joined to the next and keeps only by licence. P-0071, found the same day in the same way, fixed five constructions and did not ask which other everyday words are written with a letter that verse does not read.

**Design.** Before another word, both readings: the short one first, the long one as the licence. At the end of a half, the long one alone. أَنَّا and إِنَّا are other words and stay as they were.

**Push through.** `prosody.write_word` (PW06). The two bayts pass. Alone it frees 2 of the 1,195 marked ṭawīl bayts (915 → 917 passing) and none on bare text, where other readings of the words around it had already made those halves fit; no bayt starts passing in another meter. Measured together with P-0075 to P-0077 in `docs/measurements/2026-12-24-verifier-misread-words.md`.

**Never again.** `tests/verification/test_p0074_ana.py` (run by `check:unit-tests`): the two bayts in Claude's own marks, the word's two readings, its reading at the end of a half, and the words that only look like it.

## P-0075: Three habits of typed verse were misread: «إلاّ», «الّذي» and «امرىء»

- Status: guarded
- Found: 24 December 2026, by Claude, at 14:12, asking after P-0074 which other words the verifier misreads
- Area: reading the written marks and letters (`prosody.units`, `readings.py`): real verse as it is typed and printed. The poems of Fanar (no marks) and of Claude (standard spelling) do not have them

**Identify.** `tools/measurements/one_change.py` read again every half of the labelled ṭawīl and kāmil poems that fits no pattern of its meter, with one letter of one word changed. Of 3,192 halves, 315 fitted nothing and 190 of those would fit after one change. Most of those words come once, and are misprints or the poet's licence. Three words come back in poem after poem: «إلاّ» and its like, «ألاّ», «هلاّ», «كلاّ» (19 halves of 15 poems), «الّذي» and «الّذين» (12 halves of 11 poems), «امرىء» (9 halves of 8 poems). In all 24,210 Wikisource bayts, 614 have a shadda typed on an alif, 233 a word like «الّذي» with a shadda and no vowel on its lām, and 129 a word ending in «ىء» (counted on 24 December).

**Diagnose.** Three readings of the letters as typed. The shadda of إلّا is often typed after the alif, as the fatha of «لاَ» is (P-0048), and an alif was doubled for it. The lām of «الّذي» was taken for the article's, which needs no mark, so the word counted as fully marked and its lām was read without a vowel. Older printing writes the final hamza of امرئ beside its seat, so the ى was read as a long vowel, and the analyzer does not know the word in that spelling. P-0048 had fixed the fatha alone and did not ask what else is typed on an alif.

**Design.** A shadda on a plain alif belongs to the letter before it, like the fatha. The article's lām needs no mark only when it has no shadda. A final «ىء» is looked up as typed and as «ئ», because «يضىء» is يضيء: the word gets the analyzer's readings of both.

**Push through.** `prosody.units`, `readings._needs_mark` and `readings.hamza_seat`. The marked halves that fit their meter rise from 2,773 to 2,850 of 3,192 (one_change.py, before and after). Searched again, no word is left that blocks halves in more than three poems. With P-0074, P-0076 and P-0077, marked ṭawīl bayts pass 978 times of 1,195, against 915 (`docs/measurements/2026-12-24-verifier-misread-words.md`).

**Never again.** `tests/verification/test_p0075_typed_marks.py` (run by `check:unit-tests`) replays each habit on its word and in a half that scans only when it is read rightly; each part was seen failing with its fix removed. The search is a tool of the repository now, so the next change to the readings can be followed by the same question.

## P-0076: «فيك» was read as fāʾ and «يَكُ», «عمرو» without its tanwīn, and «وكائن» only as a noun

- Status: guarded
- Found: 24 December 2026, by Claude, at 14:27, searching bare real verse for words that one change would free (P-0074)
- Area: the readings of bare words (`readings.py`: FUNCTION_WORDS, CLASSICAL), so the poems of Fanar and any verse without marks

**Identify.** The search of P-0075, on the same halves without their marks: «فيك» blocks 4 halves in 4 poems, «عمرو» 4 in 4 and «وكائن» 5 in 5. «فيك» stands 88 times in the 24,210 Wikisource bayts and twice in the review poems generated so far, «عمرو» 91 times (with its proclitics), «كائن» 24 times (counted on 24 December).

**Diagnose.** «فيك» is the kind of clash that D-0043's table was made to remove, and the table made it: a function word is also recognized after wāw or fāʾ, and «فيك» is fāʾ and «يك», so «فَيَكُ» replaced the analyzer's «فِيكَ». Two such words were listed as ambiguous («فقد», «وبل»), found by chance and not by going through the table. For «عمرو» the analyzer gives one reading with an unmarked end, read sākin (عَمْرْ), so the name never had its case or its tanwīn. «وكائن» in classical verse is «وَكَائِنْ», how many, and the analyzer knows only the noun.

**Design.** Every word of the table after wāw and after fāʾ was set beside the analyzer's readings (58 combinations). «فيك» and «فتك» are words of their own and go back to the analyzer, and «ويك» gets «وَيْكَ» beside «وَيَكُ». In the others the analyzer's extra readings are the homographs the table is there to remove. «عمرو» gets its three cases with and without tanwīn, and «كائن» its sukūn beside the noun.

**Push through.** `readings.CLASSICAL`, `FUNCTION_WORDS` and `AMBIGUOUS_WITH_PROCLITIC`. With P-0077, the bare halves that fit their meter rise from 2,686 to 2,729 of 3,192, and bare ṭawīl bayts pass 889 times of 1,195, against 855 (`docs/measurements/2026-12-24-verifier-misread-words.md`). Searched again, none of the three words blocks a half in two poems.

**Never again.** `tests/verification/test_p0076_p0077_words.py` (run by `check:unit-tests`): bare halves that scan only with these readings, each failing with its entry removed.

## P-0077: A plural pronoun at the end of a half was always read sākin, and one typed with its mark agreed with no analysis

- Status: guarded
- Found: 24 December 2026, by Claude, at 14:27, reading the halves that no single change frees
- Area: the prosodic writing at the end of a half (PW08 with PW09) and the binding-mark rule (03 §5): bare and marked verse

**Identify.** 45 of the 471 bare halves that fitted nothing end in a plural pronoun, nearly all at the end of the ṣadr: «عفا الله عنهم», «ما علمتم وذقتم», «نيل منهم». Verse reads them there with the ṣila, «عَنْهُمُو». On marked text, 981 of the 24,210 bayts type the pronoun with its ḍamma («منهمُ»), and a half with one was often not read at all.

**Diagnose.** PW08 says that mīm al-jamʿ may be read with or without its ṣila. The code offered both only before another word: at the end of a half it applied PW09 alone, which lengthens a vowel and finds none on a sākin mīm. P-0062 had noted that bare text already gets both readings, which was true inside a half only. For the typed mark, the analyzer leaves that mīm without one, and the binding-mark rule wants the same mark on the same letter, so «منهمُ» and even «منهمْ» conflicted with «مِنْهُم», the reading they confirm. Words with at most two unmarked letters were saved by the mark-led readings, longer ones were not.

**Design.** At the end of a half a sākin mīm al-jamʿ gets both readings, unless a sukūn is written on it. A letter that the analysis leaves unmarked is read sākin, so it agrees with a written sukūn. A ḍamma written on the pronoun's mīm completes the analysis instead of refusing it.

**Push through.** `prosody.write_word`, `readings.agrees_with_marks` and `readings.with_jam_vowel`. Measured with P-0074 to P-0076 (`docs/measurements/2026-12-24-verifier-misread-words.md`): one more bare ṭawīl bayt passes as kāmil (3 of 1,195), and it is one of these: «يلتفتن إليكم» with its ṣila, on a strained reading of its first word (P-0066). No marked bayt of either meter passes in the other.

**Never again.** `tests/verification/test_p0076_p0077_words.py` (run by `check:unit-tests`): a bare half and a marked one that end in the pronoun, the pronoun with a written sukūn left sākin, and typed marks on it that agree. Each fails with its fix removed.

## P-0078: Words with every mark written were taken for unmarked ones: «وَبِالنُّجُومِ» and «الْمَآذِنُ»

- Status: guarded
- Found: 24 December 2026, by Claude, at 14:56, running the 160 poems of D-0050 and D-0051 through the studio without an analyzer (D-0052)
- Area: `readings._needs_mark` (D-0027), so every place that reads verse from its marks

**Identify.** From Claude's marks alone, 2 of the 160 poems failed that pass with CAMeL Tools beside them: «وَبِالنَّبَاتِ» and «وَبِالنُّجُومِ» each broke its half. Of the 4,813 words of the 160 poems, 20 were counted as lacking a mark: these 2, and 18 with the letter آ («الْمَآذِنُ», «آخِرَ»).

**Diagnose.** A word is read as written when no letter needs a mark. The article's lām needs none, and the test for it looked at the start of the word or after one letter: after «وَبِ» it asked for a mark and tried the lām with each vowel and with a sukūn, never silent before the sun letter. P-0071 had found the same mistake after «لِ» and «وَلِ», and fixed that form with a condition of its own instead of asking the prosodic writing, which has always found the article after two proclitics. The letter آ was never exempt, although it is a hamza and its long ā whatever is written on it: it scanned the same, but the studio would have shown it with a stray vowel. With the analyzer beside the marks neither showed, since the analyzer knows these words.

**Design.** One question, one answer: a lām needs no mark when it is the article's lām where the prosodic writing finds it. آ needs no mark.

**Push through.** `readings._needs_mark`. From their marks alone, all 160 poems pass. On the Wikisource verse one more marked bayt passes in each meter (ṭawīl 979 of 1,195, kāmil 315 of 401) and four more bare ṭawīl bayts, where CATT writes such words with all their marks (893); no bayt starts passing in the other meter (`docs/measurements/2026-12-24-verifier-misread-words.md`).

**Never again.** `tests/verification/test_p0078_fully_marked.py` replays the words, and `tests/studio/test_claude_studio.py` runs all 160 poems from their marks alone (both run by `check:unit-tests`). Both were seen failing with the fix removed.

## P-0079: The page waited for its poems in one silent request, which a browser may close before they come

- Status: guarded
- Found: 24 December 2026, by Claude, at 15:18, reading the studio once more before it runs on a Mac for the first time (H-021)
- Area: the studio's page and HTTP API (D-0039, D-0052)

**Identify.** The page sent `POST /api/poems` and waited for the answer on that one connection, on which nothing moves until the poems are written. The 32 requests of the trials took 52 to 134 seconds, and 28 of them more than 60 (`docs/measurements/2026-12-24-claude-alone-3-responses.jsonl` and `…-variety-3-responses.jsonl`). WebKit's own bug tracker names 60 seconds as the default idle limit of `fetch` (bug 164542, open since 2016). The studio has only ever run in Chrome on Linux, and a Mac's own browser is Safari. Whether today's Safari closes such a request is not known here, since nobody has opened the studio in it. In any browser, a page that was reloaded or closed lost the answer.

**Diagnose.** The answer lived only on the open connection, so whatever closed it lost the poems, while the request went on and was paid for. The tests and the demo answer in seconds, so nothing in them contained what triggers the problem (rule 4).

**Design.** No request of the page stays silent for long. It says `Prefer: respond-async`; the server starts the work and answers within a second, with the poems if they are there and else with 202 and the job's name; the page then asks for the job, each time for 20 seconds at most, until the answer comes. The last eight answers are kept, and the page remembers what it is waiting for. A script that posts without the header is answered as before.

**Push through.** `Jobs` and `answer` in `src/arabic_poetry/studio/app.py`; `api`, `follow` and `pending` in the page's script. The same path serves Fanar, whose first request may load or even download the model. Clicked through in Chrome with a stand-in that writes for 7 seconds under holds of 2: a page reloaded while it waits, and one closed and opened again, each show their five poems, and Claude is asked once for each. A studio that was restarted, or is not running, is named in words. A page that goes away leaves no traceback in the terminal.

**Never again.** `tests/studio/test_claude_studio.py` (run by `check:unit-tests`) holds the writer back and asks as the page does: each request must be answered within its hold, and the answer must still be there afterwards. It also holds the page to its one way to the server. Both were seen failing with the fix removed.

## P-0080: The verifier read the wāw of every plural verb as a consonant: «قَالُوا» as «قَالُوَا»

- Status: guarded
- Found: 24 December 2026, by Claude, between 15:55 and 16:04 (the times of the first two runs on labelled verse), reading bayts that fit no meter
- Area: `camel.complete` (P-0029), so every bare or partly marked text read with CAMeL Tools

**Identify.** MetRec's verse names its meter, so for the first time bayts outside ṭawīl and kāmil could be read and the ones that fail looked at (D-0054). Bayts with a plural verb failed at that verb: «قالوا» was offered as «قَالُوَا», a beat too long. The analyzer's own answer is «قالُوا».

**Diagnose.** `complete` gives a fatḥa to a letter that stands unmarked before a bare alif, which is right for a long ā (P-0029), and the wāw of «ـوا» stands before the silent alif. The tests held no plural verb. Verse marked in full hid it, since its marks bind, and on bare verse CATT's reading beside the analyzer's was right.

**Design.** The wāw before a word's last, silent alif is a long ū after a ḍamma, and stays as the analyzer has it. In the dual («أَنْ يَدْعُوَا») it is a consonant, and the analysis says when a verb is dual.

**Push through.** `camel.complete`. Counted with P-0081 to P-0084 in `docs/measurements/2026-12-24-all-meters.md`, and on ṭawīl and kāmil in `docs/measurements/2026-12-24-verifier-typed-text.md`.

**Never again.** `tests/verification/test_p0080_to_p0087_typed_text.py` (run by `check:unit-tests`) completes the analyzer's own answers for a plural, a dual and «رَمَوْا». Seen failing with the fix removed.

## P-0081: A mark typed on the letter beside its own, or under hamzat al-waṣl, made the right reading disagree with the text

- Status: guarded
- Found: 24 December 2026, by Claude, between 15:55 and 16:04, as P-0080; the doubled lām at 16:16, reading the bayts that still failed
- Area: `prosody.units` and the rule that written marks bind (D-0027)

**Identify.** «فَتىً» and «جوداً» carry their tanwīn on the alif, «وَاِحفَظوا» a kasra under an alif that is not heard, «عِندِيَ» a fatḥa that no analysis has, and «الَّلحاقِ» on the article the shadda of the lām after it. Each word lost its right reading, or every reading.

**Diagnose.** The rule compares marks letter by letter. P-0048 and P-0075 had each moved one mark that is typed on an alif and belongs beside it, and stopped at the mark they had met. The same is true of every mark that cannot belong where it is typed.

**Design.** `units` puts such a mark on the only letter it can belong to: a last alif's tanwīn on the letter before it, the shadda typed on the article's lām on the lām after it. A vowel typed on a plain alif binds nothing. An ending that the text writes and the analysis leaves open is taken from the text.

**Push through.** `prosody.units`, `readings.agrees_with_marks` and `readings.with_written_end`. Counts as for P-0080.

**Never again.** `tests/verification/test_p0080_to_p0087_typed_text.py` replays the five words. Seen failing with each fix removed.

## P-0082: A yāʾ or wāw before a long alif was taken for a long vowel, and «الدِيارِ» for a word with all its marks

- Status: guarded
- Found: 24 December 2026, by Claude, between 15:55 and 16:04, as P-0080
- Area: `readings._needs_mark` (D-0027, P-0051, P-0078)

**Identify.** Editions leave the fatḥa before a long alif unwritten: «الدِيارِ», «قِيامُ». The yāʾ after its kasra was read as a long ī, the word counted as fully marked and was read as written, al-dī-ā-ri, a beat short.

**Diagnose.** `_needs_mark` asks no mark of a yāʾ after a kasra or a wāw after a ḍamma, and never looked at what follows. A long ī cannot stand before a long ā.

**Design.** A glide with a long alif after it needs its mark. The wāw of a plural's «ـوا» stays a long ū, since its alif is only written.

**Push through.** `readings._needs_mark`. Counts as for P-0080.

**Never again.** `tests/verification/test_p0080_to_p0087_typed_text.py` replays three such words, and four with true long vowels. Seen failing with the fix removed.

## P-0083: «وَهُوَ» typed with its vowels could not be said «وَهْوَ»

- Status: guarded
- Found: 24 December 2026, by Claude, between 15:55 and 16:04, as P-0080
- Area: `readings.propose_readings`

**Identify.** Verse says «وَهُوَ» or «وَهْوَ» as the meter needs, and editors write the first out of habit. Bare, the word had both readings (FUNCTION_WORDS); with its vowels typed it had one, and bayts that need the other failed.

**Diagnose.** Written marks bind, and this one says how the word is spelled and not how the line is said.

**Design.** The vowel of that hāʾ, after وَ or فَ, binds nothing where the text is an edition's. Where the marks are all there is, as in Claude's poems, they are the poet's own and bind as before.

**Push through.** `readings.as_said`. Counts as for P-0080.

**Never again.** `tests/verification/test_p0080_to_p0087_typed_text.py` reads both words with an analyzer and without. Seen failing with the fix removed.

## P-0084: The verifier knew none of the licences a rhyme takes

- Status: guarded
- Found: 24 December 2026, by Claude, between 15:55 and 16:04, as P-0080; the pronoun's hāʾ from 16:22 to 16:46, reading the bayts that still failed
- Area: `prosody.write_word`, for verse that people wrote (D-0054)

**Identify.** Whole poems rhyme on a still letter («مَا تَعِدْ … مِمَّا تَجِدْ»), a jussive or a command takes a kasra to rhyme («فَاشْهَدِ»), a pronoun's hāʾ closes a rhyme still («مَنْ غَابَ غَابَ نَصِيبُهْ»), and after a still letter it is sometimes drawn out («وَأَبُوهُو»). None of these scanned.

**Diagnose.** The rules were written for the study's poems, where a rhyme word is read with its ending. Every verse measured until today was ṭawīl or kāmil, whose rhymes are rarely still.

**Design.** Rules PW14 (a rhyme word said still), PW15 (a still verb with a kasra) and PW16 (a hāʾ drawn out after a still letter), read only under a profile that asks for them. A typed mark still decides, except on the pronoun's hāʾ, which machine-marked sites always give a vowel. The studio's own poems and the study are read without them.

**Push through.** `prosody._rhymes` and `write_word(licences=True)`, `configs/verification/any-meter.yaml`. Of 210 bayts that fitted nothing at 16:41, drawing out the hāʾ gave 10 their named meter and 1 another.

**Never again.** `tests/verification/test_p0080_to_p0087_typed_text.py` holds each licence, what a typed mark does to it, and that no other profile takes one. Seen failing with each rule removed.

## P-0085: Marked text was diacritized as if it were bare, and the reading was then thrown away for contradicting the marks

- Status: guarded
- Found: 24 December 2026, by Claude, at 16:06, looking at the bayts that had a word with no reading at all
- Area: `diacritizer.WithDiacritizer` (D-0040)

**Identify.** After P-0080 to P-0084, 113 of 2,100 bayts still had a word that nothing could read, though CATT reads any word. «الفُتْخ» had been read «الْفَتْخُ», which its ḍamma rules out.

**Diagnose.** `context_readings` took the marks off, asked CATT, and `propose_readings` dropped what disagreed with the marks. The best evidence there was could refuse an answer and never guide one.

**Design.** CATT scores every mark of every letter. Where a letter is marked, only the marks that agree with it are left to choose from. Bare text is read as before.

**Push through.** `CattEO.guided`. With the meter finder of D-0054, which cuts nothing for want of room, the bayts left unread fell from 113 to 14, and with P-0088 to none.

**Never again.** `tests/verification/test_p0085_p0088_marked_text_steers.py` reads a marked word with a small stand-in for CATT whose first choice contradicts the mark. Seen failing with the fix removed.

## P-0086: What marked editions leave unmarked was looked up in a lexicon that lacks the words

- Status: guarded
- Found: 24 December 2026, by Claude, at 16:16, reading where the remaining bayts break, word by word
- Area: `readings.propose_readings`

**Identify.** «وَجداً», passion, had one reading: «وَجَدًّا», and a grandfather. «يُقدَر» was «يُقَدَّرُ», «ضَجاجٌ» was «ضَجَّاجٌ», «الضالِ», the lotus tree, was «الضَّالِّ», gone astray; and «حَقاً», typed without its shadda, was read as it stands, a beat short.

**Diagnose.** Editions mark by a habit: a letter with no mark is a long vowel, the letter before one, the article's lām, or still. The adapter treated every missing mark as unknown and asked an analyzer built for modern prose, which does not know these words, or knows them too late: «وَرْدٌ», roses, is its 43rd answer for «ورد», and the marks were compared with the first 32. What the page says plainly was never read.

**Design.** `by_convention` reads a partly marked word by the habit, and is silent where that gives what cannot be said. Its reading stands beside the others, and first where there is no analyzer. The marks are compared with the first 96 answers. Where a fully marked word is no word the analyzer knows, but is one with a letter doubled, that is read too.

**Push through.** `readings.by_convention`, on under `configs/verification/any-meter.yaml`. With the longer look and the doubled lām of P-0081 it took the bayts that pass their named meter from 1,648 to 1,688 of 2,100. It also means marked verse can be weighed with nothing installed.

**Never again.** `tests/verification/test_p0080_to_p0087_typed_text.py` reads thirteen words by the habit and five that it must leave alone, and `tests/studio/test_weigh.py` weighs two bayts from such marks alone. Seen failing with the fix removed.

## P-0087: «الى» and «الا», written without their hamza, were taken for words with all their marks

- Status: guarded
- Found: 24 December 2026, by Claude, at 16:22, reading where the remaining bayts break
- Area: `readings._needs_mark` (D-0027)

**Identify.** In text typed without hamzas «الى» had one reading, «الى» itself, with no mark on it, and any half that holds it failed.

**Diagnose.** A first alif needs no mark, nor does the lām after it, taken for the article's, nor a last alif maqṣūra. A word of only such letters was fully marked with no mark at all. The analyzer knows «إِلَى» and was never asked.

**Design.** The article has a word after it, which never starts with a long vowel: before one, the lām is a letter like any other. Function words written without their hamza take the readings of both seats («ان» is إِنْ or أَنْ).

**Push through.** `readings._needs_mark` and `readings.function_word`.

**Never again.** `tests/verification/test_p0080_to_p0087_typed_text.py` replays them. Seen failing with the fix removed.

## P-0088: A word the analyzer does not know could be weighed in one way only, and one wrong mark failed its bayt

- Status: guarded
- Found: 24 December 2026, by Claude, at 16:22, reading where the remaining bayts break
- Area: `readings.propose_readings`, `diacritizer.CattEO`

**Identify.** «المتذلل» at a rhyme had CATT's first reading alone, «الْمُتَذَلِّلِّ», and its bayt failed. Known words fared no better where the analyzer lacks the right noun: «وجدي», my passion, had thirteen readings and not that one.

**Diagnose.** CATT was asked for its best line, not for what else each word could be. Its `alternatives` change one or two letters of a whole line and mostly change case endings, which weigh the same.

**Design.** `CattEO.said` gives for each word where it stands up to k readings that differ in their beats, the least surprising first. More readings let more wrong meters scan, so the plainest one names the meter, and only verse that people wrote is read this way.

**Push through.** Up to six ways for a word that nothing else reads, three for any other (`any-meter.yaml`): the bayts named right rose from 1,684 to 1,792 of 2,100, and those that pass only another meter from 49 to 65.

**Never again.** `tests/verification/test_p0085_p0088_marked_text_steers.py` holds the order, the ceiling, that no two ways weigh the same, and where they are offered. Seen failing with the fix removed.

## P-0089: «الِانْتِظَار», «يَكْرَهُ» and «وَتَاللَّهِ» were written as nobody says them

- Status: guarded
- Found: 24 December 2026, by Claude, between 19:28 and 19:33, reading where the last 106 of the fifth sample's 191 bayts that fit no meter break
- Area: `prosody.write_word` (PW03, PW08), so the study's profile and the studio's poems as well as pasted verse

**Identify.** A noun that begins with a hamzat al-waṣl of its own, after the article, was written with two still letters at its start: «الِابْتِسَامِ», properly marked, came out as اْلِابْتِسَامِ. Any hāʾ at a word's end after a vowel was drawn out as a pronoun's, so «يَكْرَهُ» and «يُشْبِهُ» ended on a long ū. «وَتَاللَّهِ» kept its alif. A bayt with one of these failed however well it was marked. Claude has written none of them so far (0 of 6,234 words), and a poem on waiting or longing, «الِانْتِظَار», «الِاشْتِيَاق», would have been refused.

**Diagnose.** Three rules knew the usual case and took it for the only one. Hamzat al-waṣl was looked for at the start of a word, and never after the article. A final hāʾ was not asked whose it was. The oath was known by its bare spelling alone (P-0049), and it is nearly always said after و.

**Design.** The noun is known by the pattern of its letters, as the verbal nouns of the seventh to tenth forms are, and the lām takes a kasra. That is the rule of the handbooks, and real verse was asked before it was trusted: with the rule alone, bayts read rightly fell from 49 to 36 of 73. Poets say the hamza of these nouns more often than they drop it, «الْإِرْتِحَالِ». So both ways are tried (PW17), and only a kasra typed on the lām decides. A hāʾ is the word's own when its vowel is not the one a pronoun's would take after that letter, when the word has the article, or when its root is one of those that end in hāʾ. «يَا أَللَّهُ» may keep its hamza too.

**Push through.** On 73 real bayts with such a noun or the oath, the meter is named rightly for 62, against 49. On 400 with a word of a root in hāʾ, for 347 against 335, and none is lost. Such bayts are rare: among 2,100 drawn from every meter not one turned on it (`docs/measurements/2026-12-24-all-meters-2.md`). One real bayt of the two-meter benchmark no longer passes: its poet says «أَنْتَهِ» with a long ī, a licence that the old rule let through because it drew out every hāʾ.

**Never again.** `tests/verification/test_p0089_to_p0093_real_verse.py` replays the words of P-0089, a pronoun's hāʾ that must still be drawn out, and nouns that only look alike («الْأَحْبَاب»). Each part was seen failing with its fix removed.

## P-0090: A mark typed by habit on a pronoun's end decided the meter

- Status: guarded
- Found: 24 December 2026, by Claude, between 19:09 and 19:28, reading where the fifth sample's bayts break
- Area: `prosody._sila`, `camel.complete`, `identify.LICENCE`

**Identify.** One bayt with «لَهُمُ» scans only with لَهُمْ, and one with «بِأَنَّهُمْ» only with بِأَنَّهُمُو. The site had typed the other mark, and both failed. «بِجِسْمِيَ» had to be said بِجِسْمِي. The other way round, one «إِنِّي» needs إِنِّيَ, and no reading offered it.

**Diagnose.** The rule that a typed mark binds (D-0027) was made for a poet's own marks. Printed verse and sites put a ḍamma or a sukūn on that mīm, and a fatḥa on that yāʾ, by habit or by machine, whatever the line needs: 1.8% of 47,124 real bayts have the mīm with ḍamma. P-0083 had found the same of «وَهُوَ».

**Design.** In verse that people typed, the other way of saying the ending is tried too (PW18), and costs as much as any licence, so the typed one wins wherever it scans. The analyzer's readings with a speaker's yāʾ come in two forms, ī and iya. A poet's marks bind as before: in the studio's own poems nothing changes.

**Push through.** Of 2,100 bayts that nobody had looked at (`docs/measurements/2026-12-24-all-meters-2.md`), five more are named rightly for this alone, and none is lost.

**Never again.** `tests/verification/test_p0089_to_p0093_real_verse.py` replays P-0090's words, and holds that a poet's marks still bind. Each part was seen failing with its fix removed.

## P-0091: A rhyme on a doubled letter, or on «الْحَيَاةِ», was said in a way that no rhyme is

- Status: guarded
- Found: 24 December 2026, by Claude, between 19:09 and 20:00, reading where the fifth sample's bayts break
- Area: `prosody._write`, `prosody._rhymes`

**Identify.** A bayt that closes on «قَدْ دَلّْ» was written with two still lāms, which no meter ends on. «مِنَ الْخَلِي» for الْخَلِيِّ had no reading. «هُدَاةِ», with its kasra typed, was read هُدَاهْ, though the poem rhymes on -ātī.

**Diagnose.** The rules wrote the last word of a line as they write any other and then lengthened or stilled its end. How a rhyme treats a doubled letter was nowhere in them, and the tāʾ marbūṭa was always a still hāʾ there (PW11).

**Design.** A doubled letter that ends a bayt still is said once (PW19); this is no licence but how such rhymes are counted. Where the ending is not typed, a doubled yāʾ or wāw may end as a long vowel. A tāʾ marbūṭa with a vowel may keep it, as a tāʾ (PW20). The last two are for verse that people typed.

**Push through.** Of 2,100 bayts that nobody had looked at (`docs/measurements/2026-12-24-all-meters-2.md`), three more are named rightly for this alone, and none is lost.

**Never again.** `tests/verification/test_p0089_to_p0093_real_verse.py` replays P-0091's endings, and that inside a line a doubled letter is still two. Each part was seen failing with its fix removed.

## P-0092: A bayt divided one word off fit no meter, and nothing said why

- Status: guarded
- Found: 24 December 2026, by Claude, between 19:09 and 19:28, reading where the fifth sample's bayts break
- Area: `identify.matches`

**Identify.** In one bayt the site broke a word, «الْبَشِي ⁂ رِ», though the meter divides after it. Another is divided one word late. Both are sound, and both were told that a word breaks them.

**Diagnose.** The halves were weighed as they were typed, or as one line that divides inside a word beside the typed place (D-0054). A division that is simply in the wrong place was a case nobody had thought of, though five of the 191 bayts that fit no meter are broken so and one is divided so.

**Design.** Where nothing else fits, the bayt is tried divided a word earlier and a word later, and with a broken word put back whole on either side. Dividing anywhere was tried first: it gave five bayts the meter of their page and six another, and those six cost 10 to 36 nats, the five 0 to 3.4. So the place moves by one word at most, and only for a reading within 12 nats of the plainest. The page then says where the halves divide.

**Push through.** Of 2,100 bayts that nobody had looked at (`docs/measurements/2026-12-24-all-meters-2.md`), six more are named rightly for this alone, and none is lost.

**Never again.** `tests/verification/test_p0089_to_p0093_real_verse.py` divides one bayt early, late and inside a word (P-0092), and two words off, which must fail; `tests/studio/test_weigh.py` holds what both pages are told. Each part was seen failing with its fix removed.

## P-0093: «قاريء», «وَالَمَنزِلُ» and «تُحدِثُه» had no reading that a reader would give them

- Status: guarded
- Found: 24 December 2026, by Claude, between 19:09 and 19:30, reading where the fifth sample's bayts break
- Area: `readings.propose_readings`, `readings.by_convention`

**Identify.** «قاريء» is how many sites type قارئ, and it was read with a long ī. «هُنِّىءَ» had only that reading. «وَالَمَنزِلُ» carries a fatḥa on the article's lām, a slip of the keyboard, and was read as a word that begins with a long ā. «تُحدِثُه» was read with a still hāʾ, since its last letter has no mark.

**Diagnose.** Each is a habit of typing that the rules for marks took at its word. P-0075 had taught them «ىء» and not «يء». P-0086's habit, that a letter without a mark is still, is right inside a word and wrong for a pronoun's hāʾ, which is left unmarked because everybody knows its vowel: 7% of real bayts have such a word.

**Design.** «يء» is looked up as «ئ» only where nothing knows the word as it is typed, since «شيء» is one. The vowel on the lām is dropped only where every analysis of the letters has the article there. A final hāʾ without a mark takes the vowel that the letter before it asks for.

**Push through.** On the fifth sample, where they were found, three more bayts are named rightly for this alone. Among 2,100 that nobody had looked at not one turned on it (`docs/measurements/2026-12-24-all-meters-2.md`): these habits are rare.

**Never again.** `tests/verification/test_p0089_to_p0093_real_verse.py` replays P-0093's words beside the ones that must stay as they are typed. Each part was seen failing with its fix removed.

## P-0094: The studio asked Ollama for a model by its own name for it, and every test passed

- Status: guarded
- Found: 24 December 2026, 22:13, by Claude, on the first real request to a model that is not Claude (the time is the server's log)
- Area: `generation/poet.py`, `tests/studio/test_any_model.py`

**Identify.** `ollama/qwen3:4b` is what a person types to name a service and its model. The studio sent all of it to Ollama, which knows only `qwen3:4b`, and got a 404. 53 tests of the new doors had just passed.

**Diagnose.** A model has two names, the person's and the service's. `Writer.write` handed the door the first. They are the same for every model that `configs/external/models.yaml` knows, and the server that stands in for the services in the tests answers whatever it is asked for, so no test could see it.

**Design.** A test for each way of naming a model that looks at the name in the request itself. A stand-in shows what is sent, never whether a service would take it, so whatever can be tried for real is tried before it is called done (rule 4): here that is Ollama, and `docs/decisions/D-0058-any-model-writes.md` says which services have not been met.

**Push through.** The door gets the service's name. The same request was then answered by Qwen3 4B.

**Never again.** `tests/studio/test_any_model.py` names a model in seven ways and reads the request (P-0094). It was seen failing with the old line.

## P-0095: The copy for the public would have shown what Yahia had typed in a chat

- Status: guarded
- Found: 25 December 2026, 09:40, by Claude, reading the records once more before the first push (the time is the list's file). Nothing was public yet
- Area: `docs/decisions/`, the tool that makes the public copy (D-0057)

**Identify.** 21 decision records quoted the chat message in which Yahia had decided something, word for word as he had typed it, and so did one commit message. The copy made the evening before had passed its search with "nothing private found".

**Diagnose.** The search looked for what somebody had already thought of as private: names, addresses, numbers, keys, other projects, his friend's notes. What Yahia typed was on nobody's list, because in the working repository such a quotation is evidence of who decided (rule 1), and it belongs there. "Nothing private found" meant no more than "none of these kinds".

**Design.** The working repository keeps the quotations. The copy says each one in plain words, in every version of the file, and the search knows one more kind: a line that says who decided and holds a quotation, or a quotation after "he wrote". A search finds only what it was told to look for, so before the first push the 322 different sentences that speak of him or his friend, in any version of any written file, were read as well.

**Push through.** The copy was made again with a plain sentence for each, and its search finds none in any version of any file or message. The reading gave 13 more places to say another way, among them two parts of his friend's notes.

**Never again.** `tools/private/make_public_copy.py` refuses a copy with such a line and names the file (P-0095). Its test was seen failing without that kind.

## P-0096: Files that the tools write took each platform's line endings again, and nothing here could see it

- Status: guarded
- Found: 25 December 2026, 09:57, by the first run on GitHub's Windows machine since 23 December (P-0059): 3 of 1,066 tests failed
- Area: `tools/`, `docs/architecture/source/render.py`, `tools/check.py`

**Identify.** On Windows three files that a tool writes, and that a test compares with the committed one byte for byte, came out with `\r\n`: two reports on Fanar's poems and one file of requests. The files in the repository are right, since all of them were written on Linux. The log did not name the tests: the check showed the last 1,500 characters of pytest's output, and one test's message filled them.

**Diagnose.** It is P-0019 again. Its fix named the line ending where a test had failed, and left 4 places that no test looked at. Its guard was the run on Windows, which stopped on 23 December (P-0059). The new check, run on the old commits, counts 4 such places at the last one that Windows had seen, and 60 on the morning it ran again. A guard that needs another machine is no guard while that machine is off.

**Design.** The mistake can be read in the code, on any platform: a call that writes a text file and names no `newline`, or opens one and names no `encoding`. A check reads every call in `src/`, `tools/` and the figure's source, and the tests' calls for the encoding. Before the fix the tests were also run here with text files written as Windows writes them: three failed, as many as on GitHub, and among them the one its log shows.

**Push through.** All 60 places name `\n`, and the places without an encoding name UTF-8. A failed run now names every test before it shows the end of the output.

**Never again.** `check:text-files` refuses the next one on any platform, before a commit. `tests/test_text_files.py` replays the line that failed and P-0019's own mistake, and a report whose last message is longer than what is shown (P-0096).

## P-0097: The studio's $10 limit was one for each model, and three side by side could spend $30

- Status: guarded
- Found: 25 December 2026, 10:40, by Claude, reading the writer to give one poet many models (the time is the replay's file)
- Area: `src/arabic_poetry/generation/poet.py`

**Identify.** The README, the runbook and D-0058 say that a session stops before it can spend more than $10. With three paid models, each stopped at $10 of its own: a replay with costly answers spent $32.06 in one session. The limit on models without a price, 30 requests, was counted in the same way. With one model, which is how Yahia has run it, both held.

**Diagnose.** `Writer` was written for one model (D-0052) and kept the count of what it had spent. D-0058 made several writers and gave each the same settings, and so each a limit of its own. The page added their sums up and showed them right, and no test had two models that cost money.

**Design.** What belongs to a session is one thing, made once and shared: the money spent and the requests without a price. A writer holds no count of its own.

**Push through.** `Session` in `generation/poet.py`, made when the studio starts and handed to every poet. In the replay the three models together now stop before $10.

**Never again.** `tests/studio/test_any_model.py` lets three paid models write until each is stopped, and counts what they spent together (P-0097). It was seen failing with a count for each.

## P-0098: The page offered models that answer hours later, because their list was read only as its documentation shows it

- Status: guarded
- Found: 25 December 2026, 11:08, by Claude, reading OpenRouter's real list a few minutes before the public push (the time is the list's own file)
- Area: `src/arabic_poetry/generation/doors.py`

**Identify.** Of the 489 models on OpenRouter's real list, 94 are batch models: they answer within a day, for half the price, at another address than the one the studio asks, so a person who picked one on its page would have got no poems. Three more came to light beside it. OpenRouter gives its list whatever the key, so a wrong key passed the start, which D-0060 says it cannot. OpenAI lists models that it takes in another form than the studio's, its pro ones among them, and the page would have said that they do not exist. And Google's image models have a name of their own, «nano-banana», which no filter knew, so that they stood among the poets.

**Diagnose.** The doors' answers in the tests were written from the documentation, by the one who wrote the doors, so they held what he had read and nothing else. D-0058 and D-0060 both say that these services take a key. For a poem they do. OpenRouter's list does not, nor does a refusal, nor do the companies' pages of their models, and that had not been tried. P-0094 had taught the same lesson the day before, that the service within reach is to be tried before the rest is written, and it was kept in the estimate for that work and in no rule.

**Design.** What a service says of a model decides whether it is shown: the ways it can be asked, where the list has them. Where the list says nothing, the words of the companies' own names do. A key is looked at where only a right one opens. And the tests hold what the services themselves gave.

**Push through.** `ChatCompletions.models` leaves out what is not asked through chat completions, and asks OpenRouter's page of the key first (`check` in `configs/external/models.yaml`). A model that is asked in another form has a kind of its own, `way`, and its own words on the page. The filters for OpenAI and Google were set on the names that their pages list. On the page, the real list gives 372 models by 59 makers and none in batches.

**Never again.** `tests/studio/test_any_model.py` holds ten rows of the real list (`tests/studio/openrouter-list.json`), the companies' real names in two heaps, those that write and those that do not, and how OpenRouter, OpenAI and Google really refuse a key (P-0098). Each was seen failing without its fix. Rule 4 of `CLAUDE.md` now says it for every service: what can be met without a key is met before the door is called done.

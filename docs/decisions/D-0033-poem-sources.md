# D-0033: Take the calibration and qualification poems from Arabic Wikisource, checked against scanned editions, and keep AlDiwan-derived text out

- Status: proposed, and deferred by D-0034 until something is published (H-004 in `docs/handoffs/README.md`)
- Date: 23 December 2026
- Decided by: pending Yahia; proposed by Claude from the published terms read on 23 Dec 2026. This record reads terms; it is not legal advice.
- Recorded: 23 December 2026

## Context

Qualification needs permissioned, edition-verified poems (04 §2, 05 §1). Per meter it plans 46 poems in that meter, 12 in other meters and 12 calibration poems: 140 for the two meters before any reuse, with no poet over half of a meter's clusters (DES §7). Training needs a larger corpus later. The only text in hand is the five Shawqi files, every permission `pending` (`data/sources.yaml`); the original notebook names AlDiwan as their source (plan §3).

Terms as read on 23 Dec 2026:

| Source | What its terms say | Origin of the text |
| --- | --- | --- |
| AlDiwan, [Terms of Service](https://www.aldiwan.net/Terms-of-Service) | A text being on the site gives no right to republish it elsewhere (§5). Data extraction, intensive crawling and copying its databases need written permission (§9); so does copying its compilations (§11). A work's age does not by itself mean its rights lapsed (§7). | Its own transcriptions |
| [`arbml/ashaar`](https://huggingface.co/datasets/arbml/ashaar) | "Released under fair use for research development only"; no commercial use; poets and the website's authors may take material down. 254,630 poems, meter labels in 101 classes. | Not named; the sample rows link to aldiwan.net |
| Arabic Wikisource, [copyright policy](https://wikisource.org/wiki/Wikisource:Copyrights) | Every work is public domain or CC BY-SA 4.0, a license that allows use, change and redistribution, commercial or not, with attribution and share-alike. Shawqi's author page marks his works public domain in Egypt. | Volunteer transcriptions; scans of print editions are hosted beside them (for Shawqi, a 499-page الشوقيات and the 1370 AH مطبعة مصر edition of part 1) |
| OpenITI, [release 2025.1.9](https://zenodo.org/records/17767721) | CC BY-NC-SA 4.0. | Mostly Shamela and other online collections, of varying fidelity to print |
| Hindawi | The plan records that its edition of al-Barqūqī's commentary on al-Mutanabbī is marked all rights reserved (plan §3). | Its own editions |

Counted so far: the Wikisource category أحمد شوقي lists 263 pages (its category page, 23 Dec). Whether the five poems of the local files are among them, and how many ṭawīl and kāmil poems each poet has there, is not counted yet. Wikimedia's API answered "429 Too many requests" twice from Claude's workspace on 23 Dec, so the fetch has to run elsewhere.

## Options

1. Arabic Wikisource for calibration and qualification. Each poem's transcription is checked against a scanned print edition before use, and Shawqi's poems come from there instead of the AlDiwan files.
2. Ask AlDiwan for written permission for the five files (and for the texts behind Ashaar).
3. Use Ashaar under its own "fair use for research" statement.
4. OpenITI under CC BY-NC-SA 4.0.
5. Hindawi's editions after written permission, or commissioned verse under written terms.

## Decision

Option 1, proposed. Register Arabic Wikisource as source `wikisource-ar` with `acquisition`, `internal_indexing`, `training`, `evaluation` and `reviewer_access` allowed, `excerpt_publication` allowed with attribution and share-alike, and `hosted_judge`, `adapter_release` and `serving` pending until a release is prepared (D-0002). Each record keeps its page URL, revision ID and the edition it was checked against. The five AlDiwan-derived files stay local fixtures only, as now. Ashaar stays local triage only (`docs/PRIOR_ART.md`). OpenITI is the first candidate for the training corpus, decided at `split_frozen`. Hindawi and commissioned verse are used only for quotas that Wikisource cannot fill.

## Why

- Of the five sources, it is the only one whose terms plainly allow every use the study needs before release.
- The scans beside the transcriptions make edition verification possible, which qualification requires (04 §2).
- Shawqi's poems stay available, so the adapter and its tests keep their meaning, without asking a third party who may never answer.

## Why not

- Option 2: nothing can be used until a written answer arrives, and AlDiwan's terms say that a work's age does not settle its rights.
- Option 3: Ashaar's texts come from AlDiwan. A dataset's own "fair use" statement cannot give AlDiwan's permission.
- Option 4: the license forbids commercial use, and texts derived from Shamela need their own edition check. That is acceptable for training, and weaker for qualification.
- Option 5: all rights reserved, or paid and slow. It stays a fallback for gaps.

## Revisit when

- The survey shows that Wikisource cannot fill a quota (for example, independent kāmil poems, or less familiar poems for the altered items), or a needed poem has no scanned edition.
- AlDiwan or Hindawi grant written permission.
- The training corpus is chosen at `split_frozen`, or a release is prepared (excerpts, adapters, serving).

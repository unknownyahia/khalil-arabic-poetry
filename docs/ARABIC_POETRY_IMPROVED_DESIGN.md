# Khalīl: improved Arabic poetry research platform design

**Full-system implementation design · Revision 4 · 21 December 2026**

The platform takes an Arabic subject, a meter, a rawī and a verse count. It generates a fixed pool of classical Arabic poem candidates, applies a qualified verifier, and records the evidence needed to compare verification-guided selection with model-likelihood selection from that same pool. The system covers source acquisition, historical replay, verifier qualification, the feasibility experiment, model adaptation, final evaluation, independent reproduction and release. It includes an offline research CLI and a controlled demonstration with a specified path to live inference. This design implements **Revision 5** of the [final research plan](../ARABIC_POETRY_RESEARCH_IMPROVEMENT_PLAN.md). The [as-built design](ARABIC_POETRY_EXISTING_DESIGN.md) documents the starting point. The [detailed design package](design/README.md) fixes the exact formats, algorithms, schemas and test fixtures for implementation.

- [Scope and delivery sequence](#1-scope-and-delivery-sequence)
- [Architecture and package boundaries](#2-architecture-and-package-boundaries)
- [Data preparation and partitions](#3-data-preparation-and-partitions)
- [Request and completion contracts](#4-request-and-completion-contracts)
- [Prosody, rhyme and ranking](#5-prosody-rhyme-and-ranking)
- [Candidate generation and selection](#6-candidate-generation-and-selection)
- [Qualification and pilot](#7-qualification-and-pilot)
- [Checkpoint benchmarking and adaptation](#8-checkpoint-benchmarking-and-adaptation)
- [Human evaluation and statistical analysis](#9-human-evaluation-and-statistical-analysis)
- [Originality and release decisions](#10-originality-and-release-decisions)
- [Run storage and recovery](#11-run-storage-and-recovery)
- [CLI, environments and resources](#12-cli-environments-and-resources)
- [Optional demonstration](#13-optional-demonstration)
- [Verification and implementation order](#14-verification-and-implementation-order)
- [End-to-end workflow and artifact contracts](#15-end-to-end-workflow-and-artifact-contracts)
- [Corpus and verifier implementation detail](#16-corpus-and-verifier-implementation-detail)
- [Model execution, training and experiment scheduling](#17-model-execution-training-and-experiment-scheduling)
- [Evaluation evidence, originality and research release](#18-evaluation-evidence-originality-and-research-release)
- [Demonstration API, deployment and operations](#19-demonstration-api-deployment-and-operations)
- [Full implementation sequence and acceptance](#20-full-implementation-sequence-and-acceptance)
- [Independent review traceability](#21-independent-review-traceability)

## 1. Scope and delivery sequence

The initial form is the classical monorhymed poem `الشعر العمودي`. One verse is a complete `بيت` with `صدر` and `عجز`. The original brief's rhyme letter means the rawī of the paused second hemistich in every bayt. The pilot enables full-form `الطويل` and `الكامل` after separate qualification, with requests for two or four bayts and a frozen inventory of supported rawī values. New meters, subforms and longer requests need ruleset entries, independent qualification and a protocol decision before use in a scientific run.

| Milestone | Implementation target | Evidence to advance |
| --- | --- | --- |
| Protocol and fixtures | Archive source files by digest. Define schema, permissions, prosody conventions, labeling instructions and planned tests. | Permissioned fixtures, independent reader roles, identified devices and a dated protocol. |
| Offline vertical slice | Parse a synthetic request and pool, apply deterministic verifier fixtures, record two selections and rebuild a report from those records. | The whole contract runs on CPU using local fixtures, including malformed outputs and interruption cases. |
| Verifier qualification | Qualify meter and rawī on separately labeled authentic and deliberately flawed examples. | Each check meets its per-meter acceptance thresholds. |
| Feasibility | One unmodified checkpoint per attempt, about 40 development requests, two selectors and blinded generated-candidate audits. | Evidence of availability, checker behavior, selection effect, time, memory and reviewer effort. A documented proceed, narrow or feasibility-only decision. |
| Full study | Benchmark unmodified checkpoints, adapt one anchor, freeze the final test, evaluate and audit originality. | The final decision criteria, artifact rights, costs and available review time are committed before opening the test. |
| Reproduction and release | Independent rerun of the agreed work, regenerated tables and documented release manifest. | Traceable permitted artifacts. Demonstration clearance applies to any displayed generated outputs. |

The protocol records threshold values, sampling rules and amendment dates. Configuration examples in this design are engineering starting points. Values that affect scientific inference enter the frozen protocol and its resolved run configuration before the corresponding held-out examples are scored.

## 2. Architecture and package boundaries

```mermaid
flowchart TD
    Source["Registered, permissioned sources"] --> Prep["Ingest, normalize and cluster"]
    Prep --> Split["Frozen poem partitions"]
    Split --> Train["Adapt anchor on training partition"]
    Split --> Index["Training-only overlap index"]
    Request["Frozen request manifest"] --> Generate["Generate a sealed candidate pool"]
    Model["Pinned base or adapted checkpoint"] --> Generate
    Train --> Model
    Generate --> L["Likelihood selector"]
    Generate --> V["Verification-guided selector"]
    Index --> V
    Rules["Qualified meter and rawī rules"] --> V
    L --> Blind["Blinded review items"]
    V --> Blind
    Blind --> Scores["Independent ratings and adjudication"]
    Reference["Permissioned offline reference index"] --> Audit["Originality audit"]
    L --> Audit
    V --> Audit
    Scores --> Report["Paired analysis and reproducible report"]
    Audit --> Report
```

Use one Python package with file-based contracts and explicit dependency direction. Run the model and verifier locally in the reference research workflow. The CLI passes resolved configs and artifact references between modules. Data preparation and evaluation can run independently of accelerator libraries.

| Path under `src/arabic_poetry/` | Ownership and interface |
| --- | --- |
| `domain.py` and `schemas/` | Immutable value objects, JSON Schema versions, status enumerations and canonical serialization. Other modules import these contracts. |
| `data/` | `prepare(source_snapshot) -> DatasetManifest`, `split(dataset, split_spec) -> SplitManifest` and training-index creation. Source adapters emit canonical poem records. |
| `models/` | Resolve a pinned checkpoint, tokenizer and adapter. Provide prompt encoding, candidate generation and conditional token scoring to the caller. |
| `training/` | Build masked examples, run adaptation, checkpoint and resume. Reads train and validation manifests, then emits an adapter revision or a full checkpoint. |
| `verification/` | `parse_completion(text) -> ParseResult` and `verify(request, parsed, profile) -> VerificationReport`. Includes meter, rawī, semantic ranking features and the training-copy policy. |
| `generation/` | `generate_pool(request, budget) -> CandidatePool` and `select(pool, selector_config) -> SelectionResult`. Owns deadlines, slot seeds and attempted token accounting. |
| `evaluation/` | Build blind items, import human judgments, score scheduled requests, run offline originality audits and compute the frozen statistics. |
| `artifacts.py` and `cli.py` | Validate manifest digests and stage transitions, commit run artifacts and expose commands. |
| `legacy/` and `apps/` at repository root | Separate legacy Keras replay and optional service/UI. The service calls the same generation contracts used by the CLI. |

Use typed dataclasses for internal records and versioned JSON/JSONL at file boundaries. Keep resolved configs as inspectable JSON and authoring configs as YAML loaded with a safe parser. Stream corpus records in JSONL shards with a manifest and byte-offset index if random access is needed for training. A local SQLite index is sufficient for exact lookups and shingle postings at initial scale. Treat emitted manifests, predictions and scores as evidence for the report. MLflow can mirror them for browsing.

### Artifact and access boundaries

| Artifact | Writer | Intended reader |
| --- | --- | --- |
| Source snapshot and permissions register | Data steward | Data preparer and rights reviewer. Raw sources remain in the access scope granted by their terms. |
| Corpus, train/validation/test manifests and poet holdout | Data pipeline | Trainer can read training and validation. Final-test access is released to the evaluation run at protocol freeze. |
| Development and final request manifests | Benchmark author | Development runners use development requests. The final evaluator receives the frozen final manifest. |
| Candidate pools, selector traces and resolved run configs | Generation runner | Evaluation runner and research auditors with permission for the recorded text. |
| Blind review packet and ID mapping | Evaluation coordinator | Experts get blind items. The coordinator retains the mapping and adjudication history. |
| Training overlap index and external reference index | Controlled index jobs | The generation runner can read the training index. The external index is available to the offline audit and clearance workflow. |
| Scores, report tables, release manifest | Evaluation and release jobs | Researchers and approved recipients according to the artifact register. |

Represent unresolved and restricted permissions explicitly. Pin the source, derived snapshot and relevant terms evidence. Use capabilities for acquisition, internal indexing, training, evaluation, reviewer access, transfer to a hosted judge, excerpt publication, adapter release and serving. A stage uses the intersection of permissions on its inputs and records the evidence it used. Author the two-meter fixture from cleared editions or commissioned material. The supplied Shawqi files provide local format evidence. Study use requires edition attribution, verified pairing and a recorded use decision.

## 3. Data preparation and partitions

### Source registry and canonical record

For each source, record `source_id`, dataset or edition URL, acquisition date, version or commit, license and terms evidence reference, per-file digest, permitted uses, attribution, owner and known restrictions. Each record carries its source record locator, file or shard digest and source spans. Preserve both an original source value and a canonical value for any label used by the study. Unknown fields are JSON `null` with provenance and review status where required. Keep annotation values distinct from rule-engine predictions. Treat candidate datasets and models as pending until their pinned artifacts and intended uses have been reviewed. [Ashaar dataset card and terms](https://huggingface.co/datasets/arbml/ashaar#license)

This abbreviated record illustrates shape. The text is a structural fixture with intentionally unknown prosody labels.

```json
{
  "schema_version": 1,
  "poem_id": "fixture-poem-001",
  "source": {
    "source_id": "authored-structure-fixture",
    "revision": "v1",
    "record_locator": "fixture-001"
  },
  "poet_id": null,
  "era_id": null,
  "source_theme": null,
  "subject": null,
  "subject_label": null,
  "meter_id": null,
  "meter_subform": null,
  "rawi": null,
  "diacritization": "partial",
  "normalization_version": "nfc-v1",
  "bayts": [
    {"sadr": "طابَ الهَوى", "ajuz": "بَدا القَمَرُ", "boundary_kind": "word_boundary", "source_lines": [1, 2]},
    {"sadr": "مَرَّ النَّسيمُ", "ajuz": "صَفا الخَبَرُ", "boundary_kind": "word_boundary", "source_lines": [3, 4]}
  ]
}
```

The complete schema also carries content digest, actor and method for label assignments, original labels, provenance for each half-verse, data use decision and duplicate-cluster ID once clustering is complete. The stable logical `poem_id` is derived from source ID and the source's stable locator. The record version and content digest identify a specific transcription. For file inputs, record the manifest spelling, resolved on-disk path and NFC display name. Resolve each path segment using an exact UTF-8 byte match first. If absent, require one NFC-equivalent directory entry. Reject ambiguous fallbacks, duplicate physical targets and any resolution outside the source root. Verify the original byte digest after resolution. The decomposed names of Ahmed 04 and Ahmed 07 are cross-filesystem regression fixtures.

### Ingestion and normalization

1. Read only paths listed by the source manifest, within the source root. Check the expected digest before strict UTF-8 decoding. Quarantine decoding failures, illegal controls, malformed rows, missing fields required by an adapter and unexpected structure. Record byte offset or line range, reason and source digest for review.
2. Retain three text views. Keep original bytes and original Unicode spellings for audit. Produce a canonical display/training/scansion view with NFC, normalized line endings and defined whitespace policy, preserving distinctions such as hamza, tāʾ marbūṭa, alif maqṣūra, shadda and vowel marks. Produce a matching view with a separately versioned punctuation, whitespace, tatwīl and diacritic policy. Use language-aware, documented letter folds only in matching where supported by calibration. Save normalization IDs with every derived file. [Python Unicode normalization API](https://docs.python.org/3/library/unicodedata.html#unicodedata.normalize)
3. Let the adapter declare where verses begin and end. A Shawqi adapter first records adjacent candidate pairs with source line offsets. It promotes them to trusted bayts after comparison with a verified edition. A source with verse halves or stanza delimiters can supply those boundaries directly after validation. Preserve per-record source-specific repairs with before/after references. Use explicit quarantine for odd counts, wrapped lines or ambiguous headings.
4. Map taxonomy values into canonical poet aliases, period, source theme, meter/subform and rawī. Record unknown or conflicting values. Source theme and reviewed free-text subject have separate fields and provenance. An example enters supervised conditional training only when all fields required by the prompt are reliable and its use is permitted.

### Training subject acquisition

Use an editor-supplied description after Arabic review, or have a reader write a concise Arabic subject from the poem or accepted excerpt. Start with that route for the pilot-sized adapted dataset. If more coverage is needed, pilot a pinned local `Qwen/Qwen3-1.7B` annotator from the instruction-capable checkpoint with its non-thinking chat template. Generate a single topical phrase from the allowed text after cluster splitting. This annotator is distinct from the base poetry generator. Use the authorized local artifact and record a source decision that covers machine annotation, review and derived labels. Keep author-written final prompts outside this workflow. [Qwen3-1.7B annotation candidate](https://huggingface.co/Qwen/Qwen3-1.7B#enable_thinkingfalse)

Record `subject_label.method` (`editorial_reviewed`, `human_authored` or `local_generated`), parent poem/version, excerpt bayt range, source theme, generator and prompt revisions where applicable, raw proposal, normalized subject, rights decision, review status, sample/batch reference and reviewer evidence. A batch groups the same source revision, generator and prompt with a declared sampling mix over meter, era/theme and excerpt use. Before use, randomly review 100 proposals per batch, or the whole batch if smaller. Score whether the phrase reflects the displayed poem or excerpt, with at least 4/5 required and no unsupported specifics. Double-read a random 20% of the reviewed sample and adjudicate disagreement. Approve batch-based inference when at least 90% of reviewed proposals meet the rule and error review shows adequate coverage for the intended strata. Quarantine flagged proposals and underperforming batches for human rewrite or exclusion. Publish counts, sample precision and training attrition. For the regression fixture, a poem about dawn at sea with source theme `عام` may accept `هدوء البحر عند الفجر` after review, while a war description fails and the coarse theme remains source metadata.

### Duplicate clustering and split algorithm

Build normalized exact fingerprints for the whole poem and every bayt using ordered, delimited half-verses. Collect exact matches, shared distinctive verses, alternate editions and possible excerpts across sources. Generate near-duplicate candidates with normalized character shingles and a scalable inverted index or MinHash index. Start with five-character shingles as a development setting. Confirm candidates using sequence-aware comparisons that capture contiguous or ordered bayt overlap and review uncertain matches with source context. A common quoted phrase or stock rhyme can supply a review flag. A confirmed related poem, alternate edition or excerpt adds an edge connecting source records. Build connected duplicate clusters from confirmed edges and inspect large or weakly connected components for accidental bridging.

1. Identify canonical held-out poets before creating training examples. Move every eligible record for those poets and its cluster into the held-out path if it can be isolated cleanly. Exclude cross-poet clusters with conflicting attribution when a clean holdout assignment would be ambiguous. Log both moves and exclusions.
2. Assign remaining whole clusters to train, validation and within-distribution test using a fixed seed and a stable cluster ordering. A deterministic greedy assignment can optimize the deviation from target sizes and preserve meter coverage. Break ties by a seeded cluster key. Record counts and deviations for source, theme, length, era and meter. Assess sparse strata before approving a final split.
3. Validate that a cluster occurs in one partition, that no known held-out poet occurs in train or validation, and that excluded or unpermissioned records stay out of supervised data. Build the generation overlap index after these checks from the training manifest alone. Confirm that the external reference index excludes clusters found in training.
4. Materialize examples and retrieval indexes after splitting. Every excerpt, prompt variant, paraphrased description and generated derivative carries its parent poem ID, original split and cluster ID. An independently authored request benchmark has its own prompt-family IDs and split. Source-derived holdout requests may use an independently written subject and approved metadata while keeping the source verses out of the prompt.

A split manifest contains source snapshot digests, schema and algorithm versions, alias table revision, stratum targets, seed, rules for cross-partition groups, excluded record reasons and sorted assignments. Recompute the manifest on identical inputs and compare stable bytes. Record corpus totals and eligible counts, missingness, boundary and label audits, duplicate review outcomes and the rights decisions that controlled admission.

## 4. Request and completion contracts

| Field | Contract |
| --- | --- |
| `subject` | Required one-line Arabic subject or phrase, NFC, trimmed of surrounding whitespace, with at least one Arabic letter. A provisional engineering cap is 240 Unicode code points and 960 UTF-8 bytes after normalization. Reject control characters and line separators before trimming. |
| `meter_id` | Required canonical ID from the enabled ruleset, initially `taweel` or `kamil`. The CLI and UI may display `الطويل` and `الكامل` as labels. |
| `rawi` | Required single Arabic rawī letter from the qualified profile. The starting pilot inventory is `ب د ر س ع ل م ن` with no aliases in that set. Enable a subset after checking actual coverage. Future `ء` can accept `أ إ ؤ ئ` only by explicit profile alias. Bare alif, tāʾ marbūṭa and hāʾ retain separate input meanings. |
| `bayt_count` | Required JSON integer from the study profile. The pilot permits `2` and `4`. Reject Boolean and string values in this field. |
| `seed` | Optional nonnegative integer up to `2^53-1` for interchange. For a study, use the assigned seed from the schedule. For an interactive call, resolve and return the seed used. |

The request manifest adds `request_id`, `prompt_family_id`, split, sampling stratum, scope version and permission record. Experiment settings and backend options come from resolved config. A client controls the poem constraints and optional seed. It selects a published profile at most, and the runner controls resource ceilings.

```json
{"subject":"هدوء البحر عند الفجر","meter_id":"taweel","rawi":"ر","bayt_count":2,"seed":1729}
```

Use a versioned zero-shot Arabic prompt for the initial base-model pilot and its fallback. The renderer serializes the canonical request and ends with exactly one LF immediately following `الأبيات:`. The same controlled comparison uses one prompt version across base and adapted checkpoints. A fixed-example remedy, when activated, uses a single independently approved example of the format from disjoint development material, fixed across the applicable arms under a new prompt version. Record rendered bytes or their permitted digest, token IDs and tokenizer revision. Instruction-tuned or specialist systems use an explicit model adapter under the same comparison scope.

```text
اكتب شعرًا عربيًا عموديًا وفق الشروط التالية.
الموضوع: هدوء البحر عند الفجر
البحر: الطويل
الروي: ر
عدد الأبيات: ٢
اكتب كل بيت في سطر واحد وضع || بين الصدر والعجز.
الأبيات:
```

Each canonical output line has the form `sadr || ajuz`. Capture the entire emitted decoder completion after the prompt token span. Parse the payload defined by the shared generation boundary in Section 6, which starts at the first nonblank line. Convert CRLF to LF, remove at most one terminal LF, apply NFC and trim ASCII spaces at the edges of each half. Require exactly one ` || ` separator per line and Arabic letter content on each side. Residual pipes, an internal blank line, invalid controls, replacement characters, standalone headers or code fences fail the structure check. Record original text and one-based malformed line numbers. The supported profile treats the delimiter as a lexical word boundary. Represent confirmed split-word boundaries as `tadwir` in source or expert annotations and return `meter.tadwir_unsupported` for formal evaluation. An uncertain boundary that could change meter is `meter.boundary_uncertain`. Keep such generated requests in the denominator.

```text
طابَ الهَوى || بَدا القَمَرُ
مَرَّ النَّسيمُ || صَفا الخَبَرُ
```

The example is for parser testing. Store `structure_ok` and `actual_bayt_count`, then derive `length_ok` by comparison with the request. A complete parseable poem with a wrong count can be served by an unguided arm and fails the requested length. The verified arm requires both checks. Special model syntax is mapped by a declared native-format adapter and both raw and canonical forms are preserved. Apply the comparable length metric to all scored bayts.

## 5. Prosody, rhyme and ranking

### Roles of the checker and independent readers

The checker decides which generated candidates are eligible during selection. Its predictions and evidence are also scored for qualification and diagnostic agreement. Independent expert labels determine primary meter and rawī success. Rule authors, reading-provider tuners and anyone exposed to checker output during calibration are ineligible to label or adjudicate the qualification, generated audit or final panels. The coordinator validates an assignment roster against those roles and records any replacement under the same exclusion rule.

| Object | Required data |
| --- | --- |
| `ProsodyRuleset` | Version, source and reviewer approval, enabled meter/subform IDs, allowed positions and foot variations, compatible `عروض` and `ضرب` pairs, cross-bayt consistency policy, pause and pronunciation conventions, rawī inventory and branch limits. |
| `PronunciationPath` | Surface span, proposed vocalization, source and rule trace, prosodic writing, pattern symbols, pause mode and completeness of the proposal. |
| `BaytEvidence` | Bayt index, candidate scans for both halves, allowed meter matches and ending variants, proposed rawī values at the `عجز`, check outcomes and reason codes. |
| `VerificationReport` | Parser and ruleset revisions, observed bayt count, per-verse evidence, structure, length, meter, rawī, copying and ranking outcomes, and elapsed time by stage. |

### Meter and rawī algorithms

1. **Compile the approved rule table.** Start by evaluating the relevant Qawafi prosody tables at a pinned revision. Export the paired full-form patterns for the two meters as versioned data with provenance, variation IDs and side roles. Qawafi documents enumerating full `كامل` bayt patterns and allowed terminal combinations. Obtain the same evidence for `طويل` through the pinned implementation or an independently approved rule table. A prosodist signs off on supported variants and on the distinction between full form and subform before qualification. Unit tests use approved examples and role-sensitive negative cases. [Qawafi prosody examples and implementation](https://github.com/ARBML/qawafi#bohour)
2. **Generate bounded readings.** Segment graphemes, explicit marks, punctuation and lexical boundaries with surface offsets. A sufficiently marked half can use the orthographic-rule path when all needed positions are determined by the text and rules. Otherwise call the ranked local provider through the contract in Section 16. Compose only compatible analyses and track search coverage.
3. **Rewrite and match.** Apply the frozen rules for shadda, tanwīn, long vowels, hamzat al-waṣl, clitic boundaries and verse-final pause. Encode vocalized and quiescent positions as a symbol sequence. Look up `(meter_id, sadr_pattern, ajuz_pattern)`. The entry links feet, allowed variations and terminal family IDs. The initial monometer profile requires a consistent approved ḍarb family across a poem, allowing the documented variants within that family. A nearest-pattern distance is diagnostic evidence. [Tahḏīb, rhythm from vocalized text](https://aclanthology.org/2025.arabicnlp-main.15/)
4. **Extract rawī independently.** Apply the paused-ending rules to each `عجز` reading. Record the inferred letter, suffix, and any `وصل`, `ردف` or other rhyme defect as separate evidence. Under the opening convention, the first `صدر` can also rhyme. Hamza seats remain in the text, but a verified pronounced hamza rawī is labeled `ء`. Resolve whether a written trailing alif is prolongation, part of a lexical ending or silent after plural wāw. Resolve whether a final tāʾ marbūṭa is pronounced as hāʾ or tāʾ under the qualified rule and whether that sound carries rawī. Final hāʾ can be a suffix under the ruleset. Ambiguous roles yield an uncertain label. Reviewers record actual rawī as one letter and flag other rhyme defects separately. [Qawafi rhyme and rawī examples](https://github.com/ARBML/qawafi#testing)
5. **Apply the fixed decision rule.** For each check and complete set of plausible readings, return `pass` only if every reading supports the requested constraint and `fail` only if every reading refutes it. Mixed readings, an indeterminate reading or a capped search that could change the outcome yield `uncertain`. For meter, a reading of the whole poem satisfies the check only if every bayt fits and the compatible terminal families have a nonempty intersection. For rawī, every `عجز` must use the requested letter. Section 16 specifies how to apply the same universal rule without enumerating every global combination. A malformed completion receives a structure failure. Handle provider errors and timeouts as execution outcomes.

A candidate's formal eligibility is complete generation, valid structure and length, and `pass` on meter and rawī. The enabled copying policy also has to clear before selection in the full system. Qualification can call the formal checker directly without any ranker or language model.

| Example reason | Use |
| --- | --- |
| `format.delimiter`, `format.blank_line`, `length.mismatch` | Structure and exact-length evidence. |
| `meter.no_allowed_pattern`, `meter.ending_pair` | Determinate formal failures with affected verse span. |
| `rawi.mismatch`, `rawi.ambiguous_suffix` | Observed or ambiguous rawī evidence. |
| `vocalization.conflicting_readings`, `vocalization.search_limit` | Insufficient certainty under the configured reading policy. |
| `verifier.deadline`, `verifier.unavailable` | Model, ruleset, hardware or evaluator execution failures. |

### Subject ranker and repetition

The initial pilot uses a pinned local `intfloat/multilingual-e5-small` with fixed cosine ordering and no learned threshold or weight tuning. Encode the subject with `query: ` and the poem with `passage: `, use attention-mask-aware pooling and unit-normalize vectors. Freeze an aggregation of whole-bayt windows if required by the encoder length, and record covered spans. Use the complete-pool sample's independent pilot subject ratings to compare E5 with lexical overlap and calibrate the full-study ranking. Keep related prompt families together across calibration and validation, and validate new settings on fresh development prompts or grouped held-out development folds. Include irrelevant keyword-heavy candidates and relevant paraphrases. [Multilingual E5 model card and input conventions](https://huggingface.co/intfloat/multilingual-e5-small)

Pilot selection uses a descending subject score after formal eligibility, followed by ascending slot index. For the full system, add a configurable, development-calibrated penalty for repeated bayts or long in-poem spans and a coherence feature if its independent calibration supports use. A simple first choice is proximity of adjacent bayt embeddings, assessed alongside repeated-language penalties. Freeze score transforms and weights before the test, and log every component and the final tie-break. The training index supplies copying flags through the policy in Section 10. Subject ranker scores guide selection and remain secondary evaluation evidence.

## 6. Candidate generation and selection

### Pool lifecycle and budgets

```mermaid
sequenceDiagram
    participant C as CLI runner
    participant G as Model worker
    participant P as Pool store
    participant L as Likelihood selector
    participant V as Verifier selector
    C->>G: Pinned request, slot seeds and generator budget
    loop Each scheduled slot
        G-->>P: Completion or terminal attempt record
    end
    C->>P: Seal ordered slots
    P-->>L: Same sealed pool
    P-->>V: Same sealed pool
    L-->>C: Selected slot and score trace
    V-->>C: Selected slot or typed failure
```

1. Resolve a frozen work item comprising request, model/tokenizer snapshots, engine, rendering rules, seed and budget. Derive one per-slot seed from a stable, domain-labeled encoding of the experiment seed, request ID, generation replicate and slot index. Use the same seed assignment policy when comparing checkpoints. Each execution logs the resolved seeds and seed API. Start with one request and one slot at a time in an isolated model worker so backend RNG calls cannot interfere across requests.
2. Encode the prompt once and verify room for the configured completion ceiling. Use `K=4` for the initial pilot and fallback, with candidate defaults of 256 prompt tokens and 256 new tokens per slot, subject to the frozen tokenizer/device profile. Set the request token ceiling, common generator time allowance and end-to-end deadline with time reserved for selectors. An eight-candidate remedy uses its own frozen and budgeted attempt. Run the model in evaluation mode with resolved sampling and stop configuration.
3. Decode generated token IDs after the prompt using fixed cleanup behavior. Apply the shared output boundary below. Record the raw emitted text and token IDs when permitted, terminal reason, payload end, actual token count, elapsed time and any co-emitted suffix. A token or deadline cap without a normal boundary remains a failed delivery, even if the partial text parses.
4. Preallocate slot IDs from 0 to `K-1` and seal after every slot reaches a terminal state. Normal stops are `eos`, `line_guard` and `blank_line`. Other statuses include `token_limit`, `deadline`, `budget_unstarted`, `cancelled` and `worker_error`. A `worker_error` or `cancelled` slot also records `interruption_cause`, set by the supervisor from system evidence: `host_preempted`, `host_lost`, `storage_unavailable` and `operator_abort` are external, while `code_error`, `out_of_memory` and `unknown` are not. Retain partial records, actual tokens and unreconciled reservations. Apply the attempt policy below before selecting the pool for scoring.
5. Both selectors consume the sealed pool by manifest digest. A result contains `request_id`, `pool_id`, selector revision, selected slot or null, served flag, failure code, elapsed work and artifact references. The verifier may emit `no_eligible_candidate`, `verification_uncertain`, `deadline_exceeded` or `service_unavailable` with decision counts. An optional diagnostic preview carries its actual status.

### Shared output boundary

Start the line counter after the final LF of the prompt. Inspect the stable decoded completion, treating CRLF as LF and waiting for incomplete UTF-8 decoder tails. A physical line is complete when its LF is observed. Blank lines, including ASCII-space-only lines, that come before the first nonblank line are leading blank lines. They do not end the output, stay in the raw record and the scored token span, are counted in `leading_blank_lines`, and are excluded from the payload, which starts at the first nonblank line. Any nonblank physical line counts toward the guard, even if its syntax later fails parsing. After the first nonblank line, the first complete blank line, including an ASCII-space-only line, ends the payload before that line. The LF closing the Nth nonblank line ends the payload immediately after that LF. The earliest of those stops and EOS is the normal boundary. On EOS, include any unterminated final nonblank line in the payload and exclude the EOS symbol. The parser checks that final line's shape and count. Preserve all malformed content before the boundary. An empty payload fails delivery and cannot be ranked by the likelihood selector.

If the last allowed token creates a normal boundary before the deadline, record the normal stop. Otherwise reaching the cap is a truncation. If one emitted token spans the boundary and subsequent characters, store the entire token and raw decoding. Record the exact payload end and co-emitted suffix in UTF-8 bytes. Charge and score the entire boundary token, since the emitted IDs are the model's output, and show reviewers only the delimited payload. EOS and padding remain excluded from mean likelihood. If a native specialist adapter cannot represent equivalent line boundaries, qualify its native stop and report it as a separate system comparison. Keep the four legacy notebook replay prompts on their documented historical settings.

For a separate development count-control diagnostic use the same prompts and decoding budget with the guard at N+1. Classify normal endings of fewer than N, exactly N, and at least N+1 lines, plus capped or indeterminate cases. This measures whether models finish at N before a protective guard forces that count. The primary task evaluates delivered poems under the shared N-line service boundary.

| Selector | Rule on its assigned pool |
| --- | --- |
| Single draw | Serve or fail with the fixed first slot from a one-draw schedule. Use matched settings for untouched and fine-tuned checkpoints. |
| Random | Draw uniformly over all scheduled slot indices with a prespecified seed. The result reflects the chosen slot's status, including failed or unstarted attempts. |
| Likelihood | Rank normally stopped slots with a nonempty payload by mean conditional model log probability per emitted completion token, then lowest slot index. Format and count are scored after selection. If no slot is rankable, record `no_normal_completion`. A prespecified sensitivity arm also considers token-capped slots and counts a chosen capped slot as undelivered. |
| Verification-guided | Evaluate formal results and the training-copy policy, score eligible candidates and select the highest frozen rank. A confirmed gate failure or unresolved check cannot satisfy the verified delivery contract. |
| First ablation | Use the same sealed pool and verified-arm ranker. Retain structure and exact count as the only formal gates, with identical non-formal policies such as copying. Subsequent ablations remove the meter and rawī checks individually as capacity allows. All outcomes remain independently scored. |

### Candidate and selection records

| Record | Required fields and validation |
| --- | --- |
| `CandidatePool` | Schema version, ID, request ID, checkpoint/tokenizer digests, seed and replicate, rendering and generator profile, requested and observed budgets, ordered slot IDs and artifact digest. A sealed pool has one terminal row per scheduled slot. |
| `CandidateSlot` | Pool and slot IDs, slot seed, terminal status, stop reason, interruption cause when applicable, start/elapsed durations, intended/observed token counts, raw-text artifact and digest if present, payload start and end in raw UTF-8 bytes, `leading_blank_lines` count and scored token span. Null text and token score are valid for an unavailable slot. |
| `CandidateAssessment` | Pool and slot IDs, parser result, structure and length, verifier outcomes and evidence reference, scalar likelihood sum/count when scored, and rank components when enabled. Each assessor writes its own immutable records. |
| `SelectionResult` | Request, replicate, pool and arm IDs, selector version, selected slot nullable, outcome, served, explicit failure code, deadline and actual duration, and content evidence reference when applicable. Each scheduled arm has one outcome row. |

Choose failure status before publishing the result. A consumed deadline produces a timeout row. Worker or evaluator failure yields an unavailable row with the failing stage. If the verified arm completed all required checks and there is no eligible candidate, return `verification_uncertain` when an unresolved decision could make a candidate eligible and `no_eligible_candidate` when observed outcomes rule out all candidates. Carry format and copying causes on individual candidate rows for diagnosis.

### Computing model likelihood and time

Let `P` be the encoded prompt length and `C` be the number of emitted content tokens, excluding EOS and padding. Compute the mean of `log p(x[P+j] | x[:P+j])` for `j=0..C-1`. In a teacher-forced forward pass, the logits at index `P+j-1` predict token `P+j`. Use the stored generated token IDs, the model's unmodified logits and stable log-softmax in suitable accumulation precision. Accumulate one candidate or a small microbatch at a time and persist the scalar sum and denominator. A zero-token completion has an undefined score. Sampling processors can modify probabilities during decoding. The likelihood score measures the original model distribution. [Transformers generation outputs](https://huggingface.co/docs/transformers/en/internal/generation_utils#transformers.generation.GenerateDecoderOnlyOutput)

The paired experiment assigns the single observed generator duration to each arm and charges each arm for its own postprocessing, including likelihood rescoring or verification and semantic ranking. A shared generator cutoff leaves the same bounded compute envelope for the selectors. Enforce the same end-to-end deadline per arm. Incomplete selection at the deadline produces a failure row in the scheduled denominator. A completed candidate is served by an unguided arm when it parses and arrives in time, even if it violates requested content or count. A timeout or token-limited completion records a failed delivery under the primary contract.

Profile warm end-to-end performance with uncached runs of each arm, on the reference device and fixed concurrency. Interleave arm order and synchronize accelerator work at timing boundaries. Report cold startup, per-stage work, p50/p95 experienced time up to the deadline, the share censored at the deadline, and memory and token usage. Record successful-only timings as a diagnostic. The quality analysis continues to use the identical saved pools. [PyTorch CUDA timing and synchronization](https://docs.pytorch.org/docs/stable/notes/cuda.html) · [PyTorch MPS operations](https://docs.pytorch.org/docs/stable/mps.html)

### Attempt inclusion and offline selection

Allow at most one retry for a documented external infrastructure interruption before the pool is sealed, such as worker host preemption. Only an external `interruption_cause` qualifies, and the supervisor records it before anyone inspects the slot's output. Start a new linked attempt with the same request, exact configuration, K and per-slot seeds. A sealed pool is immutable. Allow at most one selector retry from that exact pool for a documented external selector interruption. Use the original pool's generation elapsed time and the same per-arm budget for the resumed selection. A model-induced OOM, malformed output, truncation, normal abstention or measured deadline miss is an included outcome and remains in the scheduled denominator. If external retries are exhausted, also include an explicit failure. Include the first outcome eligible by this policy in the frozen schedule row. Publish attempt counts, causes and measurements alongside the selected records.

`arabic-poetry select` consumes a sealed pool and immutable assessments with stored likelihood sum/count, stop and score versions, plus the selector config and schedule. An eligible scored slot with an absent required assessment is a typed selector-input failure. The `no_normal_completion` result means the pool actually lacks normally stopped slots with a nonempty payload. In offline replay, use recorded timing evidence and return selection rows without model initialization. Where a supplementary selector lacks timing evidence, publish its decision as a content diagnostic and time the workflow separately. `generate` calls the same selection library. Charge primary likelihood scoring only for its normally stopped candidates. Score any capped slots for the permissive sensitivity analysis separately. Uncached timing runs supply performance evidence and the saved included outcomes reproduce the quality table.

## 7. Qualification and pilot

### Verifier qualification protocol

Define one qualification record per fixture variant with a source-poem cluster ID, displayed text, requested meter and rawī, perturbation, vocalization condition, intended truth for each check and final adjudicated truth. Keep variants of a source poem in one partition and calibration/qualification clusters disjoint. Choose permissioned source poems and screen for overlap with known learned-tool training sources. Include fully, partly and unvocalized cases, allowed variations, wrong rawī with sound meter, broken meter and sound verse in a different meter paired with the wrong requested meter. Add malformed and unsupported-boundary examples as separately labeled controls.

Two independent prosody readers label displayed structure, actual meter, scansion, terminal family and rawī. They scan each display as written: emitted short vowels, tanwīn, sukūn and shadda are binding, unmarked positions may take any reading the approved conventions allow, and a mark that breaks the meter or the rawī makes that bayt invalid. The checker's reading provider applies the same rule (Section 16), and the same instruction governs pilot audits and the final panel. Conceal requested and perturbation labels and checker outputs during annotation. An independent adjudicator resolves disagreements using source evidence and approved conventions. The coordinator checks all three assignments against the separate rule-author and calibration-access roster before export. Pair adjudicated observations with requested values only after sealing the labels. Run the frozen checker against that evidence. Preserve eligibility and unresolved cases before scoring.

For each of the two requested meters and for each check (meter and rawī), predesignate at most one primary observation per independent source-poem cluster in each truth group. Choose the case mix and sample sizes in advance and retain additional variants for grouped diagnostics. Require all of the following per meter/check group.

- Valid-example pass rate at least **80%**, with abstentions on valid examples counted in the denominator.
- Observed false accepts divided by adjudicated invalid cases at most **5%**.
- Exact one-sided 95% upper limit on that false-acceptance probability at most **10%**.
- Valid-example pass rate at least **80%** within each gated vocalization condition, defined below the workload table.

Report explicit false rejection, abstention, raw counts, agreement and rates by meter, vocalization and negative type. For `x` false accepts in `n` independent invalid cases, compute the Clopper–Pearson upper limit with the 0.95 quantile of `Beta(x+1, n-x)` for `x<n`, or 1 when `x=n`. Use source-poem-cluster resampling for diagnostic rates that include multiple versions. Illustrative exact minima from the scoped calculation are below. They are planning aids for selecting the evidence size before observing results. [SciPy exact binomial confidence intervals](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats._result_classes.BinomTestResult.proportion_ci.html)

| False accepts | Minimum independent invalid cases meeting both error gates | Upper limit at that count |
| ---: | ---: | ---: |
| 0 | 29 | 9.81% |
| 1 | 46 | 9.90% |
| 2 | 61 | 9.96% |
| 3 | 76 | 9.89% |

| Planned workload | Per requested meter | Two meters |
| --- | ---: | ---: |
| Shared valid displays for the two checks | 30 | 60 |
| Invalid meter displays across independent groups | 46 (34 broken-foot, 12 sound other-meter) | 92 |
| Invalid rawī displays with sound meter | 46 | 92 |
| Primary displays before any reuse | 122 | 244 |
| First-pass formal readings at two per display | 244 | 488 |
| Separate calibration target clusters, starting reserve | 12 | 24 |

Plan for 46 eligible target-meter clusters plus 12 independent other-meter negatives per meter. Reuse a target poem across truth groups or checks only within the declared grouping rules and for a single observation in each applicable group. Reserve additional distinct sources for screened overlap and controls. At illustrative rates of three minutes per initial read and six minutes per adjudication on 20% of displays, the primary work is about 24.4 reader-hours plus 4.9 adjudicator-hours. If the 24 calibration clusters contribute up to three displays each with two reads, reserve up to another 7.2 initial reader-hours at the same rate. Budget source verification, additional controls and fresh requalification separately and replace planning rates with measured times. The Phase 1 record has confirmed edition/record quotas and approved uses, named independent readers/adjudicator in the restricted roster and named rule authors, and a dated budget and reserve. Candidate editions are listed in the research plan. Cap any one poet at half of a meter's qualification clusters, take deliberately altered items from less familiar poems or commissioned verse, and report results by poet. Poems used as worked examples or unit-test fixtures, including those in the detailed design package, are rule-author material and stay out of qualification clusters. The supplied Shawqi meter assignments remain provisional until expert confirmation.

Match the qualification vocalization mix to the generators. Before freezing the case mix, run an unscored vocalization survey on both pilot checkpoints: the eight readiness prompts with four draws each, using the planned prompt, boundary policy and decoding settings. The survey needs only the generation path of the model runner. Classify each nonempty payload by the share of Arabic letters immediately followed by a short-vowel, tanwīn, sukūn or shadda mark (U+064B–U+0652): unvocalized below 5%, fully vocalized at 30% or more, and partly vocalized otherwise. These starting cut-offs come from the supplied Shawqi transcriptions, whose vocalized lines have a median marked share of 50% and a 1st percentile of 29%. Confirm them on calibration data before freezing. Allocate valid and invalid displays in proportion to the pooled survey, keeping at least three valid displays per condition and meter for diagnostics. A condition is gated when it makes up at least a quarter of either checkpoint's surveyed output, and it must then also reach 80% valid-example passes within that condition. Repeat the survey if the prompt, boundary or decoding settings change before the pilot, and again on the adapted development bridge. If a condition that was not gated reaches a quarter there, qualify it on fresh clusters before final test access.

Proceed with both meters when each of their checks qualifies. A change to a failed rule is calibrated with development data and qualified again on fresh clusters before use. A narrower study scope requires a dated protocol decision before new scoring.

### Inference-only pilot schedule

Lock the initial `Qwen/Qwen3-0.6B-Base` and sole fallback `Qwen/Qwen3-1.7B-Base` revisions, renderer, boundary policy, `K=4`, decoder and candidate budgets before collecting scored data. Freeze absolute readiness deadline in seconds, approved device/host capacity in bytes and context settings before screening either model. After one warm-up, run eight unscored one-slot prompts, four per meter and balanced across the two lengths. Require eight valid terminal attempts (EOS, boundary stop or token cap) within budget, zero worker errors, OOMs or deadline events and measured memory at most 80% of each applicable capacity limit. Validate boundary and score parity on synthetic traces. Treat natural format compliance as a recorded readiness diagnostic and assess model quality on the pilot.

Use approximately 40 development requests, half per meter, balanced across subject, rawī and two or four bayts. Share each pool across pilot arms. The pilot uses qualified formal checks and fixed E5 cosine ordering. Add and validate copying, repetition and any learned score combination for the full profile under the development and holdout rules.

| Review stream | Sampling and evidence |
| --- | --- |
| Selected outputs | Blind the two delivered selections for each scheduled request. Two fluent Arabic raters score subject and literary quality. Two prosody readers judge the formal constraints and use independent adjudication. Reuse a blind rating for identical displayed text within the same request. |
| Candidate verdict sample | Freeze a seed and caps, initially up to eight per formal disposition (pass, fail, uncertain). Sample candidates within each status and send them to the two blind prosody readers. Report sampling fractions and verdict disagreements by meter and failure type. |
| Complete-pool sample | Before generation select five requests per meter at random. Review every scheduled slot in these ten pools. Log definite operational failures, and grade completed candidates for formal validity and subject fit. Compute both expert-confirmed formal availability and full four-constraint availability per pool. Report confirmed presence, confirmed absence and indeterminate availability. |

For a pool with a truly compliant candidate, follow its ID into the eligibility trace and the selected outcome. This links failure to candidate scarcity, verifier rejection of valid verse, ranker error or late delivery. For unresolved expert cases, show the confirmed availability rate and the bound obtained by counting all indeterminate pools as possible passes. Use exhaustive pool reviews for the overall candidate error estimates, and use the disposition-based sample for deeper review of checker decisions. At the initial `K=4` the workload before duplicate-rating reuse is 160 literary ratings on selected outputs, 80 supplementary subject ratings and 288 formal judgments. At `K=8` it rises to 160, 160 and 368. Calibration and adjudication come on top in both cases.

Activate the fallback at most once, using its own readiness evidence and a reserved fresh development set with equivalent strata and disjoint prompt families. The trigger is either initial readiness failure or expert-confirmed scarcity, defined by at most one of the ten pools containing a formally valid candidate, with all ten pools conclusively classified. Checker rejection of expert-valid candidates calls for verifier diagnosis. Retain the attempt history and evaluate selection differences within each attempt.

Before scoring, record the minimum eligible-pool share and a cost and staffing envelope. Review paired gains and losses, delivery, error patterns, reviewer hours and the device profile. Correct a demonstrated boundary defect on unscored data before interpreting scarcity. If a readiness-qualified checkpoint still gives insufficient candidate availability after any triggered fallback, apply a bounded, preregistered route. Try K=8 if funded. If malformed format still limits the pool, test a single frozen approved example while keeping all other aspects of the current comparable prompt profile fixed. If the resulting base runs still leave adaptation feasibility unanswered, allow a separately budgeted development-only LoRA attempt on permitted training material. A starting ceiling for that remedy is 100 optimizer steps or 100,000 target tokens, whichever comes first, within the approved time envelope. Use at most one run per remedy, on fresh disjoint development requests. Freeze one feasibility-phase ceiling on newly authored development requests, reviewer-hours and compute that covers the fallback, every remedy and the adapted bridge. Reaching it stops the ladder with a narrow or feasibility-only decision. Activate or skip each step using the documented failure class and readiness/capacity criteria, and report all results. Full benchmarking and long training follow the plan's resource gate.

The base pilot measures candidate supply, verifier behavior and review effort at that checkpoint. After validation selects the adapted anchor, plan a development bridge of about 40 fresh requests balanced across both meters, using the intended study K and matched selectors. Include the same planned ten fully reviewed pools if staffing permits. Measure expert-valid pool availability, delivery, latency, paired discordance, annotation variance and the vocalization mix in Section 7. Use those results to set or confirm numerical delivery, timing, precision and resource limits. Limited or unfavorable bridge evidence calls for a scoped development remedy, narrower study or feasibility report before final test access.

## 8. Checkpoint benchmarking and adaptation

### Model adapters

| Checkpoint or family | Adapter contract and use |
| --- | --- |
| Legacy `gpt2_base_en` | Separate KerasHub lock and replay entry point. Archive the two originals privately by digest and publish only separately reviewed scrubbed derivatives if publication is permitted. Replay the four pretrained prompts and log exact versions, preset files and seed. Reconstruct Shawqi training from a fresh preset and permitted manifest if approved. Preserve original outputs as historical evidence and use the reconstruction's own run ID. [Historical KerasHub example](https://keras.io/examples/generative/gpt2_text_generation_with_keras_hub/) |
| `aubmindlab/aragpt2-base` | Small Arabic-pretrained comparison. Qualify tokenization, context, supported precision and permitted artifact use. Eligible as an anchor at the documented validation selection stage. [AraGPT2 model card](https://huggingface.co/aubmindlab/aragpt2-base) |
| `inception42/jais-family-590m` | Arabic–English comparison. Pin and review required model code and run the model in an isolated process. Verify load, generation and adapter injection before making it a training candidate. [Jais model card](https://huggingface.co/inception42/jais-family-590m) |
| Qwen3 base models | Use native Transformers support for the pinned Qwen3 architecture. The model card identifies Transformers 4.51.0 as the support floor for the base model. Qualify one locked version with the actual runtime. [Qwen3-0.6B-Base model card](https://huggingface.co/Qwen/Qwen3-0.6B-Base) |
| `QCRI/Fanar-2-Diwan` | Specialist baseline if access and device allow. The native prompt uses structured labels and initial verse content. Map canonical meter and rawī to the pinned vocabulary. Declare how subject and length are supported, log the injected starter, and evaluate the shared controls under the approved native adapter and budget. Track overlap with likely upstream poetry sources. [Fanar model card and native format](https://huggingface.co/QCRI/Fanar-2-Diwan#model-usage) |

Each model config pins checkpoint revision, tokenizer revision, selected files and digests, loader class, default and explicitly resolved BOS/EOS and padding, maximum approved context, precision, model code revision, license decision and prompt adapter ID. Prefer reviewed safetensors and native model classes. Where custom code is required, authorize the pinned revision in the isolated runner and record source review. Load from verified local snapshots during scored runs. [Transformers model loading and custom-code guidance](https://huggingface.co/docs/transformers/en/models#custom-models)

Benchmark unmodified models with a common Arabic task suite, comparable visible output budgets and explicit native adapter declarations. Use identical tokens, deadlines, samples and settings when comparing the same checkpoint and tokenizer. For different tokenizers, log each model's cap, realized tokens and output bytes, and report the compatible control set for each native interface. Choose one anchor on validation by a documented task performance and resource criterion. Save training and validation manifests before adaptation and reserve final prompts until the protocol is frozen.

### Supervised example and loss

Create one example from the canonical request and one eligible poem or documented contiguous bayt excerpt. Set the target count to the actual source excerpt length and carry the parent ID, covered verses and partition. Render the same format used at inference. Build separate prompt and target token sequences under the fixed tokenizer to specify the boundary deterministically. Concatenate the exact prompt IDs used by inference, target IDs and one configured EOS. The target text is the canonical bayt lines joined by LF with no terminal LF, so a fine-tuned model normally ends with an `eos` stop. Apply the documented BOS policy once. Keep every target bayt whole. For examples over the context limit, either choose a predeclared valid excerpt or omit the example and record its cause and target-token count.

```text
input_ids:   [     P0,   P1,   Y0,   Y1,  EOS,  PAD]
labels:      [   -100, -100,   Y0,   Y1,  EOS, -100]
attention:   [      1,    1,    1,    1,    1,    0]
```

Set `labels=-100` on prompt and padding positions using position and the attention mask. This preserves a supervised EOS even if EOS and pad use the same token ID. Shift labels once according to the causal LM interface. Count effective supervised tokens after masking and aggregate loss by supervised tokens, including across gradient accumulation boundaries. The latency and likelihood score in Section 6 uses emitted content tokens as its denominator, with the EOS convention recorded explicitly.

| Training item | Design |
| --- | --- |
| Adaptation | Start with LoRA on the selected anchor. Resolve target modules against that model's named layer types and report trainable parameters. Keep the base state attributable to the pinned snapshot. |
| Config | Version rank, alpha, dropout, learning rate and schedule, context, microbatch, accumulation, clipping, optimizer, precision, epoch/token budget, validation cadence, patience, checkpoint cadence and seeds. A first development LoRA candidate can use rank 8, alpha 16 and AdamW at `1e-4` on the chosen qualified stack. Treat these as starting settings for the declared validation-only sweep. |
| Validation | Record masked validation loss and fixed development task outcomes and cost. Select a run and step by the prespecified rule. Use separate manifests for train, validation and final evaluation. |
| Larger methods | Consider QLoRA and full fine-tuning after the primary paired comparison is resourced. Qualify the quantization library on the device and report an equivalently quantized unmodified control when feasible. Run a full forward, backward, save, reload and short resume check before scheduling long work. [PEFT quantization guide](https://huggingface.co/docs/peft/developer_guides/quantization) |
| Replication and comparison | Use three independent training seeds when resourced. Record the seed schedule, effective target tokens, accelerator time, memory, failed runs and all attempted configs. Matched base and adapted inference uses the same tokenizer, prompt, precision, generation allowance and request schedule. |

Checkpoint at an optimizer boundary after the optimizer and scheduler update. Save complete model or adapter, optimizer, scheduler and precision state as applicable, RNGs for Python, NumPy, framework and active devices, the ordered sampler state, epoch, next batch cursor and effective tokens seen. Load only when base/tokenizer, source, split, config and environment agree with the resume manifest. Match a short uninterrupted run by validating data order, next optimizer step and parameters or metrics within a predeclared numeric tolerance. Keep the same device and pinned stack for that test. [PyTorch reproducibility notes](https://docs.pytorch.org/docs/2.16/notes/randomness.html)

## 9. Human evaluation and statistical analysis

### Final schedule and blind packet

Freeze a schedule keyed by `request_id`, model seed or replicate, and arm before opening the final test. Attach the prompt-family and sampling-stratum IDs and the intended weighting. The primary panel is a stratified random sample of the two matched-pool adapted arms, likelihood selection and verification-guided selection. Keep the untouched and fine-tuned single-draw arms for the matched adaptation comparison and the random selector and ablations for other planned analyses. Publish the sampling rule, power or precision assumptions and eligible arms with the protocol.

1. Preallocate a result per scheduled arm and request replicate. A delivered poem's display bytes are the role-appropriate canonical rendering of its emitted halves. For the poem digest, serialize the two surface halves with ` || ` and join bayts with LF in NFC UTF-8, with no terminal LF. Preserve all emitted vowel marks. A formatter uses the same renderer for every arm and never consumes inferred vocalization or verifier evidence. Blind generated-audit items with malformed payload show that payload through the common text renderer with no repairs or checker labels. Exact equal display bytes within the same request share a blind key and ratings across arms.
2. Randomize and counterbalance presentation. Prosody readers see the bayts and annotate actual meter, ending family, rawī, other defects and evidence under the binding-mark rule in Section 7. Literary raters see the subject and the identical rendering. The coordinator retains generator/selector identity, requested meter/rawī and checker traces privately. The display identity test renders the same candidate through the likelihood and verified paths and asserts byte equality even when the verifier has a different vocalization trace.
3. Assign three independent Arabic literary readers per output and a reserve by a fixed queue, and two independent prosody readers plus an adjudicator under the role exclusion in Section 5. Before dispatch, record participants' consent and their terms for source access, de-identified results, correction/withdrawal contact and retention. Use the same blind packet for reserve replacements after the designated cutoff trigger. Capture item, assessor, rubric revision, values, missing reason and adjudication. Record corrections as revisions with a disposition.
4. If capacity permits after the primary panel, run a smaller blinded panel comparing one draw of the untouched anchor with one draw of its adapted version, using the same settings and rubric. Prespecify the sample and its intended level of inference. Fine-tuning quality remains an exploratory finding if only automatic outcomes or an undersized human panel are available.

| Dimension | Score 1 | Score 3 | Score 5 |
| --- | --- | --- | --- |
| Subject fit | Unrelated to the requested subject. | Develops part of it or uses relevant imagery intermittently. | Develops the requested subject consistently across the poem. |
| Fluency | Pervasive grammar or lexical misuse interferes with comprehension. | Mostly readable with several awkward or erroneous constructions. | Consistently idiomatic, syntactically sound classical Arabic. |
| Inter-bayt coherence | Individual lines form disconnected fragments. | A central subject is recognizable with abrupt transitions or contradictions. | Bayts develop a coherent thought, image or progression. |
| Poetic craft | Formulaic or confused expression with little poetic effect. | Some purposeful imagery or rhetoric alongside routine language. | Sustained, apt poetic imagery and deliberate diction. |

Use Arabic examples for the scale anchors and score 2 or 4 for intermediate performance. Take the median of three independent scores per dimension. If only two remain after the reserve process, take their midpoint and evaluate it without rounding. For example, subject scores of 3 and 4 aggregate to 3.5 and miss the threshold, while 3 and 5 aggregate to 4. With fewer than two usable ratings, store the dimension as missing. Report sensitivity bounds for affected joint and quality outcomes by completing missing scores at the rubric extremes and recomputing the estimands or reporting paired-row bounds. Literary composite requires the aggregated fluency, coherence and craft values. Report assigned, completed, replaced and missing counts and assess independent agreement before adjudication.

### Outcomes and estimands

| Outcome | Computation and denominator |
| --- | --- |
| Primary joint success | Per scheduled in-scope request/arm row, success requires delivery within budget, valid structure, exact count, adjudicated expert judgments that every bayt matches the requested meter and every `عجز` matches the requested rawī, and median human subject score at least 4. A failed delivery or indeterminate formal judgment lacks confirmed joint success. Report generation failures and missing annotation with distinct codes and provide missing-label sensitivity bounds if required. |
| Delivery and length | Delivery counts complete parseable poems returned by the deadline. Exact count compares parsed bayts to the request. Both use the scheduled request denominator. |
| Meter and rawī | Report strict all-bayts request rates and observed-bayt compliance with its own denominator. Show coverage relative to requested bayt slots so partial output is visible. Over-length output is measured only in the N+1 count-control diagnostic, because the primary run stops at N lines. Keep official formal labels and automated diagnostics as distinct data fields. |
| Literary quality | Compare paired composites where both outputs are judgeable. Report usable pairs, coverage and uncertainty. In the all-request sensitivity analysis assign the rubric floor to delivery failures. Treat annotation missingness using the frozen rules. |
| Originality | Report reviewed exact and near-match hits for training and reference indexes, per scheduled and per delivered poem. Document coverage, unresolved findings and any review or release decisions. |
| Efficiency | Per-stage time, uncached warm p50/p95 and cold startup, realized tokens/bytes, timed-out shares, throughput, accelerator and host memory, and cost under the frozen run profile. |
| Intrinsic diagnostics | Use masked perplexity within compatible tokenizers. If comparing across tokenizers with identical source text and loss coverage, report log likelihood in bits per UTF-8 byte and note any lossy normalization. |

### Statistical implementation

Compute the paired joint-success difference on rows with the same request and replicate ID for both selectors. Keep any missing output with its schedule-derived failure status. Where requests are repeated across seeds, aggregate contrasts within the request with the prespecified weighting and retain per-seed estimates. Put each prompt family in one sampling stratum in the schedule so the resampling block stays intact. Compute each stratum's mean paired contrast, then sum with its declared target weight. For intervals, resample prompt families with replacement within strata, keeping requests, seeds, ratings and all arms together. Use a fixed bootstrap seed and a prespecified replicate count, such as 10,000. Report the number of independent families and the assumptions about strata and missing ratings. Freeze a small-sample or sparse-stratum interpretation before opening the test.

Pilot and adapted development bridge inputs for sizing include paired discordance, expert adjudication time, variance of paired literary differences and timeout rate. In an illustrative independent-pair normal approximation, with discordant share `q` and true gain `d`, the standard error is `sqrt((q-d*d)/n)`. A target of +10 points and a positive lower bound require an estimated gain at least 0.10 and above 1.96 standard errors respectively. With `q=0.30` the following illustrates the distinction between a precision target and probability of meeting the two-part decision.

| Independent pairs | True gain | Estimate at least +10 | 95% lower bound above 0 | Both |
| ---: | ---: | ---: | ---: | ---: |
| 175 | 0 points | 0.8% | 2.5% | 0.8% |
| 175 | +10 points | 50.0% | 69.0% | 50.0% |
| 175 | +15 points | 89.5% | 96.5% | 89.5% |
| 228 | 0 points | 0.3% | 2.5% | 0.3% |
| 228 | +10 points | 50.0% | 80.1% | 50.0% |
| 228 | +15 points | 92.4% | 99.0% | 92.4% |

At `q=0.30` and a +10-point true gain, roughly 175 independent pairs give a 0.08 half-width and about 228 give 80% probability of a positive lower bound in this approximation. For the final protocol, simulate the exact family resampling and planned sample structure over the development ranges of discordance, request-family dependence, rating missingness and seed/stratum mix. Include true gains of 0, +10 and +15, and report probabilities of each decision and both together. Lock the simulation seed, analysis code and evidence before final access. Secure commitments for the planned precision and inference level.

| Final decision item | Starting target from the plan |
| --- | --- |
| Practical joint gain | At least **+10 percentage points** for verification over matched likelihood. |
| Statistical evidence | Prespecified paired 95% lower confidence bound above zero. An interval lower bound at least +10 points supports a gain of that size. |
| Literary noninferiority | Lower bound for paired composite difference above **−0.25** on judgeable pairs, subject to the frozen minimum usable coverage. |
| Delivery | Draft target of at least **80%** of scheduled in-scope requests served by the verification-guided arm within the deadline. Confirm the target after adapted development profiling. |
| Warm latency | Draft target of p95 at most **1.25×** matched likelihood, plus the absolute deadline and reference device limit finalized on the adapted development bridge. |
| Cost | Frozen ceilings for generated tokens, memory, accelerator-hours, study spend and inference cost per 100 scheduled requests. |

Prespecify which secondary comparisons support confirmatory inference and how their error rates are controlled. An optional powered fine-tuning panel has its own effect estimand, precision and multiplicity treatment. Report the other arms and ablations as exploratory with uncertainty and denominators. Keep independent evidence for practical success, performance, literary quality and cost visible in the results.

## 10. Originality and release decisions

### Indexes and matching

The selection verifier queries a permissioned index built from the training partition. The offline audit uses that index and a separate approved reference snapshot after removing known training-overlap clusters. Give each index a manifest identifying source editions, covered poets and eras, source and split digests, normalization and thresholds. Keep both query and returned matched spans subject to the permissions register.

1. Query normalized whole-poem keys and whole-bayt keys. Retrieve candidates for distinctive longer passages via shingle postings or a MinHash index. Confirm candidate similarity with aligned spans over the normalized sequence, track ordering and project spans back to the stored source. Calibrate thresholds on copies, variants and recurring stock phrases in development material.
2. For the full selector, apply a frozen copying policy to training-index results. It defines which high-confidence matches exclude a candidate and how to treat ambiguous flags. Persist the reason and an opaque source reference. Profile the index budget like any other verification work. The offline audit inspects the untouched anchor, adapted likelihood arm and verified arm on matched assigned requests under the same detection and review policy.
3. Create a review item for every exact poem or bayt match and each threshold-crossing long-span or near-duplicate hit. The reviewer identifies the source and edition, aligned span, evidence of distinctiveness, and a disposition of formulaic, substantive or unresolved. A match is substantive when a documented source's distinctive expression is reproduced across a whole bayt, a longer passage or a sequence of bayts, verbatim or with minor changes. A second reader reviews ambiguity. Audit a planned sample of rejected candidates if capacity supports it.
4. Report reviewed rates, unresolved cases, thresholds, sampled arms and reference coverage. Relate a no-hit decision to the texts and matchers covered by this audit. The result leaves broader originality undetermined.

### Withholding and investigation

A demo displays outputs from a clearance manifest. Clear an unflagged poem within the approved workflow or one whose flagged match was reviewed and resolved as non-substantive. Hold a flagged poem during review and withhold confirmed substantive and unresolved matches. When the same displayed text appears in several arms or the audit or model revision changes, carry forward the disposition only for an identical text digest, matching audit policy and compatible release permission. Release jobs retain decisions and evidence even when a poem is withheld. Research denominators keep the scheduled observations and report permitted aggregates.

Investigate any confirmed full-poem or consecutive-bayt reproduction, substantive matches recurring across at least two independent request families, or a verifier-arm increase above the frozen matched-request margin. Trace training hits through corpus versions and clusters. Trace external-only hits through available pretraining evidence and inspect the candidate and selector records when arm rates differ. Hold the affected demo checkpoint or configuration until the case is reviewed and remedies, if any, are re-audited. A remedy chosen after seeing final outcomes needs fresh held-out evidence for a new confirmatory claim.

### Source takedown

The data steward records a reported takedown using the source/version, affected record IDs, supporting evidence, effective scope and status. A verified change to permissions supersedes the old capability decision. Traverse the manifest lineage through variants, partitions, matching indexes, training examples, checkpoints, reviewer packets and release bundles. Suspend affected training or scoring inputs and public outputs while their permissions are reassessed. Rebuild approved derived files from the superseding snapshot and issue a new eligible release only after its clearance and lineage checks pass. Retain provenance and audit evidence within the allowed scope. A revocation fixture should reject a dependent package even when its original file digest still verifies.

## 11. Run storage and recovery

### Storage layout and identity

```text
runs/<run_id>/
  run.json                     # attempt, parent and experiment fingerprint
  resolved_config.json         # exact parameters and input manifest digests
  environment.json             # code, libraries, hardware, device and precision
  schedule.jsonl               # immutable request and arm assignments
  pools/<pool_id>/             # ordered candidate rows and the sealed manifest
  selections/<arm>.jsonl       # selected IDs, typed outcomes and timing
  checkpoints/                 # verified checkpoint packages and latest pointer
  review/                      # controlled human evidence and blind mapping
  audit/                       # controlled matches and release decisions
  scores/                      # per-request and aggregate data
  report/                      # reproducible tables, charts and artifact index
```

| Identity | Construction and use |
| --- | --- |
| `run_id` | Unique execution attempt ID. Record parent ID when repeating an experiment or rerunning a failure. |
| Experiment fingerprint | Digest of canonical resolved config, code revision or source-manifest digest, environment identity, input manifests, model/tokenizer revisions, seeds, prompt and evaluator versions. Keep timestamps and mutable progress fields out of the semantic fingerprint. |
| `pool_id` and slot ID | Stable within a run for the work item, checkpoint and replicate. Candidate slots use their integer indices. Separate the scheduled identity from the sealed pool manifest digest. |
| `blind_id` | Opaque ID scoped to the request and exact display text. Only the coordinator links to runs and arms. |
| `content_sha256` | Integrity digest over the exact stored file bytes. For structured digest inputs, use the serializer profile below. |

Pin the CPython runtime version for artifact producers. Apply field-specific normalization before serialization. Canonical text fields use NFC/LF where declared, raw text and the actual path spelling stay intact, and record keys are strings. Encode JSON with `json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)` and then UTF-8. Use schema-defined numeric types, normalize floating negative zero to `0.0` and use the pinned CPython finite float encoding. Reject duplicate input keys and non-finite numbers. Hash a standalone canonical object with no terminal LF. Each JSONL record receives exactly one LF before hashing the file. Define row sort keys in each manifest. Independent readers verify bytes directly or reproduce them with the pinned helper and golden byte/digest fixtures.

Run state flows from created to running to completed, failed or cancelled. Validate configuration and dependency digests before opening artifacts. The scheduler and individual workers can record typed events, but a single owner publishes each manifest. Use separate filenames for concurrent worker shards and merge deterministic key order at stage completion.

1. Stage files under the destination filesystem, write and flush them, compute digests and verify the manifest. Publish the final manifest or a small pointer atomically only when the package is complete. Readers consume published packages and verify the referenced files. Keep pending output and previous valid checkpoints recoverable. [Python atomic replace semantics](https://docs.python.org/3/library/os.html#os.replace)
2. Lock the run writer for mutation and verify digests when reattaching a stage. Preserve interrupted attempts and their terminal causes. A timed retry has a new linked attempt ID and obeys Section 6's single external-infrastructure retry and inclusion policy. Recorded model failures remain included for their scheduled observations.
3. Resume training from a valid optimizer-boundary checkpoint only after verifying input and environment equality. Restore the saved RNGs, sampler and data cursor before fetching the next batch. Record later incomplete work as superseded by the resume. Merge metrics by stable step keys and retain event history.
4. Rebuild reports from sealed selections, review outcomes and scoring config. Identical label imports are idempotent by item, rater and revision. Use explicit amendments for corrected or superseded data. Protect original text, candidate traces and rater mapping with access controls and keep routine operational logs to IDs, counts, timing and reason codes.

## 12. CLI, environments and resources

### Command contracts

| Future entry point | Inputs and observable result |
| --- | --- |
| `arabic-poetry data prepare` | Registry, approved snapshot and normalization config. Writes canonical records, rejected source spans, source and data digests and coverage report. |
| `arabic-poetry data split` | Dataset and split config. Writes immutable train, validation, within-distribution test and poet-held-out manifests and disjointness evidence. |
| `arabic-poetry data index` | Declared index role, source or split manifest and matching profile. Writes a training index from the train assignment, or an offline reference index with a checked training-overlap exclusion manifest. |
| `arabic-poetry baseline replay` | Legacy preset manifest and replay config. Writes environment, historical prompt outputs, timings and optional permitted reconstruction evidence. |
| `arabic-poetry verify` | Request fixtures or a candidate manifest and frozen verifier profile. Writes typed parser and verifier outcomes with reasons. |
| `arabic-poetry select` | Sealed pool, request/schedule references, assessments, stored likelihood and selector config. Writes typed outcomes and a trace without initializing the generator. |
| `arabic-poetry generate` | Request manifest, pinned model profiles and selector config. Writes sealed pools and assessments, invokes the same selection implementation and writes one row per scheduled arm. |
| `arabic-poetry train` | Matching train and validation manifests and adaptation config. Writes training events, checkpoints and resume state. |
| `arabic-poetry evaluate qualify` | Separate evidence manifests for calibration and expert-adjudicated qualification. Returns per-meter/check evidence and qualification status. |
| `arabic-poetry evaluate export-review` and `import-review` | Scheduled outcomes, review spec and role. Writes blind packets and validates returns before scoring. |
| `arabic-poetry evaluate score` and `audit` | Frozen outputs, labels, endpoints and permissioned indexes. Writes per-request metrics and originality evidence. |
| `arabic-poetry report` | Approved run, scoring revision and artifact scope. Rebuilds summary tables, error examples, cost and coverage figures and release manifest. |

A command validates paths, permission scope and manifest digests before model work. Use exit code 0 for a successfully written scientific result, even when a scientific criterion fails. Use a distinct usage/input failure code and an execution failure code. Emit a machine-readable terminal summary with artifact path, attempt ID and status. Keep the CLI import path free of model initialization until a command actually needs it.

An example first pipeline invocation sequence for the implementation follows. The fixture manifest is authored for the offline test.

```bash
arabic-poetry verify --requests fixtures/requests.jsonl --candidates fixtures/pool.jsonl --profile configs/verification/fixture.yaml --out runs/fixture
arabic-poetry select --requests fixtures/requests.jsonl --pools fixtures/pool.jsonl --assessments runs/fixture/assessments.jsonl --likelihood-scores fixtures/likelihood.jsonl --config configs/evaluation/fixture.yaml --out runs/fixture
arabic-poetry evaluate score --run runs/fixture --ratings fixtures/ratings.jsonl --protocol configs/evaluation/fixture.yaml
arabic-poetry report --run runs/fixture --out runs/fixture/report
```

The pilot config resolves the same runtime interface with an approved real checkpoint and frozen model settings. A concrete starting shape follows. The referenced device profile supplies the actual seconds, memory and concurrency ceilings measured during readiness. Validate that the effective prompt plus the per-slot ceiling fits the approved model context and that the total token budget can cover the scheduled slots under the intended profile.

```yaml
schema_version: 1
purpose: feasibility
models:
  initial: configs/models/qwen3-06b-base.yaml
  fallback: configs/models/qwen3-17b-base.yaml
generation:
  slots: 4
  max_prompt_tokens: 256
  max_new_tokens_per_slot: 256
  max_new_tokens_total: 1024
  stop_policy: requested_lines_blank_eos_v2
  prompt_profile: arabic_zero_shot_v1
  sampling: {kind: top_p, temperature: 0.8, top_p: 0.95}
selection:
  arms: [likelihood, verified]
  verifier_profile: configs/verification/qualified-two-meter.yaml
  subject_ranker: configs/models/multilingual-e5-small-fixed.yaml
budget_profile: configs/hardware/pilot-reference.yaml
evidence_profile: configs/evaluation/pilot-audit.yaml
```

### Environment profiles

| Profile | Responsibility and qualification |
| --- | --- |
| `cpu-test` | Offline schema, Unicode, parser, split, selector, aggregation, persistence and tiny model tests. Use a tiny randomly initialized local model with a fixture tokenizer for the framework smoke tests. |
| `mps-development` | Native Mac inference or small training only after the installed PyTorch build reports MPS availability and the exact model, dtype, forward and optimizer path qualify. Record CPU fallback behavior and the observed device for each stage. [PyTorch MPS backend](https://docs.pytorch.org/docs/main/notes/mps.html) |
| `accelerator-study` | Pinned Linux driver and accelerator profile for any principal training or inference runs. Record backend flags, compilation, precision, concurrency and storage path. Qualify the resume and uncached profiling procedures on that stack. |
| `keras-legacy` | Independent Python and Keras/JAX/TFDS versions and preset files for replay. Explicitly select device and numeric policy. Use snapshot paths in place of notebook-specific drives and record changes to the replay environment. |

Start with a supported Python minor per profile and commit exact resolved dependencies after qualification. Use reproducible lockfiles and local cached model snapshots. CPU checks in the current workspace used Python 3.13.1 on arm64 with NumPy, SciPy and nbformat. PyTorch, Transformers, PEFT, KerasHub and TensorFlow were absent from that interpreter. Actual accelerator availability and model runtime therefore remain to be measured on a prepared environment.

### Memory and workload estimates

At approximately 0.6B and 1.7B parameters, raw two-byte weight storage is on the order of 1.2 GB and 3.4 GB respectively. FP32 approximately doubles those figures. From the published model configs, an ordinary unquantized KV cache at batch one and total sequence length 512, with 28 layers, eight key/value heads, head width 128 and two bytes per element, is about 56 MiB. A full FP32 logits matrix over 512 tokens and a vocabulary of 151,936 is about 297 MiB before framework overhead. The runtime footprint also includes activations, dtype conversions, tokenizer and allocator buffers. The model and subject ranker may run in different processes or devices if the measured profile benefits. Use sequential candidate generation and one likelihood-scoring microbatch initially to limit peak memory. [Qwen 0.6B configuration](https://huggingface.co/Qwen/Qwen3-0.6B-Base/raw/main/config.json) · [Qwen 1.7B configuration](https://huggingface.co/Qwen/Qwen3-1.7B-Base/raw/main/config.json)

| Quantity | Planning and measurement |
| --- | --- |
| Pilot tokens | At 256 new tokens per candidate, 40 × 4 implies at most 40,960 new tokens per attempt. With eight candidates the ceiling is 81,920. Allow a separate envelope for a triggered fallback and uncached profiling. |
| Inference time | Profile prompt prefill, generation, per-arm follow-up and I/O. Scale measured times by request count and the planned K and add a named reserve for failed runs. |
| Training time | Estimate using effective supervised tokens per second on the eligible sample and planned updates, with separate validation and checkpoint time. Record peak accelerator and host memory and disk use of resume state. |
| Review | Convert pilot judgments and adjudication counts to hours using measured times. A 200-pair primary panel alone can require 1,200 initial literary ratings and 800 formal judgments. Confirm adjudication and originality-review capacity as well as the optional second panel. |
| Cost | Calculate actual or quoted compute hours, storage and reader time by stage. Cap study spend, per-run memory and accelerator time and inference cost per 100 scheduled requests before final runs. |

Use a reference profile with a known checkpoint, tokenizer, prefill length, new-token ceiling, fixed batch/concurrency and measurement scope. A qualification log captures load, tokenization, one uncached generation, an independent equivalent likelihood calculation and a test of cancellation or deadline handling. A training profile adds forward/backward/optimizer, save/reload and interrupted/resumed equivalence on a tiny permitted fixture. Store the resulting profiles with run artifacts.

## 13. Optional demonstration

Start with release-reviewed saved examples exposed through a read-only artifact bundle. The Arabic-first interface shows request fields, a side-by-side view of baseline and adapted outputs on the same request and budget, and an optional verified result. Each bayt shows `صدر` followed by `عجز` in reading order. Use Arabic labels, `lang="ar"` and `dir="rtl"`, with bidirectional isolation for Latin model names, digests and mixed numbers. Keep field status, keyboard focus, labels and errors accessible and test mobile and desktop line wrapping with vowel marks. Source charts and constraint values from the approved results, identifying the model and data revisions. [W3C right-to-left markup guidance](https://www.w3.org/International/questions/qa-html-dir.en.html) · [WCAG 2.2](https://www.w3.org/TR/WCAG22/)

For live use, the planned service uses a thin API and a bounded inference worker. The API validates allowed combinations and routes to a configured model profile. The worker shares the CLI's parser, verifier and selector. A service result carries the resolved seed, request and model IDs, status, resource slots and a permissioned evidence summary. Detailed traces and original text stay with their controlled study artifacts. Deliver generated text only after the clearance workflow confirms that disclosure is permitted.

| API behavior | Contract |
| --- | --- |
| `POST /v1/generate` | Accept canonical request fields, dispatch to a qualified profile and return structured status and permitted evidence. A completed computation can return `200` with `served` or a scientific failure outcome such as `no_eligible_candidate`. |
| `GET /healthz` and `GET /readyz` | Report process liveness and model/validator readiness. A starting or quarantined checkpoint stays out of ready traffic. |
| Rejections and limits | Use `422` for invalid or unsupported requests, `429` for rate or queue limits, `503` for unavailable profiles and `504` for expired deadlines. The server sets per-request K, token ceilings, latency cap and queue capacity. |
| Release review | Use `202` and an opaque clearance reference when display is pending. A controlled status lookup returns text only after a clearance decision is attached to the current digest and policy. Unresolved, substantive or unavailable results stay withheld. |

Track queue depth, latency, timeouts, model and worker errors, validation outcomes, memory and counts of release holds. Use scoped credentials, escaped text rendering and protected research artifacts. On disconnect or deadline, propagate cancellation to the worker and release queue capacity when the work stops or is isolated. Verify restart and rollback to a known good checkpoint/profile pair, including release manifest compatibility, under expected load. The static demonstration can ship independently of the live API's readiness when the approved findings and assets are sufficient.

## 14. Verification and implementation order

### Scoped design checks performed

These checks used notebook inspection and disposable Python fixtures. Their results support the described data and control contracts.

| Check | Observed result |
| --- | --- |
| Source validation | Both notebooks passed nbformat validation and all 26 code cells parsed. All five text files decoded as UTF-8 and all seven source digests matched the plan appendix. |
| Completion parsing | Thirteen cases exercised NFC, CRLF, missing and extra separators, headings, blank lines, control characters and malformed halves. A parseable wrong-count poem remained a separate length failure. |
| Pool and delivery rules | The same synthetic four-slot pool gave different selections for likelihood and verification, with stable slot-index tie-break and a retained unstarted slot for random selection. The deadline included each selector's own work. |
| Pilot fallback | A conclusively audited pool set with one formally valid pool triggered scarcity. Two formally valid pools and an unresolved pool followed the other prespecified outcomes. |
| Likelihood and masking | In a toy logits example the raw log probabilities were −0.185 and −1.312. Using top-1 processed probabilities made both zero. The causal index and shared EOS/padding mask checks passed. |
| Split integrity | A clean poem-cluster assignment passed. Fixtures with a cross-split cluster or a poet shared between development and poet holdout were rejected. |
| Recovery primitive | On one filesystem, a staged manifest remained invisible before atomic publication, and altering a referenced artifact produced a digest failure. |
| Exact qualification bounds | SciPy reproduced the one-sided bounds in Section 7, including 10.15% for zero errors in 28 cases and 9.81% in 29. |
| Earlier mock pool-to-report flow | The disposable probe exercised four scheduled outcomes and blind-key reuse. It used the previous sensitivity rule that allowed cap-truncated slots in likelihood ranking. The regression inputs below specify the revised primary contract. |

The checks establish structural and numerical behavior in fixtures. Actual model output, target-device latency and memory, training resume equivalence, and expert-scored meter and rhyme accuracy still require their designated qualification runs. The source permissions decisions and final-study reviewer commitments also remain to be recorded.

Persist this authored mock pair as a regression fixture when implementing the first slice. The evidence fields are test doubles. The example poems exercise recorded structure and mock judgments without asserting real meter or rawī.

```yaml
display_texts:
  a: "طاب الهوى || بدا القمر\nمر النسيم || صفا الخبر"
  b: "طلع الصباح || وسار الركب\nمضى الرفيق || وبان الدرب"
pools:
  fx-1:
    requested_bayts: 2
    slots:
      - {index: 0, stop: line_guard, text: a, logp_sum: -2, content_tokens: 10, structure: pass, length: pass, meter: fail, rawi: pass, expert_joint: false}
      - {index: 1, stop: eos, text: b, logp_sum: -9, content_tokens: 10, structure: pass, length: pass, meter: pass, rawi: pass, expert_joint: true}
      - {index: 2, stop: eos, text: a, logp_sum: -7, content_tokens: 10, structure: pass, length: pass, meter: fail, rawi: pass, expert_joint: false}
      - {index: 3, stop: budget_unstarted, content_tokens: 0}
  fx-2:
    requested_bayts: 2
    slots:
      - {index: 0, stop: token_limit, text: b, logp_sum: -1, content_tokens: 10}
      - {index: 1, stop: line_guard, text: a, logp_sum: -11, content_tokens: 10, structure: pass, length: pass, meter: fail, rawi: pass, expert_joint: false}
      - {index: 2, stop: worker_error, content_tokens: 0}
      - {index: 3, stop: budget_unstarted, content_tokens: 0}
```

| Request | Arm | Selected slot | Delivery | Joint success |
| --- | --- | ---: | --- | --- |
| `fx-1` | Likelihood | 0 | Served | False, expert fixture marks meter invalid. |
| `fx-1` | Verified | 1 | Served | True, all expert fixture labels pass. |
| `fx-2` | Likelihood | 1 | Served | False, slot 0 is excluded by the normal-stop rule and expert fixture marks slot 1 meter invalid. |
| `fx-2` | Verified | — | Failed | False, all slots failed eligibility. |

The expected report has two scheduled rows per arm, two likelihood deliveries and one verified delivery. Joint success is zero and one respectively. Under the permissive likelihood sensitivity arm, `fx-2` selects the higher-scoring capped slot 0 and fails delivery. If slot 1 also lacks a normal stop, primary likelihood returns `no_normal_completion`. For the blind rendering fixture, vary discarded vowel-mark suggestions across two selectors of the same text and require identical displayed bytes and one review item.

For two requested lines, use these boundary fixtures independent of model behavior. The chunks are synthetic decoded evidence and the strings represent raw UTF-8 payload bytes.

```json
[
  {"chunks":["س || ع\n","ب || ج\nلاحق"],"terminal_input":"token_limit","stop":"line_guard","payload":"س || ع\nب || ج\n","suffix":"لاحق"},
  {"chunks":["س || ع\r\n","\r\n"],"terminal_input":"none","stop":"blank_line","payload":"س || ع\r\n"},
  {"chunks":["س || ع\n","ب || ج"],"terminal_input":"eos","stop":"eos","payload":"س || ع\nب || ج"},
  {"chunks":["س || ع\n","ب || ج"],"terminal_input":"token_limit","stop":"token_limit","payload":"س || ع\nب || ج"},
  {"chunks":["\n","س || ع\n","ب || ج\n"],"terminal_input":"none","stop":"line_guard","leading_blank_lines":1,"payload":"س || ع\nب || ج\n"},
  {"chunks":["\n"],"terminal_input":"eos","stop":"eos","leading_blank_lines":1,"payload":"","likelihood_rankable":false}
]
```

Include the canonical-byte golden case `{"n":1,"أ":"ب"}` with no terminal LF for object hashing, and path cases with exact NFC/NFD spellings, a unique normalized alias and an ambiguous normalized alias. Add retry cases for external pre-seal interruption, selector interruption on a sealed digest, and an in-scope model deadline that remains a scored failure. Add a binding-mark pair: a correctly vocalized bayt that scans, and the same bayt with one mark changed so that it adds or removes a syllable. The checker must pass the first and fail the second, and the reader instructions must label the second invalid.

### Implementation slices and acceptance evidence

| Slice | Build first | Acceptance test before the next slice |
| --- | --- | --- |
| 1. Local contracts | Schema validation, canonical serialization, request parser, candidate slot states and minimal CLI. Use synthetic input files and stub generation/evidence. | One command sequence starts from two mock pools, chooses both arms, counts failed slots and regenerates exact JSON and report outputs offline. |
| 2. Data and governance | Source registry, historical read-only archive, deterministic ingest, strict Unicode, fixture provenance and clustered split. | Odd pairs and invalid UTF-8 are quarantined, duplicate runs give the same manifests, and published splits reject cluster, poet and derivative leakage. |
| 3. Formal verifier | Load pinned two-meter pattern tables, reading provider, rawī extraction, typed evidence and qualified gold fixtures. Add the independently rated semantic ranker on development cases. Run the unscored vocalization survey with the pinned generation path before freezing the qualification mix. | Positive, wrong-meter, wrong-rawī, broken-foot, ambiguous and malformed cases have inspectable evidence. Both per-meter checker gates pass on independent qualification data. |
| 4. Model runner and pilot | Pinned model adapter, raw generation, conditional likelihood, fixed pools, deadline accounting and blind review export/import. | A tiny local checkpoint completes an end-to-end smoke. On the qualified pilot model, review-ready pools and timing evidence support the feasibility decision and any fallback decision. |
| 5. Training and full evaluation | Build masked examples and checkpoint/resume, matched baselines, panel sampling, scoring, bootstrap and originality audit. | Uninterrupted and resumed smoke runs agree within tolerance, all scheduled requests are scored, and the full-study resource and review gate is recorded. |
| 6. Reproduction and release | Rebuild results tables, package cards and manifests, document permitted access and exercise the static demo if appropriate. | An independent researcher rebuilds the agreed snapshot and short run and regenerates the report. Public or controlled outputs meet their applicable permission and clearance decisions. |

CI should start with deterministic CPU contract tests and the offline fixture pipeline. Add schema compatibility tests, golden corpus samples, a small locally initialized model test and persistence fault cases as their modules arrive. Test duplicate submission, sample gaps, missing human labels, rank ties, ambiguous scans, normalization edges, late completions and rerun handling. Schedule expensive exact-device tests explicitly and keep their commands, hardware metadata and tolerances in the reproduction guide.

Maintain a separate reliability suite for invalid requests. Include invalid JSON, missing subject, malformed UTF-8, Arabic control/bidi formatting, UTF-8 and character oversize, profile/field combinations outside the catalog, multi-letter rawī, disallowed single letters, Boolean and string bayt counts, seed out of range and prompt/context overflow. Check the matching CLI input error or API `422` and prove that the case never enters a scheduled scientific pool. Track in-scope model-generated malformed text separately as a scientific outcome.

The CPU fixture proves the common data flow. Sections 15–20 specify the artifacts, interfaces, state transitions and acceptance evidence for implementing the whole system, through independent reproduction and the optional live service.

## 15. End-to-end workflow and artifact contracts

### Stage interfaces

Each row represents a callable stage with one inspectable handoff. The CLI can invoke stages individually or run them from an approved schedule. A researcher can start a scoring or report job from preserved outputs without initializing the language model.

| Stage | Required inputs | Published result | What consumes it |
| --- | --- | --- | --- |
| Archive and replay | Original notebook digests, pinned legacy preset, four historical prompts and a permitted corpus manifest for any training replay | Private original-file archive manifest, separately hashed scrubbed derivative if released, pretrained replay outputs and a distinct reconstruction run if exercised | Baseline evidence and historical comparison |
| Source admission | Source version/edition, digest, attribution, terms evidence and allowed activities | Source snapshot manifest and use dispositions | Ingest, reviewers and release jobs |
| Ingest and normalize | Admitted snapshot and adapter and normalization versions | Poem shards, source locations, quarantine records and reconciliation counts | Cluster construction and source audit |
| Cluster and partition | Accepted poem records, permitted-use decisions, alias map and split policy | Approved cluster map and train/validation/test/poet-held-out manifests | Training, evaluation and indexing |
| Build matching indexes | Train partition digest and separate permissioned reference manifest | Training index, offline reference index, matching profile and training-overlap exclusions | Verification-guided selection and originality audit under their index roles |
| Verify and qualify | Frozen meter/rawī rules, permissioned fixture partitions and adjudicated labels | Rule bundle, per-meter evidence and supported scope manifest | Pilot generation and later scored verification |
| Profile and run feasibility | Qualified rules, frozen pilot manifest, pinned checkpoint, readiness and profiling config | Shared pools, per-arm outcomes, blinded audit records, resource measurements and proceed/narrow/feasibility-only decision | Resource review and full-study protocol |
| Benchmark and adapt | Proceed decision and scope, eligible train/validation manifests, model configs and named devices | Unmodified baseline table, chosen anchor, adapter/checkpoint packages and recovery evidence | Final schedule and inference |
| Freeze and execute final study | Frozen test protocol, request schedule, selected checkpoint digests, verifier/ranker revisions and committed budget | Sealed pools, typed outcomes, blind review assignments, imported judgments and scored requests | Statistical analysis and originality audit |
| Audit and report | Frozen test and audit indexes, blinded judgments, selectors' outputs and versioned estimators | Originality dispositions, tables, model/data/evaluator cards and independent-reproduction evidence | Research release |
| Publish permitted bundle | Approved reports, artifacts, access matrix and release manifest | Versioned offline bundle. A demo bundle carries explicit text clearance for every displayed poem. | Researchers and, if enabled, controlled demonstration |

Use one mutable status pointer per attempt under the local writer lock in Section 11. Keep stage handoffs immutable. Before a stage opens content, resolve manifest references against its allowed artifact roots, verify file digests and check that the referenced capability covers the operation. Then validate semantic cross-references such as tokenizer revision and request split. Where a stage has multiple outputs, publish them under one manifest after validation. Express a scientific failure with a completed evidence artifact and a failed criterion. Express an infrastructure failure with a typed attempt status and the evidence that survived.

### Protocol and access transitions

| Decision recorded | Minimum content | Effect on later work |
| --- | --- | --- |
| Qualification version frozen | Meter/subform scope, accepted rule set, label tasks, sample cases, cluster boundaries and statistical gates | Binds the qualification attempt to its independent evidence. |
| Pilot protocol frozen | Audited scope, request and reserve-set digests, checkpoint identities, candidate limits, sample seed and fallback trigger | Fixes the pilot schedule and the only checkpoint fallback. |
| Remedy attempt frozen | Triggering failure class, remedy type, fresh request digest, budget, stop condition and remaining phase ceiling | Fixes that remedy's single scored run. |
| Full-study disposition | Proceed, narrower scope or feasibility report, with linked pilot evidence, hardware, permissions, staffing and budget | Releases full benchmark and adaptation work in approved scope or produces the feasibility report. |
| Development bridge frozen | Selected adapted and base checkpoint digests, fresh request digest, K, selectors, audit sample and remaining phase ceiling | Fixes the bridge run whose evidence sets the final limits. |
| Final-test protocol frozen | Arms, eligible adapted and base checkpoint artifacts, custodian's prior test digest, bridge evidence, sampling weights, score rules, thresholds and analysis config | Grants the evaluation role access to the exact committed test manifest and creates a first-access record. |
| Release bundle reviewed | Permitted file list, scope of distribution, scientific report and clearance for displayed poem digests | Enables the named bundle and, with service readiness, the named demo profile. |

The frozen configuration contains model, data, rule, sampling and environment dependencies by digest. Authoring YAML can use paths for convenience. Resolve those paths and environment-specific defaults into an immutable run config before a work item starts. Set each dependency exactly once in the resolved config. Put execution-only values such as store root and device slot in the recorded environment profile. Store declared scientific and resource thresholds together with units. A later change creates a new config revision through the plan's amendment procedure.

The independent prompt custodian writes the final request file in the canonical manifest format and supplies its SHA-256 and aggregate stratum counts for protocol freeze. The content stays in an access-controlled location outside the trainer and development runner roots. Once the approved protocol with its committed digest is frozen, the custodian grants read access to the evaluation role alone. The CLI requires that role, the frozen protocol and evaluations' exact manifest reference. Record the first authorized open and digest-verification result with the reader role, time, run and protocol IDs in a controlled access log. A hash mismatch produces a typed failure before use. Any refreshed test manifest needs its own custody record and protocol digest.

### Shared manifest envelope

Every stage return uses the same manifest envelope. Paths are relative to the package root and stored file digests are calculated over bytes. A manifest is complete only after every entry and referenced input has been checked. The manifest digest is computed by its caller or recorded in a pointer, outside the manifest's own hashed bytes.

| Field | Shape and semantics |
| --- | --- |
| `schema_version`, `artifact_type` | Integer schema version and stable string type from a versioned enumeration such as `split_manifest`, `candidate_pool` or `release_bundle`. |
| `artifact_id`, `producer` | Logical ID and code/version information for the stage that published it. |
| `run_id`, `protocol_ref` | Attempt ID and the governing protocol ID/digest where the artifact belongs to a study. Source snapshots may have neither. |
| `inputs` | Ordered typed references with role, artifact ID and SHA-256. Use the role to distinguish train from validation, raw poetry from an external reference, or a checkpoint from an adapter. |
| `files` | Relative path, byte count, SHA-256, media type and record count when defined by the format. Reject duplicate paths and paths that escape the package. |
| `access_scope`, `permissions_ref` | Distribution scope and digest of the capability decision. |
| `summary` | Type-specific counts and terminal outcomes. Use explicit zero, empty arrays or null according to the schema. |

The evaluation schedule is the backbone of denominators. One immutable row contains `schedule_id`, `request_id`, `prompt_family_id`, assigned checkpoint and adaptation seed, generation replicate, `arm_id` and deadline profile. A shared-pool key covers the same request, checkpoint, replicate and generator profile across all pool-based arms. A single-draw schedule uses its own one-slot budget. A scored row references exactly one scheduled row and the recorded attempt included under the frozen policy. Import checkers enforce unique keys and resolve every foreign reference before analysis.

| File or artifact | Primary key | Required invariant |
| --- | --- | --- |
| `poems.jsonl` | `poem_id` and record version | Stable locator, trusted source and raw reference, ordered bayts and label evidence. |
| `split_assignments.jsonl` | Poem record version | A single assignment, with one partition per cluster and disjoint held-out poets. |
| `requests.jsonl` | `request_id` | Canonical request, immutable prompt family and sampling stratum. |
| `candidates.jsonl` within a pool | Pool/slot | Exactly K terminal records matching the pool manifest. |
| `selections.jsonl` | Schedule ID | Exactly one included outcome per arm and request replicate, with a pool link for pool-based arms. |
| `ratings.jsonl` | Blind item/rater/revision | At most one active independent rating per assessor and role. Adjudication references the input labels. |
| `scores.jsonl` | Schedule ID and analysis revision | One row per scheduled observation with metric components, declared missingness and evidence references. |
| `release.json` | Release ID and version | Immutable references to published files, permitted use and release-time clearance evidence. |

For record evolution, validate versioned readers and writers using fixtures before allowing an additive format change. A semantic change such as renaming a check outcome or redefining valid length produces a new schema or profile version and a new artifact. Preserve old versions as auditable inputs.

### End-to-end execution sequence

The commands below define expected future invocations. Follow the stage handoffs above to select the actual approved input files and supply expert labels between review export and import.

```bash
arabic-poetry baseline replay --config configs/models/legacy-gpt2.yaml --out runs/legacy
arabic-poetry data prepare --sources data/sources.yaml --snapshot data/snapshot.json --out artifacts/corpus
arabic-poetry data split --dataset artifacts/corpus/manifest.json --config configs/data/split.yaml --out artifacts/partitions
arabic-poetry evaluate qualify --profile configs/verification/two-meter.yaml --fixtures artifacts/qualification/manifest.json --ratings artifacts/qualification/adjudicated.jsonl --out runs/qualification
arabic-poetry generate --config configs/experiments/pilot.yaml --requests artifacts/requests/pilot.jsonl --out runs/pilot
arabic-poetry evaluate export-review --run runs/pilot --protocol configs/evaluation/pilot.yaml --out review/pilot
arabic-poetry evaluate import-review --run runs/pilot --ratings review/pilot/returned.jsonl
arabic-poetry evaluate score --run runs/pilot --protocol configs/evaluation/pilot.yaml
```

Saved-pool investigations can run `select` with the same pool digests and saved likelihood/assessment artifacts to produce ablation or sensitivity outcomes. Record content replay separately from the scheduled timing and measure any new selector's latency on its reference workflow.

After the documented full-study decision, apply the same generation interface to baseline models on development requests. The adaptation and final-scoring path then uses the approved anchor, frozen partitions and final protocol.

```bash
arabic-poetry data index --role training --input artifacts/partitions/manifest.json --config configs/data/matching.yaml --out artifacts/audit/training
arabic-poetry data index --role external_reference --input artifacts/reference/manifest.json --training-splits artifacts/partitions/manifest.json --config configs/data/matching.yaml --out artifacts/audit/external
arabic-poetry train --config configs/training/anchor-lora.yaml --splits artifacts/partitions/manifest.json --out runs/anchor-adaptation
arabic-poetry generate --config configs/experiments/final.yaml --protocol protocol/final-frozen.json --requests "$FINAL_REQUESTS_FROM_CUSTODIAN" --out runs/final
arabic-poetry evaluate export-review --run runs/final --protocol configs/evaluation/final.yaml --out review/final
arabic-poetry evaluate import-review --run runs/final --ratings review/final/returned.jsonl
arabic-poetry evaluate score --run runs/final --protocol configs/evaluation/final.yaml
arabic-poetry evaluate audit --run runs/final --protocol configs/evaluation/final.yaml --training-index artifacts/audit/training/manifest.json --reference-index artifacts/audit/external/manifest.json
arabic-poetry report --run runs/final --out runs/final/report
```

## 16. Corpus and verifier implementation detail

### Corpus adapter and eligibility

Implement source adapters as readers that emit a typed source record or a typed rejection. An adapter owns record boundaries, decoding and structural interpretation for its source revision. Shared code owns canonical values, feature eligibility and manifests. The Shawqi adapter uses manifest order and explicit UTF-8, records both original line/byte spans for each possible bayt, and gives each pair a review status until checked against an edition. A structured provider supplies its stable field names and declared delimiters in its adapter config.

| Record | Data to retain | Produce when |
| --- | --- | --- |
| `SourceRecord` | Source ID, edition/revision, original locator, raw file digest, start/end offsets, original metadata and extraction adapter version | The adapter can identify the input unit. |
| `PoemRecord` | Source reference, record-version digest, ordered halves, status and provenance for each label, verse-span mapping, text view versions and capability reference | Boundaries and decoding are valid. Optional fields can remain unknown. |
| `QuarantineRecord` | Source locator or file range, digest, reason, date and disposition/evidence if reviewed | Decoding, alignment, mandatory adapter fields or structural verification fails. |
| `EligibilityRecord` | Poem record version, permitted uses, reliable labels and allowed research roles with per-role reasons | Eligibility is evaluated for training, qualification, evaluation, indexing or release. |

Track one terminal ingest disposition per source unit and reconcile input, canonical and quarantine counts. Record byte offsets using the original encoding and newline bytes. Track half-verse code-point offsets separately for evidence, so normalization into NFC cannot invalidate the raw source locator. Label overrides create a new record version with the previous value, responsible reviewer and reason. Regenerate the final eligibility report from the exact reviewed record versions. Keep unknown poet and questionable training labels explicit, and exclude them from any assignment that depends on those fields. Data protection and permissions follow the reference chain through derived shards, tokenizer inputs, training artifacts and release bundles.

Create a public notebook derivative from the private audited original by removing personal Colab execution metadata, including `executionInfo.user` and the authorship tag. Review historical output for permission and information that should stay private. Record input and output digests and the scrub profile/version in the archive manifest. Verify the permitted metadata and outputs before including a copy in the release.

### Clustering and partition execution

Use the following sequential pipeline. Search indexes can narrow review workload. Evidence of a relationship is used to join clusters.

1. **Build exact keys.** Serialize whole poems and ordered bayts with preserved half boundaries from the matching view. Index verified text matches under normalized poem and bayt digests. A shared whole poem provides a direct duplicate edge after confirming the normalized content. Frequent single-bayt or stock phrase matches become review evidence.
2. **Retrieve probable related records.** Use a shingle index over poems and their windows, with exact bayt postings for excerpt candidates. A practical large-corpus starting profile is deterministic five-character shingles, banded MinHash signatures for whole poems, and rare-bayt or ordered multi-bayt keys for alternate editions and partial copies. Store algorithm, seeds, shingle length, window size, frequent-key policy and configured per-record candidate limits. Test recall against known duplicates and excerpt pairs before limiting postings. Measure candidate counts and skipped key categories so common phrasing does not silently dominate coverage.
3. **Confirm and merge.** Compare candidate pairs with exact and normalized spans, edit similarity and longest ordered bayt overlap. Create a review record with source pair, normalized evidence, original spans and proposed relationship. Union accepted edges. Review large components and possible bridge records before freezing the group list. Preserve rejected or unresolved pair records and the rule used for any automatic acceptance.
4. **Split by group.** Canonicalize poets before assigning the explicit poet holdout. Produce exclusions for unresolved cross-poet duplicates. Use cluster assignments for the rest of the corpus. In the pinned split algorithm, consume a deterministic sequence of whole clusters, score candidate partitions against meter and size targets, and break ties by a recorded seed. Validate every member after assignment. Recheck this invariant before every training and index job and append counts and hashes to its preflight.
5. **Materialize downstream views.** Export training and validation examples only after split publication. Build the selector's index from the exact train partition. The independent external audit index has its own source manifest and an exclusion report for known training-overlap groups. Preserve each normalized hit's link back to a source edition and original span.

For development use a single local database with immutable index versions. An exact-key table maps matching digests to source records and span offsets. A postings table maps a key or band to candidate IDs. Keep scope and match profile in the index manifest. Build the index in a staging directory, test a known-copy probe and a known-distinct probe, publish it atomically, and open it read-only in generation or auditing. Refuse a selection run whose index manifest references the external reference or a split other than train.

### Meter and rawī engine interfaces

Keep the pure rules independent of model and service code. An approved rules bundle contains a pattern dictionary, pronunciation rules, vocalization provider contract, rawī ending rules, and gold test references. Entries point to a reviewed source, revision and convention. A single direction-aware pattern dictionary indexed by meter and the two half patterns yields matching entries with licensed variants and terminal family IDs. Store the reviewed eligibility scope and qualification artifact together.

| Interface | Input and return | Edge behavior to implement |
| --- | --- | --- |
| `parse_completion` | Raw completion and format profile → valid bayt pairs or structured format issues | Keep original text, canonical halves and observed count. Multiple delimiters, line controls, empty halves and absent Arabic letter content receive precise reasons. |
| `propose_readings` | Half-verse, pause role and provider profile → bounded vocalized hypotheses plus coverage flag | Explicit short-vowel, tanwīn, sukūn and shadda marks constrain compatible hypotheses under the binding-mark rule in Section 7. Mark exhausted search, conflicting explicit marks and unsupported text. |
| `scan_readings` | A bounded reading set and ruleset → normalized prosodic patterns and evidence spans | Apply documented connected speech or pause rules and map expanded sounds back to original grapheme offsets. |
| `check_meter` | Sadr/ajuz hypotheses and requested meter → pass/fail/uncertain with compatible entries | Compare both half patterns as one bayt. Handle full/subform distinctions, alternative terminal pairings and consistency across bayts under the ruleset. |
| `check_rawi` | Paused ajuz ending hypotheses and requested rawī → pass/fail/uncertain with suffix and rawī evidence | Trace each possible assignment to its ending rule. Keep an ambiguous suffix or unresolved vocalization visible. |
| `rank_subject` | Subject, eligible candidate text and ranker config → score and coverage/evidence | A failed encoder call returns a typed provider failure. Apply the single external-interruption retry policy in Section 6. |
| `verify_candidate` | Request, terminal candidate and profile → per-check evidence plus eligibility | Produce an attempt record for structural failures and unavailable evidence. Compute formal gates before subject rank. |

The reading adapter returns ordered proposals with surface span, word-analysis and provider provenance, vocalized form, rank, score when available, and a coverage flag. Compare two local candidates on permissioned calibration data. The initial branch uses CAMeL Tools' `MLEDisambiguator` with `calima-msa-r13`. The contextual alternative uses `BERTUnfactoredDisambiguator.pretrained(model_name="msa")`. Both adapters read the ranked `ScoredAnalysis.diac` values, preserve the original spans and record package, model and analyzer database versions and hashes. Verify data/model permissions and known training overlap for the pinned packages. Compare calibrated valid-example passes, false accepts, abstention and elapsed time within the planned scope. Select the best valid-example coverage among options meeting the frozen calibration error and resource targets, then prefer lower false acceptance and latency on ties. Freeze the chosen provider and its search profile before independent qualification. [CAMeL MLE API](https://camel-tools.readthedocs.io/en/stable/api/disambig/mle.html) · [CAMeL contextual API](https://camel-tools.readthedocs.io/en/stable/api/disambig/bert.html) · [Ranked analysis records](https://camel-tools.readthedocs.io/en/stable/api/disambig/common.html)

A plausible reading starts with the provider's highest-ranked distinct compatible vocalizations for each lexical token. After NFC, each analysis preserves the underlying graphemes under the approved spelling mapping and agrees with every explicit short-vowel, tanwīn, sukūn and shadda mark, the binding-mark rule that expert readers also apply. Order equal provider scores deterministically by normalized vocalization and include ties at the configured plausibility cutoff. Construct compatible half-verse paths and pause variants using the approved pronunciation tables. The requested meter and rawī are absent from the provider's input, compatibility filters and ranking. Before qualification, calibrate and freeze the rank window and caps. Initial bounds are four distinct compatible analyses per token plus ties and 16 complete pronunciation paths per half. The adapter may increase the provider's returned top-N up to a preset retrieval bound to find a closed eligible set. If eligible ranks or ties remain unread, pronunciation is unresolved, or a search guard discards a plausible path that could change the result, flag incomplete coverage. Full vocalization is determinate only when remaining unsupplied sounds are fixed by the rule tables. Runtime or provider errors have their own reason and elapsed time.

The meter evaluator uses the universal rule in Section 5. For each bayt hypothesis pair, collect the allowed terminal-family IDs for the requested meter. Start with the approved family set and propagate the reachable intersections across bayts, branching on each plausible bayt reading and deduplicating identical sets. A nonempty set at the end is a compatible poem-level reading. If all reachable completed readings are compatible, return pass. If all refute the request, return fail. A mix, an indeterminate result, or unresolved coverage that could change the conclusion yields uncertain. A cap or unsupported form never turns a sampled top reading into a definitive pass. Retain reading provenance for both meter and rawī so that their evidence can be compared.

For rawī, apply the same unanimity rule to each paused `عجز`. The record contains requested and observed letters, ending source span and treatment of the suffix. Keep letter judgments and other qāfiyah defects separate. Create fixtures for hamza-on-seat, trailing vocalic alif, plural-wāw silent alif and tāʾ marbūṭa versus hāʾ. Potential source cases include Shawqi Ahmed02 `ـبوا` endings, Ahmed01 `ـاؤوا` endings and Ahmed 04/07 alif endings. Use them as gold cases only after permission, edition and expert label verification.

Store `boundary_kind` as `word_boundary`, `tadwir` or `unknown`. The initial ruleset carries `supports_tadwir=false`. Do not split or move an emitted word during parsing or blindly scan across a source join. Confirmed tadwīr yields `meter.tadwir_unsupported` and stays out of supported corpus/qualification positives. Supervised training admits `unknown` boundaries, because excluding them would remove most of the corpus, but excludes confirmed tadwīr and halves that the source itself marks as split, such as a hemistich ending or starting with tatwīl or a hyphen. Report the admitted `unknown` share in the dataset report. A generated poem with that boundary remains a failed or unresolved scheduled outcome. An uncertain source pairing stays under review. Keep Ahmed01 lines 3–4 and 527–528 as edition-check references for possible tadwīr. A later supported profile would add a whole-bayt reading path with reviewed split offsets and independent qualification.

### Qualification artifact and generated-domain measurement

Publish a qualification result row per `requested_meter × check`, plus one per gated vocalization condition, with valid/invalid counts, passes, false accepts, explicit failures and abstentions, confidence bound, independent source-cluster count, underlying fixture and label digests, and pass/fail decision. Produce diagnostics by vocalization and perturbation class from the additional variants. Summarize disagreement and excluded samples. Only a scope whose enabled formal checks pass is exported as a qualified profile.

Maintain disjoint authentic-poetry calibration and qualification sets. During feasibility, link every audited generated candidate to its displayed form, audited status, expert evidence and all selectors that could have used it. Compute the fraction of audited full pools with a formally valid poem and the fraction with a joint-success poem. For formal scarcity, use the ten exhaustively audited requests and require that their presence/absence labels be determinate before the fallback criterion can fire. Inspect whether eligible candidates were missed by the verifier, filtered by configured copying policy in the full study, or outranked or timed out. These labels identify the component that needs diagnosis before a change to generation or rules is justified.

## 17. Model execution, training and experiment scheduling

### Model adapter contract and worker lifecycle

Represent each model load with a `CheckpointSpec`. It identifies the base weights, optional adapter, tokenizer, local snapshot file manifest, loader and code revision, permitted use, expected device profile and precision, canonical/native prompt adapter and generation defaults. At startup verify the files and tokenizer, test that configured stop IDs exist, register the model's declared context and expose the qualified profile. A single worker owns model state for initial reference runs. Run the legacy preset in its own environment and reviewed custom loader code in a restricted runner under its pinned revision.

| Worker operation | Input and result | Contract |
| --- | --- | --- |
| `load` | Checkpoint and device profiles → ready model handle and resolved environment | Match model, adapter, tokenizer and precision to the approved registration. Record rejected or unavailable profiles. |
| `render` and `encode` | Canonical request and a prompt adapter/version → prompt text and token IDs | Stable completion boundary and scope validation. Enforce reported context room. Preserve native control mappings and starter provenance for specialist benchmarks. |
| `generate_one` | Prompt ID sequence, slot seed, boundary/count profile, token ceiling and monotonic deadline → terminal slot result | Persist emitted token IDs, payload boundary and exact stop reason. A cooperative stop or worker terminal error retains every scheduled slot. |
| `score_tokens` | Exact prompt and content IDs and checkpoint handle → log-probability sum and count | Teacher-forced score uses native unmodified logits and the causal shift. EOS and pad are logged with their denominator treatment. |
| `prefill_profile` | Frozen unscored readiness workload → load time, capacity and memory report | Qualifies the intended checkpoint, device, precision, format handling, runtime and limits before the pilot. |

Resolve terminators from the checked tokenizer/config. Use one stable stop reason per slot, selected from the earliest observed boundary under the generation profile. A token-capped sequence records each reserved/generated token and a truncation state. Use elapsed time from a monotonic clock for budgets and UTC timestamps for audit. Compose per-arm work on top of the common elapsed generator duration from the sealed pool. Offline replay can rerun selector computations using the immutable input pool and its budget policy. Uncached latency trials launch their own paired workloads and record both the generation and selector timings.

### Executing a scheduled experiment

1. Load the frozen schedule and reserve per-attempt capacity against the study profile. Validate that prompt families, eligible lengths, meter rules, model arms and references match the protocol. Enumerate pool-based work items by request, checkpoint and replicate. Schedule single-draw observations with the same request fields and a one-slot generation budget.
2. Materialize exactly K ordered slot reservations for each shared work item. Derive and persist all seeds before generation. Prompt rendering or load failure can terminate all its slots as unstarted or failed with a reason. Stop accepting slots when the shared token or generator time ceiling is reached. Durably commit the partial records, close the rest with typed outcomes and seal the item.
3. Link each applicable selector to the same pool digest. Likelihood sorts normally stopped slots with a nonempty payload by mean log probability and slot order. Its chosen row goes through delivery checks. Random draws from the scheduled slot range, including failed slots. Verification checks structure and length, then formal gates, copying policy and frozen rank. The first ablation keeps the same rank and non-formal policies and drops the meter and rawī gates. Compute evaluator diagnostics after selection when they would affect measured selector timing. Write one row per arm, including failures.
4. Compare workload and outcomes by joining schedule and output records on schedule ID. Test join counts with the fixture. Freeze the pool and outcome manifest for independent ratings. Apply the Section 6 retry and inclusion rule and record the included attempt and all excluded attempts with their reasons.
5. Treat the untouched and single-draw adapted pair as the comparison that addresses the adaptation itself. Treat the paired identical-pool selectors on the adapted checkpoint as the primary verification comparison. Evaluate ablations on the same schedules, omit the declared component from eligibility or ranking and apply the predeclared coverage and cost analysis.

The orchestrator can dispatch independent requests across multiple workers once that concurrency and seeding profile has passed consistency and latency checks. Keep each worker's results in its own shard. Assign a request to one model worker per pool to preserve seed order and resource accounting. Keep the serialized reference profile available for diagnosis and offline reproduction.

### Adaptation data loader and training loop

Create one immutable `TrainingExample` per accepted parent/excerpt version. Fields include `example_id`, `poem_id`, version/cluster and partition reference, rendered request/config, source bayt range, prompt IDs, target IDs, mask boundary and length metadata. Generate it from approved train or validation manifests, with the same tokenizer and render policy used at inference. Keep parallel raw text only within the source scope and permitted reviewer access. Record the reasons for any excluded sample, including missing labels and context overflow.

1. Build the complete ordered eligible example list and stable IDs. From the recorded epoch seed produce the shuffle order and persist the order or its deterministic reconstructible reference. Use a collator that pads according to the profile and writes label ignore positions from the prompt boundary and attention mask. Verify that an EOS shared with the padding ID remains trainable in target position.
2. For a batch, run the model under the qualified precision. Calculate the summed target loss and count supervised tokens. Over an accumulation window, normalize by the window's effective supervised-token count. Clip gradients if configured and execute one optimizer and scheduler update. Log both tokens and model updates. Exclude any zero-supervision window from optimizer progression with a reason.
3. At the configured cadence, run masked validation and a fixed development task subset, in evaluation mode. Write loss, task metrics, resource use and progress at a durable step ID. Use the frozen rule for early stopping and checkpoint selection. Store unsuccessful and out-of-memory attempts with their config and partial evidence. Changes to token, batch or precision profiles create traceable new attempts.
4. Commit the step's checkpoint package after its optimizer update. Include model or adapter, base and tokenizer digests, optimizer/scheduler, precision scaler where applicable, RNG states, shuffle cursor, completed update and effective token count, and resolved device/config. Verify files in staging, publish the manifest and switch the latest-checkpoint pointer. Keep the previous known recovery point until the new one has been loaded successfully on its qualified profile.
5. Resume at the next deterministic data cursor after loading the latest complete compatible package. A replay of a final partially executed optimizer window starts from the saved boundary. Record any repeated work as attempt timing and keep logical metric rows keyed by update. Compare an interrupted tiny run with an uninterrupted one under the same stack and documented tolerance.

A LoRA training config chooses module names, rank/alpha/dropout, precision, batch schedule, token/update ceilings, learning rate, optimizer/schedule, clipping, stop/selection criteria, training seeds and checkpoint cadence. Resolve actual injected layer names and trainable parameter count into the preflight artifact. Implement standard LoRA on the approved unquantized anchor using a qualified precision profile. A qualified low-bit backend or full fine-tuning uses the same data/masking interface with its own matched control profile, save/resume evidence and resources.

### Resource accounting and comparison deliverables

For each attempt store model/precision, device count, peak host/device memory, sampler and batch mode, scheduled vs completed requests, actual and reserved tokens, wall time, accelerator time, storage bytes and the cost basis. Trial generation cost includes scoring/ranking and shared generation attribution for each arm. Compare token-tested compute and the experienced end-to-end service time as distinct metrics. Keep cached data and generation outcomes available for scoring reproducibility, and exclude reused generation artifacts from uncached latency timings.

Use measured limits in resource planning. If the next stage cannot fit the staffed review panel, storage or device envelope, the recorded full-study decision preserves the plan's core paired comparison and reports the scoped work or feasibility-only result. The benchmark matrix tracks each candidate checkpoint's coverage, readiness, unsupported controls and reason for inclusion or exclusion. This keeps larger models and extra training methods behind the plan's staffing and inference requirements while maintaining a complete interface for each supported route.

## 18. Evaluation evidence, originality and research release

### Blind review and score import

A review job consumes an immutable assignment list and a role-specific rubric. The literary packet provides the subject and display text. The prosody packet provides the ordered bayts and asks for actual meter, rawī and evidence. Keep requested meter/rawī, generator identity, selector, confidence scores and original paths in the coordinator's protected mapping. When arms return identical display text for one request, create one blind item and link it to both schedule IDs. The blind key is scoped to that request, so the same poem under another subject can receive its own subject assessment.

| Record | Essential fields | Validation |
| --- | --- | --- |
| `BlindItem` | Blind ID, role, stable display digest, question/rubric version, scope and assignment batch | No arm or model identity in the reviewer export. Text and subject appear only when needed for the assigned role. |
| `Rating` | Blind ID, assessor ID, role, revision, rubric version, scores or formal labels, evidence, judgment status and elapsed time when measured | Use the defined 1–5 scale and approved labels. Match the assignment and rubric. Preserve case-level unknowns. |
| `Adjudication` | Blind ID, evidence and prior rating references, resolved per-check truth, rationale, revision and adjudicator role | Record reviewer disagreements and reasons for any unresolved decision. |
| `ScoredRequest` | Schedule ID, selected slot/format evidence, delivery and all joint components, expert rating refs, unknown/missing flags and analysis profile | Reconcile all in-scope scheduled observations before writing metrics. |
| `DecisionTable` | Criterion ID, intent, estimate, interval endpoints, denominator, threshold and unit, evidence paths and outcome | Threshold and analysis revision agree with the frozen protocol. Retain inconclusive or missing evidence explicitly. |

Receive rating imports into a private staging file, check recorded consent and eligibility, assignment and revision, and commit them as versioned records. An identical submission leaves one active rating. A correction links to the prior revision and becomes active once validated. Use the designated reserve process for missing assignments and apply the two-or-three rating aggregation and sensitivity analysis in Section 9. Seal the scoring snapshot at the designated cutoff and record reasons for missing judgments. Use adjudicated formal labels and independent subject aggregates. Undelivered or unconfirmable cases receive a joint non-success status with the appropriate delivery, defect or annotation outcome.

### Metric production

1. Join the frozen schedule to exactly one included selection per row. Merge independent labels via the blind mapping. Produce a per-request row for format, delivery, exact count, expert meter, expert rawī, subject and literary components, and runtime/resources where measured. Preserve the original terminal status and reason code.
2. Calculate counts and denominators separately for scheduled observations, served poems and observed versus requested bayts. Weight request-level paired contrasts according to the target mix. Compute confidence intervals using the predeclared family-resampling and seed policy in Section 9. Share independent ratings across identical responses within a request while keeping each scheduled arm in the metric.
3. Emit the prespecified primary table, the five practical decision metrics and their uncertainty, per-meter and request-difficulty breakdowns, resource tables, independence/agreement summaries, ablations and error examples chosen by a documented sampling rule. Classify unsupported specialist controls and smaller fine-tuning comparisons with their actual evidence level.
4. Regenerate from the same scored rows or sealed source evidence using the same scoring profile. Deterministic table values should match on re-export, and numeric tolerance for reruns comes from the protocol. Prepare public tables from cleared fields with restricted text and reviewer identities removed through the manifest export scope.

Include at minimum a paired joint-success table with scheduled and delivered pair counts, literary-quality table with paired judgeable coverage, runtime and cost profile, per-meter verifier qualification sheet, pilot candidate audit table, and an originality table indexed by arm and reference source. Each estimate points to the filter, denominator, config and row set from which it was built. Report practical performance even if a target was missed, or document feasibility findings when a full study cannot run.

### Originality review and demonstration clearance

The audit accepts displayed candidates and the corresponding scheduled IDs, with two typed index roles. Query the training-only and external reference indexes, produce hits with offsets and provenance, and translate normalized spans back to original source. For long-span and near matches, store the matched original and normalized lengths, extent by bayt, score and threshold version. No text from a restricted source enters a public bundle through a match trace.

| Disposition | Evidence required | Downstream action |
| --- | --- | --- |
| `no_detected_match` | Both required scans completed under the frozen policies and no flag exceeded thresholds | Eligible for clearance when permissions and the release profile permit it. The result describes coverage-limited evidence. |
| `pending_review` | An exact bayt/poem match, thresholded long span or near match has been flagged | Hold output for an Arabic originality reviewer. |
| `non_substantive` | Qualified review records formulaic, conventional or otherwise non-substantive overlap with rationale | Permit clearance if all remaining flags and rights checks clear. |
| `substantive` | Review confirms distinctive expression across a whole bayt, substantial span or sequence of bayts | Withhold text and record the trigger, affected checkpoint and disposition. |
| `unresolved` | Review, permissions or required comparison cannot resolve the flag | Withhold from display and retain an auditable reference. |

The clearance record references exact displayed bytes, subject/request context, index versions, audit policy, review decisions and release scope. An investigation record opens for a confirmed full-poem or consecutive-bayt reproduction, recurrent substantive matches across at least two independent prompt families, or an excess arm rate above the frozen matched-request margin. Tie corrective actions to source/cluster provenance, model version or selector evidence. A revised published bundle requires fresh clearance under the affected policy. Findings from the original experiment remain attributable to its recorded artifacts.

### Reproduction and publication package

| Package member | What it provides |
| --- | --- |
| Reproduction handbook and environment locks | Exact commands, input roles, hardware/profile, term decisions, setup, expected evidence and tolerance. |
| Protocol, configs and dated amendments | Study question, comparison arms, scope, holdout access record, decision thresholds and statistical method. |
| Model, corpus and evaluator cards | Supported meters and constraints, dataset eligibility, active learned components, calibration, known errors and use restrictions. |
| Per-run manifests and permitted data | Source and checkpoint lineage, curated examples, score fields, traceability of any published text and links to controlled access where appropriate. |
| Report tables, plots and claims | Rebuildable comparisons, qualification sheets, pilot gate decision, originality audit, cost and limitations. |
| Independent replay record | Snapshot reconstruction, selected short run under a comparable profile and regenerated report tables with documented results. |
| Release manifest | Public vs controlled artifact scope, exact file digests, version, data/model attribution, citation and text clearance where applicable. |

An independent researcher validates the release manifest, rebuilds the approved snapshot and reruns the prescribed short experiment. Require the intended environment and data digests, deterministic source/split artifacts and agreed tolerances for numerical outputs. Record any deviations and the disposition of failed checks. The release process can publish permitted aggregate findings and supported reproduction paths while access-restricted source text, review assignments and model assets remain in controlled storage.

## 19. Demonstration API, deployment and operations

### Delivery profiles

The static demonstration uses an approved result bundle with a release ID, visible request fields and a list of cleared baseline, adapted and verifier-guided examples. The client loads the bundle's read-only metadata and renders the approved subjects, bayts, constraint outcomes, availability and measured resource examples directly. Each displayed poem retains request, arm, model revision, digest and clearance reference. Disable free-text generation controls until the live profile is ready, and give the user a clear label for available saved examples.

The live demonstration uses the same package with a small API, one bounded worker as the reference deployment, a queue/state store and an offline clearance job. A private local SQLite job store can support a single service instance. A bundle-only deployment needs static assets and its published manifest. Keep the research storage and reviewer tool paths inaccessible from the public service. Mount the selected checkpoint, rules and release profile read-only. Store job state and any permissioned outputs in separate access-scoped storage.

```mermaid
flowchart LR
    UI["Arabic-first interface"] --> API["Request API and approved profiles"]
    API --> Q["Bounded job state and queue"]
    Q --> W["Isolated model and verifier worker"]
    W --> C["Offline originality and rights clearance"]
    C --> Q
    Q --> API
    Static["Versioned cleared example bundle"] --> UI
```

### HTTP contracts

| Route | Request and result |
| --- | --- |
| `GET /v1/profiles` | Returns published profile IDs, supported meters and rawī values, verse counts and available modes for the active deployment. List values come from cleared rules and the enabled service configuration. |
| `POST /v1/generate` | Accepts the Section 4 canonical request and optional catalogued `profile_id`. Validates, resolves seed and immutable profile version, and schedules the worker under the configured live deadline. Returns an outcome or a status reference when clearance is pending. |
| `GET /v1/requests/{request_id}` | Returns that caller's request status with safe evidence. A served response includes cleared text and checks by bayt. Pending, failed and withheld responses omit candidate text, source spans and model traces. |
| `GET /healthz` | Returns API process health. |
| `GET /readyz` | Returns whether the active profile's worker, rules, configured model and clearance path can accept live work. |

Request bodies are JSON, independent of display label aliases except those explicitly supported by the profile. Resolve `seed` once and return it. Keep the public handle opaque. Support a caller-scoped idempotency key so that retrying identical input returns the existing job and original profile revision. Store a unique record for principal/key and the digest of canonical submitted fields. Reject reuse of a key with distinct input using `409`. Request and response text is normalized and rendered as plain escaped text. The request specifies poetic constraints and an allowed profile. Filesystem paths, model URLs and resource overrides stay in service-side configuration.

```json
{
  "subject": "هدوء البحر عند الفجر",
  "meter_id": "taweel",
  "rawi": "ر",
  "bayt_count": 2,
  "seed": 1729,
  "profile_id": "verified-arabic"
}
```

This example is a pending response carrying no displayed poem.

```json
{
  "schema_version": 1,
  "request_id": "example-request-id",
  "status": "pending_clearance",
  "seed": 1729,
  "profile_id": "verified-arabic",
  "profile_revision": "example-profile-revision",
  "status_path": "/v1/requests/example-request-id",
  "poem": null
}
```

| Status or HTTP code | Meaning and action |
| --- | --- |
| `200 served` | Response includes ordered bayts, expected vs observed values and per-constraint verdicts, published checkpoint/rules versions, elapsed run time and clearance ID. |
| `200 no_eligible_candidate`, `200 verification_uncertain` | Generation completed and the result is a scientific failure or abstention. Include stable reason counts or a safe reason category. |
| `200 no_normal_completion` | A likelihood or single-draw baseline profile produced no normally stopped candidate with a nonempty payload. |
| `202 pending_clearance` | Complete inference awaits an offline scan or originality review. Return the status path and a bounded polling hint. |
| `200 withheld` | A clearance decision prevents display. Use a safe status and no flagged text or source. |
| `422`, `409` | Invalid/unsupported request and idempotency conflict respectively. |
| `429` | Rate limit or queue capacity. Return a retry hint when the service has a meaningful estimate. |
| `503`, `504` | Service/model unavailable and live execution deadline exceeded. |

### State, overload and recovery

The durable job row stores caller scope, canonical request digest, resolved profile and seed, accepted time, generation deadline, worker ownership, outcome reference, clearance reference and idempotency key. A worker atomically claims a queued job, marks running, and publishes exactly one generated outcome. A valid candidate proceeds to clearance, then served or withheld. A scientific failure or execution error commits directly to its terminal state. The API can return pending clearance before a human reviewer completes their part. The live deadline bounds queue wait plus generation and selector work. Measure offline clearance time separately and show the pending state accurately. Retain control of the live response budget even when clearance spans multiple review sessions.

| Fault | Required behavior and evidence |
| --- | --- |
| Unsupported combination or full queue | Reject before worker dispatch. Record validation/queue outcomes separately from generation, which never ran for that request. |
| Client disconnect or deadline | Cancel queued work where possible and signal an active worker at its supported cancellation points. Mark the result timed out or cancelled and keep its resource record. A worker still executing reserves its slot until it stops or the supervisor isolates it. |
| Worker exit during generation | Publish an unavailable/failed outcome for that attempt and release capacity after confirming the worker exit. Recover the worker under the pinned profile. A client retry can deliberately request a new attempt according to profile policy. |
| Offline review not finished | Keep the output unavailable for display with a pollable clearance status. When the review retention window ends, close with a withheld status. |
| Stale or revoked clearance | On every text read, check active release scope and the exact display digest and clearance policy. Suppress text and return an appropriate revised status if the release no longer covers it. |
| Bad deployment | Withdraw readiness for the profile, stop admitting work, drain or cancel current work and switch to the last approved model/rules/release combination. Revalidate the restored profile before reopening. |

Use separate access scopes for operator logs, job status, protected candidate text and independent review. Staff retrieve structured events using run/request IDs and model/profile versions. Use authentication and caller-level rate limits appropriate to the deployment, scoped upstream identities when available, and application-level ownership checks for result lookup. Keep per-request prompts and flagged candidates out of general logs. Define retention for raw candidate text, private review and public assets in the release configuration and apply it at cleanup.

Mark live status and generated-text responses as non-cacheable and check current clearance on every read. Static comparison metadata can use a versioned cache. Load the current bundle and validate its active release scope before retrieving display text, so a withdrawal applies to subsequent app reads. Release downloadable bundles only to the permitted audience and record publication and withdrawal events.

Instrument active queue length, admissions vs refusals, per-stage latencies and timeout counts, token consumption, device failures, working memory, per-constraint abstentions, originality holds and aging pending clearances. Set production alert thresholds using the measured deployment limits and review turnaround. Treat a detected release-integrity violation, stale clearance exposure or repeated worker crashes as an operator incident with a traceable disposition before resuming.

### Interface and deployment acceptance

The form uses the active profile catalog to present subject, meter, rawī and bayt count. Static sample comparisons display their recorded request and budget. If live comparison is enabled, pair profiles on the same canonical request, seed and compatible budget, and show each arm's status and clearance. Use the shared-pool identifier only for results that came from the same candidate pool. For live generation the result view distinguishes queued/running work, pending review, verified completion, known failures and release holds using specific Arabic labels. Each bayt reads sadr then ajuz in DOM order and preserves diacritics in desktop and narrow view layouts. Use Arabic language/direction metadata, logical CSS properties, isolated Latin identifiers and accessible field descriptions and status announcements. Ensure keyboard-only request, error correction and result navigation.

Build a versioned static bundle or deployment artifact from a reviewed manifest. Verify server config and artifact digests at startup, exercise health/readiness, and test one allowed request, unsupported input, duplicate submission, exhausted queue, deadline, pending clearance, approved display, withheld output and rollback on the qualified stack. Run accessibility and desktop/mobile checks and verify comparison graphs against the released evidence. Test rights or approval revocation while cached UI metadata is present. This milestone's evidence includes a reference-load profile and the workflow to take a profile or output offline.

## 20. Full implementation sequence and acceptance

### Repository map at completion

```text
src/arabic_poetry/
  domain.py           Canonical IDs, requests, check and outcome values
  schemas/            Versioned JSON records and record validation
  artifacts.py        Integrity checks, atomic publication and lineage
  data/               Source adapters, normalization, clustering, partitions and indexes
  models/             Checkpoint profiles, tokenizers, prompt adapters and model workers
  verification/       Structural parser, prosody, rawī, subject and copying rules
  generation/         Per-slot plans, generation budgets, selection and delivery outcomes
  training/           Example builder, masking, optimizer loop, validation and resume
  evaluation/         Schedules, blind review, metrics, statistical analysis and originality audit
  cli.py              Stage entry points, argument validation and terminal summaries
configs/              Pinned model, rules, analysis, study and hardware profiles
data/                 Source registry and references to immutable snapshots
tests/                Contract, property, isolation, fixture and small-model tests
legacy/               Scrubbed notebook copies, Keras replay and separate dependency lock (originals stay in the private archive)
docs/                 Existing work, system design, protocol and reproduction handbook
apps/                 Cleared demo bundle, interface and optional live API
```

The package implements the reusable research path first. The demonstration imports the same request and outcome contracts and loads only approved profiles and outputs. The permissioned data, learned weights, reviewer records and run output live in their declared artifact roots. The repository carries their manifests and the permitted fixtures needed to reproduce the public workflow.

### Work packages and exit evidence

| Work package | Implementable tasks | Dependencies and evidence of completion |
| --- | --- | --- |
| Domain and artifact layer | Implement strict request/record schemas, status values, canonical encoding, manifest checks, staged publication and lightweight CLI dispatch. | Synthetic records and version fixtures validate. A corrupt digest, unknown required field, duplicate key or interrupted stage gives the designed failure. |
| Historical replay | Archive original notebooks by digest, pin preset and legacy libraries, replay historical prompts and implement the permitted Shawqi reconstruction route. | Active replay environment and provenance captured. Original output and replay report carry distinct run and corpus identities. |
| Corpus and access | Implement source adapters, permission checks, three text views, data/label validation, quarantine and source trace. | Approved sources reconcile with accepted and rejected records. Editions, reviewed boundaries, source use and label confidence are auditable. |
| Clusters and partitions | Build exact and shingle retrieval, reviewed clustering, alias-based poet holdout, split generation and train-only loader/index. | Duplicate/variant, excerpt and held-out-bridge fixtures reproduce the expected groups. Every cluster and held-out poet meets the disjointness tests and the training index points to the train digest. |
| Formal verifier | Import reviewed two-meter pattern and rhyme rules, implement bounded readings, emit per-bayt evidence and add cases for vocalization and terminal variants. | Independent per-meter qualification passes using real evidence. Ambiguous and incomplete hypotheses produce inspectable abstentions. |
| Semantic features and selection | Implement versioned subject and coherence features, repetition and training-copy policy, deterministic selector ordering and explicit failure outcomes. | Held-out development calibration is recorded and the same pool drives all matched selectors. Controlled feature ablations produce their expected traces. |
| Model runner and pilot | Implement pinned loader, seeded K-slot generation, unmodified likelihood, timing, device preflight and candidate audits. | Tiny offline checkpoint and exact-device readiness succeed. The pilot produces paired observations, independent full-pool availability and the documented fallback and feasibility disposition. |
| Baselines and adaptation | Execute legacy and modern baseline workflows. Build the fine-tuning examples, optimizer loop, validation selection, recovery packages and same-precision untouched/adapted controls. | The chosen anchor and each attempted config are attributable. The uninterrupted/resumed smoke passes and eligible training jobs use only approved split versions. |
| Scoring and human evaluation | Implement immutable test schedule, blind export/import, adjudication, joint and literary scoring and protocol-driven statistical analysis. | Each scheduled observation is represented, including missing output/labels. Primary intervals and secondary estimates regenerate from stored evidence under the frozen analysis. |
| Originality and clearance | Build offline indexes, match and span projection, independent review, escalation and approval manifests. | Test copies, stock phrases, unresolved and revoked clearances demonstrate correct audit and withholding on the approved policy. |
| Research release | Implement deterministic report export, access-aware bundle generation, dependency locks, cards and independent replay instructions. | Results tables regenerate from sealed data and a separate researcher reproduces the agreed work. The release contains only artifacts authorized for its intended distribution. |
| Controlled demonstration | Implement a released example bundle, accessible Arabic UI, then the live request API, worker queue, clearance states and operations if enabled. | Cleared comparisons render and unapproved text stays unavailable. Live service passes deadline, state recovery, load, rollback and accessibility checks on the measured profile. |

The dependency chain is corpus and protocol first, then formal qualification and pilot, then the staffed and budgeted full study. Archive/replay, CPU tests and the static release renderer can progress independently when inputs are available. Full study execution includes benchmarking, adaptation, a frozen final request schedule, blinded evaluation, originality review and independent reproduction. Treat supported optional paths such as QLoRA, the secondary adaptation panel and live serving as separately qualified profiles or outcomes associated with the release.

### Whole-system acceptance scenarios

| Scenario | Expected evidence |
| --- | --- |
| Clean research run | A known source snapshot feeds normalized records and disjoint splits. A qualified model/verifier profile emits a sealed pool, two paired outcomes and blind assignments. Independent labels and a completed audit flow into the final table and its decision artifact. |
| No candidate available | K slots still appear with their terminal states. An unguided arm's selected malformed or truncated outcome is scored as unserved, and verified selection reports the applicable failure. Both remain scheduled in the paired analysis. |
| Verifier uncertainty | A candidate with readings that change the requested meter or rawī result retains all evidence and produces uncertainty. Expert review remains independent and records whether the issue was actual generation quality or checker coverage. |
| Qualification evidence too small | Per-meter validation with zero false accepts in 28 invalid independent cases fails the 10% upper-bound gate. The corresponding 29-case test can meet that error criterion. Valid-example pass rate and independence still qualify in their own checks. |
| Aborted training and resume | A failure during staging leaves the last complete checkpoint available. Resume verifies the same inputs, restores data order and matches the subsequent updates of the uninterrupted smoke within tolerance. Log the interrupted work as attempt cost. |
| Candidate suppressed on release | A threshold hit creates a pending record and omits text from API/browser output. Substantive and unresolved review decisions retain the hold. Only a current scoped clearance referencing the exact digest can enable display. |
| Scope narrowed or project ends after feasibility | The decision artifact names the measured blocker, affected scope, study budget/reviewer availability and permissible report contents. Saved outputs can be scored and released as feasibility evidence under the agreed terms. |
| Independent rerun | A second researcher can verify digests, access authorized inputs, execute the agreed short run and regenerate the report with documented tolerances. |
| Production interruption | The optional service exposes the correct degraded status during a failed worker, queue overflow or outdated clearance and returns to a known approved profile after recovery. |

Verify completion against the final plan at two levels. Engineering acceptance checks the contracts, execution, evidence and reproducibility. Scientific acceptance reports whether the target effect, evidence interval, literary quality, delivery, latency and cost criteria were met. A scientifically inconclusive result still needs complete engineering and reporting evidence. This separation lets each stage be implemented and tested even while final performance, permissions and expert availability are being measured.

## 21. Independent review traceability

| Review findings | Design changes and acceptance evidence |
| --- | --- |
| 1–2, 14 · Boundary and controls | Sections 4 and 6 specify the newline-ended zero-shot prompt, shared three-way normal stop, retained raw tokens, N+1 diagnostic, normally stopped likelihood control and structure/count ablation. Section 14 provides revised paired and boundary fixtures. |
| 3, 8, 22 · Formal verifier | Sections 5, 7 and 16 define the CAMeL provider comparison, admissible readings, universal meter and rawī decision rule, tadwīr scope and sound other-meter negatives. A selected provider and numerical accuracy still need calibration and independent qualification. |
| 4–5 · Qualification budget and roles | Section 7 budgets 244 primary displays and 488 reads before reuse and records staffing, permissioned edition/record quotas and the independence rule. Rights and individual commitments have to be confirmed for the actual fixtures. |
| 6 · Subject source | Section 3 defines editorial/human and local generated subject paths, label provenance, batch review and excluded examples. |
| 7, 15 · Base and adapted feasibility | Sections 5, 7 and 9 define fixed pilot E5 ranking, readiness criteria, bounded remedies, and the adapted-checkpoint development bridge and ranking calibration. Actual limits are selected from device and development evidence. |
| 9, 21 · Human measurement | Sections 9 and 18 use identical surface rendering, protect the blind assignment, assign reserve raters and specify minimum scores, missingness and sensitivity analysis. |
| 10–11 · Replay and retries | Sections 6, 11, 12 and 15 define offline selection, retry inclusion, evidence preserved across failures and reproducible score/latency purposes. |
| 12–13 · Holdout and decisions | Sections 9 and 15 define manifest custody and logged access, and the probability table and operating-characteristics procedure before test opening. |
| 16–18 · Historical evidence | The as-built design records unexecuted cell behavior explicitly, identifies the ResNet decoding call and metadata exposure. Section 16 requires a private archive and separately hashed, reviewed publication copy. |
| 19–20 · Artifact identity and paths | Sections 3, 11 and 14 specify exact path matching first, unique NFC fallback, serializer bytes and golden fixtures. |
| 23 · Remaining contract gaps | Sections 9, 10, 14 and 18 address delivery by the verifier-guided arm, consent, source takedowns and a separate malformed-request suite. The header identifies the governing plan revision. |
| Second review 4–9 · Sources, ceilings and minor gaps | Sections 6, 7, 8, 9, 15, 16, 19 and 20 cap any one poet's share of qualification clusters, keep worked examples out of qualification, freeze one feasibility-phase ceiling, add remedy and bridge freeze states, record interruption causes before retries, define training use of unknown boundaries, fix the training target ending, and correct the over-length, archive, final-command, API and K=4 workload statements. |
| Second review 1–3 · Boundary, marks and vocalization | Sections 6 and 14 skip leading blank lines, keep empty payloads out of likelihood ranking and add both boundary fixtures. Sections 7, 9 and 16 apply one binding-mark rule to the checker and the expert readers. Section 7 sets the qualification vocalization mix and per-condition gates from an unscored generator survey that is repeated on the adapted bridge. |

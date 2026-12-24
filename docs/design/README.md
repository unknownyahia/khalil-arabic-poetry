# Khalīl: detailed design package

**Implements** the [improved design](../ARABIC_POETRY_IMPROVED_DESIGN.md) (Revision 4) and the [research plan](../../ARABIC_POETRY_RESEARCH_IMPROVEMENT_PLAN.md) (Revision 5) · 21 December 2026 · `kaggle-t4x2` profile added 22 December 2026 · problem and change rules (01 §11) added 23 December 2026

The design documents say what the platform does. This package says exactly how: byte formats, algorithms, state tables, configuration and the test vectors the code must reproduce. An implementer should not need to invent a format, an ordering, a tie-break or a threshold. Where a value cannot be known yet, `parameters.yaml` names who sets it and at which freeze point.

## Contents

| File | What it fixes |
| --- | --- |
| [01-contracts.md](01-contracts.md) | IDs, canonical JSON, seeds, enumerations, file publication, path resolution, exit codes, access scopes, problem stubs and change rules |
| [02-generation-and-selection.md](02-generation-and-selection.md) | Prompt bytes, generation loop, output boundary, parser, likelihood, selectors, attempt inclusion |
| [03-verifier.md](03-verifier.md) | Prosodic writing, reading provider adapter, meter and rawī algorithms, vocalization share, qualification displays |
| [04-data-pipeline.md](04-data-pipeline.md) | Source registry, Shawqi adapter, text views, eligibility, training subjects, clustering, split, indexes, takedown |
| [05-evaluation-and-statistics.md](05-evaluation-and-statistics.md) | Qualification gates, reader instructions, pilot audits, blind review, scores, bootstrap, decision rows, originality |
| [06-state-machines.md](06-state-machines.md) | Run, pool, selection, protocol, review, clearance, demo job, training and custody transitions |
| [07-training-and-recovery.md](07-training-and-recovery.md) | Examples, masking, loss, data order, LoRA, checkpoints, resume test, legacy replay |
| [08-cli-and-configs.md](08-cli-and-configs.md) | Commands, request validation, configuration files, fingerprint, HTTP mapping, environments |
| [parameters.yaml](parameters.yaml) | Every configurable value with status: fixed, starting, measure or decide |
| `schemas/` | 27 JSON Schemas (draft 2020-12), one `$id` base, relative references |
| `fixtures/` | 20 test-vector files, including one valid instance per schema and negative cases (`schema_examples.json`) |
| `rules/meters.draft.yaml` | Draft two-meter grammar awaiting prosodist sign-off |
| `MANIFEST.sha256` | Digests of every file in this package |

## How to use it

1. Slice 1 copies `schemas/` and `fixtures/` unchanged into `src/arabic_poetry/schemas/` and `tests/fixtures/` and checks them against `MANIFEST.sha256` (`shasum -a 256 -c MANIFEST.sha256` on a Mac).
2. Each fixture drives one test module. The expected values were computed by a throwaway reference implementation while writing this package. The real code must reproduce them exactly. When code and fixture disagree, suspect the code first. Changing a fixture needs a dated note and a new manifest.
3. Build in the slice order of DES §14. Each slice needs only the specs and fixtures listed for it.

| Slice | Specs | Fixtures → test module |
| --- | --- | --- |
| 1. Local contracts | 01, 02, 05 §5–6, 06 §1–3, 08 §1–3 | `schema_examples` → `tests/contracts/test_schemas.py` · `canonical_json` → `tests/contracts/test_canonical.py` · `seed_vectors` → `test_seeds.py` · `path_resolution` → `test_paths.py` · `reliability_suite` → `test_requests.py` · `prompt_rendering`, `boundary_cases`, `parser_cases`, `selection_cases`, `attempt_inclusion_cases` → `tests/generation/` · `evaluation_cases`, `bootstrap_case`, `scarcity_cases` → `tests/evaluation/` |
| 2. Data and governance | 04, 06 §9 | `shawqi_adapter_expected` → `tests/data/test_shawqi_adapter.py` (runs only where the files are held; skipped in CI) · `subject_review_cases` → `tests/data/test_subject_review.py` |
| 3. Formal verifier | 03, 05 §1–2 | `meter_dictionary`, `scansion_examples`, `rawi_cases.draft`, `vocalization_cases` → `tests/verification/` · `qualification_gate_cases` → `tests/evaluation/test_qualification_gates.py` |
| 4. Model runner and pilot | 02 §2, §5, §7–9, 05 §3–4, 06 §4–5 | Tiny local model; slice 1 fixtures rerun through the real worker |
| 5. Training and full evaluation | 07, 05 §6–7, 06 §6, §8 | Resume equivalence test (07 §7) |
| 6. Reproduction and release | 08 §5–6, 06 §6–7 | Clearance and revocation cases (DES §10, §19) |

## Before the code can be final

These are decisions, not implementation work. The code reads them from configuration, so building can start now.

| Item | Who | Needed by |
| --- | --- | --- |
| Sign-off of `rules/meters.draft.yaml`, PW01–PW13, RW01–RW10 and the reader instructions (03 §1, 05 §2) | A prosodist who is not a qualification reader | `qualification_frozen` |
| Reading provider, search caps and spelling map (03 §5) | Rule author, on calibration data | `qualification_frozen` |
| Permissions for every source, including `shawqi-local` (04 §2) | Rights reviewer | Any use beyond local fixtures |
| The first bayt of Ahmed02 is quoted in `scansion_examples.json`, `vocalization_cases.json` and `schema_examples.json`: clear it, or swap in the same bayt from a cleared edition | Rights reviewer | Making the repository public |
| Holdout poets and split targets (04 §6) | Data steward | `data split` |
| Values marked `measure` or `decide` in `parameters.yaml` | As named there | The listed freeze point |

## Conventions

Terms follow DES: bayt, ṣadr, ʿajuz, rawī, ʿarūḍ, ḍarb, taṣrīʿ, tadwīr. Pattern strings use `1` for a mutaḥarrik and `0` for a sākin letter. Section references such as "02 §3" point into this package; "DES §6" points into the improved design.

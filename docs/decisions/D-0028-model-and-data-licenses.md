# D-0028: Licenses of the models and data the platform downloads

- Status: accepted for development runs; the rights reviewer confirms it before any release (DES §19)
- Date: 23 December 2026
- Decided by: Claude, recording the licenses read on 23 Dec 2026 from the Hugging Face API and CAMeL Tools' catalogue
- Recorded: 23 December 2026

## Context

Model configs need `license_decision_ref` (08 §4), and slice 3b downloads CAMeL Tools data. Each download has its
own license, and some uses (fine-tuning, releasing an adapter, shipping files) depend on it.

| What | Pinned as | License (read 23 Dec 2026) |
| --- | --- | --- |
| `Qwen/Qwen3-0.6B-Base` | `da87bfb608c14b7cf20ba1ce41287e8de496c0cd` | apache-2.0 |
| `Qwen/Qwen3-1.7B-Base` | `ea980cb0a6c2ae4b936e82123acc929f1cec04c1` | apache-2.0 |
| `intfloat/multilingual-e5-small` | `614241f622f53c4eeff9890bdc4f31cfecc418b3` | mit |
| CAMeL Tools 1.6.0 (code) | PyPI `camel-tools==1.6.0` | MIT |
| `disambig-mle-calima-msa-r13`, `morphology-db-msa-r13` | `camel_data` catalogue | GPL v2 |

## Options

1. Use all of them as tools, download them on each machine from their pinned source, and never copy their files
   into the repository or a release (chosen).
2. Vendor the files into the repository for reproducibility.
3. Avoid the GPL data and use only the BERT disambiguator (MIT) as the reading provider.

## Decision

Option 1. Configs pin each download by revision and file digest, and loaders refuse a differing file. Releases
name and pin the downloads instead of shipping them. An adapter trained on a Qwen base is released, if at all,
under Apache-2.0's conditions (notice and license kept), after the release review.

## Why

Pinned downloads give the same reproducibility as vendored files without redistributing anything, which keeps
the GPL data and the model weights out of the repository's own license questions.

## Why not

- Option 2 redistributes the GPL v2 data and gigabytes of weights, and the repository is private but may not stay so.
- Option 3 decides the reading provider before calibration, which 03 §5 reserves for the calibration set.

## Revisit when

The rights reviewer reviews the release, a pinned source changes its license, or the provider choice is made.
Whether the verifier's outputs, which use the GPL data at run time, raise any obligation is for that reviewer;
this record does not claim an answer.

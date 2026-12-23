# Khalīl

Khalīl is a research platform for controllable classical Arabic poetry. A request names a subject, a meter, a rawī and a number of bayts. The platform generates a sealed pool of candidates, checks meter and rawī with a qualified formal verifier, and compares verification-guided selection with likelihood selection on that same pool, judged by blind expert review.

## Where things are

| Path | Contents |
| --- | --- |
| `ARABIC_POETRY_RESEARCH_IMPROVEMENT_PLAN.md` | Research plan (Revision 5) |
| `docs/ARABIC_POETRY_IMPROVED_DESIGN.md` | Full-system design (Revision 4) |
| `docs/ARABIC_POETRY_EXISTING_DESIGN.md` | As-built design of the original notebooks |
| `docs/design/` | Detailed design: specs, JSON Schemas, test fixtures, parameter register |
| `docs/architecture/` | Architecture figure (PNG, PDF, SVG) and its source |
| `notebooks/kaggle_t4x2_smoke_test.ipynb` | Device check for the `kaggle-t4x2` profile: GPUs, model digests, fp16 training, speed, resume test |
| `docs/measurements/` | Device test results, starting with the Kaggle T4×2 smoke test of 22 December 2026 |

## Kept out of Git

- `Poetry/` holds the Ahmed Shawqi transcriptions. Permission to use them is still pending, so they stay on the machines that already hold them. Copy them by hand and check them against the SHA-256 digests in the plan's appendix.
- `NLP_GPT2_Text_Generation.ipynb` and `NLP_PretrainedAndFinetune.ipynb` are the original notebooks. They contain the original author's Colab account details, so only scrubbed copies will be committed, under `legacy/`.

`.gitattributes` turns off line-ending conversion, because the design manifest, the test fixtures and the corpus are checked byte for byte.

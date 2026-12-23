# Kaggle T4×2 smoke tests · 22 December 2026

Two runs of `notebooks/kaggle_t4x2_smoke_test.ipynb` on Kaggle, both interactive:

- **Version 1** (raw report `2026-12-22-kaggle-t4x2-smoke.json`): the first notebook plus the `torchao` fix. It took 153 seconds of compute.
- **Version 2** (`2026-12-22-kaggle-t4x2-smoke-v2.json`): adds 384-token lengths, microbatch 1 for Qwen3-1.7B and PyTorch's expandable memory segments, and picks a two-GPU microbatch with memory headroom. It took 235 seconds of compute.

The notebook uses synthetic token IDs, so no corpus left the laptop. Figures below come from version 2 unless marked.

## Environment

| Item | Value |
| --- | --- |
| Image | `gcr.io/kaggle-gpu-images/python@sha256:fc720c15545eb096a510e1f085b17fc118387a007599424d953a4f327b71cacf` |
| GPUs | 2 × Tesla T4: 15,360 MiB each, compute capability 7.5, no native bf16; driver 580.178.04 |
| Host | 4 CPUs, 31.3 GiB RAM |
| Python and packages | Python 3.13.16 · torch 2.11.0+cu130 (CUDA 13.0, cuDNN 9.27) · transformers 5.20.2 · peft 0.21.2 · huggingface_hub 1.33.0 · safetensors 0.8.0 · numpy 2.1.3 |
| Removed before import | `torchao` 0.10.0. PEFT 0.19–0.21 refuse to build LoRA layers while an older `torchao` is installed. |
| Allocator | `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` (version 2) |
| `pip freeze` | 934 packages, SHA-256 `03d5957a53155284f9afa93e569909f00c6a3760f46d55c38aa698bdb3e6767e` (same in both runs) |

## Checks

| Check | Version 1 | Version 2 |
| --- | --- | --- |
| Two GPUs | pass | pass |
| Design vectors (01 §3–4, 02 §1) | pass | pass |
| Same tokenizer in both models | pass | pass |
| fp16 numerics | pass | pass |
| Speed, Qwen3-0.6B and Qwen3-1.7B | pass | pass |
| Resume equivalence (07 §7) | pass | pass |
| Two-GPU speed (DDP) | out of memory: microbatch 8 needs 13.4 GiB on one GPU, plus DDP buffers and the 788 MiB the notebook kernel held | pass, at microbatch 4 |

## Model snapshots

These fill `configs/models/*.yaml` (08 §4).

| Model | Repository and commit | `model.safetensors` | `config.json` |
| --- | --- | --- | --- |
| `qwen3-06b-base` | `Qwen/Qwen3-0.6B-Base` @ `da87bfb608c14b7cf20ba1ce41287e8de496c0cd` | `cd2a512003e2f9f3cd3c32a9c3573f820bb28c940f73c57b1ddaa983d9223eba` | `504a6b58c4271583724e66584b6b7698aea18450209df6b2f7582df0e89cee59` |
| `qwen3-17b-base` | `Qwen/Qwen3-1.7B-Base` @ `ea980cb0a6c2ae4b936e82123acc929f1cec04c1` | `6df85b39330e5a425ee36253d0f894e4387e4f0a15b9c53cb467d668e6b3a841` | `1bb33a92c3548fbc68b889b490e810440435253598835bd71dff0396060c12db` |

Both snapshots share the same tokenizer files (`tokenizer.json` `c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539`) and the same generation config. Every file digest is in the JSON reports. Both runs downloaded identical files.

Tokenizer facts for both models:

- `Qwen2Tokenizer`, 151,669 entries, no BOS token.
- Encoding the prompt with `add_special_tokens` true or false gives the same IDs, so the model config can declare `false`.
- EOS and padding are both `<|endoftext|>` (ID 151643), which is also the generation config's EOS. 07 §1 already covers an EOS that equals the pad ID.
- The checkpoints are stored in bfloat16.

LoRA (07 §4) matched 196 target modules in each model. Trainable parameters: 5,046,272 for 0.6B and 8,716,288 for 1.7B, all float32.

## Token counts (Qwen3 tokenizer)

| Text | Tokens |
| --- | --- |
| Prompt `arabic_zero_shot_v1`, the two fixture requests | 72 and 73 |
| One bayt, plain | 25 (2 bayts: 51; 4 bayts: 103) |
| One bayt, fully vocalized | 76 (2 bayts: 153; 4 bayts: 307) |
| Training example, prompt + target + EOS, plain | 125 (2 bayts), 177 (4 bayts) |
| Training example, fully vocalized | 227 (2 bayts), 381 (4 bayts) |

The sample is the opening bayt of Imruʾ al-Qays's muʿallaqa (public domain, al-ṭawīl), fully vocalized, and the same bayt with its diacritics removed. Full vocalization triples the token count.

## Speed and memory

One T4, fp16 autocast over float32 base weights, float32 LoRA weights and optimizer, GradScaler. Synthetic sequences of fixed length, so there is no padding.

| Model | Length × microbatch | Tokens/s | Seconds per update | Peak memory |
| --- | --- | --- | --- | --- |
| Qwen3-0.6B | 256 × 4 | 1,995 | 0.51 | 8.4 GiB |
| Qwen3-0.6B | 256 × 8 | 2,056 | 1.00 | 13.4 GiB |
| Qwen3-0.6B | 256 × 16 | out of memory | | |
| Qwen3-0.6B | 384 × 4 | 1,856 | 0.83 | 11.2 GiB |
| Qwen3-0.6B | 384 × 8 | out of memory | | |
| Qwen3-0.6B | 512 × 4 | out of memory | | |
| Qwen3-1.7B | 256 × 1 | 717 | 0.36 | 11.4 GiB |
| Qwen3-1.7B | 256 × 2 | 1,054 | 0.49 | 13.0 GiB |
| Qwen3-1.7B | 256 × 4 | out of memory | | |
| Qwen3-1.7B | 384 × 1 | 999 | 0.38 | 12.2 GiB |
| Qwen3-1.7B | 384 × 2 | out of memory | | |
| Qwen3-1.7B | 512 × 1 | 964 | 0.53 | 13.2 GiB |
| Qwen3-1.7B | 512 × 2 | out of memory | | |

**Both GPUs (DDP), Qwen3-0.6B, 256 × 4 per GPU:** 3,718 tokens/s, 1.86 times one T4, with 8.4 GiB peak per GPU.

Version 1 measured the same 0.6B settings 3% faster (2,060 and 2,142 tokens/s), which is within run-to-run variation. Doubling the microbatch from 4 to 8 adds only 3–4% throughput, so one T4 is already saturated at about 1,000 tokens per microbatch.

## Numerics and resume

- **fp16 sanity run** (40 updates, learning rate 1e-3, synthetic data): the loss fell from 13.4 to 0.49 in both runs, with no non-finite loss. Two updates were skipped while the loss scale settled at 16,384.
- **Resume test** (07 §7; 20 updates, microbatch 4, `grad_accum` 2):

  | | Version 1 | Version 2 |
  | --- | --- | --- |
  | Two identical uninterrupted runs (the device's noise floor) | 2.3e-4 | 2.8e-4 |
  | Stopped after 10 updates, resumed from the checkpoint | 2.1e-4 | 2.6e-4 |

  Figures are the largest absolute difference in the LoRA parameters. The resumed run stays within the noise floor. The profile tolerance is 3e-3, ten times the larger floor.

- **Limit of the GPU resume test:** on this GPU, two identical runs already differ by about 3e-4, so the test can only catch resume errors larger than that. A resume error can be smaller: on the tiny CPU model, a deliberately skipped RNG restore changed the parameters by 1.1e-4. The exact guard is the CPU test (07 §7, tolerance 1e-6), which the same notebook code passes with zero difference.

## What this settles

- **`max_train_context` = 512.** It covers the longest example, 381 tokens.
- **`max_new_tokens_per_slot` 256 → 384 and `max_new_tokens_total` 1024 → 1536.** A fully vocalized 4-bayt poem needs 307 tokens plus its end token. The improved design calls 256 a candidate default, subject to the tokenizer and device profile ("Pool lifecycle and budgets"). These values stay `starting` until `pilot_frozen`.
- **`kaggle-t4x2` microbatch for Qwen3-0.6B: 4**, while the longest training example is at most 384 tokens (11.2 GiB). Above that, use 2; this is untested, but it carries half the tokens of a setting that fits.
- **`kaggle-t4x2` microbatch for Qwen3-1.7B: 1**, up to 512 tokens, at about 1,000 tokens/s. Small 1.7B runs can use Kaggle; larger ones go to `accelerator-study`.
- **Time per training pass (epoch):** examples × padded length ÷ throughput, plus validation.

  | Setup | Per 1,000 examples, plain (177 tokens) | Per 1,000 examples, fully vocalized (381 tokens) |
  | --- | --- | --- |
  | Qwen3-0.6B, one T4 | about 1.5 minutes | about 3.4 minutes |
  | Qwen3-0.6B, both T4s | about 0.8 minutes | about 1.8 minutes |
  | Qwen3-1.7B, one T4, microbatch 1 | about 4 minutes | about 6.4 minutes |

## Still open

- **Data parallel training:** 07 specifies single-GPU training. Using both T4s (1.86×) needs a data-parallel section before the trainer is built. It must define which microbatches each rank takes in a window, the window-wide `n_sup`, the loss scaling for DDP averaging, and per-rank RNG state in checkpoints.
- **A sensitive GPU resume test:** it could run with a deterministic attention backend, so the noise floor drops to zero and small resume errors show.

## Update, 23 December 2026

- **Sensitive GPU resume test:** solved another way. The notebook now compares an exact digest of the restored training state with the digest taken at save, and the example IDs of every update (P-0013, D-0010). Noise cannot hide a missed restore from that check. Version 3 of the notebook, with this change, has not run on Kaggle yet.
- **Qwen3-0.6B above 384 tokens:** microbatch 2 is still untested. The sweep now halves the microbatch before recording "does not fit" (P-0012), so the next run measures it.
- **Token caps on real text:** all 707 Shawqi bayts were counted with the pinned tokenizer. The longest 4-bayt span is 258 tokens as written and 107 without diacritics, below the probe's 307 (`2026-12-23-shawqi-token-lengths.json`).
- **Version 3** ran on 23 December, and every check passed. See `2026-12-23-kaggle-t4x2-smoke-v3.md`.

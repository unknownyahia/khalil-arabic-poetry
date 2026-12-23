# 07 · Adaptation training, checkpoints and recovery

Implements DES §8, §11 and §17. Schema: `training-example`. State machine: 06 §8.

## 1. Examples

Inputs: published `train` and `validation` assignments, eligible poem versions (04 §4), approved excerpt subjects (04 §5), the model config's tokenizer and the inference prompt profile. A poem version enters when its `training` eligibility row fails nothing but `subject_label`, because the subject comes per excerpt: from a JSONL file named by the training config's `subjects`, with `poem_id`, `record_version`, `bayt_range`, `subject` and `approval`, of which only `batch_approved`, `human_authored` and `editorial_reviewed` rows are used (until `data subjects` writes this file). An excerpt without one is omitted as `subject_missing`.

**Excerpt policy `excerpt-v1`** (starting choice; one subject label per excerpt):

```python
def excerpts(poem):                               # n = number of bayts
    out = []
    if n >= 2: out.append((0, min(n, 4)))         # opening excerpt, 2–4 bayts
    if n >= 8:
        k = derive_seed("split", purpose="excerpt", poem_id=P, record_version=V) % ((n - 4) // 2)
        out.append((4 + 2 * k, 6 + 2 * k))        # one later 2-bayt excerpt, no overlap
    return out                                    # [start, end) bayt indices
```

**Token sequences**

```python
req         = {"subject": s, "meter_id": m, "rawi": r, "bayt_count": end - start}
prompt_ids  = tok(render_zero_shot_v1(req), add_special_tokens=cfg.add_special_tokens).input_ids  # identical to inference
target_text = "\n".join(f"{b.sadr} || {b.ajuz}" for b in bayts[start:end])   # canonical halves, NFC, no terminal LF
target_ids  = tok(target_text, add_special_tokens=False).input_ids
input_ids   = prompt_ids + target_ids + [eos_id]
labels      = [-100] * len(prompt_ids) + target_ids + [eos_id]
```

- BOS follows the model config: whatever `add_special_tokens` adds to the prompt, once, and nothing else.
- If `len(input_ids) > max_train_context`: shorten an opening excerpt from 4 to 2 bayts once; otherwise omit the example with reason `context_overflow` and its token count.
- `example_id = "ex-" + hex16({"bayt_range": [start, end], "poem_id": P, "record_version": V})`.
- Store the ID arrays in `examples.npz` (uint32), keyed by `example_id`; the JSONL rows store their digests (`schemas/training-example.schema.json`).
- Report: examples per partition, meter and bayt count; omissions by reason; share of `unknown` boundaries.

## 2. Batches and loss

```python
def collate(batch):                     # right padding
    L = max(len(x.input_ids) for x in batch)
    ids  = [x.input_ids + [pad_id] * (L - len(x.input_ids)) for x in batch]
    attn = [[1] * len(x.input_ids) + [0] * (L - len(x.input_ids)) for x in batch]
    lab  = [x.labels + [-100] * (L - len(x.labels)) for x in batch]    # by position, never by token value
    return tensors(ids, attn, lab)

def window_step(microbatches):          # one optimizer update
    n_sup = sum(int((mb.labels[:, 1:] != -100).sum()) for mb in microbatches)
    if n_sup == 0: log_skip("zero_supervision"); return
    for mb in microbatches:
        logits = model(input_ids=mb.ids, attention_mask=mb.attn).logits
        loss_sum = F.cross_entropy(logits[:, :-1].flatten(0, 1).float(), mb.labels[:, 1:].flatten(),
                                   ignore_index=-100, reduction="sum")
        (loss_sum / n_sup).backward()
    clip_grad_norm_(trainable_params, max_grad_norm); optimizer.step(); scheduler.step(); optimizer.zero_grad()
```

- The shift is applied once, here; do not also pass `labels=` to the model.
- An EOS that equals the pad ID still trains, because labels are masked by position.
- Log per update: supervised tokens, loss sum, learning rate, grad norm, elapsed time, peak memory.

## 3. Data order

- Epoch order: example IDs sorted by `derive_seed("training_shuffle", training_seed=T, epoch=e, example_id=X)`.
- Microbatches are consecutive chunks of that order; an accumulation window is `grad_accum` consecutive microbatches. No length bucketing in v1, so the order is reconstructible from the seed alone.
- Cursor = (`epoch`, index of the next example).

## 4. LoRA and optimizer (starting values for the validation-only sweep)

| Item | Value |
| --- | --- |
| Target modules (Qwen3) | `q_proj k_proj v_proj o_proj gate_proj up_proj down_proj`; resolve against `named_modules()` and record names and trainable parameter count in the preflight |
| Rank / alpha / dropout / bias | 8 / 16 / 0.05 / none |
| Optimizer | AdamW, lr 1e-4, betas (0.9, 0.999), eps 1e-8, weight decay 0.0 |
| Schedule | linear warm-up over 3% of updates, then cosine to 10% of peak |
| Clipping | max grad norm 1.0 |
| Precision | the qualified device profile: bf16 autocast on an accelerator with native bf16; on one without it (the T4s of `kaggle-t4x2`), fp16 autocast over fp32 base weights, with fp32 LoRA weights, fp32 optimizer state and a GradScaler; fp32 on CPU. A device without native FP64, such as Intel Arc graphics, trains without GradScaler; bf16 does not need it. Log every skipped fp16 update; a loss scale below 1 stops the run (exit 3) |
| Seeds | three training seeds when resourced |

## 5. Validation and selection

- Every `validate_every` updates and at the end: masked validation loss (`sum / supervised tokens` over the whole validation set) and a fixed development task subset generated with the inference settings, one slot per request with fixed seeds, scored automatically (delivery, structure, length, checker meter and rawī).
- Frozen selection rule: among validated steps whose development delivery rate is at least the base model's, take the lowest validation loss; stop early after `patience` validations without improvement.
- Every attempt, including OOM and abandoned ones, keeps its config, events and partial evidence.

## 6. Checkpoint package

```
checkpoints/step-000300/
  adapter_model.safetensors     # or full weights
  optimizer.pt  scheduler.pt  scaler.pt (fp16 only)
  rng.json                      # python random.getstate(), numpy get_state(), as JSON
  rng_torch.bin                 # torch.get_rng_state() + device states (xpu and cuda: get_rng_state_all, mps: get_rng_state)
  sampler.json                  # epoch, next index, order digest, training_seed
  progress.json                 # optimizer_step, effective_tokens, examples_seen
  manifest.json                 # inputs: base, tokenizer, split, config, environment digests
```

Write after the optimizer and scheduler update, publish with 01 §7, then move `LATEST`. Keep the previous package until the new one has been loaded once on the qualified profile.

## 7. Resume

```python
def resume(run, request):
    pkg = read_pointer(run / "checkpoints" / "LATEST")          # verify every file digest
    for key in ("base", "tokenizer", "split", "config", "environment"):
        if pkg.inputs[key] != request.inputs[key]: refuse(f"resume_mismatch:{key}")   # exit 2
    load_weights(pkg); load_optimizer_scheduler_scaler(pkg); restore_rng(pkg)
    order = epoch_order(pkg.sampler.training_seed, pkg.sampler.epoch)
    assert digest(order) == pkg.sampler.order_digest
    continue_from(pkg.sampler.epoch, pkg.sampler.next_index, pkg.progress.optimizer_step + 1)
```

A partly executed accumulation window is discarded and replayed from the saved boundary. Metric rows are keyed by optimizer step; repeated work is logged as attempt time, not as new steps.

**Equivalence test** (tiny local model, same device and stack): 20 updates uninterrupted versus interrupted after update 10 and resumed. Require identical example IDs per update, identical step numbers, and parameters and losses within tolerance (CPU fp32: max absolute difference 1e-6; accelerator profiles: the tolerance recorded in that profile).

## 8. Legacy replay and archive

- `keras-legacy` environment with its own lock. Replay the four historical prompts with the pinned preset and record outputs, timings, versions and seed under a new `run_id`.
- Originals are archived privately by digest. A public copy is a scrubbed derivative (profile `colab-scrub-v1`): remove `metadata.colab` authorship fields and every `cells[*].metadata.executionInfo.user`, then review outputs for private content. The archive manifest records input and output digests and the scrub profile.
- An optional reconstruction of the Shawqi fine-tune runs only on a permitted corpus manifest and keeps its own run and corpus identity.

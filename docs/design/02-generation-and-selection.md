# 02 · Generation, output boundary and selection

Implements DES §4 and §6. Fixtures: `prompt_rendering.json`, `boundary_cases.json`, `parser_cases.json`, `selection_cases.json`, `attempt_inclusion_cases.json`.

## 1. Prompt rendering (`arabic_zero_shot_v1`)

```python
METER_LABEL = {"taweel": "الطويل", "kamil": "الكامل"}
DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")

def render_zero_shot_v1(req) -> str:
    lines = ["اكتب شعرًا عربيًا عموديًا وفق الشروط التالية.",
             "الموضوع: " + req.subject,
             "البحر: " + METER_LABEL[req.meter_id],
             "الروي: " + req.rawi,
             "عدد الأبيات: " + str(req.bayt_count).translate(DIGITS),
             "اكتب كل بيت في سطر واحد وضع || بين الصدر والعجز.",
             "الأبيات:"]
    return "\n".join(lines) + "\n"          # exactly one LF after الأبيات:
```

- The output must equal the template printed in DES §4 byte for byte; the first case in `prompt_rendering.json` checks this.
- Encode with the model config's `add_special_tokens` value. At load, encode the rendered prompt and check that the only special tokens present are the ones the config declares.
- Check `len(prompt_ids) + max_new_tokens_per_slot <= max_context` before generating; otherwise refuse the request with `input.context_overflow`.
- `arabic_one_example_v1` (the fixed-example remedy) inserts one approved example between the format line and `الأبيات:`, written as `مثال:` + LF + two example bayts + LF. Its text comes from the frozen remedy record, never from code.

## 2. Generation loop

One isolated worker per checkpoint. Slots run one at a time in slot order.

```python
def generate_pool(work_item):
    reserve K slots; seeds[i] = derive_seed("slot", experiment_seed=E, request_id=R, replicate=k, slot=i)
    tokens_left = max_new_tokens_total; t0 = monotonic()
    for i in range(K):
        if tokens_left <= 0 or elapsed(t0) >= generator_time_ms:
            write_slot(i, status="budget_unstarted"); continue
        set_all_seeds(seeds[i])
        cap = min(max_new_tokens_per_slot, tokens_left)
        result = generate_one(prompt_ids, cap, deadline=t0 + generator_time_ms, criteria=BoundaryCriteria(N))
        tokens_left -= result.generated_token_count
        write_slot(i, result)             # durable append before the next slot
    seal_pool()                            # writes pool.json after K terminal rows exist
```

- Decoding uses Hugging Face `generate` with `do_sample=True`, `temperature`, `top_p`, `top_k=0`, `repetition_penalty=1.0`, `num_beams=1`, `max_new_tokens=cap`, `eos_token_id` from the model config, and a `StoppingCriteria` that runs §3 after every step and also stops at the deadline.
- `generate_one` decodes `output_ids[prompt_len:]`, drops a final EOS ID before decoding, and decodes with `skip_special_tokens=False, clean_up_tokenization_spaces=False`.
- Terminal status, in this order: boundary found during decoding (`line_guard` or `blank_line`); last token was EOS (`eos`); `generated == cap` (`token_limit`); deadline passed (`deadline`). A boundary created by the last allowed token is a normal stop.

## 3. Output boundary (`requested_lines_blank_eos_v2`)

`N` is the requested bayt count (N+1 for the count-control diagnostic). The tracker re-scans the whole decoded text after every step.

```python
def find_boundary(text: str, N: int, final: str | None):
    scan = text
    if final is None:                      # still generating: hold back incomplete tails
        scan = scan.rstrip("\ufffd")       #   an incomplete UTF-8 sequence decodes as U+FFFD
        if scan.endswith("\r"): scan = scan[:-1]   # possible first half of CRLF
    lines, tail_start = complete_lines(scan)       # LF or CRLF ends a line; a lone CR is ordinary text
    leading, start, count = 0, None, 0
    for content_start, content_end, line_end in lines:
        content = scan[content_start:content_end]
        blank = set(content) <= {" "}               # empty or ASCII spaces only; a tab is not blank
        if start is None:
            if blank: leading += 1; continue        # leading blank lines never end the output
            start = content_start
        if blank:  return Stop("blank_line", start, content_start, line_end, leading)
        count += 1
        if count == N: return Stop("line_guard", start, line_end, line_end, leading)
    if final is None: return None
    tail = text[tail_start:]
    if start is None:                               # no nonblank line at all
        if set(tail) <= {" "}: return Stop(final, None, None, len(text), leading)   # empty payload
        start, end = tail_start, len(text)
    else:
        end = len(text) if not set(tail) <= {" "} else lines[-1][2]
    return Stop(final, start, end, len(text), leading)
```

`Stop(stop, payload_start, payload_end, boundary_end, leading_blank_lines)`. Then:

- `payload = text[payload_start:payload_end]`; empty when `payload_start` is `None`. Store start and end as UTF-8 byte offsets into the raw text.
- `suffix = text[boundary_end:]` is the co-emitted text after the boundary character in the same token. Store its byte length.
- The scored token span runs from the first emitted token through the token that contains the boundary character. Leading blank lines stay inside it.
- Delivery needs a normal stop **and** a nonempty payload. Reviewers see only the payload.

## 4. Parser

```python
SEP = " || "
def parse_payload(payload: str, N: int) -> ParseResult:
    text = payload.replace("\r\n", "\n")
    if text.endswith("\n"): text = text[:-1]        # at most one terminal LF
    text = unicodedata.normalize("NFC", text)
    if not text: return ParseResult(False, None, 0, False, ["format.empty_payload"], [])
    reasons, bad, good = [], [], 0
    for i, line in enumerate(text.split("\n"), 1):
        r = []
        if any(unicodedata.category(c) in ("Cc", "Cf") for c in line): r.append("format.invalid_control")
        if "\ufffd" in line: r.append("format.replacement_character")
        if set(line) <= {" "}: r.append("format.internal_blank_line")
        elif line.count(SEP) == 0:
            r.append("format.missing_separator")
            if "|" in line: r.append("format.residual_pipe")
        elif line.count(SEP) > 1: r.append("format.extra_separator")
        else:
            sadr, ajuz = (h.strip(" ") for h in line.split(SEP))
            if "|" in sadr or "|" in ajuz: r.append("format.residual_pipe")
            if not sadr or not ajuz: r.append("format.empty_half")
            elif not has_arabic_letter(sadr) or not has_arabic_letter(ajuz): r.append("format.no_arabic_letter")
        if r: bad.append(i); reasons += [x for x in r if x not in reasons]
        else: good += 1
    ok = not reasons
    return ParseResult(structure_ok=ok, actual_bayt_count=good if ok else None, well_formed_lines=good,
                       length_ok=ok and good == N,
                       reasons=sorted(reasons) + (["length.mismatch"] if ok and good != N else []),
                       malformed_lines=bad)
```

`has_arabic_letter`: any code point in U+0621–U+063A, U+0641–U+064A or U+0671–U+06D3 (tatwīl U+0640 does not count). Headers, code fences and numbered lines fail as `format.missing_separator`.

## 5. Likelihood score

```python
def score_tokens(model, prompt_ids, content_ids):        # content_ids: scored span, EOS excluded
    ids = torch.tensor([prompt_ids + content_ids])
    with torch.no_grad():
        logits = model(ids).logits[0].float()              # unmodified logits, float32
    logp = torch.log_softmax(logits[len(prompt_ids) - 1 : -1], dim=-1)
    picked = logp.gather(1, torch.tensor(content_ids)[:, None]).squeeze(1)
    return float(picked.double().sum()), len(content_ids)  # mean = sum / count in float64
```

Score every slot with a normal stop and a nonempty payload. Score `token_limit` slots separately, flagged `permissive_only`, for the sensitivity arm. A zero-token slot has no score.

## 6. Selectors

All selectors read one sealed pool by digest plus its assessments. None of them loads a model; `arabic-poetry select` and `generate` call the same functions.

```python
NORMAL = {"eos", "line_guard", "blank_line"}

def slot_failure(s):            # why a chosen slot cannot be delivered, or None
    if s.status in ("token_limit", "deadline"): return "truncated_output"
    if s.status in ("budget_unstarted", "worker_error", "cancelled"): return "slot_unavailable"
    if not s.payload_nonempty: return "empty_payload"
    if not s.parse.structure_ok: return "malformed_output"
    return None

def likelihood(pool, permissive=False):
    c = [s for s in pool if s.tokens > 0 and ((s.status in NORMAL and s.payload_nonempty)
                                                or (permissive and s.status == "token_limit"))]
    if not c: return Outcome("no_normal_completion")
    best = min(c, key=lambda s: (-s.mean_logprob, s.slot))
    return Outcome(slot_failure(best) or "served", best.slot)

def eligibility(s, gates):      # "yes" | "maybe" | "no"
    if s.status not in NORMAL or not s.payload_nonempty: return "no"
    if not (s.parse.structure_ok and s.parse.length_ok): return "no"
    outs = [s.check[g] for g in gates]                 # gates ⊆ {"meter", "rawi", "copy"}
    return "no" if "fail" in outs else ("maybe" if "uncertain" in outs else "yes")

def verified(pool, gates=("meter", "rawi", "copy")):
    e = [s for s in pool if eligibility(s, gates) == "yes"]
    if e: return Outcome("served", min(e, key=lambda s: (-s.subject_score, s.slot)).slot)
    if any(eligibility(s, gates) == "maybe" for s in pool): return Outcome("verification_uncertain")
    return Outcome("no_eligible_candidate")

def by_index(pool, i): s = pool[i]; return Outcome(slot_failure(s) or "served", i)
```

| Arm | Call |
| --- | --- |
| `single_draw` | `by_index(one_slot_pool, 0)` |
| `random` | `by_index(pool, derive_seed("random_selector", protocol_seed=P, request_id=R, replicate=k) % K)` |
| `likelihood` / `likelihood_permissive` | `likelihood(pool)` / `likelihood(pool, permissive=True)` |
| `verified` | `verified(pool)`; the copy gate only in the full profile |
| `ablation_format_only` | `verified(pool, gates=("copy",))`, i.e. structure and count only, same ranking |
| `ablation_no_meter`, `ablation_no_rawi` | `verified` without that gate |

- Ties compare float64 means exactly, then the lower slot index. Subject scores compare as stored, then the lower slot index.
- The pilot's subject score is the fixed E5 cosine (03 §10). The copy gate is absent in the pilot.
- Display bytes for a served poem: the parser's canonical halves joined by `" || "` and LF, NFC, no terminal LF, every emitted mark kept. The same function runs for every arm. `display_sha256` is the digest of those bytes.

## 7. Deadlines and timing

- `deadline_ms` per arm comes from the deadline profile. Remaining selector budget = `deadline_ms − pool.generation_elapsed_ms`. A selector that exceeds it returns `deadline_exceeded` in the scheduled run.
- Offline replay (`select --replay`) reuses each arm's recorded selector time and never re-times. New selectors replayed for diagnosis carry `timing.source = "content_diagnostic"`.
- Latency profiles run separately with uncached workloads (DES §6); quality tables always come from the saved included outcomes.

## 8. Attempt inclusion

```python
def include(work_item_attempts):
    a = work_item_attempts[0]
    if a.interrupted_pre_seal and a.cause in EXTERNAL and len(work_item_attempts) == 2:
        return work_item_attempts[1]          # same request, config, K and slot seeds
    return a                                   # every other outcome stands, including exhausted retries

EXTERNAL = {"host_preempted", "host_lost", "storage_unavailable", "operator_abort"}
```

- At most one pre-seal retry per work item and one selector retry per arm on the same sealed pool. A selector retry reuses the pool's generation time and the same per-arm budget.
- The supervisor sets `interruption_cause` from process and host evidence (exit signal, host events, storage errors) **before** any component reads the slot's text.
- Out-of-memory, malformed output, truncation, abstention and a measured deadline miss are model outcomes: included, never retried.
- Every attempt stays on disk; `selection-result.attempt_history` lists them with the reason each was included or excluded.

## 9. Count-control diagnostic

Same prompts, decoding and budget, with `line_guard_offset: 1` (guard at N+1). Classify each slot: `normal_fewer_than_N`, `normal_exactly_N`, `guard_at_N_plus_1` (the model kept going), `capped`, `unavailable`. Report shares per checkpoint. This is the only place over-length output is measured.

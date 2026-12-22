# 05 · Qualification, human evaluation and statistics

Implements DES §7, §9, §10 and §18. Schemas: `qualification-record`, `qualification-result`, `blind-item`, `rating`, `adjudication`, `scored-request`, `decision-row`, `clearance-record`. Fixtures: `qualification_gate_cases.json`, `vocalization_cases.json`, `scarcity_cases.json`, `evaluation_cases.json`, `bootstrap_case.json`.

## 1. Verifier qualification

### Display plan (per requested meter; double for two meters)

| Group | Displays | Notes |
| --- | ---: | --- |
| Valid, shared by both checks | 30 | Edition text with its own rawī requested. |
| Invalid for meter | 46 | 34 broken-foot, 12 sound verse of another meter. |
| Invalid for rawī, sound meter | 46 | Half wrong requested letter, half replaced rhyme word. |
| Primary displays | 122 | 244 first-pass reads at two readers each. |
| Calibration clusters (separate) | 12 | Never reused for qualification. |

- One primary observation per source cluster per truth group (`primary_for`, e.g. `["meter:valid", "rawi:valid"]`). Other variants of the cluster are diagnostics.
- At most half of a meter's clusters from one poet. Altered items come from less familiar poems or commissioned verse. Rule-author material (03 §1, this package's examples) is excluded.

### Vocalization mix

1. Survey before freezing the mix: on each pilot checkpoint, the 8 readiness prompts × 4 draws with the planned prompt, boundary and decoding. Classify each nonempty payload (03 §8). Payloads without Arabic letters are counted separately.
2. `pooled[c]` = mean over the two checkpoints of each checkpoint's share of condition `c`.
3. A condition is **gated** if its share is at least 0.25 on either checkpoint.
4. Allocate with largest remainder, ties in the order `unvocalized, partial, full`: valid displays with at least 3 per condition, invalid displays with no minimum.

```python
valid   = allocate(30, pooled, minimum=3)    # e.g. {unvocalized: 19, partial: 7, full: 4}
invalid = allocate(46, pooled, minimum=0)    # e.g. {unvocalized: 36, partial: 8, full: 2}
```

Repeat the survey if the prompt, boundary or decoding changes, and on the adapted bridge. A condition that becomes gated there is qualified on fresh clusters before final access.

### Gates (per meter × check, from adjudicated truth)

| Checker outcome | On a valid display | On an invalid display |
| --- | --- | --- |
| `pass` | valid pass | false accept |
| `fail` | explicit false rejection | correct rejection |
| `uncertain` | abstention (counts as not passed) | abstention (not a false accept) |

```python
qualified = (valid_pass / valid_n >= 0.80
             and false_accepts / invalid_n <= 0.05
             and cp_upper(false_accepts, invalid_n) <= 0.10          # beta.ppf(0.95, x+1, n-x); 1 if x == n
             and all(valid_pass[c] / valid_n[c] >= 0.80 for c in gated_conditions))
```

- A display whose adjudicated truth is `unresolved` leaves that check's denominators and is reported.
- A display whose adjudicated truth differs from its intended truth counts in the adjudicated group if its cluster has no primary there yet; otherwise it becomes a diagnostic. Report all flips.
- Publish one `qualification-result` row per meter × check (`stratum: all`) and one per gated condition. Only a scope whose enabled checks all qualify is exported as a qualified profile.
- A changed rule is calibrated on development data and qualified on fresh clusters. A narrower scope needs a dated protocol decision.

## 2. Prosody reader instructions

The same instruction governs qualification, pilot audits and the final panel. The prosodist signs it off with the rules (03 §1).

1. Read every display exactly as written. Written short vowels, tanwīn, sukūn and shadda are binding. Unmarked positions may take any reading the approved conventions allow.
2. For each bayt record: actual meter (`taweel`, `kamil`, another named meter, `not_metrical` or `uncertain`), the (ʿarūḍ, ḍarb) family, the rawī letter of the ʿajuz, defects, a scansion string as evidence and a confidence level.
3. A written mark that breaks the meter makes the bayt invalid (`mark_breaks_meter`). A written mark that changes the rawī makes that ʿajuz invalid.
4. A poem is metrically valid only when every bayt is in one meter and all bayts share one family (taṣrīʿ allowed in the first bayt).
5. Record rhyme defects other than the rawī letter (iqwāʾ, sinād, īṭāʾ) as defects. They do not change the rawī judgment.
6. You never see the requested meter or rawī, the model, the selector or any checker output.

Poem-level expert truth after adjudication:

| Field | `valid` | `invalid` | `indeterminate` |
| --- | --- | --- | --- |
| `expert_meter` | Every bayt in the requested meter and one shared family | Any bayt in another meter or not metrical, a family mismatch, or `broken_foot` / `mark_breaks_meter` | Otherwise (some bayt `uncertain` or unresolved, none invalid) |
| `expert_rawi` | Every ʿajuz has the requested rawī | Any ʿajuz has another letter or none | Otherwise |

Adjudication is required when the two readers disagree on any of these per-bayt values or either marks `uncertain`. Agreements become `method: reader_agreement`.

## 3. Pilot audits

- **Complete-pool sample.** Before generation pick 5 requests per meter: ascending `derive_seed("audit_sample", protocol_seed=P, request_id=R)` within each meter. Review every slot of those 10 pools, including failed slots (recorded as operational failures).
- **Pool availability.** `present` if some candidate is expert-confirmed valid for structure, meter and rawī; `absent` if every candidate is confirmed invalid or failed operationally; `indeterminate` otherwise. Compute the same with all four constraints (subject aggregate ≥ 4).
- **Scarcity trigger** (`scarcity_cases.json`): `no_trigger` if at least 2 pools are present; otherwise `undetermined` if any pool is indeterminate; otherwise `trigger`.
- **Verdict sample.** Candidates with a normal stop and a nonempty payload, grouped by verifier disposition: `pass` (eligible), `fail` (any failed check, including structure or length), `uncertain` (otherwise). Take the first `min(8, n)` per disposition and run by ascending `derive_seed("verdict_sample", run_id=..., pool_id=..., slot=...)`.
- For every pool with a truly compliant candidate, trace it through eligibility to the selected outcome: scarcity, false rejection, ranker error or late delivery.

## 4. Blind review

- One `blind-item` per (`request_id`, `display_sha256`, role). Arms that return identical bytes for one request share the item; the mapping to schedule rows stays with the coordinator.
- Literary items show the subject and the display text. Prosody items show only the display text.
- Final panel: within each stratum (meter × difficulty), the first `n_s` requests by ascending `derive_seed("panel_sample", protocol_seed=P, request_id=R)`, with `n_s` from the frozen protocol. The panel covers the likelihood and verified rows of those requests.
- Assignment: literary items get 3 raters plus 1 reserve; prosody items get 2 readers plus 1 adjudicator. Take raters round-robin from the role roster sorted by `rater_id`, starting at `derive_seed("blind_order", review_seed=S, blind_id=B, purpose="assignment") % roster_size`, skipping anyone excluded by the role rules (rule authors, provider tuners and calibration-access holders never read qualification items).
- Each rater sees items in ascending `derive_seed("blind_order", review_seed=S, batch_id=K, blind_id=B, rater_id=R)`.
- Record consent, access terms, retention and withdrawal contact before dispatch.
- Import: validate schema, assignment, rubric version and consent; an identical resubmission is a no-op; a correction supersedes the earlier revision. At the reserve cutoff, items with fewer than 3 complete literary ratings go to the reserve. At the scoring cutoff the snapshot is sealed and remaining gaps get a `missingness` reason.

## 5. Scores per scheduled row

```python
def aggregate(r):            # per dimension; unrounded
    r = sorted(r)
    if len(r) >= 3: return median(r)
    if len(r) == 2: return (r[0] + r[1]) / 2
    return None

def joint_outcome(row):      # precedence is fixed
    if not row.served: return "delivery_failure"
    if not row.length_ok: return "length_failure"
    if "invalid" in (row.expert_meter, row.expert_rawi): return "formal_defect"
    if (row.expert_meter, row.expert_rawi) != ("valid", "valid"): return "formal_indeterminate"
    s = aggregate(row.subject_ratings)
    if s is None: return "annotation_missing"
    return "joint_success" if s >= 4.0 else "subject_below_threshold"
```

- Literary composite = mean of the fluency, coherence and craft aggregates; missing if any is missing.
- Missing-rating sensitivity: recompute every estimand with missing scores set to 5 (best case) and to 1 (worst case).
- Flags: `two_subject_ratings`, `reserve_rater_used`, `formal_unresolved`, `panel_member`, `late_rating_excluded`.
- Vectors: `evaluation_cases.json`.

## 6. Analysis

### Paired contrast and interval

```python
# rows: one per (request, replicate) with J_verified and J_likelihood in {0, 1}
d_request = mean over replicates of (J_verified - J_likelihood)
estimate  = sum(w[s] * mean(d_request for requests in stratum s) for s in strata)
interval  = family_bootstrap(d_request, w, analysis_seed, B)   # bootstrap_case.json
```

`family_bootstrap`: in each stratum, draw as many prompt families as the stratum has, with replacement; draw `j` of replicate `b` picks family index `derive_seed("bootstrap", analysis_seed=A, replicate=b, stratum=s, draw=j) % n_families` over families sorted by ID; pool all request contrasts of the drawn families (a family drawn twice counts twice). Interval = sorted replicate estimates at `floor(0.025·B)` and `ceil(0.975·B) − 1`. `B = 10000` in the final analysis.

### Decision rows

| ID | Statistic | `met` when | Otherwise |
| --- | --- | --- | --- |
| `C1_practical_gain` | Joint-success difference, verified − likelihood | estimate ≥ 0.10 | `not_met` |
| `C2_statistical_evidence` | Same, 95% interval | lower > 0 | `inconclusive` if the interval contains 0, `not_met` if upper ≤ 0 |
| `C2b_gain_at_least_10` | Same | lower ≥ 0.10 | `inconclusive` if estimate ≥ 0.10, else `not_met` |
| `C3_literary_noninferiority` | Paired composite difference on judgeable pairs | lower > −0.25 | `missing_evidence` if usable pairs < `min_usable_pairs`, else `not_met` |
| `C4_delivery` | Verified-arm served share of scheduled rows | ≥ frozen target (draft 0.80) | `not_met` |
| `C5_latency_ratio` | Warm p95, verified ÷ likelihood (uncached profile) | ≤ 1.25 | `not_met` |
| `C5b_latency_absolute` | Warm p95, verified | ≤ frozen seconds | `not_met` |
| `C6_cost` | Tokens, memory, accelerator-hours, cost per 100 requests, study spend | every ceiling respected | `not_met` |

Every row stores estimate, interval, denominator, threshold with unit, the analysis revision and evidence paths. Thresholds are read from the frozen protocol, never from code.

### Operating characteristics (before final access)

```python
for q in dev_discordance_range: for gain in (0.0, 0.10, 0.15): for scenario in dependence × missingness × mix:
    hits = Counter()
    for sim in range(n_sims):                      # seeds from derive_seed("bootstrap", analysis_seed=SIM, replicate=sim, ...)
        data = simulate_families(planned_structure, q, gain, scenario)
        est, (lo, hi) = estimate(data), family_bootstrap(data, ...)
        hits["point"] += est >= 0.10; hits["lower"] += lo > 0; hits["both"] += est >= 0.10 and lo > 0
    record(q, gain, scenario, {k: v / n_sims for k, v in hits.items()})
```

Lock the simulation seed, code and inputs before final access and put the table in the protocol.

### Agreement

Before adjudication: Krippendorff's alpha (ordinal) per literary dimension; for formal labels, percent agreement and Cohen's kappa on poem-level `expert_meter` and `expert_rawi`.

### Latency statistics

Nearest rank: `sorted(v)[max(1, ceil(q·n)) − 1]`. A request that hits the deadline enters at the deadline value and is also counted in the censored share. Cold start is reported separately.

## 7. Originality audit and clearance

- Query both indexes for each displayed poem: exact poem, exact bayt, long span (aligned span of at least one whole bayt at or above the frozen threshold) and near duplicate (MinHash candidate with poem similarity at or above the threshold).
- Every exact hit and every thresholded hit opens a review. Reviewer decisions: `non_substantive`, `substantive`, `unresolved`; ambiguous cases get a second reviewer.
- Disposition and clearance states follow 06 §6. A disposition carries over only for an identical display digest under the same audit policy and a compatible release scope.
- Open an investigation for a confirmed full-poem or consecutive-bayt reproduction, substantive matches in at least two independent prompt families, or a verified-arm excess above the frozen margin.

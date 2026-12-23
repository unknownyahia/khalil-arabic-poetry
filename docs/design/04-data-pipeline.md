# 04 · Data pipeline

Implements DES §3, §10 (indexes) and §16. Schemas: `source-registry-entry`, `poem-record`, `split-assignment`, `manifest`. Fixtures: `shawqi_adapter_expected.json`, `path_resolution.json`, `subject_review_cases.json`.

## 1. Commands and outputs

| Command | Reads | Publishes (one manifest per package) |
| --- | --- | --- |
| `data prepare` | `data/sources.yaml`, source snapshot, `configs/data/normalization.yaml` | `artifacts/corpus/`: `poems.jsonl`, `quarantine.jsonl`, `eligibility.jsonl`, `repairs.jsonl`, `reconciliation.json` |
| `data split` | corpus manifest, `configs/data/split.yaml`, `data/poet_aliases.yaml` | `artifacts/partitions/`: `edges.jsonl`, `pair_reviews.jsonl`, `clusters.jsonl`, `split_assignments.jsonl`, `disjointness.json` |
| `data index` | partition manifest (role `training`) or reference manifest (role `external_reference`), `configs/data/matching.yaml` | `artifacts/audit/<role>/`: `index.sqlite`, `exclusions.jsonl` (external only), `probes.json` |
| `data subjects` | partition manifest, subject config | `artifacts/subjects/<batch_id>/`: `proposals.jsonl`, `review_sample.jsonl`, `batch_decision.json` |
| `data takedown` | takedown record | `artifacts/takedowns/<id>/`: affected-package list from manifest lineage |

JSONL sort keys: `poems.jsonl` by (`poem_id`, `record_version`); `quarantine.jsonl` by (`source_id`, locator, byte start); `split_assignments.jsonl` by (`poem_id`, `record_version`); `clusters.jsonl` by `cluster_id`; `edges.jsonl` by (`a`, `b`).

## 2. Source registry

`data/sources.yaml` is a list of `source-registry-entry` records. Status moves `pending_review → admitted → superseded | withdrawn`. Every operation checks one permission key and refuses (exit 2) unless it is `allowed`:

| Operation | Required permission keys |
| --- | --- |
| `data prepare` | `acquisition` |
| Training or validation examples | `training` |
| Training index | `internal_indexing`, `training` |
| External reference index | `internal_indexing` |
| Qualification, calibration and audit displays | `evaluation`, `reviewer_access` |
| Hosted AI judge | `hosted_judge` |
| Text in a report or bundle | `excerpt_publication` |
| Released adapter or checkpoint | `adapter_release` |
| Live demo | `serving` |

The local Shawqi files are registered as `shawqi-local` with every key `pending`. `data prepare --local-fixture` may read a source whose `acquisition` is pending. It publishes with `access_scope: restricted` and `summary.use: fixture_only`, and every other command refuses such a package. This is how the adapter regression fixture runs on the machine that holds the files.

## 3. Ingestion

```python
def prepare(source, adapter):
    for f in source.files:                                  # manifest order
        path = resolve(snapshot_root, f.spelling)           # 01 §8
        data = path.read_bytes()
        if len(data) != f.bytes or sha256(data) != f.sha256: fail("digest_mismatch")   # exit 3 here; see below
        try: text = data.decode("utf-8", errors="strict")
        except UnicodeDecodeError as e: quarantine(f, "decode_error", byte_offset=e.start); continue
        for unit in adapter.units(f, data, text):            # SourceRecord or QuarantineRecord
            emit(unit if unit.rejected else build_poem_record(unit))
    reconcile()   # input units == poems + quarantined units, per file and in total; otherwise exit 3
```

Every file's digest is also checked in the preflight, before a run directory exists, so a file that differs from the registry is refused with exit 2 (`input.digest_mismatch`, 08 §2). The check inside the loop catches a file that changes after work has started, and that is exit 3 (P-0026).

### Shawqi adapter `shawqi-lines-v1`

1. Physical lines are separated by exactly `b"\r\n"`. A lone CR or LF anywhere quarantines the whole file (`unexpected_line_ending`). A missing terminal CRLF is normal for these files.
2. A line that is empty or only spaces quarantines the whole file (`blank_line`). An odd number of lines quarantines the whole file (`odd_line_count`), because one missing half would shift every later pair.
3. Lines 2i−1 and 2i become bayt i: ṣadr then ʿajuz. Record `source_lines` (1-based) and `source_bytes` per half, excluding the CRLF.
4. One file is one poem. `record_locator` is the NFC display name; `poem_id` uses the registry entry's `source_id`, which is `shawqi-local` for these files (P-0025).
5. Every bayt gets `boundary_kind: unknown`, `boundary_source: line_pairing`; the poem gets `pairing_status: pending_edition_check`.
6. Labels: meter and rawī are `null` with `method: alias_table` evidence pointing at the plan's provisional list, `confidence: questionable`, until a prosodist confirms them.

Expected values for all five files (bytes, lines, pairs, first spans, NFC-changed lines, the one line with a surrounding space at Ahmed01:300, `poem_id`s): `shawqi_adapter_expected.json`. Run that fixture only on the machine that holds the files.

### Text views

| View | ID | Rule |
| --- | --- | --- |
| Raw | — | Original bytes and spans. Never modified. |
| Canonical | `nfc-v1` | NFC. Trim U+0020 at both ends of each half, collapse internal runs of U+0020 to one. Each change is a row in `repairs.jsonl` with before/after code-point spans, each span in the text just before that change; a half trimmed at both ends gives two rows (P-0027). Any other whitespace, any Cc or Cf character, or U+FFFD in a half quarantines the poem (`illegal_character`). Hamza forms, tāʾ marbūṭa, alif maqṣūra, U+064B–U+0652, U+0670 and tatwīl are kept. |
| Matching | `match-v1` | From canonical: delete U+064B–U+0652, U+0670 and U+0640; replace every Unicode punctuation character (category P*) with a space; collapse and trim spaces. No letter folds. |
| Matching with folds | `match-v1-fold` | `match-v1`, then أ إ آ ٱ → ا, ى → ي, ة → ه, ؤ ئ → ء. Use only if calibration shows higher recall without lower precision; it is a separate profile ID. |

Bayt key = `sadr_match + " || " + ajuz_match`. Poem key = bayt keys joined by LF. Key digest = SHA-256 of the UTF-8 bytes.

Source-marked splits: a half that ends or starts with U+0640 or a hyphen (U+002D, U+2010–U+2014) gets `boundary_kind: tadwir`, `boundary_source: source_split_marker`.

## 4. Eligibility

`eligibility.jsonl` holds one row per (`poem_id`, `record_version`, role) with `eligible` and a list of failed conditions. Rebuild it from the exact record versions whenever a label or permission changes.

| Role | Conditions |
| --- | --- |
| `training`, `validation` | Permission `training`. `pairing_status` is `source_delimited` or `edition_verified`. Meter in the profile (`taweel`, `kamil`) with `confidence: reliable`. Rawī reliable. Subject label approved (§5). No `tadwir` bayt inside the excerpt; `unknown` boundaries are allowed and counted in the dataset report. |
| `qualification`, `calibration` | Permissions `evaluation`, `reviewer_access`. Edition-verified text. Canonical poet. Not listed as rule-author material. |
| `index_training` | Assigned to `train` by the published split. |
| `index_external` | Permission `internal_indexing`; cluster not linked to any training cluster. |
| `release_excerpt` | Permission `excerpt_publication` and a clearance record (05 §7). |

## 5. Training subjects

Methods: `editorial_reviewed`, `human_authored`, `local_generated`. The local generator is the instruction checkpoint `Qwen/Qwen3-1.7B` (not the base generator) with `enable_thinking=False`, greedy decoding, `max_new_tokens: 32` and one user message:

```text
اقرأ الأبيات التالية واكتب موضوعها في عبارة عربية قصيرة واحدة من ثلاث إلى ثماني كلمات، دون شرح.
الأبيات:
{excerpt: one bayt per line, halves joined by " || "}
الموضوع:
```

Post-processing: first line only, NFC, trim; reject unless it passes the request subject rules (08 §3). Starting template; the first batch review decides whether it stays.

Batch review (`subject_review_cases.json`):

```python
sample = sorted(batch, key=lambda p: derive_seed("subject_review_sample", batch_id=B, proposal_id=p.id))[:min(100, len(batch))]
double = sorted(sample, key=lambda p: derive_seed("subject_review_sample", batch_id=B, proposal_id=p.id, stage="double_read"))[:ceil(0.2 * len(sample))]
accepted = [p for p in sample if final_score(p) >= 4 and not p.unsupported_specifics]   # adjudicated where double-read disagrees
decision = "batch_approved" if len(accepted) >= 0.90 * len(sample) else "batch_quarantined"
```

A batch groups one source revision, generator, prompt and declared sampling mix. Rejected proposals go to human rewrite or exclusion. Publish counts, sample precision and attrition. `data subjects` runs twice per batch. The first run writes `proposals.jsonl`, `review_sample.jsonl` (with the double reads marked) and a `batch_decision.json` awaiting review. The second names that package in the subjects config's `proposals`, and the reviewers' results in `reviews` (rows with `proposal_id`, `reviewer_id`, `stage` `first`, `second` or `adjudication`, `score` 1–5 and `unsupported_specifics`); it decides the batch and writes `approved.jsonl`, the file the training config's `subjects` names, and `rewrite.jsonl`.

## 6. Clusters and split

### Candidate pairs

1. **Exact.** Equal poem-key digests make an edge (`same_poem`, auto-accepted). A bayt digest shared by at most `rare_bayt_max_df` poems makes a candidate pair for every two of them; a more frequent bayt digest is recorded as stock evidence only.
2. **MinHash.** Shingles: every 5-code-point substring of the poem key with LF and ` || ` replaced by a space. Hashes:

```python
P = 2**31 - 1
def h(s): return int.from_bytes(hashlib.blake2b(s.encode(), digest_size=8).digest(), "big") % P
A = [derive_seed("split", purpose="minhash_a", i=i) % (P - 1) + 1 for i in range(128)]
B = [derive_seed("split", purpose="minhash_b", i=i) % P for i in range(128)]
signature[i] = min((A[i] * x + B[i]) % P for x in shingle_hashes)      # vectorize with int64
```

   32 bands of 4 rows; equal band values make a candidate pair. Cap candidates per record at `max_candidates_per_record` and log what was skipped.

### Confirmation (starting rules, calibrated before the split is frozen)

| Rule | Condition | Result |
| --- | --- | --- |
| A1 | Equal poem keys | accept `same_poem` |
| A2 | Normalized Levenshtein similarity of poem keys ≥ 0.90, both poems ≥ 2 bayts | accept `alternate_edition` |
| A3 | Longest ordered run of matching bayts ≥ 3, or ≥ 50% of the shorter poem with at least 2 | accept `excerpt` |
| R1 | One shared rare bayt, or poem similarity in [0.60, 0.90) | human review |
| — | otherwise | reject |

Bayts match when the normalized similarity of their bayt keys is at least 0.85. Use `rapidfuzz` (pinned) for similarity. Union-find over accepted edges. A component with more than 50 poems, or one joined by a single A3 edge between two parts of at least 10 poems each, needs a bridge review before the split is frozen. Keep rejected and unresolved pairs in `pair_reviews.jsonl`.

### Assignment

```python
def assign(clusters, cfg):
    for c in clusters:
        poets = {canonical_poet(m) for m in c.members}
        if poets & cfg.holdout_poets:
            if None in poets: exclude(c, "unknown_poet_for_holdout")
            elif poets <= cfg.holdout_poets: put(c, "poet_holdout")
            else: exclude(c, "cross_poet_cluster")
        elif any(not permitted(m) for m in c.members): exclude(c, "unpermissioned")
    rest = sorted(unassigned, key=lambda c: (-c.bayts, derive_seed("split", split_seed=S, cluster_id=c.id)))
    for c in rest:
        m = c.dominant_meter
        score = {p: (cfg.target[p] * total_bayts - got[p]) / total_bayts
                    + (cfg.target[p] * meter_bayts[m] - got_m[p][m]) / meter_bayts[m]
                 for p in ("train", "validation", "test")}
        put(c, max(score, key=lambda p: (score[p], -ORDER[p])))   # ties: train, validation, test
```

`disjointness.json` must show: one partition per cluster; no holdout poet outside `poet_holdout`; no excluded or unpermissioned record in train or validation; byte-identical output on a rerun with identical inputs. Every later training and index job rechecks these and records counts and digests in its preflight.

## 7. Indexes

- `index.sqlite` tables: `exact_keys(kind, digest, poem_id, record_version, bayt_index, char_start, char_end)`, `postings(band, value, poem_id)`, `meta(key, value)`. The manifest records role, profile (`match-v1`, shingle length, bands, rows, `rare_bayt_max_df`, thresholds), source or split digest.
- Build in staging. Before publishing, a known-copy probe must hit and a known-distinct probe must not; results go to `probes.json`. Open read-only (`sqlite3.connect("file:...?mode=ro", uri=True)`).
- `select` and `generate` refuse an index whose role is not `training` or whose split digest differs from the run's partition manifest.
- The external reference index lists every cluster it dropped for overlapping training in `exclusions.jsonl`, with the edge evidence.
- A hit stores an opaque source reference and spans in the stored source, never restricted text.

## 8. Takedown

A takedown record (YAML) names `takedown_id`, `source_id`, `revision`, `record_ids` (empty for the whole source), `evidence`, `scope` and `status`. `data takedown` walks manifest `inputs` from those records through partitions, indexes, training examples, checkpoints, review packets and bundles, and writes the affected list. Affected packages are suspended: commands refuse them (exit 2, `input.suspended`) even when their file digests still verify (DES §10 revocation fixture). Commands find an input's own inputs in the store by artifact ID and manifest digest (D-0025). Rebuild from the superseding snapshot and re-clear before any new release.

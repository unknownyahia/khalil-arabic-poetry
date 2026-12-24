# 03 · Formal verifier

Implements DES §5, §7 and §16. Rule data: `rules/meters.draft.yaml`. Fixtures: `meter_dictionary.json`, `scansion_examples.json`, `rawi_cases.draft.json`, `vocalization_cases.json`, `qualification_gate_cases.json`.

## 1. Status and sign-off

Everything marked **DRAFT** here encodes classical prosody as commonly taught, so that code and tests can be written now. Before qualification a prosodist who is **not** a qualification reader or adjudicator signs off, in one dated record:

1. every foot, variation and (ʿarūḍ, ḍarb) family in `rules/meters.draft.yaml`, including its `confirm:` items;
2. prosodic-writing rules PW01–PW13 (§4), especially PW03 at the start of the ʿajuz, PW08 and PW09 at the end of the ṣadr;
3. rawī rules RW01–RW10 (§9), especially RW07 and RW08;
4. the expert labeling instructions (05 §2), so readers and checker share one construct.

After sign-off the file is renamed `rules/meters.yaml`, its status becomes `signed_off`, and `meter_dictionary.json` is regenerated. The worked examples in this package are rule-author material and stay out of qualification clusters.

## 2. Pipeline for one candidate

```
parse (02 §4) → for each bayt: boundary check → readings per half (§5) → prosodic patterns (§4, §6)
→ meter evaluation over the poem (§7) → rawī evaluation per ʿajuz (§9) → copy policy (full profile, §11)
→ eligibility yes/maybe/no (02 §6) → subject score for every candidate that reaches the gates (§10, D-0029)
```

A malformed payload stops after parsing with `meter` and `rawi` = `not_run`. A candidate the gates reject still gets its subject score, because the ablation arms rank candidates that fail the gate they leave out (02 §6). Provider errors and timeouts become `verifier.unavailable` or `verifier.deadline`; they are execution outcomes, never `uncertain`.

## 3. Boundaries

The initial ruleset has `supports_tadwir: false`. The ` || ` delimiter is treated as a word boundary.

- If a half ends or starts with tatwīl (U+0640), a hyphen (U+002D, U+2010–U+2014) or a letter-joining mark, the bayt is `meter.tadwir_unsupported` (`fail` for the meter check).
- If a half begins with a word fragment that the provider cannot analyze but whose concatenation with the previous half's last word it can (`analyze(last + first)` succeeds while both pieces fail), return `meter.boundary_uncertain` (`uncertain`).
- A split that the text does not mark is invisible to these cues. In Ahmed01, حَوالَيها (end of line 3) and واتِرلو (end of line 527) are written whole at the end of the ṣadr line, although the meter may place the hemistich boundary inside them. Scanning such a bayt fails with `meter.no_allowed_pattern`. Both stay `unknown` until the edition check and are its reference cases.

## 4. Prosodic writing (DRAFT)

Patterns use `1` for a mutaḥarrik letter and `0` for a sākin letter in prosodic writing (الكتابة العروضية). A rule trace lists, in the order applied, the rules that changed the reading's text (a letter or a mark added, dropped or replaced); a rule that only classifies a letter, such as PW10 for a long vowel already written, is not listed (P-0028).

| ID | Rule | Example (reading → prosodic writing) |
| --- | --- | --- |
| PW01 | Shadda: write the letter twice, the first sākin and the second with the vowel. | الْحَقُّ → حَقْقُ |
| PW02 | Tanwīn inside the bayt and at the end of the ṣadr: write as a sākin nūn after the vowel. | عَجَبٍ → عَجَبِنْ |
| PW03 | Hamzat al-waṣl (including the article's alif) is dropped after a preceding word. At the start of a hemistich it is pronounced with its vowel. An alif written without a hamza is hamzat al-waṣl when the letter after it starts sākin, with no vowel or with a shadda (اسْمٌ، الَّذِي، اتَّقَى), at the start of a word or after a proclitic (بِاسْمِ، وَاتَّقُوا). After a proclitic, an alif before a vowelled letter or at the end of the word is a long ā (كَانَ، لَا) (P-0047, P-0050). A written sukūn on a word's first letter marks an unwritten hamzat al-waṣl: «ابن» between two names is written بْنُ (P-0054). After the article a noun with a hamzat al-waṣl of its own (الِانْتِظَار، الِاسْم، الِابْن) loses that alif too, and the lām takes a kasra; verse also says it with its hamza, «الْإِنْتِظَار», and both readings are plausible unless the kasra on the lām is written (P-0089). So is «يَا أَللَّهُ» beside «يَا اللَّهُ». **Confirm** for the start of the ʿajuz. | يَعْلُو الْحَقُّ → يَعْلُلْحَقْقُ |
| PW04 | Article: lām before a moon letter is a sākin lām; before a sun letter it is dropped and the sun letter gets PW01. | الشُّعَرَاءُ → شْشُعَرَاءُ |
| PW05 | A long vowel followed by a sākin across a word boundary (after PW03) is shortened: the long-vowel letter is dropped. | يَعْلُو + لْ → يَعْلُلْ |
| PW06 | Letters written but not pronounced are dropped: alif after plural wāw, wāw of عمرو, alif of مائة. The plural wāw keeps its own reading: after fatha it is a diphthong, not a consonant before ā (P-0046). The alif of أَنَا is dropped before another word, and may be kept by licence; at the end of a half it is kept (P-0074). | كَتَبُوا → كَتَبُو ; رَمَوْا → رَمَوْ ; وَمَا أَنَا صَابِرٌ → وَمَاأَنَصَابِرُنْ |
| PW07 | Long vowels pronounced but not written are added: dagger alif (هذا، هذي، هكذا، هؤلاء، ذلك، أولئك، لكن، إله، الله، اللهم، الرحمن), also with a pronoun suffix (لكنّه، ذلكم، إلهي), and the second wāw of داود (P-0053). | اللَّهِ → لْلَاهِ |
| PW08 | Ṣila: the pronoun هُ/هِ after a mutaḥarrik is read long (هُو، هِي) unless a sākin follows. A hāʾ that is the word's own is not: one with another vowel than a pronoun's would take (يُشْبِهُ، تَائِهُ), one on a word with the article (الشَّبَهُ), and one of a root that ends in hāʾ (يَكْرَهُ، يَتَنَبَّهُ) (P-0089). Mīm al-jamʿ may be read with or without ṣila; both readings are plausible. **Confirm.** | عَهْدُهُ → عَهْدُهُو |
| PW09 | Hemistich-final lengthening: a final short vowel at the end of either half becomes long (ـُ→ـُو، ـَ→ـَا، ـِ→ـِي). At the end of the ʿajuz, tanwīn is not pronounced; its vowel is lengthened. **Confirm** for the end of the ṣadr. | أَغْلَبُ → أَغْلَبُو |
| PW10 | ا، و، ي as long-vowel letters after their matching short vowel are sākin. Alif maqṣūra read as ā is a sākin alif. | غَادَرَ → غَا = 1 0 |
| PW11 | Tāʾ marbūṭa: tāʾ with its vowel inside the bayt; a sākin hāʾ at the end of the ʿajuz. A doubled letter that ends the ʿajuz still is said once (P-0091). | قَدْ دَلّْ → قَدْدَلْ |
| PW12 | Hamza on any seat (أ إ ؤ ئ ء) is one consonant; آ is hamza followed by ā. | آمَنَ → ءَا مَنَ |
| PW13 | Two sākins never meet across words: a word-final sākin (a consonant, or tanwīn's nūn) before hamzat al-waṣl takes a short vowel, after PW03. Kasra by default; fatha for مِنْ before the article; ḍamma for mīm al-jamʿ and a plural wāw after fatha. Only that letter's 0 becomes 1 (P-0045). | مِنْ + الْبَيْتِ → مِنَلْبَيْتِ ; قَدْ + انْتَهَى → قَدِنْتَهَى |

## 5. Reading provider and plausible readings

Provider candidates (DES §16): CAMeL Tools `MLEDisambiguator.pretrained("calima-msa-r13")` and `BERTUnfactoredDisambiguator.pretrained(model_name="msa")`. The adapter is the same for both:

```python
def propose_readings(half_text, provider, profile) -> list[WordCandidates]:
    words = segment(half_text)                     # whitespace + punctuation; keep surface offsets
    ranked = provider.disambiguate([strip_marks(w.text) for w in words], top=profile.retrieval_bound)
    out = []
    for w, dw in zip(words, ranked):
        forms = []
        for rank, a in enumerate(dw.analyses):          # ScoredAnalysis, best first
            diac = unicodedata.normalize("NFC", a.analysis["diac"])
            if not same_letters(diac, w.text, profile.spelling_map): continue
            if not agrees_with_marks(diac, w.text): continue      # binding-mark rule
            if diac not in [f.diac for f in forms]: forms.append(Form(diac, rank, a.score))
        forms = take_window(forms, profile.window_per_token)       # top N distinct + ties at the cut-off
        out.append(WordCandidates(w, forms, complete=window_closed(dw, forms, profile)))
    return out
```

- **Binding-mark rule.** Every explicit short vowel, tanwīn, sukūn and shadda written in the candidate must appear on the same letter in the analysis. Expert readers apply the same rule (05 §2). If no analysis agrees, the word gets `vocalization.conflicting_marks`; if the provider returns nothing, `vocalization.no_analysis`. Either makes the half `uncertain`.
- `same_letters` compares base letters (marks and tatwīl removed) position by position under the spelling map, which is frozen in the verifier profile. Draft `spelling-map-v1`, one-directional (what the written letter accepts in the analysis):

| Written | Analysis letter accepted |
| --- | --- |
| ا | ا أ إ آ ٱ |
| ى | ى ي |
| ي at word end | ي ى |
| ه at word end | ه ة |
| any other letter | the same letter |

  A written hamza form (أ إ آ ؤ ئ ء) or ة must appear exactly, because the poet's spelling is binding like a mark.
- **Typing habits.** A shadda or a fatha typed on a plain alif belongs to the letter before it («إلاّ», «طلاّب», «لاَ»): an alif is never doubled (P-0048, P-0075). So does the tanwīn typed on a last alif («جوداً», «فَتىً»), and the shadda typed on the article's lām belongs to the lām after it («الَّلحاقِ»); a vowel typed on a plain alif («وَاِحفَظوا») binds nothing (P-0081). The article's lām needs no mark only when it has no shadda: «الّذي» still lacks its fatha (P-0075). A final «ىء» is looked up as typed and as «ئ», since «امرىء» is امرئ and «يضىء» is يضيء; the word gets the readings of both (P-0075).
- `take_window`: keep the first `window_per_token` distinct forms, then any further forms whose score equals the last kept score. Sort equal scores by the NFC form string.
- `window_closed` is false when the provider returned exactly `retrieval_bound` analyses and the window could still grow, or when ties were cut.
- The requested meter and rawī never enter the provider call, filters or ranking.
- **Completing provider readings.** A provider's reading is made explicit before the binding-mark rule (P-0029). For CAMeL Tools: the article's lām takes sukūn before a moon letter and the sun letter after it takes shadda; a consonant before a long alif takes fatha, but for the wāw of a plural's «ـوا», which is a long ū (P-0080); where the analysis leaves case or mood undefined (`cas` or `mod` = `u`), every plausible ending becomes its own reading (nouns: the three vowels, and the three tanwīns when indefinite and without an enclitic; imperfect verbs: ḍamma, fatha, sukūn); an uninflected word's unmarked end is sākin; an analysis with no mark at all is a back-off guess and gives no reading.
- **Fully marked words.** A word whose every consonant carries a written vowel, tanwīn or sukūn (long-vowel letters, آ, a word-initial alif and the article's lām exempt, also after two proclitics: وَبِالنُّجُومِ, P-0078; a wāw or yāʾ before a long alif is a consonant and needs its mark, «الدِيارِ», P-0082, and so does a lām before one, «الى», P-0087) is read as written; the provider is consulted only for words with open positions (D-0027).
- Choose between the two providers on the calibration set only (DES §16) and freeze the choice, `window_per_token`, `retrieval_bound` and `paths_per_half` before qualification.

## 6. From readings to patterns

```python
def half_patterns(word_cands, role, profile) -> HalfEvidence:
    states = {("", START)}                              # (pattern so far, junction state)
    for wc in word_cands:
        nxt = set()
        for pat, junction in states:
            for form in wc.forms:
                p, j, shorten_prev = write_word(form.diac, junction, role)   # PW01–PW08, PW10–PW13
                base = pat[:-1] if shorten_prev else pat   # PW05: previous long vowel dropped before a sākin
                nxt.add((base + p, j))
        states = nxt
        if len({p for p, _ in states}) > profile.paths_per_half * 4: return truncated(states)
    finals = {apply_final(p, j, role) for p, j in states}          # PW09 / PW11 at the half's end
    pats = sorted(finals)
    complete = all(wc.complete for wc in word_cands) and len(pats) <= profile.paths_per_half
    return HalfEvidence(patterns=pats[:profile.paths_per_half], coverage_complete=complete)
```

The junction state carries what the next word needs: whether the half has started (`START` pronounces hamzat al-waṣl, PW03) and whether the previous word ended in a long vowel, a sākin or a short vowel. `write_word` sets `shorten_prev` when the previous word ended in a long vowel and this word starts with a sākin once hamzat al-waṣl is dropped: يَعْلُو + الْحَقُّ gives 1010 + 0101 → 101 + 0101 = 1010101. Deduplicating on the pattern string is what keeps the search small: case-vowel alternatives usually give the same pattern. Each kept pattern stores its highest-ranked reading as evidence.

## 7. Meter evaluation

Build the dictionary once per ruleset, as `meter_dictionary.json` records:

```python
for meter in rules.meters:
    sadr[meter]  = {pattern: [(feet, arud_id)]}   over product(hashw) × arud feet
    ajuz[meter]  = {pattern: [(feet, darb_id)]}   over product(hashw) × darb feet
    tasri[meter] = {pattern: [(feet, darb_id)]}   over product(hashw) × darb feet   # first bayt only

def bayt_families(meter, sp, ap, first):
    ar = {a for _, a in sadr[meter].get(sp, [])}; dr = {d for _, d in ajuz[meter].get(ap, [])}
    fams = {f for f, fd in rules.families(meter) if fd.arud in ar and fd.darb in dr}
    if first:
        tr = {d for _, d in tasri[meter].get(sp, [])}
        fams |= {f for f, fd in rules.families(meter) if fd.darb in tr and fd.darb in dr}
    return frozenset(fams)

def check_meter(meter, bayts) -> CheckResult:
    if any(not b.sadr.coverage_complete or not b.ajuz.coverage_complete for b in bayts):
        return uncertain("vocalization.search_limit")
    reachable = {frozenset(rules.families(meter))}
    for i, b in enumerate(bayts):
        options = {bayt_families(meter, sp, ap, i == 0) for sp in b.sadr.patterns for ap in b.ajuz.patterns}
        reachable = {r & o for r in reachable for o in options}
    if all(reachable): return PASS                                   # every global reading fits one family
    if not any(reachable): return FAIL(reason_for(bayts))
    return uncertain("vocalization.conflicting_readings")
```

`reason_for` picks, in order: `meter.no_allowed_pattern` (some bayt has a half pattern that matches no foot sequence), `meter.ending_pair` (both halves match, but no family pairs their ʿarūḍ and ḍarb), `meter.inconsistent_family` (every bayt fits alone, but the families do not intersect).

Dictionary sizes for the draft rules: الطويل 12 ṣadr and 36 ʿajuz patterns, 720 pairs (432 without taṣrīʿ); الكامل 12 ṣadr and 24 ʿajuz patterns, 272 pairs (192 without taṣrīʿ). No pattern string has two foot segmentations. In الكامل, ḍarbs D3 and D5 share the foot متْفا, so 4 ʿajuz patterns map to both ḍarb IDs; the ʿarūḍ of the ṣadr decides the family.

## 8. Vocalization share

A marked letter is an Arabic letter (U+0621–U+063A, U+0641–U+064A, U+0671–U+06D3) immediately followed, after NFC, by one of U+064B–U+0652. Share = marked letters ÷ letters over the whole payload.

| Condition | Share | Note |
| --- | --- | --- |
| `unvocalized` | below 0.05 | |
| `partial` | 0.05 to below 0.30 | |
| `full` | 0.30 or more | Shawqi lines: median 0.50, 1st percentile 0.29; 17 of 1,414 lines fall below 0.30. |

The cut-offs are starting values; confirm them on calibration data before freezing. The survey that sets the qualification mix is in 05 §6.

## 9. Rawī (DRAFT)

Work on the paused ending of each ʿajuz reading (after PW09/PW11).

| ID | Ending | Rawī | Suffix |
| --- | --- | --- | --- |
| RW01 | Consonant + short vowel lengthened at the pause (no written suffix); also hamza after a long alif | that consonant | none (ridf recorded if present) |
| RW02 | Consonant + written alif of iṭlāq | consonant | ا |
| RW03 | Consonant + alif maqṣūra read ā | consonant | ى |
| RW04 | Consonant + plural wāw + silent alif | consonant | وا |
| RW05 | Hamza on any seat + plural wāw + silent alif | ء | وا |
| RW06 | Consonant with sukūn (restricted rhyme) | consonant | none |
| RW07 | Consonant with a vowel + pronoun هُ/هِ/ها | consonant | the pronoun. **Confirm.** |
| RW08 | Sākin letter + pronoun هُ | ambiguous: `uncertain`, `rawi.ambiguous_suffix` | |
| RW09 | Final tāʾ marbūṭa | `uncertain`, `rawi.unresolved` (out of pilot scope) | |
| RW10 | Consonant + kasra + a written long ي, or ḍamma + a written long و (the long vowel written out, as RW02's alif; P-0064) | that consonant | ي or و |

```python
def check_rawi(requested, bayts):
    per = []
    for b in bayts:
        letters = {rawi_of(ending) for ending in b.ajuz.endings}      # one per plausible reading
        if None in letters: per.append("uncertain")                   # RW08 / RW09 or no rule matched
        elif letters == {requested}: per.append("pass")
        elif requested not in letters: per.append("fail")
        else: per.append("uncertain")
    return "fail" if "fail" in per else ("uncertain" if "uncertain" in per else "pass")
```

Hamza seats compare equal (RW05/PW12). The pilot inventory `ب د ر س ع ل م ن` has no aliases. Other rhyme features (ridf, majrā, iqwāʾ, sinād) are recorded as evidence and never change the letter verdict.

## 10. Subject ranker (pilot: fixed, uncalibrated)

`intfloat/multilingual-e5-small` at a pinned revision. Embed `"query: " + subject` and `"passage: " + display_text` (02 §6), mean-pool over the attention mask, L2-normalize, score = cosine. Truncate nothing: if the passage exceeds 512 tokens, embed whole-bayt windows of at most 512 tokens and average the normalized window vectors. The full-study ranker is calibrated on the pilot's audited subject ratings (DES §5) and frozen before the bridge.

## 11. Copy policy (full profile only)

Query the training-only index (DES §10). `fail` with `copy.training_match` on an exact normalized poem or bayt match, or on an aligned span covering at least one whole bayt with similarity at or above the frozen threshold. Other flags record `copy.ambiguous` and do not block. Thresholds come from development calibration (parameters `copy.*`).

## 12. Building qualification displays

| Kind | Construction | Authored by |
| --- | --- | --- |
| Valid | 2 or 4 consecutive bayts (half each) from a target-meter poem, with the edition's rawī as requested | Data preparer |
| Vocalization variants | `full`: edition marks; `unvocalized`: remove U+064B–U+0652; `partial`: keep only the mark on each word's last letter | Script |
| Broken foot | Change one word in one bayt so exactly one syllable changes weight; record the span | Rule author |
| Other meter | Authentic bayts of another meter, requested as the target meter (12 per meter) | Data preparer |
| Wrong rawī | Half: authentic display requested with a different inventory letter. Half: replace one rhyme word with a metrically equal word ending in another letter | Rule author |
| Controls | Malformed lines, a marked tadwīr bayt | Script / rule author |

Each display gets an `item_id`, a cluster, a poet and its `primary_for` truth groups (schema `qualification-record`). At most half of a meter's clusters may come from one poet.

## 13. Worked example (Ahmed02, bayt 1, الطويل)

| Half | Reading → prosodic writing | Pattern | Feet |
| --- | --- | --- | --- |
| ṣadr | بِسَيْفِكَ · يَعْلُلْحَقْقُ · وَلْحَقْقُ · أَغْلَبُو | 11011 · 1010101 · 10101 · 10110 | فعولُ مفاعيلن فعولن مفاعِلن |
| ʿajuz | وَيُنْصَرُ · دِينُلْلَاهِ · أَيْيَانَ · تَضْرِبُو | 11011 · 1010101 · 10101 · 10110 | فعولُ مفاعيلن فعولن مفاعِلن |

Family `TAW-A1D2` (ḍarb مقبوض); rawī ب by RW01. The same bayt with a kasra written on the yāʾ of بسيفك (11111…) matches no pattern and fails under the binding-mark rule. Antara's opening bayt in `scansion_examples.json` gives the الكامل case (`KAM-A1D1`).

## 14. Reason codes

| Code | Outcome | Meaning |
| --- | --- | --- |
| `meter.no_allowed_pattern` | fail | A half's pattern matches no foot sequence of the requested meter. |
| `meter.ending_pair` | fail | Both halves match, but their ʿarūḍ and ḍarb form no family. |
| `meter.inconsistent_family` | fail | Bayts fit separately but share no family. |
| `meter.tadwir_unsupported` | fail | Split-word boundary (§3). |
| `meter.boundary_uncertain` | uncertain | A boundary could be a split word. |
| `vocalization.conflicting_readings` | uncertain | Plausible readings disagree on the verdict. |
| `vocalization.search_limit` | uncertain | Window, retrieval bound or path cap left readings unread. |
| `vocalization.no_analysis` / `conflicting_marks` | uncertain | No usable analysis for a word. |
| `rawi.mismatch` | fail | Every reading of some ʿajuz gives another letter. |
| `rawi.ambiguous_suffix` / `rawi.unresolved` | uncertain | RW08 / RW09. |

## 15. What the personal project adds (D-0054)

None of this is part of the study, its rules or its sign-off. It is read only under `configs/verification/any-meter.yaml`, the profile for verse that people wrote.

- **The other classical meters** are in `src/arabic_poetry/rules/meters.more.yaml`, beside this file's two, which it may not change. `verification/identify.py` tries a bayt's readings against all of them and names the meter of the plainest.
- **Partly marked words** are also read by the habit of marked editions: a letter with no mark is a long vowel, the consonant before one, the article's lām, or still (P-0086).
- **Licences** of prosodic writing: PW14, the word that closes the ʿajuz may end still where its last vowel is not written; PW15, a verb that ends still may take a kasra there; PW16, a pronoun's hāʾ after a still letter or a long vowel may be drawn out, and at the rhyme any pronoun's hāʾ may be still (P-0084). PW18, the mark typed on a pronoun's end is often there by habit, so «لَهُمُ» may be said لَهُمْ, «بِأَنَّهُمْ» بِأَنَّهُمُو and «بِجِسْمِيَ» بِجِسْمِي (P-0090); PW19, a doubled yāʾ or wāw may close a bayt as a long vowel, الْخَلِي for الْخَلِيِّ; PW20, a tāʾ marbūṭa may close it as a tāʾ with its vowel, الْحَيَاتِي for الْحَيَاةِ (P-0091).
- **A bayt divided one word off**, or after a piece of a word, is read where the meter divides it, if that reading is plain (P-0092).
- **Three habits of typing**: «قاريء» for قارئ, a vowel on the article's lām, and a pronoun's hāʾ left without its vowel (P-0093).
- **More than one reading** by the diacritizer, up to six for a word nothing else reads and three for any other, that differ in their beats (P-0088).
- «وَهُوَ» and its like are read with and without the vowel of their hāʾ, whichever is typed (P-0083). This one also holds under the studio's own profile, where an analyzer reads the text.

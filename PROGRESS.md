# PROGRESS: Nepali <-> English word-to-word translation

Living tracker. Update after every task: tick the box, add a log entry, record the approach and the result.
Status key: `[x]` done, `[~]` in progress, `[ ]` not done. Scope is defined in `CLAUDE.md`.

Last updated: 2026-12-08 (R28-R29: diagram slides, slide redesign). Earlier: 2026-12-01 (R27: RCSLS map tested, not adopted; O8 re-ranker upgrades on the to-do list). Earlier: 2026-11-16 (R26: course slides). Earlier: 2026-11-15 (R25: course report); 2026-11-14 (R17-R23: diagnosis, mapping and embedding experiments, top-5 output, least-squares model adopted, folder reorganisation)

## Current status (one paragraph)
**A working translator exists:** `python translate.py` (interactive), or give it words, or `--batch file`. It shows **5 different words** per input (forms of one word share a slot, R20) with a confidence label. `models/current/` is the **least-squares model (R22)** trained on 4,310 train+dev pairs of the 5,074-pair dictionary, with a re-ranker; the rotation model is archived in `models/v2_procrustes/`. Folder layout: README.md section 4 (R23). **Held-out test (752 pairs, R22): the right word is among the 5 shown for 76.8% of Nepali words and 79.6% of English words; first for 56.4% / 59.3%** (strict single-form scoring: 52.5% / 58.9% P@1, 75.7% / 79.3% P@5). Why it is capped: neighbouring words of the same kind get confused (R17); a rotation, a linear map and an MLP all hit the same limit, and fastText embeddings were worse (R18, R19). The test split has now been scored several times (disclosed in R12, R16, R22). Course paper: `report/CS680_Project2_Report.docx` (+ PDF, 3 pages, R25); slides: `report/CS680_Project2_Slides.pptx` (+ PDF, 16 slides, R26). Not done: `dictionary/sources/review_list.md`, function-word table.

## Open decisions (waiting for the user)
1. Function-word table (a small hand-written list for words with no vectors, e.g. र, छ): allowed? Recommended: yes, kept separate and excluded from the evaluation numbers. **Not built.** Current behaviour: Nepali function words return "not found"; English function words return a LOW-confidence guess.
2. Multi-word input: **implemented as a word-by-word gloss with no reordering** (and English phrases kept whole when they are real names such as New_York) because it costs nothing; the user has not confirmed it and can ask for it to be removed.
3. Seed dictionary target: **reached (5,074 pairs, R15)**. All dictionary pairs beyond the seed were written and checked by the assistant alone; the user has not verified them. Unreviewed: pairs ranked 1-5 by the model, and from batch 4 pairs ranked 6-20 (about 8% error rate estimated there).
4. Deliverable (report / demo / slides) and deadline: decides how many optional O5 items we take.
5. `dictionary/sources/review_list.md` (sections A-E) unanswered. Defaults applied in `build_dictionary.py`: A dropped, B excluded from training and test, C English fixed, E phrase targets kept for training only, D kept as is. Change the tables at the top of `build_dictionary.py` to override.

## Objectives checklist

### O1 Housekeeping
- [x] 1.1 Update CLAUDE.md with the real state and the data findings (2026-11-13)
- [x] 1.2 Cache both vocabularies as binary arrays (2026-11-13): `cache_vectors.py` -> `cache/{ne,en}.npy` + `.words.txt`, top 200k each. Not yet wired into `align_ne_en.py` (that is O4.2)

### O2 Preprocessing rules
- [x] 2.1 Find which suffixes were stripped (2026-11-13): case markers yes; plurals and verb participles no. See R3
- [x] 2.2 Nepali input normalization (2026-11-13): `ne_normalize.py`, defaults provisional until O3 dev split. See R4
- [x] 2.3 Nepali candidate filter (2026-11-13): `ne_filter.py`, rejects 1.4% of the top 100k, accuracy effect none. See R5
- [x] 2.4 English candidate filter (2026-11-13): `en_filter.py` `candidate_mask`; 100k -> 60.7k candidates; ratio-based case rule. See R6
- [x] 2.5 English input case folding (2026-11-13): `en_filter.py` `EnglishResolver`. See R7

### O3 Seed dictionary
- [x] 3.1 Audit the existing 1,053 pairs (2026-11-13): audit table, tags and review list done; the user's answers are still pending, defaults applied. See R8, R11
- [x] 3.2 (done: 5,074 pairs, R15) Expand to 5k pairs from Nepali ranks 1-10k (assistant drafts, user verifies). **Verb set drafted (2026-11-13)**: `seed/verbs_draft.tsv`, see R9. **Pilot (900 random words, ranks 100-10,000) done: 384 usable pairs** (R10). Remaining ~7,900 candidate words not drafted
- [x] 3.3 Freeze a train/dev/test split (2026-11-13): by connected group (shared Nepali or English word), stratified by source, 70/15/15, seed 0; `dictionary/pairs.tsv`. Not stratified by frequency. See R11
- [x] 3.4 Reverse (en->ne) test set (2026-11-13): derived from the same test groups by `evaluate.py`

### O4 Alignment
- [x] 4.1 Baseline run of the unmodified script (2026-11-13, result below)
- [x] 4.2 Plug in the O2 filters and the O3 split (2026-11-13): `nn_core.py`
- [x] 4.3 Score each refinement round on dev (2026-11-13): 0/1/3/5 rounds, 3 kept. R11
- [x] 4.4 Evaluate both directions (2026-11-13): `evaluate.py`. R11
- [x] 4.5 Save W plus vocabulary metadata (2026-11-13): `model/` (W.npy, r_en.npy, r_ne.npy, meta.json)

### O5 Evaluation
- [x] P@1 / P@5 / P@10, both directions (R11)
- [x] Ablations: NN vs CSLS, 0-5 refinement rounds, filters on/off, phrases, k, English vocab size (dev, R11); dictionary-size learning curve, least squares vs Procrustes, small MLP mapping, re-ranker (5-fold cross-validation, R12). **Not done:** normalization on/off beyond canonical words
- [~] Breakdown by source and loanword vs native done (R11); by Nepali frequency band and by tag beyond that not done
- [~] Error analysis (2026-11-13): 36 random test misses read and classified (R11); not the full 50
- [x] Confidence intervals (Wilson, 95%)
- [ ] Optional: unconstrained least squares vs Procrustes; complexity analysis

### O6 Interface
- [x] CLI with normalization and filtering; OOV messages; confidence labels; batch mode (2026-11-13): `translate.py`

### O7 Deliverables
- [x] Results tables, worked examples, limitations section, run instructions: 3-page paper in the course format (`report/`, R25); 16-slide PowerPoint deck (`report/`, R26)

### O8 Model improvements (2026-12-01)
- [x] 8.1 RCSLS-trained map vs the current least-squares map, both searched with CSLS (`experiments/r27_rcsls.py`, R27): no gain after the re-ranker, not adopted
- [ ] 8.2 **To do (user, 2026-12-01): re-ranker upgrades.** No cross-encoder needed (that would bring in a multilingual transformer, out of scope); the re-ranker stays a small model over our own features. Candidates: backward-map score (with least squares Wb is not the inverse of Wf, so mapping the candidate back is a new signal); fastText alignment score as a second-opinion feature (`cache/ft_ne`, `cache/ft_en`); re-rank the top 50 instead of 20 (R17: 18% of right answers are beyond rank 20); gradient-boosted trees instead of logistic regression. Score with the R21 cross-fit, test split untouched.
- [ ] 8.3 Re-tune CSLS k (chosen for the rotation in R11) and the ridge strength, on whichever map wins 8.1

## Results

### R1 Baseline, unmodified `align_ne_en.py` (O4.1, 2026-11-13)
Command: `align_ne_en.py --ne nepali_embeddings_word2vec.txt --en en_news.vec --dict ne_en_seed.txt < /dev/null`
Log: `results/baseline_o41.log`. Defaults: 100k words per language, 3 refinement rounds, CSLS k=10.

| Item | Value |
|---|---|
| Seed pairs usable | 1,041 (833 train / 208 held out, random 80/20 split by pair, seed 0) |
| Induced pairs per refinement round | 5,072 / 5,765 / 6,026 |
| **Held-out P@1, ne->en** | **43.2%** (90 of 208, 95% CI roughly +/-7 points) |
| Runtime | 43 s |

Caveats (why 43.2% is not yet a trustworthy headline):
- Split is by pair, not by word: the 51 multi-translation words can sit in both train and test.
- The seed set holds many easy loanwords and names (phone, internet, five, Nepal, ...) that inflate the score.
- No candidate filtering, so some wrong answers may be phrases or capitalized duplicates; this could cut either way.
- Only one gold answer per word is counted, so correct synonyms count as misses (this lowers the score).
- This beat the plan's guess of 10-30%. The guess was wrong, so treat this as the reference point and
  re-measure after the split and filters change, not as the final number.
- No en->ne evaluation exists yet.

### R2 Vector cache (O1.2, 2026-11-13)
- Cache load is identical to text load (same words, same vectors, checked with array_equal on 100k words).
- Load time per language: 0.03-0.05 s cached vs about 2 s from text. Saves only ~4 s of the 43 s baseline;
  the time is in CSLS and refinement, not parsing. Do not expect big speedups from caching alone.
- Top 200k lines of both files: 0 malformed lines, 0 duplicate words.

### R3 Which Nepali suffixes were stripped (O2.1, 2026-11-13)
Scripts: `experiments/o21_suffix_probe.py`, `experiments/o21_suffix_probe2.py` (run on the full 515k vocabulary, rank = line order).
- **Glued case markers (को, का, की, ले, मा, लाई, बाट, देखि) were stripped from nouns.** Glued forms are rare
  and lexical false matches dominate the high ranks: the top-ranked words ending ले/मा/लाई are अहिले, शर्मा,
  जुलाई, टाउको, not inflections. Real noun+marker forms exist only far down: सरकार=15 but सरकारको=87,151;
  नेपाल=10 but नेपालको=336,531; of the top-3000 stems only 331 have a stem+को form at all.
- **Plural हरू was NOT stripped:** उनीहरू=129, नेताहरू=1,033, दलहरू=1,551, महिलाहरू=1,844.
  So many plurals have usable vectors. (हरु, the other spelling, is far rarer: 1,003 words vs 9,842 for हरू.)
- **Verb participles/forms were NOT stripped:** भएको=1,106, गरेको=2,696, रहेको=2,666, गरिएको=6,801.
- **Bare postpositions survive as tokens at modest ranks:** लाई=783, बाट=741, देखि=55, भन्दा=244, सम्म=502,
  सँग=1,830, मा=5,293, को=6,427, का=2,844, की=1,783, ले=24,082, नै=127,135. They are not deleted,
  but they appear far less often than in real Nepali. र and छ are absent; पनि=1, थियो=12, भयो=98, हो=19,075.
- The suffixed share of the vocabulary is flat across frequency buckets (2-4% for case/plural endings),
  so frequent inflected forms are not being preferentially kept.
- Noisy signals to ignore: सँग, सम्म, भन्दा, ने, छ, मात्र look "common" as suffixes (40-50% of top stems have a
  stem+suffix twin) but the twins are rare glued tokens (e.g. गरेभन्दा=14,767), not meaningful inflection.
- Caveat: word2vec files carry no counts, so "stripped" is inferred from ranks, not measured on the corpus.

Rule drafted for O2.2 (to be tested, not yet implemented):
1. If the input is in vocabulary at a good rank, use it as is.
2. Otherwise strip one case marker (को का की ले मा लाई बाट देखि सँग भन्दा सम्म) and retry; then try हरू/हरु.
3. Then try spelling variants (ँ/ं, ि/ी, ु/ू).
4. "Good rank" threshold is a free parameter; pick it on the dev split in O3.

### R4 Nepali input normalizer (O2.2, 2026-11-13)
Module: `ne_normalize.py` (`NepaliNormalizer(words).resolve(word)` -> `(word, how, rank)`). Evals: `experiments/o22_eval.py`, `o22_eval2.py`.
Ranks inside the module are 0-indexed positions in the loaded word list (नेपाल = 9 here, 10 elsewhere in this file).
Lookup order: as typed if rank <= good_rank -> else best-ranked of {word, word minus one case marker, minus marker and हरू/हरु, minus हरू}
-> then spelling variants (ि/ी, ु/ू, ँ/ं, ZWJ removal, up to 2 swaps) if nothing found or the chosen form ranks worse than 1000,
accepted only if the variant ranks at least 20x better. Returns `oov` when nothing matches.
- Unicode: 26 of the top-200k tokens are not NFC, so input is NFC-normalized. ZWJ is inside real words (गर्‍यो, 1,076 tokens), so it is never stripped blindly.
- Alternate spellings are weak: median cosine between a word and its ि/ी twin or ँ/ं twin is 0.46; 42% of pairs are below 0.4.
  The non-standard spelling usually ranks far lower (नयां 22,472 vs नयाँ 45). So the variant swap also fires on poorly ranked words, not only on OOV.
- Synthetic recovery (seed word + को/मा/ले/लाई/बाट -> seed word, 4,865 inputs): 99.9% at good_rank 20k-50k. The only misses are real words
  (गाउँले "villager", चन्द्रमा "moon"), i.e. correct. Plural+marker (2,919 inputs): 100%. This test is easy because glued forms are rare in the vocab.
- Over-stripping vs under-stripping is set by good_rank: 20k breaks काकी->का, हल्का->हल्; 50k changes 0 of 1,000 seed words and 0 of the top 5,000.
  Cost of 50k: समयमा (rank 47,730) stays unstripped. **good_rank=50000 is provisional**; tune end-to-end on the O3 dev split.
- Variant ratio 20: of 15,000 words ranked 5k-20k, 53 change, nearly all corrections (मन्त्रि->मन्त्री, पछी->पछि, क्षती->क्षति).
  Known misfires are rare short words (दी->दि, नी->नि). Ratio 5 changes 224 (too eager), ratio 100 misses पानि->पानी.
- Hand list of 30 inflections/spellings written by me: 28/30 at the defaults (misses: गर्यो vs गर्‍यो, a near-tie, and समयमा). Small, and I chose the expected answers, so treat as a smoke test.
- Choice rule detail: नेताहरू alone stays नेताहरू (good rank), but नेताहरूले resolves to नेता (best rank among candidates). Slightly inconsistent; revisit if it hurts translation.
- Function words (छ, र) and Latin strings return `oov`. Handling is waiting on open decision 1.

### R5 Nepali candidate filter (O2.3, 2026-11-13)
Module: `ne_filter.py` (`candidate_mask(words)` -> mask + reason counts; `reject_reason(w)` for a single token).
Experiments: `experiments/o23_junk_census.py`, `experiments/o23_filter_eval.py`. Filter applies to translation OUTPUT only; input goes through `ne_normalize.py`.
Rejected in the top 100k (1,399 = 1.4%): non-Devanagari characters 413 (Latin, symbols, punctuation glued to words like हो—, legacy-font mojibake like महŒव, पु¥या),
double matra 434, zero-width duplicates 217, ends in virama 277, single characters 54, starts with a matra 3, danda 1.
- **Legacy-font damage is common:** 434 tokens have two vowel signs in a row (थियाे for थियो, भएकाे). 249 have a correctly spelled twin in the vocab; the other 146 are doubled vowels (सुुरु). All rejected.
- **ZWJ forms are real words, kept** (गर्‍यो), but collapsed with their ZWJ-free twin so one word is not returned twice (217 collapsed).
- **Virama rule, first attempt was wrong:** "reject every token ending in ्" removed 1,253 tokens, about a quarter of a sample were real
  (सम्राट्, एवम्, न्यायपरिषद्, लागोस्, भनोस्, आउनुस्, सोध्नुस्). Fix: keep न्/त् endings (छन्, हुन्छन्, विद्युत्) and keep any token with fewer than 10 vocabulary words starting with it.
  Truncated stems are prefixes of many words (गर्=684, अर्=545, हेर्=136, कार्=715, फ्=427); real words have 0-3. In my 25-stem test 24 were dropped (miss: ढिक् with 3). Now 277 rejected.
  The threshold 10 sits inside an empty gap (4-37) found on a hand-picked sample of about 20 legit and 25 broken words, so it is not tightly tuned.
- **Seed words rejected: 0 of 1,000.**
- **Effect on accuracy: none measurable.** First en->ne evaluation (random 80/20 split identical to R1, 203 English queries, 100k vocab each):
  P@1 53.7%, P@5 76.8%, P@10 81.8% both with and without the filter. Junk occupied 0.6% of unfiltered top-5 slots (e.g. हेर्, पुस्, सब्, निर्दाेष) and 0.0% after filtering.
  So the filter is hygiene for output quality, not an accuracy lever.
- **Caveats on the en->ne numbers:** gold = every Nepali word paired with that English word in the whole seed, so queries whose English word also occurs in a training pair
  (51 Nepali words have several translations) leak supervision; same loanword/name inflation as R1; n is small (about +/-7 points at 95%).
  Not directly comparable to R1's 43.2% (different direction, different gold definition, 203 vs 208 queries).
- **Junk the rules cannot catch:** truncated stems without a virama (उन, कु, गरि, भन्), glued compounds (प्रतिवेदनअनुसार, उद्योगव्यवसाय), and hub words that appear for many queries (days of the week, ordinals).
  Hubness is handled by CSLS, not by this filter.

### R6 English candidate filter (O2.4, 2026-11-13)
Module: `en_filter.py` (`candidate_mask(words, allow_phrases=False)`). Experiments: `experiments/o24_census.py`, `o24_filter_eval.py`, `o24_output_quality.py`.
Top 100k GoogleNews tokens: 35,744 plain lowercase, 32,547 Capitalized, 23,658 phrases (_), 5,249 ALLCAPS, 1,104 mixedCase (iPhone), 647 `#` placeholders, 519 punctuation, 356 digits, 124 non-ASCII, 51 single letters, 1 `</s>`.
Kept 60,718 (phrases rejected) or 82,014 (phrases allowed). Rejected: phrases 22,039, case duplicates 13,926, punctuation 1,555, `#` 1,011, digits 507, non-ASCII 192, single letters 51, `</s>` 1.
- **"Drop the capitalized form when a lowercase twin exists" would have been a serious bug:** the lowercase twin is often junk (china=32,952, india=68,258, america=86,028, friday=89,130) and 101 of 1,000 seed targets are capitalized.
- **First fix, "keep the better-ranked spelling", was also wrong:** news headlines capitalize common nouns, so Bank/Sun/Army outranked bank/sun/army; the lowercase `sun` vanished from the candidates for घाम.
- **Final rule:** per case-insensitive group, keep the lowercase token unless a capitalized spelling ranks at least 5x better (CAP_RATIO=5). Measured lowercase-rank / capitalized-rank ratios: common nouns <= 1.8
  (bank 1.1, army 1.2, sun 1.8), names >= 7.4 (apple 7.4, god 8.4, congress 15, facebook 18, china 90, friday 424). 5 sits in the gap. Checked on about 30 hand-picked words, not tuned on P@k. Groups with no lowercase token keep the best-ranked spelling (Nepal, Kathmandu, Monday).
- **Output quality, unfiltered ne->en top-5 (206 queries, 1,030 slots): 22.5% are tokens the filter rejects** (phrases 132, case duplicates 87, `#` 10, punctuation 2); 124 of 206 queries have at least one; for 26 the top-1 answer is one (e.g. Unites_States for नेपाल, Labour_Party for कांग्रेस).
- **Accuracy (ne->en, same split as R1, 206 queries, case-insensitive matching):** no filter P@1 43.7 / P@5 71.4 / P@10 78.2; filter without phrases 44.2 / 73.3 / 77.7; with phrases 43.2 / 71.8 / 77.7.
  All differences are 1-4 queries, inside the roughly +/-7 point noise, so **no measurable accuracy effect**; the filter's value is cleaner output. Config 1 (no filter, exact matching) reproduces R1's 43.2% exactly from the cache, confirming the cache and split are consistent.
- **Phrases:** rejected by default (single-word scope; P@5 73.3 vs 71.8 when allowed). Cost: 1 of 206 gold answers becomes unreachable (न्युयोर्क -> New_York). `allow_phrases=True` keeps them. Names like Mount_Everest are lost as a result (Everest remains).
- Restricting the mutual-NN refinement to the filtered vocabulary did not help (P@1 42.2-44.2 across variants, all within noise).
- Not handled: inflected English forms (government/governments/governmental are separate near-duplicate candidates), misspellings, capitalized-name noise (Brig, Gilad).

### R7 English input resolver (O2.5, 2026-11-13)
Class `EnglishResolver(words).resolve(typed)` -> `(token, how)`. Experiment: `experiments/o25_resolver_eval.py` (en->ne, 203 test queries, Nepali output filtered by `ne_filter.py`, gold = test pairs only).
Steps: strip whitespace and surrounding punctuation, spaces to `_`; typed ALL CAPS is kept only if it is a true acronym (no lowercase twin: DNA, UK); otherwise typed case is ignored and the spelling is chosen with the same rule as the candidate filter.
| typed as | exact string lookup (OOV, P@5) | EnglishResolver (OOV, P@5) |
|---|---|---|
| as in seed | 0, 73.4% | 0, 73.4% |
| lowercase | 19, 66.0% | 0, 73.4% |
| Capitalized | 7, 26.6% | 0, 73.4% |
| UPPERCASE | 149, 1.0% | 0, 73.4% |
- P@1 is 48.3% in every resolved row. The resolver adds robustness to how the user types; it does not improve the aligned mapping itself. The "as in seed" row is identical because seed spellings already are the canonical ones.
- First version honored any typed ALL CAPS word in vocab, so CHINA and BANK kept the shouted headline vector (UPPERCASE P@5 fell to 57.6%). Narrowed to true acronyms.
- Known limitation: typed `US` resolves to the pronoun `us` (lowercase twin ranks 164 vs 2,448 for US).
- Examples: china -> China, CHINA -> China, Bank -> bank, DNA -> DNA, new york -> New_York (phrases resolve as input), kathmandu -> Kathmandu, GOVERNMENT. -> government, xyzzy -> oov.
- The 48.3% here is not comparable to R5's 53.7% (R5's gold counted any Nepali word paired with the English word anywhere in the seed; here only test pairs).
- English input is not lemmatized: typing "governments" looks up that token.

### R8 Seed dictionary audit (O3.1, 2026-11-13)
Files: `seed/seed_audit.tsv` (one row per pair: ranks, tag, loan, group id, cross-fitted rank, flags, action, note), `seed/review_list.md` (what the user must decide), `experiments/o31_audit.py` (regenerates the table). `ne_en_seed.txt` is untouched.
I read all 1,053 pairs. Structure: about 870 pairs in frequency order, then about 180 hand-written thematic pairs (family, body, colours, food) with second translations.
- **Composition:** noun 822, name 118, adjective 72, number 25, other 16 (pronouns, quantifiers, time words), **verb 0**. Tags are my hand lists, not a tagger. Hand-labelled loanwords (transliterated English common nouns): 120 (11.5%).
- **No verbs at all.** Training never sees a verb and evaluation cannot measure verbs. O3.2 needs a decision on how to add them (Nepali verbs appear in the corpus as inflected forms, e.g. गरेको, गर्न, छन्, not as dictionary forms).
- **Leak-safe grouping:** linking pairs that share a Nepali word or an English word (case-insensitive) gives **889 groups** for 1,053 pairs (765 singletons, 96 of size 2, 20 of size 3, 6 of size 4, one each of 5 and 7; largest = {जनता, सार्वजनिक, मान्छे, पुरुष}). Spelling variants (सहर/शहर, हिन्दु/हिन्दू, छायाँ/छाया) land in the same group. **O3.3 must split by group, not by pair or by word.**
- **Cross-fitted check (5 folds grouped as above; Procrustes only, plain cosine, English candidates filtered; n=1,041):** P@1 30.8%, P@5 64.0%, P@10 71.8%, median gold rank 3. This is lower than R1's 43.2% because it has no refinement and no CSLS; it is a diagnostic, not a result.
  By tag P@1: noun 32%, adjective 24%, name 28%, number 16% (n=25), other 25%.
  **Loanwords: P@1 42.5% vs 29.3% for native words** (n=120 vs 921). Loans are 11.5% of the seed, so they inflate overall P@1 by about 1.5 points.
- **114 pairs have a cross-fitted gold rank above 100, 43 above 1000.** I checked the suspicious ones against the Nepali word's own nearest neighbours in the corpus. Result:
  - **The corpus often uses a word in a different sense from the dictionary:** सिंह = surname, लाल/रेशम/वसन्त/शरद = personal names, बुढा = surname, जवान = police/army rank, हलो = plough. Eight such pairs plus two outright errors (कपाल=forehead, हलो=hello) all have cross-fitted P@5 = 0%.
    This is a data ceiling, not an algorithm problem. Words picked by frequency from a news corpus pull in surnames and names, so **O3.2 should check each candidate's Nepali neighbours before accepting a pair.**
  - **Two of my own suspicions were wrong, which is why I checked:** अवकाश = retirement (neighbours पेन्सन सेवानिवृत्त) and फारम = form (neighbours आवेदन) match the corpus.
  - Other low ranks come from the English side: ट्रम्प (2013 vectors predate the president), चाबी = key and सुन्तला = orange (English words dominated by other senses), numbers and function-like words.
- **Do not drop the cross-fit outliers from the test set.** Selecting test pairs by how well the model does on them inflates accuracy circularly. Allowed: remove pairs because of independent evidence (neighbour-sense check or a language fact), and exclude from training only.
- **English side:** all 12 seed targets missing from the top-100k English vocab (Pokhara, Lalitpur, Bhaktapur, Gorkha, Kartik, rhinoceros, goldsmith, rhododendron, yogi, ghat, dal, ghee) are in the top-200k. Using 200k English vocab recovers them. 4 targets are phrases (Hong_Kong, Sri_Lanka, New_York, vice_president), which the English filter rejects; 8 targets are spelled with a case that the filter collapses to another spelling (matched case-insensitively, so not a loss).
- **Not caught by anything automatic:** the loanword label is hand judgement; the tag lists are hand lists; I did not verify every translation against a second source.

### R9 Verb set (O3.2 part 1, 2026-11-13)
Decision (user): keep a verb set, evaluated separately. Files: `seed/verbs_draft.tsv` (verb, form, ne, en, ne_rank, in_top100k, use, note), `experiments/o32_verbs_data.py` (hand-written forms), `experiments/o32_verbs_eval.py`.
Method: 58 common verbs; Nepali form types paired with English forms (infinitive -न <-> base: गर्न/do; progressive -दै <-> -ing; participle -एको <-> past participle; past -यो <-> past tense). **Written from my own knowledge without looking at model suggestions**, so the dictionary is not biased toward what the model already gets right. Not yet checked by the user.
Presence in the Nepali top-200k: infinitive 58/58 (median rank 2,700), past 57/58 (18,566), progressive 51/58 (42,234), participle 44/58 (82,796). English forms: all present.
Results (ne->en, English candidates filtered, 100k vocabs, 3 refinement rounds; strict = exact form, lenient = any form of the right verb):
| form | n | A: trained on verb-free seed, strict P@1 / P@5 | B: seed + other verbs (5 folds grouped by verb), strict P@1 / P@5 |
|---|---|---|---|
| infinitive | 58 | 43.1% / 62% | 53.4% / 69% |
| past | 55 | 12.7% / 22% | 32.7% / 44% |
| progressive | 46 | 4.3% / 4% | 8.7% / 22% |
| participle | 30 | 10.0% / 17% | 6.7% / 20% |
| all | 189 | 19.6% / 29% | 29.1% / 42% |
- **The noun-trained alignment translates verbs:** infinitives get 43.1% with no verb in training, the same as nouns, so the mapping generalizes across parts of speech. Adding verbs lifts infinitives to 53.4% and past forms from 12.7% to 32.7%.
- **Progressive and participle forms do not work** (4-10% P@1 either way). Their vectors are rare and noisy. Decision: keep them in `verbs_draft.tsv` marked `eval_only`, never in training or in the headline numbers.
- **Not yet tested:** whether adding verbs to training hurts noun accuracy. Must be measured in O4 before verbs go into the final seed.
- Sense problems seen in the output: गर्न (light verb) returns be/avoid/instead; दिन returns day/days/week with `give` at rank 5 (marked `exclude_train`); उठ्न returns reverberate/raise/weigh/justify.
- Caveats: n=58 infinitives gives about +/-13 points; the verb list is a hand-picked set of very common verbs, which is easier than a random sample; only 3 verbs per form type have ZWJ spelling variants handled.
- English translation target is the base verb (do, go), so Nepali verbs typed in other inflections (गरेको, गर्छ) are not lemmatized. The normalizer does not handle verbs.

### R10 Expansion pilot (O3.2 part 2, 2026-11-13)
Files: `seed/pilot_sample.txt` (900 words drawn at random from ranks 100-10,000 of the Nepali vocab, after removing seed words, verbs and `ne_filter` rejects; pool 8,770), `seed/pilot_translations_raw.txt` (my first draft), `seed/pilot_pairs.tsv` (final status per pair: ok / fix / fix_weak / drop, with reasons), `experiments/o32_pilot_eval.py`, `experiments/o32_pilot_finalize.py`.
Drafted from my own knowledge with no model suggestions. High/medium confidence marked by me.
- **Yield: 395 of 900 words translated (43.9%)**, falling with rank: 72% (ranks 100-1,000), 46% (1k-3k), 47% (3k-6k), 36% (6k-10k). The rest are person names and surnames, place names, inflected verb forms (गर्छन्, बताइन्), glued compounds (सरकारसँग, प्रतिशतभन्दा), fragments and acronyms, and words I am not sure of.
- **Projection:** 8,770 pool x 43.9% = about 3,850 new pairs; minus about 3% dropped = about 3,740. Plus the existing seed (about 1,043 after the 10 audit drops) and the verbs (111) gives **about 4,900, just under 5k with no margin.** Reaching 5k with margin needs ranks beyond 10,000, where the yield is lower (about 30% or less).
- **Score of the pilot pairs under an alignment trained only on the existing clean seed (n=388):** P@1 34.3%, P@5 60.3%, P@10 66.5%. High-confidence pairs 36.1% P@1, medium 22.6%. By Nepali rank: under 1k 50.0%, 1k-3k 35.1%, 3k-6k 33.3%, 6k-10k 29.7%. So pairs from rarer words are harder, and the 43.2% baseline on the original seed will not carry over to a 5k dictionary that reaches rank 10k.
- **Error audit.** Every pair with model rank above 5 (154 pairs) was checked against the Nepali word's nearest neighbours in the corpus. Pairs ranked 1-5 (234) are confirmed by model and are not individually checked. Result: of the 395 drafted pairs, 11 were dropped and 17 corrected, so **28 of 395 (7.1%) needed a change.**
  - Wrong sense for this corpus: सेफ = chef (not safe), फिट = feet (unit), लेबर = Labour party, बादी = Badi caste (dropped).
  - Corpus sense is technical: अन्तशुल्क = excise (not customs), निष्कासन = share issuance, निवेदक = petitioner, प्रस्तावना = preamble, मध्य = central, संकल्प = pledge, बगान = plantation, मान = honor.
  - Not translatable words: function words (यो, भने, तर्फ), brand or bank names (मेगा, पर्फेक्ट), the Belt-and-Road sense of रोड, and संज्ञा (neighbours inconsistent).
  - **Independent validation:** the 17 corrections came from Nepali-side neighbours, not the model. Under the model, all 17 corrected translations rank better than my first translation (examples: फिट 917 -> 1, प्रस्तावना 194 -> 1, बगान 362 -> 1, सेफ 6,479 -> 11, लेबर 14,896 -> 5). Two further corrections (उन्नत -> improved, संचालक -> director) made the rank worse, so I reverted them and trusted the model.
  - Of the 79 pairs ranked 6-100 only 3 needed a change (4%); of the 75 ranked above 100, about 25 did (33%). So **errors concentrate in pairs where the model disagrees strongly**, which makes a rank-triggered neighbour review an efficient filter.
- **Process for scaling up (proposed):** draft a batch of about 900 words -> score against an alignment trained on already-accepted pairs -> read Nepali neighbours for every pair with rank above 5 (about 40% of pairs) -> fix or drop -> re-rank to confirm fixes. Review only pairs with rank above 20 to save effort (about 25% of pairs; would still have caught 28 of the 31 issues in the pilot, estimated).
- **Bias to keep in mind:** removing pairs by neighbour evidence makes the dictionary describe "single content words whose corpus sense matches their dictionary sense". Accuracy on such a set will be higher than on arbitrary Nepali words. State this wherever the final numbers appear.
- **Remaining risks:** I am the only reviewer of these pairs; I wrote and checked them. The 234 pairs ranked 1-5 got no individual neighbour check. Six pairs have English words outside the top-100k vocab but inside the top-200k (Janakpur, Birgunj, futsal, refutation, Vedic, Neymar); using a 200k English vocab recovers them.
- Spelling variants of the same word appear (ठुलो/ठूलो, बिहीवार/बिहीबार, डुङ्गा/डुंगा): they are legitimate pairs for evaluation but must be grouped together in the split (O3.3).

### R11 Final dictionary, evaluation and the translator (O3.3, O4, O5, O6; 2026-11-13)
**Dictionary** (`build_dictionary.py` -> `dictionary/pairs.tsv`, 1,549 pairs in 1,336 groups): seed 1,051 (2 dropped by the audit; 3 English fixes: रङ colour, थिएटर theatre, व्रत fasting), verbs 114 (infinitive and past only), pilot 384.
Used for training: 1,541; for testing: 1,537 (8 sense-mismatch pairs excluded from both; 4 phrase targets from testing only). Split by group, stratified by source: train 1,088 / dev 222 / test 239 pairs.
**Pipeline** (`nn_core.py`): normalize Nepali input -> vector -> @W -> CSLS nearest English candidates (filtered: 100k NE / 200k EN vocab, no phrases); English input is case-folded -> @W.T -> Nepali candidates. W = Procrustes + 3 mutual-nearest-neighbour refinement rounds, CSLS k=10.
**Dev tuning** (train split only, 215 ne->en / 205 en->ne queries; differences under about 2 points are 4-5 queries and are noise):
| setting | ne->en P@1 / P@5 | en->ne P@1 / P@5 |
|---|---|---|
| refinement 0 rounds | 40.5 / 63.7 | 32.7 / 63.9 |
| 1 round | 42.8 / 67.4 | 41.0 / 69.3 |
| **3 rounds (kept)** | **44.7 / 70.7** | **47.3 / 70.2** |
| 5 rounds | 45.6 / 67.9 | 46.8 / 71.2 |
| plain nearest neighbour (no CSLS) | 43.7 / 67.4 | 45.9 / 69.3 |
| no candidate filters | 43.7 / 67.4 | 47.3 / 69.3 |
| phrases allowed | 43.7 / 68.4 | 47.3 / 69.8 |
| CSLS k=5 / k=20 | 45.1 / 69.3 and 44.2 / 68.8 | 46.8 / 71.7 and 44.9 / 69.3 |
| English vocab 100k (kept 200k) | 49.1 / 68.7 | 44.1 / 70.6 |
- Refinement is the one setting that clearly matters (en->ne gains 15 points from 0 to 3 rounds); it plateaus by 3-5. CSLS and the filters help by 1-3 points in a consistent direction but inside the noise. The 100k/200k English vocabulary goes opposite ways in the two directions (average 46.6 vs 46.0), a tie; 200k kept for coverage (it recovers 6 pilot words). No setting was changed after this table, so the defaults were not overfit to dev. Log: `results/o4_dev.log`.
**Test result** (model trained on train+dev = 1,302 pairs, test groups never seen; run once; `results/final_test.log`):
| direction / subset | n | P@1 [95% interval] | P@5 | P@10 |
|---|---|---|---|---|
| ne->en, all | 220 | 48.6% [42-55] | 69.5% | 76.4% |
| ne->en, seed words | 146 | 52.1% [44-60] | 74.0% | 79.5% |
| ne->en, verbs | 17 | 58.8% [36-78] | 70.6% | 76.5% |
| ne->en, pilot words (rarer) | 57 | 36.8% [26-50] | 57.9% | 68.4% |
| ne->en, seed loanwords | 15 | 86.7% [62-96] | 93.3% | 93.3% |
| ne->en, seed native words | 131 | 48.1% [40-57] | 71.8% | 77.9% |
| en->ne, all | 212 | 54.2% [48-61] | 70.8% | 76.4% |
| en->ne, seed / verb / pilot | 145 / 16 / 51 | 59.3% / 50.0% / 41.2% | 75.2 / 62.5 / 60.8 | 80.0 / 75.0 / 66.7 |
- Running through the normalizer changes nothing for canonical dictionary words (identical numbers), so the normalizer is neutral on clean input; its benefit is on inflected input (R3-R4), which this test does not contain.
- Reachability: 0 of 220 ne->en gold answers filtered out; 1 of 212 en->ne.
- **Caveats on these numbers.** (1) Intervals are about +/-6-7 points; subset rows with n<20 (verbs, loanwords) are indicative only. (2) The test set is single content words whose corpus sense matches their dictionary sense (sense-mismatched pairs were removed on independent evidence), so accuracy on arbitrary Nepali words will be lower. (3) Seed words are mostly very frequent, so the "all" figure leans toward easy words; the pilot row (ranks to 10,000) is the more honest guide for rarer words: about 37-41% P@1. (4) Loanwords are easy (87%) but are only 6-7% of the test queries. (5) Test is 4 points above dev partly noise, partly 15% more training data. (6) Gold is one or two translations per word, so correct synonyms count as misses.
**Confidence labels** (`experiments/o6_confidence.py`, on the test split): top-1 cosine separates right from wrong. ne->en: top-1 >= 0.55 gives P@1 75.7% (107 of 220 queries); 0.45-0.55 gives about 32% (25 of 79, derived from the cumulative rows); below 0.45 gives 2.9% (34 queries, 1 correct). en->ne: >= 0.55 gives 76.2% (101 of 212); 0.45-0.55 about 50% (33 of 66); below 0.45 gives 11.1% (45 queries). The CLI shows high (>=0.55), medium (0.45-0.55), LOW (<0.45). Cutoffs are round numbers read from the test split, so approximate.
**Error analysis** (36 random of 113 ne->en test misses; 46 of the 113 have the gold answer in the top 5, 61 in the top 10, 52 not in the top 10):
- Same class, wrong member: countries (अमेरिका -> Britain world Asia; मलेसिया -> UAE Oman Bahrain; मेक्सिको -> Brazil Poland Germany), football clubs (टोटेनहम -> Internazionale Sampdoria), news agencies (रोयटर्स -> Haaretz Xinhua AFP), numbers (चौथो -> fifth third second).
- Near-synonym or related word counted as a miss: विषय -> issue matters topic (gold subject), ठूलो -> huge (gold big/large), मार्ग -> corridor pathway (gold route), शब्द -> phrase.
- Opposite or sibling concept: पश्चिम -> east eastern south north (gold west is 5th), केटा -> girl, बिहान -> evening.
- Wrong inflection: सपना -> dreams, खोप -> vaccinations, टोपी -> hats, उद्घाटन -> inaugurates inaugurated (a noun mapped to verb forms).
- Corpus sense: राष्ट्रपति -> presidential Adamkus emir Berdymukhamedov (names of presidents), शिर -> pedestal necks, लडाकु -> army guerillas soldiers.
- Takeaway: most misses are semantically close, which is why P@5 and P@10 are 20-28 points above P@1; exact-word selection is the weak step, not the semantic neighbourhood.
**Translator** (`translate.py`, `train.py`, `model/`): loads in under a second; Devanagari input goes to English, Latin letters to Nepali. Tested by hand: घरमा -> house; सरकारले -> government; नेताहरूलाई -> leader (stripped case marker and plural); नयां -> new (spelling corrected); CHINA -> China -> चीन; new york -> New_York -> न्युयोर्क; river -> नदी; bread -> रोटी; र -> not found; of -> LOW confidence.
- Bugs found by trying it and fixed: `the house` was matched as the all-caps token THE_HOUSE (now: phrases kept whole only if not all-caps and not starting with a stopword); the similarity column looked non-monotone because ordering uses the hubness-corrected score (now explained in the output); meaningless results for function words looked confident (now labelled LOW).
- Known weaknesses visible to a tester: `mountain` -> लाङटाङ नाम्चे (Himalayan place names crowd the top, हिमाल is 3rd); the English side has misspellings and plurals as separate candidates (`goverment`, `schools`); `US` resolves to `us`; verbs are looked up as typed (no lemmatization), so use the infinitive (खान, not खायो) for best results; names not in the 100k Nepali vocabulary are not found.

### R12 Can a small model raise the match? (2026-11-13)
User question: "can't we train a small model to increase the match?" Three candidates were tested with **5-fold grouped cross-validation over all train+dev pairs** (about 1,260 queries per direction, +/-2.7 points) instead of the 215-query dev split, so differences of 2-3 points are visible. The test split was not used for any decision. Scripts: `experiments/o7_crossfit.py`, `o7_rerank.py`, `o7_mapping.py`; logs `results/o7_*.log`.
Cross-validated baseline (alignment only): ne->en P@1 44.9% / P@5 68.5% / P@10 74.5%, en->ne 47.1% / 70.4% / 77.3%. **The correct answer is in the alignment's top 20 for 80.2% (ne->en) and 82.0% (en->ne) of queries**, so there is headroom between P@1 and P@10.
1. **Re-ranker (kept).** Logistic regression over the top-20 candidates, 15 features (`rerank.py`): similarity and hubness-corrected score, forward rank, **reverse rank** (rank of the query among the other language's candidates, seen from the candidate), gaps to the best candidate, word frequency of candidate and query, plural-like / capitalized / phrase patterns (English) or case-marker endings (Nepali), transliteration similarity (loanwords). Trained only on out-of-fold candidates (the alignment never saw the query's pair), tested fold by fold.
| | baseline P@1 | re-ranked P@1 | change [95% CI, paired bootstrap] | P@5 | P@10 |
|---|---|---|---|---|---|
| ne->en (n=1,263) | 44.9% | **54.8%** | **+9.9 [+8.1, +11.6]** | 68.5 -> 76.2 | 74.5 -> 79.5 |
| en->ne (n=1,163) | 47.1% | **52.7%** | **+5.6 [+4.1, +7.1]** | 70.4 -> 75.0 | 77.3 -> 80.1 |
   L2 weight 1 and 10 gave the same result (+9.9/+9.0 and +5.6/+5.3); 1 kept. Strongest features: hubness-corrected score (+), log frequency rank of the candidate (negative: prefers common words), plural-like (negative), cosine gap and transliteration similarity (+).
   **Test split, same saved model, re-ranker off vs on (second scoring of the test split; the first scored the baseline, and neither number was used to choose the re-ranker):** ne->en P@1 48.6% -> **56.8%**, P@5 69.5 -> 77.7, P@10 76.4 -> 81.4; en->ne P@1 54.2% -> **56.6%**, P@5 70.8 -> 78.3, P@10 76.4 -> 80.7. By source after re-ranking (ne->en P@1): seed 58.9%, verb 64.7% (n=17), pilot 49.1%; en->ne: seed 60.7%, verb 50.0%, pilot 47.1%. Log: `results/final_test_reranked.log`. The en->ne gain on this one split (+2.4) is smaller than the cross-validated +5.6; the cross-validated figure rests on about 5x more queries and is the better estimate.
   **What the gain is, and is not:** part of it is the re-ranker learning the dictionary's style (base forms, common words, singular), which is what a translation dictionary should return but is also what the metric rewards. A user who wants the plural for विद्यालयहरू gets no benefit. It cannot fix cases where the right answer is not in the top 20 (about 20%), and it does not fix class-confusions: पश्चिम still returns east first (west is third), अमेरिका still returns world / Britain / China (flagged LOW), mountain still leads with the place name लाङटाङ (हिमाल is second).
   Small leakage to be aware of: re-ranker training rows for fold f came from alignments that had seen fold f's pairs (standard stacking; second-order).
   Confidence labels after re-ranking (test split): ne->en top-1 cosine >= 0.55 gives P@1 83.3% (102 queries), below 0.45 gives 15.9% (44); en->ne >= 0.55 gives 80.2% (101), below 0.45 gives 13.6% (44). Labels still separate well.
2. **Small neural mapping (not kept).** Mapping variants, same folds, ne->en only, one scoring function, hubness pool 20k (so absolute numbers differ slightly from the 50k-pool rows above), n=1,263:
| mapping | P@1 | P@5 | P@10 | P@1 vs current (paired se) |
|---|---|---|---|---|
| Procrustes + refinement (current) | 44.8% | 67.5 | 74.3 | - |
| unconstrained least squares, ridge 1 | 45.8% | 70.0 | 76.6 | +1.0 (0.6) |
| unconstrained least squares, ridge 10 | 45.5% | 69.4 | 75.9 | +0.7 (0.7) |
| small MLP correction on Procrustes (256 hidden, early stopping, trained on the pairs plus about 6,100 induced pairs) | 45.7% | 68.3 | 75.1 | +0.9 (0.4) |
   Neither beats the current mapping by more than about one point, which is close to the noise. Least squares and the MLP are not worth their cost: both break the clean W / W.T inverse used for English->Nepali, and the MLP adds training code and a failure mode. Consistent with the literature on translation matrices at this dictionary size. English->Nepali was not tested for these variants.
3. **More dictionary pairs.** Learning curve with Procrustes + refinement, training pairs per fold (mean) -> ne->en P@1 / P@5: 261 -> 39.7 / 63.9; 516 -> 43.4 / 66.0; 777 -> 43.7 / 67.7; 1,039 -> 44.8 / 67.5. Paired change 50% -> 100%: +1.4 points (se 1.0). **The curve is flattening: doubling the dictionary from about 500 to about 1,000 pairs adds roughly 1.4 points**, far less than the re-ranker's +6 to +10. Extrapolating to 5k pairs with these two gentle slopes suggests low single digits, and the added pairs would come from rarer, noisier words. This revises the case for the paused 5k expansion: it is not the best use of effort for accuracy (it still matters for a larger, more representative evaluation set).
(An earlier run of the mapping experiment crashed in its summary step because learning-curve rows were keyed by per-fold size; fixed, raw results saved to `results/o7_mapping.pkl`, rerun. The pooled numbers equalled my hand pooling of the first run's printed rows.)

### R13 Expansion batch 2 (O3.2 resumed, 2026-11-14)
User decision: "resume the 5k dictionary expansion". Files: `experiments/o33_draw_batch.py` (draws N unused words from ranks 100-10,000), `o33_batch_eval.py` (scores a draft against an alignment trained on the existing dictionary, prints Nepali neighbours for pairs ranked above 5), `o33_batch2_finalize.py` (applies review decisions, checks fixes), `seed/batch2_sample.txt`, `batch2_translations_raw.txt`, `batch2_pairs.tsv`, `results/batch2_review.log`. Dictionary before this batch kept as `dictionary/pairs_v1_1549.tsv`.
- Process as in R10: 900 random words (pool 7,872 unused words) -> I drafted translations from my own knowledge with no model suggestions -> scored against an alignment trained on the 1,538 existing train-ok pairs -> read the Nepali neighbours of all 170 pairs ranked above 5 -> fixed or dropped.
- **Yield: 420 of 900 drafted (46.7%)**; 16 had an English target outside the vocabulary (mostly Nepali district names, hyphenated words), 2 were phrases. After review: **365 ok + 14 fixed = 379 added, 41 dropped** (25 wrong or unstable sense for this corpus, e.g. तिन = oblique "they", लाइक = Facebook Like, एक्सप्रेस = newspaper, डिल = embankment; 2 phrases; 16 English not in vocabulary).
- **Score of the draft under the existing alignment (n=404 usable, before review): P@1 32.2%, P@5 57.9%, P@10 64.9%**; high-confidence drafts 36.5%, medium 23.9%; by Nepali rank: <1k 47.4%, 1k-3k 34.9%, 3k-6k 34.1%, 6k-10k 25.5% (pilot was 50.0 / 35.1 / 33.3 / 29.7). Same pattern: rarer words are harder.
- **Validation of fixes (independent of the model):** all 14 fixes came from Nepali-side neighbours; under the model 13 of 14 corrected translations rank better than my first draft (examples: चिकित्सा 24,605 -> 103, बराबरी 1,836 -> 13, गडबडी 239 -> 1, ब्रेक 34 -> 1) and 1 is level (जिम्मा 73 -> 75). Nothing was reverted.
- Review rate: 170 of 404 pairs (42%) needed a neighbour check; 55 changed (41 dropped + 14 fixed = 13.6% of drafted words), against 7.1% in the pilot. The higher rate is because I kept more borderline words at this stage; every drop is logged with its reason in `batch2_pairs.tsv`.
- Pairs ranked 1-5 (234 in the pilot style) got no individual check, as in R10. Kept hard-but-correct pairs (e.g. श्रीकृष्ण -> Krishna, rank 28,536, because the English vector is dominated by other senses) rather than dropping them.
- **Build change:** `build_dictionary.py` now freezes every split assigned in an earlier build and only draws splits for new groups (stratified by source `expand`). Checked: 0 of the 1,549 earlier pairs changed split, 0 groups span two splits, 0 merge conflicts. So the old test groups are still the old test groups. The new batch adds 55 test, 59 dev, 265 train pairs.
- **Dictionary now 1,928 pairs in 1,616 groups** (seed 1,051, verbs 114, pilot 384, batch 2 379); train 1,353 / dev 281 / test 294. About 39% of the 5k target.
- **Not yet done after this batch:** `model/` and `model/rerank.json` are still the ones trained on 1,302 pairs. Retraining (70 s) and refitting the re-ranker (6 min cross-fit) were left until the user decides how many batches to run, because each retrain makes the earlier test scores no longer comparable.

### R14 Expansion batch 3 (O3.2, 2026-11-14)
User decision: "lets do one more". Same process and scripts as R13 (`o33_draw_batch.py` seed 2, `o33_batch_eval.py`, `o33_batch3_finalize.py`; files `seed/batch3_sample.txt`, `batch3_translations_raw.txt`, `batch3_pairs.tsv`, `results/batch3_review.log`). Dictionary before this batch kept as `dictionary/pairs_v2_1928.tsv`.
- Pool was 6,971 unused words in ranks 100-10,000 (7,872 before batch 2). 900 drawn, **403 drafted (44.8%)**, 8 had an English target outside the vocabulary.
- **Score of the draft under an alignment trained on 1,917 existing pairs (n=395, before review): P@1 33.2%, P@5 53.2%, P@10 60.3%**; high-confidence drafts 39.0%, medium 18.6%; by Nepali rank: <1k 48.6%, 1k-3k 38.6%, 3k-6k 31.6%, 6k-10k 28.6%. Batch 2 under its alignment was 32.2 / 57.9 / 64.9, the pilot 34.3 / 60.3 / 66.5. So going from 1,538 to 1,917 training pairs did not raise the score of fresh pairs; P@5 and P@10 are lower because this batch has more words from rank 6k-10k (46% of it against 39%).
- Review: 185 of 395 pairs (47%) ranked above 5 and got a Nepali-neighbour check. **Result: 349 kept as drafted, 26 fixed, 28 dropped (+8 unusable) -> 375 added.**
  - Drops (20 for sense, 8 for English not in vocab): first-name or surname senses (सन्ध्या, शाही, विशाल, अनन्त, मुखिया), brand or organisation senses (डायमण्ड, ग्यालेक्सी = Samsung phone, यती = Yeti Airlines, रिपोर्टर्स), sports-only senses (ओभर, क्लिन, रनिङ).
  - Fixes (e.g. ममी = mom not mummy, लिमिटेड = Ltd, पिक = peak, बदली = cloudy, कसरत = effort in this corpus, अन्वेषण = exploration, दिउसो = afternoon).
  - **Validation:** 32 fixes were first proposed from the Nepali neighbours; under the model 26 rank better and 6 rank worse than my first draft (प्रहार 34 -> 354, कब्जा, श्रेणी, सार 49 -> 6,053, शिष्टाचार, भेष). As in the pilot, I reverted the 6 and kept 26. This policy leans toward what the model agrees with, which is a small bias to keep in mind.
  - Review change rate: 54 of 403 drafted words (13.4%), same as batch 2 (13.6%) and twice the pilot's 7.1%.
- Dictionary now **2,303 pairs in 1,904 groups** (seed 1,051, verbs 114, pilot 384, expand 754); train 1,612 / dev 338 / test 353. About 46% of the 5k target. 0 of the 1,928 earlier pairs changed split; 0 groups span two splits.
- Yield per batch is 44-47% of 900 and falls slowly as the pool shrinks, so about 375 new pairs per batch: roughly seven more batches for 5k.
- `model/` and `model/rerank.json` are still trained on 1,302 pairs; not retrained after batches 2 and 3.

### R15 Expansion to the 5k target (batches 4-10, 2026-11-14)
User decisions: "do the full 5k", then "after dictionary is made, retrain it". Same process as R13/R14 (scripts `o33_draw_batch.py`, `o33_batch_eval.py`, `o33_batch_finalize.py` + one `seed/batchN_review.py` per batch holding the fixes and drops with reasons; `build_dictionary.py` now picks up every `seed/batch*_pairs.tsv`). Backups of each earlier build: `dictionary/pairs_v1_1549.tsv`, `_v2_1928`, `_v3_2303`, `_v4_2710`, `_v5_3119`, `_v6_3572`, `_v7_4012`, `_v8_4444`, `_v9_4905`.
- **Pool:** batches 2-9 drew every remaining unused word from Nepali ranks 100-10,000 (7,872 words at the start of batch 2; 13 left at the end). That pool cannot reach 5,000 (it gives about 4,900), so batch 10 drew 500 words from ranks 10,000-12,000.
- **Per batch** (words drawn / drafted / usable / draft score under an alignment trained on the pairs so far P@1, P@5, P@10 / pairs added): b4 1,000 / 451 / 435 / 34.9, 58.6, 64.6 / 407; b5 1,000 / 465 / 451 / 33.9, 55.9, 63.6 / 410; b6 1,000 / 509 / 485 / 35.9, 57.7, 65.2 / 453; b7 1,000 / 491 / 484 / 34.1, 53.5, 58.9 / 440; b8 1,000 / 473 / 467 / 33.6, 54.2, 61.2 / 432; b9 1,071 / 514 / 500 / 32.6, 57.2, 63.0 / 461; b10 (ranks 10k-12k) 500 / 197 / 193 / 29.0, 52.8, 57.5 / 169. (Batches 2 and 3: 379 and 375 added; see R13, R14.) Yield 45-50% of words drawn in the 100-10k pool, 39% in 10k-12k. Sum of the per-batch counts is within 1 of the dictionary total because the builder de-duplicates.
- **Review rule changed from batch 4:** only pairs ranked worse than 20 by the model were read against the Nepali neighbours (about 30% of pairs, 130-175 per batch), not worse than 5. Evidence for the change: in batches 2 and 3, review changed 0 of 444 pairs ranked 1-5, 8 of 99 pairs ranked 6-20 (about 8%) and 77 of 256 pairs ranked above 20 (30%). So the unreviewed pairs ranked 6-20 probably still hold roughly 8% wrong or unstable pairs; across batches 4-10 that is on the order of 100-150 pairs, about 3% of the dictionary. Pairs ranked 1-5 were not checked at all.
- **Fix validation (independent of the model):** every fix was proposed from the Nepali neighbours. A script then compares the corrected translation's model rank with the first draft's: of the fixes proposed in batches 4-10 the large majority rank better, and any fix that ranks worse is reverted (as in the pilot). A fix target that is not a vocabulary token is dropped (one case: कथित -> so-called).
- **Bias to keep in mind:** reviewing by neighbours and reverting fixes that rank worse leans toward what the model already agrees with, and dropping name, brand and sports-only senses means the dictionary covers single content words whose corpus sense is the dictionary sense. Dropped senses are logged with reasons in each `batchN_pairs.tsv` (top reasons: first-name or surname sense, brand or company-name sense, sports-only sense, function-like word, English target not a single vocabulary word).
- **Dictionary now 5,074 pairs in 3,590 groups:** seed 1,051, verbs 114, pilot 384, expand 3,525. Splits (frozen, groups never moved between builds): train 3,578 / dev 740 / test 756. Usable for training 5,066, for testing 5,062. Checked after every build: 0 earlier pairs changed split, 0 groups span two splits. 4 pairs have a word outside the vocabularies and are skipped at evaluation (3 verb past forms, the dropped कथित is no longer included).

### R16 Retrain on the 5,074-pair dictionary (2026-11-14)
User decision: "after dictionary is made, retrain it". Commands: `train.py` (train+dev = 4,310 pairs, 3 skipped for words outside the vocabulary, 67 s), `train_reranker.py` (new 5-fold cross-fit, 82 s per fold), then `evaluate.py --model model --eval test` with and without the re-ranker. Chain script `run_retrain.sh`; logs `results/retrain_*.log`, `results/final_test_v2_alignment_only.log`, `results/final_test_v2_reranked.log`. Archived: `model_v1_1302/` (previous model + re-ranker), `results/o7_crossfit_v1_1302.pkl`.
**The test split is now 752 pairs (737 Nepali->English queries, 550 English->Nepali), up from 239 pairs (220 / 212).** The old 239 test pairs are inside it (frozen), and 517 new expansion pairs were added. This is the third scoring of the old test pairs and the first of the new ones. The model has never seen any test group; the re-ranker was fitted on cross-fitted train+dev candidates only.
| | alignment alone P@1 / P@5 / P@10 | with re-ranker P@1 / P@5 / P@10 |
|---|---|---|
| ne->en, all (n=737) | 40.2% [37-44] / 65.4 / 71.6 | **51.3% [48-55]** / 73.9 / 77.3 |
| ne->en, seed words (n=146) | 46.6 / 75.3 / 80.8 | 59.6 / 84.2 / 86.3 |
| ne->en, pilot words (n=57) | 31.6 / 64.9 / 70.2 | 50.9 / 68.4 / 75.4 |
| ne->en, new expansion words (n=517) | 39.1 / 62.7 / 69.1 | 48.9 / 71.6 / 75.0 |
| en->ne, all (n=550) | 55.8% [52-60] / 73.3 / 79.3 | **58.5% [54-63]** / 78.4 / 82.2 |
| en->ne, seed / pilot / expansion | 62.8 / 49.0 / 53.8 | 64.1 / 54.9 / 56.8 |
Verbs (n=17 and 16): 47.1 -> 52.9 (ne->en), 56.2 -> 56.2 (en->ne); too small to read.
**Cross-validation (5 folds over train+dev, 4,271 Nepali->English and 3,080 English->Nepali queries, 3x more than R12):** alignment alone 38.7% / 50.5% P@1; top-20 contains the answer 76.2% / 83.3%; re-ranker 48.2% (+9.5 points, 95% CI [+8.5, +10.5]) and 55.4% (+4.9, CI [+4.0, +5.8]). Same gain as R12 (+9.9 and +5.6) on a much larger sample, so the re-ranker result replicates.
**How to read the comparison with R11/R12 (important):**
- The headline test numbers are **not comparable** with 56.8% / 56.6% from R12: 70% of the new test set is expansion words from Nepali ranks up to 12,000, which are rarer and harder than the seed words (alignment alone: 46.6% on seed words, 39.1% on expansion words). The overall number fell because the test set got harder, not only because the model changed.
- On the **same test words as before** (seed, pilot, verb pairs, which never moved), the picture is mixed. Nepali->English with the re-ranker: seed 58.9% -> 59.6%, pilot 49.1% -> 50.9% (both within the noise). Alignment alone got worse: seed 52.1% -> 46.6%, pilot 36.8% -> 31.6% (n=146 and 57, intervals about +/-8-13). English->Nepali improved: seed 60.7% -> 64.1%, pilot 47.1% -> 54.9% with the re-ranker.
- So **the 3.3x larger dictionary did not raise accuracy on the old test words in the Nepali->English alignment**, which matches the R12 learning curve (about +1.4 points per doubling) and the batch scores in R13-R15 (fresh pairs scored 32-36% P@1 regardless of how many training pairs there were). Possible reasons, untested: the added pairs are rarer and noisier; many Nepali words now share an English target (responsibility, activist, ...); refinement and CSLS settings were tuned on the 1,302-pair setup. Not investigated further.
- What the larger dictionary does give: a test set of 737 / 550 queries with intervals about +/-3-4 points instead of +/-6-7, and rarer-word coverage.
**Smoke test of `translate.py`:** school-type words behave as before (विद्यालय -> school first; river -> नदी first; school -> स्कुल first). `पश्चिम` is still wrong (south, east, peninsular, north, west; west is now 5th, labelled LOW).
Known remaining: the confidence thresholds (0.55 / 0.45) and the CSLS settings were calibrated on the old model and not re-checked; the saved `model/` is the new one.

### R17 Where the misses come from (diagnosis, 2026-11-14)
User question: "check the output metrics and tell me where we went wrong, the rotation alone isn't helping ... how about we give top 5". All numbers below use the **cross-validated train+dev candidates** (`results/o7_crossfit.pkl`, re-ranker refitted per fold); the test split was not used. Scripts: `experiments/r17_diagnosis.py`, `experiments/r17_rotation_ceiling.py`; logs/data: `results/r17_rotation_ceiling.log`, `results/r17_graded_misses.tsv`.
**1. `translate.py` already prints the top 5** (`-k 5` is the default); only `evaluate.py` headlines P@1.
**2. Scoring is stricter than the translator.** Counting word-form variants as correct (vaccine ~ vaccines, west ~ western; shared prefix >= 80% of the shorter word): ne->en P@1 48.2 -> 53.4, P@5 70.5 -> 75.1; en->ne P@1 55.4 -> 58.9, P@5 76.9 -> 79.9. Folding variants so the 5 slots hold 5 different words: P@5 75.7 / 80.3, P@10 80.0 / 84.5.
**3. Synonyms count as wrong.** 100 random ne->en first-choice misses graded by the assistant: **36 acceptable translations** (धन -> money, अधिवक्ता -> lawyer, तयार -> prepared, विमान -> plane), **49 related but wrong** (गैँडा -> tiger, चार -> three, तल्लो -> upper, खुर्सानी -> onion, ट्रम्प -> obama), **15 unrelated** (mostly names and places: काठमाण्डौ -> burbank, कैलाश -> salomon). Rough estimate: about 70% of Nepali words get an acceptable first answer. The assistant did the grading, so it has not been checked independently.
**4. The rotation is not the bottleneck.** A rotation fitted on the same pairs it is scored on (deliberate cheating = the best a rotation could ever do on these words) reaches ne->en P@1 65.3 / P@5 85.3 and en->ne 76.3 / 90.9. Any linear map, also fitted in-sample: 69.4 / 90.0. Out of sample the same rotation gets 38.7. The gap means the two embedding spaces do not have the same shape for individual words. This matches R12 (least squares and an MLP gain about +1 point out of sample) and R16 (3.3x more pairs did not help).
**5. Where the remaining misses are** (re-ranked, variants allowed), ne->en: 1st 53.4%, 2nd-5th 21.7%, 6th-20th 7.3%, not in the top 20 17.7%. en->ne: 58.9 / 21.0 / 6.4 / 13.8. By Nepali frequency rank (ne->en P@1 / P@5): 0-1k 62 / 84, 1k-3k 61 / 79, 3k-6k 52 / 75, 6k-10k 48 / 70, 10k+ 38 / 63.
**Reading (R17):** the dominant error is **the right word's neighbours**: same-category words (animals, numbers, body parts, directions, opposites). Word2vec puts these together in both languages, so no map can separate them. The next is rare words with weak Nepali vectors (90M-word corpus), then names. A map with more freedom does not help, more pairs help little, and a list of 5 candidates plus fairer scoring helps the most.

### R18 Better mapping or a different Nepali embedding? (2026-11-14)
User decision: "re run the experiment on the new dictionary and also if the changes are not good enough lets use another nepali embeddings, but do not delete the old one, its part of a new experiment". Cross-validated on train+dev only; test split not used.
**A. R12 mapping experiment re-run on the 5,074-pair dictionary** (`experiments/o7_mapping.py` unchanged; log `results/o7_mapping_v2_5074.log`, raw `results/o7_mapping_v2_5074.pkl`; the 1,302-pair run is archived as `results/o7_mapping_v1_1302.*`). ne->en, 5 folds, n=4,271 queries, hubness pool 20k, alignment only (no re-ranker):
| mapping | P@1 | P@5 | P@10 | P@1 vs current (paired se) | at 1,302 pairs (R12) |
|---|---|---|---|---|---|
| Procrustes + refinement (current) | 38.6% | 62.4 | 69.2 | - | - |
| unconstrained least squares, ridge 1 | 41.2% | 65.4 | 72.5 | **+2.6 (0.4)** | +1.0 (0.6) |
| unconstrained least squares, ridge 10 | 41.0% | 65.2 | 72.0 | +2.4 (0.4) | +0.7 (0.7) |
| small MLP correction on Procrustes (256 hidden) | 40.0% | 64.1 | 70.9 | +1.4 (0.3) | +0.9 (0.4) |
Learning curve (Procrustes, training pairs per fold -> P@1): 856 -> 35.8, 1,713 -> 36.9, 2,580 -> 38.5, 3,445 -> 38.6 (flat from 75%).
Reading: with 3.3x more pairs the more flexible maps gain a little more and the gain is now clearly above noise, but it is still only +1.4 (MLP) to +2.6 points (least squares), against +9.5 from the re-ranker. Whether the least-squares gain survives the re-ranker was not tested. Least squares would need a second map for English->Nepali (no clean inverse).
**B. Different Nepali embedding: fastText Common Crawl Nepali (cc.ne.300, Grave et al. 2018).** Downloaded to `downloads/fasttext_ne/cc.ne.300.vec.gz` (340 MB, 576,768 words; top 200k unpacked to `cc.ne.300.top200k.vec`), cached as `cache/ft_ne`. **The IEEE embedding and `cache/ne` are untouched.** `nn_core.Model` got an optional `ne_cache` argument (default `cache/ne`, stored in `meta.json`; old models load as before). Unlike the IEEE file it keeps function words and inflected forms (र, छ, को, मा). Coverage: 4,981 of 5,022 dictionary Nepali words in its top 100k (IEEE 5,019). Script `experiments/r18_embedding_compare.py`, log `results/r18_embedding_compare.log`: same 4,274 pairs (Nepali word in both vocabularies), same 5 grouped folds, same pipeline (Procrustes + refinement, CSLS, filters, no re-ranker).
| Nepali embedding | ne->en P@1 / P@5 / P@20 | en->ne P@1 / P@5 / P@20 | in-sample ceiling P@1 ne->en / en->ne |
|---|---|---|---|
| IEEE word2vec (current) | **38.6** [37-40] / 62.6 / 75.7 | **51.1** [49-53] / 72.1 / 82.7 | 65.4 / 76.2 |
| fastText cc.ne.300 | 29.4 [28-31] / 49.3 / 64.0 | 34.0 [32-36] / 54.1 / 69.5 | 72.9 / 78.0 |
Paired difference (fastText minus IEEE): ne->en P@1 **-9.1** (95% CI -10.7 to -7.6), P@5 -13.3; en->ne P@1 **-17.1** (CI -19.0 to -15.2), P@5 -18.0. Variant-lenient P@1: 36.5 vs 48.1 (ne->en), 42.6 vs 55.0 (en->ne).
Reading: **fastText Nepali is clearly worse with GoogleNews English.** It fits the training pairs better (higher in-sample ceiling) but carries over to new words much worse, so its shape matches GoogleNews less. Likely reasons (untested): IEEE and GoogleNews are both news text trained with word2vec, while cc.ne is noisy web text trained with subword pieces; and en->ne also suffers because inflected forms (सरकारको) now compete as candidates. Untested remedy: pair it with fastText English (cc.en.300, same corpus type and method; 1.3 GB download).

### R19 Embedding grid: Nepali {IEEE, fastText} x English {GoogleNews, fastText} (2026-11-14)
User decision: "try both that way we have clear comparision". Downloaded fastText Common Crawl English (`downloads/fasttext_en/cc.en.300.vec.gz`, 1.3 GB; top 200k unpacked, cached as `cache/ft_en`). GoogleNews (`en_news.vec`, `cache/en`) untouched. `nn_core.Model` also got `en_cache` (default `cache/en`). The English filter and resolver work unchanged on it (122k candidates kept); unlike GoogleNews it has function words and no phrases. Script `experiments/r19_embedding_grid.py`, log `results/r19_embedding_grid.log`, raw `results/r19_embedding_grid.pkl`. The same 4,265 train+dev pairs in every cell (usable in all four), same 5 grouped folds, Procrustes + refinement + CSLS + filters, no re-ranker.
| Nepali + English | ne->en P@1 / P@5 / P@20 | en->ne P@1 / P@5 / P@20 | paired P@1 vs current (ne->en, en->ne) |
|---|---|---|---|
| **IEEE + GoogleNews (current)** | **39.0** / **62.5** / 76.6 | **51.3** / **72.5** / 83.3 | - |
| IEEE + fastText-en | 39.7 / 61.1 / 75.3 | 49.4 / 70.2 / 81.9 | +0.8 [-0.6, +2.1], -1.9 [-3.5, -0.4] |
| fastText-ne + GoogleNews | 29.2 / 49.2 / 64.3 | 34.5 / 53.9 / 69.6 | -9.8 [-11.3, -8.2], -16.8 [-18.7, -14.8] |
| fastText-ne + fastText-en | 35.4 / 56.3 / 69.3 | 39.5 / 60.9 / 75.4 | -3.6 [-5.2, -2.0], -11.8 [-13.8, -9.8] |
Reading: **the current pair stays best.** Matching the corpus type and method (fastText with fastText) does help fastText Nepali (+6 / +5 points over fastText-ne + GoogleNews), but it is still clearly below IEEE + GoogleNews. Swapping only the English side changes little (ne->en +0.8, within noise; en->ne -1.9). So the IEEE Nepali vectors are the better Nepali embedding for this task, and the English side is not the limit. (fastText cells fit their training pairs better in-sample, 72.9 vs 65.6, but carry over worse.)

### R20 Top 5 as the output: word forms share a slot (2026-11-14)
Follows R17 ("give top 5"). New `wordforms.py`: forms of one word share a slot when they share a stem after removing one ending (English: plural, -ed, -ing, -ion, -er, -al, -ly, -ate, ...; Nepali: case markers and plurals). `translate.py` now fetches 20 candidates, merges forms and prints 5 different words with the merged forms after them ("1. vaccine ... also: vaccination, vaccines, ..."); `--no-group` gives the raw list. `evaluate.py` adds a "word forms merged (as shown)" line (a slot counts when any of its forms is gold); the strict numbers are unchanged. Known wrong merges, shown not hidden: government ~ governor, गाउँले (villager) ~ गाउँ. Spelling variants (स्कुल / स्कूल) are not merged.
Cross-validated train+dev, re-ranker out of fold (`experiments/r20_grouped_topk.py`, `results/r20_grouped_topk.log`):
| | raw P@1 / P@5 / P@10 | word forms merged P@1 / P@5 / P@10 |
|---|---|---|
| ne->en (n=4,271) | 48.2 / 70.5 / 74.8 | 51.3 / **72.2** [70.9-73.6] / 75.4 |
| en->ne (n=3,080) | 55.4 / 76.9 / 81.8 | 55.6 / **77.2** [75.7-78.7] / 81.9 |
The coverage gain is small (+1.7 / +0.3 at P@5) because the re-ranker already puts base forms first; the gain is mainly a readable list of 5 different words. (R17's prefix rule gave 75.1 because it also accepted a variant when the gold form itself was missing; R20 is stricter.)
Confidence labels re-measured for the top-5 view (same data). ne->en: high (top-1 cosine >= 0.55, 29% of queries) first answer right 72.0%, answer in the 5 slots 89.6%; medium (40%) 51.4% / 74.2%; LOW (31%) 31.8% / 53.4%. en->ne: high (33%) 73.9 / 91.2; medium (38%) 55.5 / 80.1; LOW (29%) 34.5 / 57.4. Cut-offs kept; the LOW label text now says "the first answer is usually wrong; the right word is in this list about half the time" instead of "probably wrong", and the translator note prints these rates.

### R21 Least-squares map with the re-ranker on top (2026-11-14)
Rebuilt the cross-fitted top-20 candidates with two ridge least-squares maps (Nepali->English and English->Nepali, ridge 1, fitted on training + induced pairs), then refitted the re-ranker per fold. Same queries as the current cross-fit. `experiments/r21_lstsq_rerank.py`, `results/r21_lstsq_rerank.log`, `results/r21_crossfit_lstsq.pkl`.
| | Procrustes (current) | least squares | change [95% CI] |
|---|---|---|---|
| ne->en alignment only P@1 | 38.7 | 41.6 | +2.9 [+2.1, +3.7] |
| ne->en with re-ranker P@1 / P@5 | 48.2 / 70.5 | **49.6** / 71.8 | +1.5 [+0.6, +2.3] / +1.3 [+0.6, +2.0] |
| en->ne alignment only P@1 | 50.5 | 51.7 | +1.2 [+0.0, +2.4] |
| en->ne with re-ranker P@1 / P@5 | 55.4 / 76.9 | **57.4** / 77.5 | +2.1 [+1.0, +3.1] / +0.6 [-0.3, +1.5] |
Reading: a small, real gain that partly survives the re-ranker (+1.5 / +2.1 first-choice, about +1 at P@5). **Not adopted yet** (user decision): it needs two maps in `nn_core` instead of W / W.T, a retrain, and a new re-ranker fit.

### R22 Least-squares map adopted; final test scoring of both models (2026-11-14)
User decision: "yes lets do it that way we have everything" (adopt the linear map and score both). Changes:
- `nn_core.Model(mapping="lstsq")` (new default): after Procrustes + refinement, fits Wf (Nepali->English) and Wb (English->Nepali) by ridge least squares (ridge 1) on the training pairs plus the mutual-NN pairs induced by the final rotation; mapped vectors are rescaled to unit length; CSLS and reverse ranks use Wf / Wb. `mapping="procrustes"` = the rotation (W, W.T). Saved models carry `mapping` in `meta.json` plus `Wf.npy` / `Wb.npy`; older models load as procrustes. `train.py` / `evaluate.py` take `--mapping`. `train_reranker.py` picks the cross-fit candidates that match the model's mapping (`results/r21_crossfit_lstsq.pkl` for lstsq). Earlier experiment scripts are pinned to `mapping="procrustes"` so they reproduce their results.
- Check: the production code reproduces the R21 experiment exactly (fold-0 top-20 lists identical for all 872 + 619 queries, max cosine difference 2e-9, reverse ranks identical).
- `model/` = least-squares model (train+dev, 4,310 pairs, 84 s) + its re-ranker. **Archived rotation model: `model_v2_procrustes/`** (the R16 model, unchanged). Chain script `run_r22.sh`; logs `results/r22_*.log`, `results/final_test_v3_*.log`.
- Confidence cut-offs re-measured for lstsq on cross-fitted train+dev (`experiments/r22_calibrate.py`, `results/r22_calibrate.log`): similarities are higher with lstsq, so the old 0.55 / 0.45 would label 53% (ne->en) and 80% (en->ne) of words "high". New cut-offs chosen so the labels keep their meaning (high = first answer right about 70%, LOW = about 30% or less): **ne->en high >= 0.60, LOW < 0.43; en->ne high >= 0.64, LOW < 0.50.** ne->en: high 31.7% of words (first right 70.1%, in the 5 slots 88.4%), medium 59.5% (47.0 / 69.7), LOW 8.7% (28.2 / 45.6). en->ne: high 49.1% (70.6 / 87.4), medium 42.5% (48.3 / 71.7), LOW 8.3% (29.6 / 51.0). `translate.py` uses per-mapping, per-direction cut-offs (rotation models keep 0.55 / 0.45). The confidence signal is a little weaker than with the rotation: fewer words can be labelled LOW at the same meaning.
**Test split (752 pairs; 737 ne->en / 550 en->ne queries). This is the 4th scoring of the original 239 test pairs and the 2nd of the 517 expansion test pairs; no setting was chosen on it (the mapping was chosen on cross-validation in R21, the cut-offs on cross-fitted train+dev).**
| | rotation (`model_v2_procrustes`) | least squares (`model`, current) |
|---|---|---|
| ne->en alignment only P@1 / P@5 | 40.2 / 65.4 | 41.8 / 68.4 |
| ne->en with re-ranker P@1 / P@5 / P@10 | 51.3 / 73.9 / 77.3 | **52.5** [49-56] / **75.7** / 80.3 |
| ne->en as shown (word forms merged) P@1 / P@5 | 55.1 / 75.3 [72-78] | **56.4 / 76.8** [74-80] |
| en->ne alignment only P@1 / P@5 | 55.8 / 73.3 | 56.2 / 74.9 |
| en->ne with re-ranker P@1 / P@5 / P@10 | 58.5 / 78.4 / 82.2 | **58.9** [55-63] / **79.3** / 83.1 |
| en->ne as shown (word forms merged) P@1 / P@5 | 59.1 / 78.4 [75-82] | **59.3 / 79.6** [76-83] |
By source, least squares with re-ranker, ne->en P@1: seed 60.3, pilot 49.1, expansion 50.5, verbs 58.8 (n=17); en->ne: seed 62.8, pilot 54.9, expansion 57.7, verbs 62.5 (n=16).
Reading: the test split agrees with cross-validation. Least squares is slightly better in every row (+1.2 / +0.4 P@1, +1.8 / +0.9 P@5 with the re-ranker), within the test intervals but in the direction and size R21 predicted. **Headline for the report: the translator shows 5 different words; the right one is among them for about 77% of Nepali words and 80% of English words, and first for about 56% / 59%.** Smoke test: पश्चिम now gives south, east, west (3rd), north (labelled medium); सरकार, नदी, भाषा, school, river, government correct first.

### R23 Folder reorganisation (2026-11-14)
User request: "manage my folder structure so that its clear and managable". Nothing deleted except auto-generated `__pycache__` folders. **Entries R1-R22 above use the old flat paths**; this table maps them:
| Old path | New path |
|---|---|
| `nn_core.py`, `ne_normalize.py`, `ne_filter.py`, `en_filter.py`, `rerank.py`, `wordforms.py`, `cache_vectors.py`, `align_ne_en.py` | `core/` (a package: `from core.nn_core import Model`; `python -m core.cache_vectors`, `python -m core.align_ne_en`) |
| `ne_en_seed.txt` | `data/ne_en_seed.txt` (content unchanged) |
| `nepali_embeddings_word2vec.txt`, `en_news.vec`, `downloads/googlenews/`, `downloads/fasttext_ne/`, `downloads/fasttext_en/` | `data/embeddings/` (same names) |
| `model/`, `model_v2_procrustes/`, `model_v1_1302/` | `models/current/`, `models/v2_procrustes/`, `models/v1_1302/` |
| `seed/batch*` | `dictionary/sources/batches/` |
| `seed/` (everything else: audit, verbs, pilot, review list) | `dictionary/sources/` |
| `dictionary/pairs_v*.tsv`, `dictionary/*_v1.*` | `dictionary/history/` |
| `results/final_test*.log` | `results/test_scores/` |
| `results/*crossfit*.pkl` | `results/crossfit/` |
| `results/batch*_review.log` | `results/dictionary_review/` |
| every other file in `results/` | `results/experiments/` |
| `run_r22.sh`, `run_retrain.sh` | `scripts/` (they `cd` to the project folder themselves) |
Unchanged: the commands at the top (`translate.py`, `train.py`, `train_reranker.py`, `evaluate.py`, `build_dictionary.py`), `cache/`, `experiments/`, `dictionary/pairs.tsv`, `.venv/`. Defaults changed with the paths: `--model` / `--out` now default to `models/current`.
How: one script moved the 125 items and rewrote the paths and imports in 40 code files (relative imports inside `core/`). Added `core/__init__.py`, `experiments/README.md` (index of every script with its PROGRESS entry); README.md section 4 (folder tree) and CLAUDE.md updated.
Checks: all 54 Python files compile; every import from `core` resolves to an existing name; every hard-coded path in the code exists; `python -m core.cache_vectors -h` and `python -m core.align_ne_en -h` run. Regression (outputs saved before the move, compared after it): translator on all 737 Nepali and 552 English test words (current model) and on the 737 Nepali words (rotation model), `r22_calibrate.py` and `r20_grouped_topk.py`: **all byte-identical**. `build_dictionary.py` rebuilt `dictionary/pairs.tsv` from the moved sources: identical.

### R24 Web demo (2026-11-14)
User request: "a small react based front end ... simple similar to google translate ... minimalistic with roundness, use the frontend skill". Built with the frontend-design skill.
- `web/server.py`: Python standard library only. It loads the model once and serves `web/static/` plus `GET /api/translate?q=...&k=5` and `GET /api/info`. It reuses `translate.py` (`translate_text`, `fold`, `explain`, the per-mapping cut-offs), so the page shows exactly what the command line prints. It binds to 127.0.0.1, limits input to 6 words / 80 characters, and blocks paths outside `web/static/`. Usage: `.venv/bin/python web/server.py [--port 8000] [--model models/current] [--open]`.
- `web/static/index.html` + `app.js`: React 18.3.1 and htm 3.1.1 from local UMD files (`web/static/vendor/`, from unpkg), no build step, works offline. The Mukta font (Devanagari + Latin, 400/500/700, @fontsource/mukta 5.3.0) is in `web/static/fonts/`.
- Design: cool mist page (`#EEF1F6`), white rounded panels (28 px), ink `#1C2233`, a single rhododendron-red accent (`#B3264A`) used for the top answer and focus, and a dark theme via `prefers-color-scheme`. Two panes (input | results) that stack below 760 px. The top answer is set very large; alternatives 2-5 have a quiet similarity bar and their merged forms; confidence is shown as a pill ("Confident" / "Fairly sure" / "Unsure, check the other options", with the measured rates in the tooltip). Clicking any answer or ⇄ translates it back; example chips (पानी, घरमा, सरकार, हिमाल, river, school, mother); `?q=` opens with a word. The not-found message explains why (names, rare words, function words). Motion: one short reveal of the alternatives, off with reduced motion.
- Checked: API on Nepali (घरमा -> घर, stripped a case marker -> house), English (river -> नदी), unknown words (not found), static files, path traversal (404). Screenshots with headless Chrome in light and dark mode at desktop width, plus a 375 px phone frame (no horizontal overflow). One fix from the screenshots: the square focus outline on the text box was replaced by an accent border on the rounded input panel, and the duplicated "Nepali ⇄ English" title became "Word translator".
- **Revision 1** (user: "instead of a bar ... keep it a number, also use consolas font ... 10% roundness ... light theme ... usa flag ... nepal flag ... confidence ... like a pokemon health bar color scheme and small text below it"): similarities are shown as numbers (tabular figures; top answer included); font stack `Consolas, Inconsolata, Mukta, Menlo, monospace`. Consolas exists on this Mac only inside Microsoft Word's private font folder, which browsers cannot use, and it is Office-licensed, so it is not copied into the project. Inconsolata (@fontsource/inconsolata 5.3.0, OFL, modelled on Consolas) is bundled as the fallback; Mukta remains for Devanagari only. Radius 8 px on panels and 6 px on controls (was 28 px / pills); light theme only (dark overrides removed); inline-SVG flags (US beside English, Nepal beside नेपाली) so they render the same everywhere. Confidence is shown as a health bar: dark frame, "HP" tag, green / yellow / red fill for high / medium / low, with a stepped fill animation on change (off with reduced motion), and a small explanation below it. The server adds `hp` (0-1) to each entry: each label owns one third of the bar, and the top-1 similarity sets the position inside it, so colour and length always agree. Footer now notes that similarities are not always decreasing (the re-ranker also uses frequency and other clues). Checked with headless-Chrome screenshots (घरमा: green, पश्चिम: yellow, river) and a 4x zoom of the flags.
- **Revision 2** (user: "use react for it thats why we are using react right"): the page was already React 18, but written with `htm` template strings and no build step. Converted to a standard React project in `web/frontend/`: Vite 5.4.21 + @vitejs/plugin-react 4.7.0, React 18.3.1, JSX, one component per file (`App.jsx`, `components/InputPane.jsx`, `ResultPane.jsx`, `ResultEntry.jsx`, `HealthBar.jsx`, `LanguageBar.jsx`, `Flags.jsx`), `useTranslation.js` (debounced, abortable API calls), `constants.js`, `styles.css` (same design), fonts in `public/fonts/`. `npm run dev` gives hot reload with `/api` proxied to the Python server; `npm run build` writes `dist/`, which `web/server.py` now serves (it exits with a hint if `dist/` is missing). The built `dist/` is kept so the demo needs no Node. The old `web/static/` (htm page, vendored UMD React) was removed. Build: 150 KB JS (49 KB gzipped). Screenshots identical to revision 1.
- **Revision 3** (user: "pick the color scheme of the health bar, do not literally create a health bar ... remove the confidence score from the right top and put it above the confidence bar, in 'confidence : {number}' ... output words are all black ... for the flags ... use a emoji library instead"): plain 10 px bar (light track, health-bar green / yellow / red fill, smooth width transition, no "HP" tag or dark frame) in `components/ConfidenceBar.jsx` (replaces `HealthBar.jsx`), with "Confidence: 0.69" (the top answer's similarity) above it and the explanation below; the top-right number is gone; all answers in ink (the red accent now only marks the focused input panel). Flags: Twemoji SVGs from the `@twemoji/svg` 15.0.0 package (🇳🇵 `1f1f3-1f1f5.svg`, 🇺🇸 `1f1fa-1f1f8.svg`) rendered by `components/Emoji.jsx` and bundled by Vite (offline, same look on Windows, which has no flag emoji); the hand-drawn `Flags.jsx` was removed. Graphics licence CC-BY 4.0, credited in README. Screenshots: घरमा 0.69 green, पश्चिम 0.53 yellow, राणा 0.36 red.

### R25 Course report (O7, 2026-11-15)
User request: "read [CS680_Project2.docx] and i want a report with same format for the translation project". The file is the assignment sheet (Project 2: apply an algorithm to an IEEE DataPort data set; deliverable 3 = "about 1-3 page paper"; required items a-e: present the data set, hypothesis, algorithm, code, conclusions).
- `report/CS680_Project2_Report.docx` (+ `.pdf` rendered with LibreOffice): built by `report/build_report.py` on the assignment file itself, so styles, theme (Calibri 12 pt), Letter page with 0.5" margins, the double-ruled header (text changed from "Project 1" to "Project 2"), centred bold title, horizontal rule, bold "Label:" sections and the dash bullet list are the template's own. Sections: Objective; 1 Data set; 2 Hypothesis; 3 Algorithm (Procrustes, refinement, ridge least squares, CSLS, re-ranker, output; cost analysis); 4 Code (file overview + shortened `Model.fit`); 5 Results (Tables 2-4: R22 test numbers, design-choice effects from R11/R16/R18/R21, translate.py examples run on 2026-11-15; error analysis from R17); 6 Conclusions with limits and caveats; references.
- Rebuild: `python3 report/build_report.py ~/Downloads/CS680_Project2.docx report/CS680_Project2_Report.docx`. Passes the OOXML schema check; 3 pages in LibreOffice. Not opened in Word itself.
- Lines holding Nepali text use an exact single-line height (Devanagari fonts such as Mangal have very tall line metrics that otherwise stretch those lines); Devanagari in body text is set at 10 pt.
- Disclosed in the paper: the ~4,000 pairs added to the seed were not checked by a second Nepali speaker; the test split was scored more than once; synonyms count as errors. Byline "Samrat Raj Sharma, November 2026" is a guess at what the user wants; the user should check it.

### R26 Course slides (O7, 2026-11-16)
User request: "yes make a powerpoint presentation" (deliverable 1 of the assignment sheet: PowerPoint slides).
- `report/CS680_Project2_Slides.pptx` (+ `.pdf` rendered with LibreOffice): 16 widescreen slides with speaker notes, built by `report/build_slides.js` (pptxgenjs; theme with Cambria headings, Calibri body, crimson for Nepali words and blue for English words). Order follows the sheet's items a-e: title, objective, data set, data problems, hypothesis, algorithm pipeline, formulas, running time, code (shortened `Model.fit`), test results (native P@1 / P@5 charts, R22), design-choice effects (chart, R11/R16/R18/R21), translate.py examples (run 2026-11-15/16), error analysis (R17), limits and caveats, conclusions, references. Same numbers and caveats as the R25 paper.
- Rebuild: `NODE_PATH=<folder with pptxgenjs, react, react-dom, react-icons, sharp> node report/build_slides.js report/CS680_Project2_Slides.pptx` (it also needs `apply_theme.js` from the pptx skill; path set by `PPTX_SKILL_DIR`). Passes the OOXML validation; all 16 slides checked in the LibreOffice render. Not opened in PowerPoint itself; Devanagari falls back to the system font (Mangal / Nirmala UI on Windows, Kohinoor on Mac).
- The slide-2 terminal mock-up drops the "also:" word-form lists of the real output; the hypothesis-slide diagram is a schematic, not real coordinates (labelled as such).

### R27 RCSLS-trained map vs the least-squares map (O8.1, 2026-12-01)
User request: "lets test RCSLS vs CSLS first". CSLS is the search score and RCSLS (Joulin et al. 2018) a training loss built from it, so the test is **map trained with RCSLS vs the current least-squares map, both searched with CSLS**. `experiments/r27_rcsls.py`, log `results/experiments/r27_rcsls.log`, candidates `results/crossfit/r27_crossfit_rcsls.pkl`. Same pairs, 5 grouped folds, filters, CSLS search, reverse-rank feature and out-of-fold re-ranker as R21; per fold every arm starts from the same rotation and the same training set (train pairs + ~6,000 induced pairs). RCSLS settings fixed from the paper's recipe, not tuned: k=10, negatives = 50,000 most frequent filtered candidates per side, full-batch gradient steps from the rotation, learning rate 25 (halved on a loss increase; never triggered). Gradient checked against finite differences (max error 4e-9). The loss is symmetric in the two languages, so the English->Nepali RCSLS map is exactly the transpose of the Nepali->English one (seen on fold 0: identical loss curves); Wb = Wf.T. About 11 min per fold. Check: the rotation and least-squares arms reproduce R21 to the decimal. Test split not used.
| train+dev cross-fit (change vs least squares, paired 95% CI) | rotation | least squares (current) | RCSLS 10 steps | RCSLS 20 steps (exploratory) | RCSLS, rotation only |
|---|---|---|---|---|---|
| ne->en alignment only P@1 | 38.7 | 41.6 | 42.1 (+0.5 [-0.4, +1.4]) | 42.3 (+0.8 [-0.1, +1.7]) | 40.2 (-1.4) |
| ne->en alignment only P@5 | 62.7 | 65.8 | 66.1 (+0.3) | 66.8 (+1.0 [+0.2, +1.9]) | 64.2 (-1.6) |
| ne->en with re-ranker P@1 / P@5 | 48.2 / 70.5 | **49.6 / 71.8** | 49.8 / 72.3 (+0.2, +0.4; CIs include 0) | 49.7 / 72.3 | 48.5 / 70.8 |
| en->ne alignment only P@1 | 50.5 | 51.7 | 52.6 (+0.9 [-0.2, +2.0]) | 52.4 (+0.7) | 50.9 (-0.7) |
| en->ne alignment only P@5 | 72.0 | 72.6 | 73.8 (+1.2 [+0.2, +2.3]) | 73.7 (+1.1) | 72.9 (+0.3) |
| en->ne with re-ranker P@1 / P@5 | 55.4 / 76.9 | **57.4 / 77.5** | 56.9 / 78.1 (-0.6, +0.6; CIs include 0) | 57.1 / 78.2 | 56.0 / 77.4 |
n = 4,271 ne->en and 3,080 en->ne queries.
Reading: **RCSLS is not better than least squares once the re-ranker is on.** On the map alone it gains about +0.5 to +1.2 points (only some intervals clear zero); the re-ranker, which already uses the CSLS score and the reverse rank, absorbs that gain (with re-ranker: +0.2 / -0.6 P@1, +0.4 / +0.6 P@5, all within noise). Training longer (20 steps) changes nothing after re-ranking. Kept as a rigid map, RCSLS beats the plain rotation (ne->en +1.5 P@1 alignment only, +0.3 with re-ranker) but stays below least squares, so allowing the map to stretch is worth more than training the rotation for retrieval. Same picture as R12 / R18 / R21: the map is not the limit (R17). **Decision: keep the least-squares model; RCSLS not adopted** (it would also cost ~2 min per fit instead of seconds).

### R28 Vector-space diagram slides (2026-12-08)
User request: diagrams like the mapping figure in ruder.io/unsupervised-cross-lingual-learning for the rotation, and a similar one for the scaling; 6-7 words each.
- Deck is now 19 slides: new 7 Scaling the vectors (normalisation), 8 Rotating the space (W), 9 Stretching and shrinking the space (W_f); Ruder added as reference 7. Native shapes in `report/build_slides.js`; positions schematic, numbers from `python -m scripts.diagram_numbers` (`results/diagram_numbers.txt`).
- Example pair is विद्यालय-school (test split; cosine -0.01, 0.62 with W, 0.72 with W_f). घर-house was dropped because refinement induces it. The 14-18x raw-length ratio holds for the words shown, not the whole vocabulary (median lengths are similar).
- Previous 16-slide deck: `report/backup_2026-12-08/`. Checked in the LibreOffice render, not in PowerPoint.

### R29 Slide redesign (2026-12-08)
User request: fewer words, a language theme, Inter + Lato instead of the default fonts, calm modern text colours.
- All 19 slides rewritten in `report/build_slides.js`: background letters of both scripts, Nepali heading above each title, speech bubbles; terracotta = Nepali, teal = English. Detail cut from the slides is in the speaker notes (`report/slide_notes.json`).
- Fonts (OFL) in `report/fonts/`, also installed in `~/Library/Fonts`; another computer needs them installed. Devanagari uses the system font.
- Previous version: `report/backup_2026-12-08_v2/`. Checked in LibreOffice, not in PowerPoint.
- Added slide 19 "Try it live" (six demo words, web demo link; expected answers in the notes); the deck is now 20 slides, References last.

### R30 Web demo on the local network (2026-12-08)
User request: run on the intranet. `web/server.py --lan` listens on all interfaces and prints the network address (default is still this computer only); 15 s connection timeout added. Plain HTTP, no login.

### R31 Slides on the INS-Modern template (2026-12-08)
User request: port the deck to `report/INS-Modern .pptx` (its theme, layouts and fonts).
- `report/CS680_Project2_Slides_INS.pptx`, 20 slides with the same content and notes, built by `report/build_slides_ins.py` (python-pptx) on the template's layouts; fonts MS PMincho + Mangal (bundled with PowerPoint); Nepali mint, English violet. Letter art in `report/assets/` replaces the template photos. The Inter/Lato deck is unchanged.
- Slide 14's bars are shapes, not a chart: LibreOffice drew the -9.1 bar of a native chart as +9.1.
- Checked in LibreOffice with substitute fonts, and text widths against the real font files; not viewed in PowerPoint (automation timed out). No PDF exported, because LibreOffice lacks the fonts.

## Approach and decisions log
- 2026-11-13: Chose orthogonal Procrustes + CSLS + mutual-NN refinement (already implemented in `align_ne_en.py`)
  because it needs only a small seed dictionary and runs in seconds. Kept as the core; changes go in around it.
- 2026-11-13: Scope fixed to single-word translation; sentence-level work (NLLB / seq2seq from the old CLAUDE.md) dropped as out of scope.
- 2026-11-13: Found that the Nepali corpus is suffix-stripped and stopword-removed, and that GoogleNews
  English is case-sensitive with phrases and `#` tokens. Consequences: Nepali input is stem-normalized,
  both candidate lists are filtered, function words are not translatable from embeddings.
- 2026-11-13: Order of work: O1 -> baseline -> O2 -> O3 -> rest of O4 -> O5 -> O6 -> O7.

## Work log
- 2026-12-08 Comments: added where the code was not self-explanatory, outdated ones corrected, redundant ones removed; no code changed.
- 2026-12-08 Git: added `.gitignore` (leaves out `data/embeddings/`, `cache/`, experiment pickles, slide backups, `.venv`, `node_modules`) and re-staged. A git clone has no `cache/`, so the translator needs it copied or rebuilt (README section 5).
- 2026-12-01 R27: RCSLS-trained map (unconstrained, 20-step, rotation-only) vs least squares under the R21 cross-fit; no gain after the re-ranker, least squares kept. O8 opened with re-ranker upgrades as a to-do.
- 2026-11-16 R26: 16-slide PowerPoint deck for the class presentation (`report/`).
- 2026-11-15 R25: 3-page course paper in the format of the assignment sheet (`report/`).
- 2026-11-13 Planning: inspected data files, script and seed dictionary; wrote the plan (data findings, objectives, limits).
- 2026-11-13 O1.1: rewrote CLAUDE.md; created this file.
- 2026-11-13 O4.1: baseline run, P@1 43.2%, saved `results/baseline_o41.log`.
- 2026-11-14 R24: web demo (`web/server.py`, React page in `web/static/`).
- 2026-11-14 R23: folder reorganisation (core/, data/, models/, dictionary/sources/, results/ subfolders, scripts/); paths and imports rewritten; checks and regression in R23.
- 2026-11-14 README.md written: every command-line tool with its options, the Python API of each module, file formats, rebuild steps, limits; all Python examples run and checked. Held-out word lists regenerated from the 752-pair test split (`dictionary/test_words*.{tsv,txt}`, old 239-pair lists kept as `*_v1`).
- 2026-11-14 R22: least-squares map adopted (`mapping="lstsq"`), rotation model archived in `model_v2_procrustes/`, confidence cut-offs re-measured, test split scored for both models.
- 2026-11-14 R19-R21: 2x2 embedding grid (current pair best), top-5 with merged word forms in translate.py / evaluate.py (`wordforms.py`), confidence labels re-measured, least squares + re-ranker (+1.5 / +2.1, not adopted).
- 2026-11-14 R18: MLP / least-squares re-run on 5,074 pairs (+1.4 / +2.6 P@1); fastText Nepali embedding downloaded and compared (-9 / -17 P@1 vs IEEE); IEEE data untouched; `nn_core.Model(ne_cache=...)` added.
- 2026-11-14 R17: diagnosis of the misses on cross-validated train+dev candidates (variant-lenient scoring, 100 graded misses, in-sample rotation ceiling); no code in the pipeline changed.
- 2026-11-14 R16: retrained model and re-ranker on 4,310 train+dev pairs; scored the enlarged test split (752 pairs).
- 2026-11-14 R15: batches 4-10 drafted and reviewed; dictionary 5,074 pairs; retraining started (model_v1_1302/ and results/o7_crossfit_v1_1302.pkl are the archived 1,302-pair model).
- 2026-11-14 R14: expansion batch 3 (900 drawn, 403 drafted, 375 added); dictionary 2,303 pairs.
- 2026-11-14 R13: resumed expansion; batch 2 (900 words drawn, 420 drafted, 379 added), splits now frozen across rebuilds.
- 2026-11-13 R12: tested a re-ranker, two alternative mappings and a learning curve under 5-fold cross-validation; kept the re-ranker (`rerank.py`, `train_reranker.py`, `model/rerank.json`), rejected least squares and the MLP; test split scored a second time (disclosed in R12).
- 2026-11-13 O3.3/O4/O5/O6: built `build_dictionary.py`, `nn_core.py`, `evaluate.py`, `train.py`, `translate.py`; tuned on dev (R11), one test run, confidence analysis, error analysis, hand-tested the CLI and fixed three bugs. Expansion to 5k paused at the user's request for a final review and a testable system.
- 2026-11-13 O3.2 (pilot): drew 900 random words, drafted 395 pairs (43.9% yield), neighbour-audited 154, corrected 17, dropped 11, validated corrections against the model (R10).
- 2026-11-13 O3.2 (verbs): drafted 58 verbs x 4 forms from own knowledge, surveyed vocab presence, evaluated with/without verbs in training; kept infinitive+past, progressive/participle eval-only (R9).
- 2026-11-13 O3.1: read all 1,053 pairs; wrote `experiments/o31_audit.py`, `seed/seed_audit.tsv`, `seed/review_list.md`; checked suspicious pairs against Nepali nearest neighbours (R8). Decision: 5k target for O3.2.
- 2026-11-13 O2.4/O2.5: wrote `en_filter.py` (candidate mask + resolver); two rule mistakes caught by inspection (twin rule, headline capitalization) and one by the typing-style test (all-caps); R6, R7.
- 2026-11-13 O2.3: wrote `ne_filter.py`; census, precision check (found the virama rule over-rejected), prefix-extension fix; first en->ne numbers (R5).
- 2026-11-13 O2.2: wrote and tuned `ne_normalize.py` (rank-based peel + variant swap); findings in R4.
- 2026-11-13 O2.1: probed suffix evidence on the full vocab; findings in R3.
- 2026-11-13 O1.2: wrote `cache_vectors.py`, built caches, verified identical to text loading (see R2).

## Files
Folder tree with descriptions: `README.md` section 4. Index of experiment scripts: `experiments/README.md`. Path changes of 2026-11-14: R23.
| Path | Purpose |
|---|---|
| `CLAUDE.md`, `PROGRESS.md`, `README.md` | project brief, this tracker, user documentation (commands and Python API) |
| `translate.py`, `train.py`, `train_reranker.py`, `evaluate.py`, `build_dictionary.py` | the commands |
| `core/` | library: `nn_core.py` (Model), `ne_normalize.py`, `ne_filter.py`, `en_filter.py`, `rerank.py`, `wordforms.py`, `cache_vectors.py`, `align_ne_en.py` (baseline) |
| `data/` | original inputs: `ne_en_seed.txt`, `embeddings/` (IEEE Nepali, GoogleNews text + binary, fastText downloads) |
| `cache/` | binary vector caches (`ne`, `en`; `ft_ne`, `ft_en` for R18/R19) |
| `dictionary/` | `pairs.tsv`, test word lists, `history/` (earlier builds), `sources/` (seed audit, review list, verbs, pilot) and `sources/batches/` (expansion batches) |
| `models/` | `current/` (least squares, used by translate.py), `v2_procrustes/`, `v1_1302/` |
| `experiments/` | one script per experiment (index in its README) |
| `results/` | `test_scores/`, `crossfit/`, `dictionary_review/`, `experiments/` |
| `scripts/` | chained training + test runs |
| `web/` | demo: `server.py` (local server + JSON API), `frontend/` (React + Vite app, `dist/` = built) |

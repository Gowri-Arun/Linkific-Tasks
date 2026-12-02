# HinglishEval

## Learning Objectives

- Compare Romanized Hinglish with Sarvam Devanagari transliteration.
- Run Hugging Face text generation, sentiment analysis, and summarization.
- Measure a small dictionary recovery baseline for observed abbreviations without claiming unseen-abbreviation coverage.

## Models Used

- `cardiffnlp/twitter-xlm-roberta-base-sentiment` for sentiment analysis.
- `Qwen/Qwen2.5-0.5B-Instruct` for text generation.
- `google/flan-t5-small` for summarization.
- Sarvam transliteration API; Sarvam-1, GPT-2, and Qwen tokenizers for token counts only.

## Methodology

The executed notebook evaluates 12 labeled sentiment inputs, three generation prompts, and three summaries in raw and transliterated forms. Sentiment uses exact label match. Generation remains human-review-only. Summarization reports exact expected-keyword retention, explicitly a narrow heuristic. `abbreviation_recovery.py` replaces only six dictionary entries (`psnd`, `mtlb`, `glt`, `zrr`, `khrb`, `smjh`) and protects API, OTP, CPU, URL, and PDF.

## Experimental Results

- Sentiment exact-label accuracy was 9/12 (75.0%) raw and 11/12 (91.7%) transliterated; two predictions changed.
- Mean token change after transliteration was GPT-2 `+46.17`, Qwen `+24.89`, and Sarvam-1 `-1.61`.
- Generation outputs require review: raw `g01` requested unavailable order details while transliterated `g01` refused; `g02` and `g03` also did not reliably follow their requested response/translation tasks. No winner is claimed.
- Summarization keyword retention was 1/3 raw and 0/3 transliterated. The sole raw hit (`u01`) retained `3`, `Zoom`, and `email`; the other saved outputs were empty or malformed. This is not a quality score and needs human review.

## Sarvam Abbreviation Findings

- In the probe, `mtlb`, `MTLB`, and `Mtlb` all rendered as `एमटीएलबी`; the tested contexts did not recover `मतलब`.
- `matlb` and `matlab` rendered as `मतलब`. API/api and OTP/otp rendered as `एपीआई` and `ओटीपी`.
- With `spoken_form=True`, `mtlb` changed to spaced `एम टी एल बी`; `glt` and `psnd` did not change; `zrr` changed from `ज़़र` to `ज़र`.
- `spelling_variants.csv` has 16 records across seven lexical families, not five or six pairs: 10 `valid` and 6 `manual_review`. Its six-record `पसंद` family has 4 valid and 2 review rows; the other six families have two records each. The prior “5/5 standard, 1/5 vowel-less” statement is not supported by these records.

## Abbreviation Recovery

- For the seven evaluation cases containing expected dictionary words, raw inputs recovered 1/7 and recovered inputs 7/7.
- All six acronym-preservation evaluations passed for both variants after comparison-only nukta normalization.
- Mean recorded API latency was 1.015 seconds raw and 0.687 seconds recovered; these are small-sample observations, not a performance claim.
- This baseline is dictionary-covered only and does not establish generalization to unseen abbreviations.

## Repeated Nukta Output

Three identical requests for `mujhe zrr aana hai` produced the same output: `मुझे ज़़़आरआर आना है`. The malformed token begins `U+091C U+093C U+093C U+093C U+0906`; full code points and request IDs are in `abbreviation_recovery_results.csv`. This records observed behavior only and does not identify an internal cause.

## Limitations

The selected datasets are small. Generation relevance and summary quality are not automatically scored. The transliteration and recovery results are observational, and only the explicit dictionary entries are covered.

## Execution

Run `jupyter nbconvert --to notebook --execute --inplace llm_model_comparison.ipynb` from `Day-15` to reproduce the notebook. It can call Sarvam for uncached transliterations and download Hugging Face models if not already cached; do not run it when avoiding API/model activity. The committed CSVs are the saved results used above.

## Files

- `llm_model_comparison.ipynb`: executed three-task Hugging Face evaluation.
- `evaluation_results.csv`: saved task outputs, labels, heuristics, and token counts.
- `spelling_variants.csv`: spelling-variant transliteration records.
- `abbreviation_probe.py` and `abbreviation_probe.csv`: controlled abbreviation probe.
- `abbreviation_recovery.py` and `abbreviation_recovery_results.csv`: dictionary baseline and repeated `zrr` records.
- `hinglish_test_cases.csv` and `transliteration_results.csv`: notebook inputs and cached transliterations.

## Credential Check

No API key or `.env` file is present in `Day-15`. Scripts read `SARVAM_API_KEY` from the repository-root ignored `.env` at runtime and do not contain a literal credential. No downloaded model weights are stored in `Day-15`; Hugging Face downloads use the external cache.

# Benchmarks

Historical experiments are documented under [docs](docs/). Results are hardware- and model-specific; they are not universal performance guarantees.

Run core tests with python -m unittest discover -s tests -v. Run the CLI benchmark with python -m trxyz_tts --benchmark after provisioning the appropriate dependencies and model. Audio quality, latency and assistive compatibility require separate real-device validation.
## Turkish speech preview · 2026-12-23

Windows, Python 3.13, RTX 5060 Laptop GPU, Torch 2.11.0+cu130. Local cached model, HF_HUB_OFFLINE=1, seed 0, 48 kHz. Five short Turkish sentences repeated eleven times in each process. The first five calls were excluded. Times measure the first returned PCM chunk, before device playback.

| EMA Lightning | normalizer-tr | Warm samples | p50 | p95 | p99 |
| --- | --- | ---: | ---: | ---: | ---: |
| 1.1.2 | 0.8.2 | 50 | 56.6 ms | 75.3 ms | 81.3 ms |
| 1.2.0 | 0.11.1 | 50 | 79.4 ms | 97.8 ms | 109.6 ms |

A single run per environment cannot isolate the effect of the model library from the normalizer or system load. The p99 estimate is particularly sensitive to the small sample size. RSS and allocated CUDA memory rounded to 1,559 MiB and 41 MiB at both checkpoints in both processes. Long-term stability and listening quality remain open.

Reproduce in each prepared environment with `python scripts/first-chunk.py`. No audio files or screen content are required. Compare identical hardware and power settings. Keep the current engine until listening and latency tests support a change.

## English words in Turkish text, 24 December 2026

55 English words and phrases that were not in the earlier dictionary, spoken by EMA and transcribed by whisper.cpp base (English). Before: 46 of 85 words recognized, 24 of 55 phrases complete. With `english_words.json`: 66 of 85 words, 39 of 55 phrases. Four phrases got worse, among them `girlfriend` and `milestone`. A small recognizer is only a rough measure; no listener has rated the voices.

The spelling rules were compared with 292 respellings that had been checked earlier: 250 identical, 3.1% character error. The 50,000 most frequent Turkish word forms from film subtitles were passed through one by one. Of the 1,816 changed forms, a Turkish morphological analyser also accepted 21, all English loans or names such as `light`, `file` or `cheesecake`. 277 Turkish sentences from this repository kept every Turkish word.

### Letter names and short product names

EMA swallows very short syllables. Each candidate spelling was spoken in 2 to 8 Turkish sentences and transcribed by whisper.cpp base (Turkish). Written as `pi si`, PC was understood in 3 of 4 sentences; as `pii sii`, in 4 of 4. `çet, cii pii tii` was understood as ChatGPT in 3 of 3, the earlier spelling in 0 of 4. "vi bir" for v1 was never understood, "versiyon bir" in 4 of 4. No spelling of URL beat the old one. Claude stays hard for the voice at the start of a sentence. These are small samples from one voice and one recognizer.

## OCR and pronunciation, 24 December 2026

Synthetic screens rendered with known text, Windows OCR (Turkish), CPU. Letter case and dash style are ignored because they are not audible.

| Full-page test, 99 paragraphs | Character error | Paragraphs with an error | Median time |
| --- | --- | --- | --- |
| Previous single reading | 2.44% | 51 | 56 ms |
| Enlarged second reading | 0.29% | 13 | 70–87 ms |

The page test mixes six font and colour styles with sentences used during development and sentences kept apart. On 96 separate single-line images the merge step alone went from 7.60% to 0.92%. The gap recovery was tuned after seeing an error in that second set, so treat the final figure as optimistic. Photos, handwriting and stylised text were not measured. A misread such as `969` for `%9` remains.

Pronunciation: 309 English words spoken by EMA and transcribed by whisper.cpp base (English). Read as written, 168 were recognized. With the respelling dictionary, 206 were. Recognition of single words is noisy, so this is a comparison between two spellings and not an intelligibility score. No human listening test was done.

### PP-OCRv5 as a second opinion

Same method, new sentences and fonts. Models: `latin_PP-OCRv5_mobile_rec` and `PP-OCRv5_mobile_det` on onnxruntime, CPU.

| Test | Windows, enlarged second reading | With PP-OCRv5 |
| --- | --- | --- |
| Unseen difficult lines, 160 images (JPEG, blur, scaling, patterns, 9 px) | 9.36% | 1.34% |
| Full pages, 11–26 px, 99 paragraphs | 0.11%, 11 with an error | 0.01%, 1 with an error |
| Full pages, 10–11 px, 72 paragraphs | 46.40%, 63 with an error | 1.69%, 33 with an error |
| English lines, 32 images | 0.24%, 3 with an error | 0%, 0 with an error |

The first row was measured before the last corrections, so no tuning had seen it. The small-text pages were used to develop the row finding and are optimistic. PP-OCRv5 alone was worse than Windows on easy lines (0.76% against 0.39%), which is why the readings are merged.

Median time for a paragraph rose by about 60 to 120 ms at normal sizes. Very small text takes about 0.6 s, up to 1 s. No text was invented on 12 pictures without text. Photos, handwriting and real applications were not measured systematically.

### PP-OCRv6 and code reading

PP-OCRv6 small alone was not better than PP-OCRv5 latin on this Turkish screen text, and it found small rows less reliably (1.39% to 1.70% against 0.91% on difficult development lines). Voting letter by letter was better than either. Same code with and without PP-OCRv6:

| Test | PP-OCRv5 | PP-OCRv5 and v6 |
| --- | --- | --- |
| Difficult lines, three sets, 520 images | 0.67% | 0.56% |
| Small-text pages, two sets, 144 paragraphs | 1.98% | 1.58% |

One of the three line sets became slightly worse (0.59% to 0.72%). PP-OCRv6 medium was slower and not better. Median time for a normal paragraph is 30 to 50 ms above Windows OCR on an idle machine.

Reading: of 327 real lines, 68 had a sign name spoken that the text did not contain, now 3. Two of these are links that a later step shortens. Of 2,455 corpus inputs, 21 changed. Five sentences were spoken by EMA and transcribed by a local Whisper model without a sign name. No human listening test was done.

### Pictures

Qwen3-VL 4B (Q4_K_M, projector Q8) on llama.cpp b13683, Vulkan, RTX 5060 Laptop with 8 GB. Small sets made or chosen during development, so these are indications and not a benchmark.

| Test | Result |
| --- | --- |
| 24 Turkish captions rendered over photographs, character error | 23.9% ordinary recognition, 2.9% picture model |
| Text invented on 22 pictures without text | 0 |
| Kinds of place on one test page (images, backgrounds, canvas, video, icons, buttons, text, empty) | 19 of 20 recognised as the right kind; an empty spot beside a form label was taken for a picture |
| First description after a pause, with loading the model | about 4 to 6 s |
| Later descriptions | about 0.5 to 2 s |

Two of the 24 captions were partly cut off or lacked a visible comma, which counts against both readers. On even backgrounds ordinary recognition is better and stays in use.

Descriptions were compared by eye with 13 pictures and four pictures on public encyclopedia pages. The main subject was right in all of them. Details were not always: six cats became five in one crop, and the meaning of a road sign was guessed. Photographs of people and real applications other than a browser were not measured.

## Paragraphs with line breaks

A Chrome page with eleven known blocks was asked at 81 points through the daily reader (line breaks, messages with preserved line ends, empty lines, styled words, links, separate boxes, program code). Before, 41 answers were only a part of the paragraph and 15 were empty. With `block_text.py` 80 answers are the expected part: 69 whole paragraphs and 11 separate boxes, later sections or code lines, which are read on their own. One click on a code line reads the whole code block. On a second page with ordinary and deeply nested paragraphs all 72 answers are complete. The first question about a new point takes about 50 ms instead of 10 ms. Firefox, Word and PDF viewers were not measured.

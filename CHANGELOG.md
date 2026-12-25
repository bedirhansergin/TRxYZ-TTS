# Changelog

## Unreleased · Eriora integration

- A paragraph written on several lines is read whole in Chromium pages and apps. Chromium ends a UI Automation paragraph at every line break, so comments and messages were cut to the clicked line. New shared module `block_text.py` joins the lines; an empty line or another block still ends the paragraph and program code stays line by line. See [measurements](BENCHMARKS.md).
- The reader answers a click on the blank rest of a line with that paragraph, and OCR looks again at the full window width when a wide paragraph is cut at the edge of the picture.
- `v1`, `v5.2` and `ver. 3` are read as "versiyon". `F5`, `S25` and `M4` use the letter names people say, addresses such as `claude.ai` are read as words, and the DEL key is no longer taken for the Turkish verb.
- Names of several words with capitals, such as VS Code, reach the dictionary whole. English words made into Turkish verbs (`deployladım`) and endings with Turkish letters straight on the word (`shortcutları`) are recognized.
- ChatGPT, HTML, bypass and desktop were respelled after listening tests with EMA and a local recognizer. See [measurements](BENCHMARKS.md).
- About 8,500 frequent English words are read with their English sound inside Turkish sentences, with or without an apostrophe before the Turkish ending (`privacy policy`, `invoice'ı`, `streamerlar`). New shared module `english_words.py` and `english_words.json`.
- Words that are also Turkish (size, in, on, meme) are read as English only between clear English words. Forms such as `parti`, `pasta` and `listede`, which look like an English word with a Turkish ending, stay Turkish. Of the 50,000 most frequent Turkish word forms none of the ordinary Turkish words is changed by mistake in our check. See [measurements](BENCHMARKS.md).
- A host may pass its own phonetic engine to `read_english`; words missing from the list are then respelled from their IPA.
- The picture model stays ready however long nobody asks. It steps aside only when another program needs the graphics memory and comes back when there is room.
- Ctrl+Alt+D describes the picture under the pointer in Turkish and reads every word on it. Named buttons still give only their name and text is read as text. A second press gives a longer description.
- New shared module `picture.py` finds pictures from what the page declares or, for background images, canvases, videos and unlabelled images, from the pixels. It orders recognised words by row or column and talks to an optional local vision model.
- The model (Qwen3-VL 4B through llama.cpp) listens on this computer only with a random key, starts on first use. `scripts/get_vision.py` downloads it (3 GB) when you run it and checks SHA-256. Without it, text on pictures is still read.
- Words over a photograph are blurred before the model describes it. It otherwise reported things that were only written, such as a rainbow. See [measurements](BENCHMARKS.md).
- New reader shortcut Ctrl+Alt+F goes to what needs attention next: a missing or invalid form field, the next search result or the next heading. Shift goes back. It moves the focus and never presses anything.
- Ctrl+Alt+S tells only what changed when the same window is asked about again. The form overview now also counts fields below the visible part.
- New shared module `brief.py` words the answers of the reader's target (Ctrl+Alt+D) and window (Ctrl+Alt+S) shortcuts. The first press is short, a second press on the same thing gives the details.
- The target answer covers link destinations, a warning when a link shows a different site, field state, file details, shortcuts and text inside pictures. The window answer covers missing form fields, result counts, folder contents, progress and errors. Field contents are never part of the window answer.
- Names that mix letters and digits, such as `PP-OCRv6'nın`, `GPT-4o'nun` or `14santimetre`, are read as words with their suffix. The engine's normalizer used to spell them sign by sign, including "kesme" and "tire".
- A guard inside the speech engine reads whatever its normalizer would still spell. A sign is named only when it is the whole text.
- Capitals without a vowel, such as PP or CTC, are read by letter name. Pronunciation dictionary entries win.
- PP-OCRv6 small reads doubtful lines together with PP-OCRv5 and the two vote. Rows with skipped words inside are now noticed.
- Lines on which the Windows readings disagree, and all lines with digits, get a second opinion from PP-OCRv5 (optional, offline, CPU). The two readings are merged letter by letter. Digits of two readings are never mixed.
- Very small text that Windows reads only in pieces is found and read by PP-OCRv5. See [measurements](BENCHMARKS.md).
- `scripts/get_ppocr.py` downloads the two model files when you run it and checks their SHA-256. Without them nothing changes.
- Windows OCR now reads the chosen paragraph again at two enlarged scales and merges the readings word by word. Skipped words, often numbers, are recovered. See [measurements](BENCHMARKS.md).
- Breadcrumb separators such as `Ayarlar > Gizlilik` are read as a pause.
- Checked loanword respellings with EMA audio and a local recognizer. One entry was corrected and one removed.
- Added readable Turkish for suffixed clock times, time and year ranges, prices with kuruş, match scores, view counts, powers, Roman numeral rulers, titles, file names, handles, emoticons and star ratings.
- Added 308 original English loanword respellings for Turkish sentences. Suffixes are kept and user dictionary entries win.
- Links and Windows paths are shortened for speech. A dropped query or deep path is announced.
- English contractions now route to English. The optional Zeyrek hint no longer counts unknown or foreign words as Turkish.
- `sync-production.ps1` copies only shared modules. It previously included `queue.py`, which would have hidden the Python standard library module in the reader folder.
- Added Turkish suffix, list, clock, unit and identifier handling with 1,164 input and expected-output pairs.
- Added reading profiles, language explanations and keyboard navigation to the panel.
- Fixed a persistent audio buffer stall and a late-cancellation cache error.
- Documented the [EMA comparison](BENCHMARKS.md) and [independent review](docs/INCELEME.md).

## 0.2.0 preview (unreleased)

- Turkish and English project documentation and Apache-2.0 licensing.
- Experimental position-aware reading, local OCR, translation, speech recognition and guarded hotkeys.
- Experimental resource policy, persistent audio, CUDA graph and alternative runtime research.
- Expanded regression tests. Production accessibility and audio validation remain pending.

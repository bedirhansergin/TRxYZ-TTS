# Architecture / Mimari

Eriora separates text processing, speech engines, audio playback and accessibility adapters. The original Python package orchestrates independent speech models rather than training a foundational model.

- normalize, pronunciation, language: text preparation and routing.
- engine, frontend: speech engine adapters.
- queue, playback, audio_sink: audio lifecycle and experimental persistent output.
- accessibility, selection, reading, windows_ocr: experimental Windows content access.
- local_ai, local_tools, toz_translate: optional local assistive integrations.
- resources, gpu_graphs, supervised: experimental performance and recovery policies.

Optional integrations require explicit local dependencies and models. No production screen-reader compatibility is guaranteed.
## Turkish speech path

1. The queue carries a profile with each job. Language detection respects manual selection. The default is Turkish. Automatic routing can report the reason locally.
2. The Windows reader and this package share `eriora_text.py`. It recognizes protected spans, removes selected decoration and handles common identifiers. This module has no Windows or ML dependencies.
3. `turkish.py` applies context rules to prose. The diagnostic preview expands common numbers locally. EMA and LiteRT receive the remaining ordinary numbers through their own frontend. Diagnostic spelling and engine output may differ.
4. Playback keeps only allowlisted stock phrases in RAM. The persistent sink stages these until successful completion and bypasses the cache when a user dictionary exists.
5. Windows content extraction uses semantic selection before optional OCR. Never use screenshots as a workaround for password controls.

## Known limits and rollback

The standalone panel and the Windows reader remain separate hosts. A full Turkish morphological analyzer, NVDA coverage, Bluetooth listening tests, long-session memory tests and reliable interruption of in-flight synthesis remain open. The technical profile bypasses Eriora text conversion. A downstream engine may still transform text. Use short synthetic examples when reporting problems.

For a side-by-side trial, keep the last working checkout and its virtual environment. Close the preview and reopen the earlier launcher to roll back. This package does not replace the Windows logon task. Keep personal dictionaries outside the repository.

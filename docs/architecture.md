# Architecture / Mimari

TRxYZ-TTS separates text processing, speech engines, audio playback and accessibility adapters. The original Python package orchestrates independent speech models rather than training a foundational model.

- normalize, pronunciation, language: text preparation and routing.
- engine, frontend: speech engine adapters.
- queue, playback, audio_sink: audio lifecycle and experimental persistent output.
- accessibility, selection, reading, windows_ocr: experimental Windows content access.
- local_ai, local_tools, toz_translate: optional local assistive integrations.
- resources, gpu_graphs, supervised: experimental performance and recovery policies.

Optional integrations require explicit local dependencies and models. No production screen-reader compatibility is guaranteed.
# Upstream research / Kaynak arastirmasi (2026-12-18)

Candidates, not integrated or independently benchmarked:
- https://github.com/sewox/turkish-neural-tts : Apache-2.0 declared; Rust/ONNX, Turkish EMA and English Kokoro. Review exact revisions, NOTICE and dictionaries before reuse.
- https://github.com/mesutde/Hitabet-Turkce-TTS : MIT declared for application; model licenses separate. Portable packaging, loopback API, model verification, accessibility themes.
- https://huggingface.co/ozcancelik/ema-lightning-onnx : Apache-2.0 declared; three graphs and optional FP16 sound graph. Pin revision and verify hashes, output parity and training-data rights.
- https://github.com/canberk7/ema-lightning : reference streaming API and Playhead scheduler; compare installed version before changes.
- https://api.nvaccess.org/documentation/userGuide.html : audio device selection and ducking; separate NVDA adapter with license review.

Decision: keep Python reference engine; evaluate full ONNX in isolation before considering Rust migration. Model integrity verification is a dependency-free prerequisite, not a complete model manager. Trusted manifest provenance and immutable model storage are still required. No external code or weights copied.
# Eriora development phase 1

Free and offline-first core; no paid API or mandatory cloud service. Existing production installation is untouched.

Implemented in this branch: optional integer priority for pending speech jobs, FIFO within a priority, cooperative cancellation retained. Active playback is not forcibly interrupted by priority alone; existing replace behavior remains available.

Existing experimental modules: EMA, LiteRT, decoder ONNX, CUDA graph policy, resource probe, stock cache, normalization, language routing, translation, OCR, UIA, local AI and hotkeys. Their presence does not establish end-to-end functionality.

Next validation gates: complete ONNX inference and audio parity; resource and game profiles; physical Bluetooth playback; alternative voices and licenses; ASR/VAD; NVDA, browser and SAPI adapters; local API/MCP security; document reading; packaging and offline model verification; CI, SDK and accessible website/UI.

No model weights or external code redistributed. See model-licenses.json for unresolved training-data rights. No new external dependencies in this phase.
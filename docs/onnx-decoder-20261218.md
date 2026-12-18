# EMA decoder experiment, 2026-12-18

BEDO, RTX 5060 Laptop GPU, ONNX Runtime 1.32.0, EMA 1.1.2.
Existing local decoder.onnx and feeds.npz, ten repeats per mode.
CPU ordinary 548.5729 ms, binding 544.83675 ms, reused host 582.48365 ms.
CPU printed matching outputs but remote command timed out after output.
CUDA ordinary 26.81375 ms, binding 38.08075 ms, reused host 45.16225 ms.
CUDA resident run excluding transfers 40.30535 ms. Outputs matched;
CUDA command exited zero. CUDA and CPU providers both registered.
No per-node placement trace, acoustic quality test or end-to-end TTS timing.

CUDA initially failed with missing cublasLt64_13.dll. Existing Torch
2.11.0+cu130 libraries supplied CUDA 13 and cuDNN 9 via process-local PATH.
No driver, system PATH or production environment changes.
Prefer ordinary session.run for this fixture; do not generalize to all graphs.
Full ONNX engine and standalone redistribution remain unverified.
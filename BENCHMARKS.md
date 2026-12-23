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

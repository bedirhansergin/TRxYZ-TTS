# Eriora

[Turkce / Turkish](README.tr.md) | [License](LICENSE) | [Roadmap](ROADMAP.md)

**A Turkish-first, offline, open-source speech and digital accessibility platform.**

**Intelligence without barriers.**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE) [![Development preview](https://img.shields.io/badge/status-development_preview-orange)](https://github.com/bedirhansergin/TRxYZ-TTS/releases)

Formerly TRxYZ-TTS. The Python package and CLI retain their existing names for compatibility.

## Mission

Eriora aims to empower blind and low-vision people to use computers and digital content independently. It combines Turkish speech synthesis, language-aware text processing and local assistive technologies. Core functionality is designed to avoid mandatory paid APIs, subscriptions and continuous internet access.

## Features and maturity

- Turkish speech synthesis through the independent EMA Lightning engine, text normalization, pronunciation dictionaries and conservative language routing.
- Keyboard-oriented high-contrast GUI, speech queue, pause, resume and cancellation.
- Experimental Windows UI Automation, selected-text reading, OCR and configurable hotkeys.
- Experimental local translation, speech recognition, WASAPI audio, CUDA graphs, LiteRT and ONNX research.
- Local resource management and privacy-oriented architecture.

This is a development preview, not a production-ready screen reader. Bluetooth compatibility, end-to-end accessibility, visual descriptions and cross-platform support remain development goals. Offline use requires dependencies and models to be provisioned first.

## Getting started

Windows, Python 3.11-3.13 (CI targets):

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[ema]"
.\.venv\Scripts\python -m trxyz_tts --gui
```

For CUDA, follow the official PyTorch installation instructions. EMA may download models on first use. Optional Windows integration dependencies are available through the windows extra.

```powershell
python -m unittest discover -s tests -v
python -m trxyz_tts --help
```

See [experimental setup](docs/legacy-setup.md), [accessibility](ACCESSIBILITY.md), [benchmarks](BENCHMARKS.md) and [third-party notices](THIRD_PARTY_NOTICES.md).

## Principles and vision

Accessibility, privacy, affordability, efficient resource use and transparent development guide this project. Our long-term vision includes screen reading, intelligent translation, visual descriptions and computer interaction, with future support for additional languages and platforms.

## Architecture and feedback

See [architecture](docs/architecture.md). Report bugs and accessibility barriers through [GitHub Issues](https://github.com/bedirhansergin/TRxYZ-TTS/issues). Turkish and English feedback is welcome.

## Contributing

Developers, accessibility specialists, linguists and users are welcome. See [contribution guide](CONTRIBUTING.md) and [security policy](SECURITY.md).

## License

Apache-2.0 applies to original project code. Third-party models, datasets and dependencies retain their own terms. Model weights and personal recordings are not distributed.
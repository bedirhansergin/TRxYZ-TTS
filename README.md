# Eriora

[Türkçe](README.tr.md) · [Quick start](#quick-start) · [Accessibility](ACCESSIBILITY.md) · [Changelog](CHANGELOG.md) · [Apache 2.0](LICENSE)

**Turkish-first speech and keyboard-driven reading for Windows.** Development preview.

I’m a blind developer building Eriora on my own. When I read an update, I want to hear what changed. When I reach a checkbox, I need to know whether it’s checked. That distinction guides how I design and test this project.

## What you hear

| On screen | Turkish speech input |
| --- | --- |
| • **Yeni güncelleme** | Yeni güncelleme |
| Türkiye’nin | Türkiyenin |
| ☑ Bildirimler | işaretli kutu Bildirimler |
| 2560×1600 | iki bin beş yüz altmış çarpı bin altı yüz |
| 14:30'a kadar | saat on dört otuza kadar |
| server'ı restart et | sörvırı ristart et |
| II. Abdülhamid | ikinci Abdülhamid |
| 1.2M görüntülenme | bir virgül iki milyon görüntülenme |

Eriora prepares a separate copy for speech. The source stays intact. The engine can apply additional pronunciation rules. The examples show text processing, and audible results depend on the voice.

## Quick start

Use Windows and Python 3.11–3.13. From a checkout of this branch, run the following in PowerShell. The original TRxYZ-TTS package name is retained for compatibility.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[ema-preview,windows]"
.\.venv\Scripts\python -m trxyz_tts --gui
```

EMA may fetch model files on first use. Prepare them before going offline. For GPU support, follow the [PyTorch installation guide](https://pytorch.org/get-started/locally/). The interface is in Turkish.

1. Paste text into the focused field. Press **Ctrl+Enter** to interrupt the current job and read it.
2. Press **Escape** to stop. Use **Tab** and **Shift+Tab** to navigate.
3. Choose **Sade** for everyday reading, **Ayrıntılı** to retain more punctuation or **Teknik** to pass text through Eriora unchanged. The voice can still normalize input.
4. **Tanılama** previews routing and text preparation. It does not send the text to a service.

After a page summary, **Ctrl+Alt+Q** reads the previous section and **Ctrl+Alt+E** reads the next section. **Ctrl+Alt+D** gives a detailed description of the focused visual or control.

## Project status

The preview includes a pronunciation editor, language selection, queue controls and Turkish streaming. Windows content capture, translation, persistent audio and hardware acceleration are experimental. The separate Windows reader shares the text cleaner, notation rules and loanword dictionary. Its system-wide shortcuts are not installed by this package. Keep your existing screen reader available.

## Test and contribute

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
```

[Report a reading issue](https://github.com/bedirhansergin/TRxYZ-TTS/issues/new/choose) with a short invented example, the expected reading and what you heard. Please omit personal text, screenshots, recordings and logs. Feedback in Turkish or English is welcome.

[Architecture](docs/architecture.md) · [Benchmarks](BENCHMARKS.md) · [Roadmap](ROADMAP.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

Original code is licensed under Apache 2.0. Models, datasets and external packages have [separate terms](THIRD_PARTY_NOTICES.md). This repository includes no personal dictionaries or voice weights.


Screen OCR uses Windows. For small, blurred or patterned text, add the optional PP-OCR models (34 MB, offline after download) with `python scripts/get_ppocr.py`. This needs `onnxruntime`, `numpy` and `Pillow`.

Optional picture descriptions use a local vision model: `python scripts/get_vision.py` (3 GB, offline after download, about 4 GB of graphics memory once started; it makes room when another program needs it). Descriptions can be wrong in details such as counts.

Use `scripts/sync-production.ps1` to preview and distribute shared files to the daily Windows installation. Preview is the default. Live copying requires `-Apply`. Personal settings and pronunciation dictionaries stay outside the repository.

The canonical Windows shortcut map is kept in [windows_hotkeys.py](trxyz_tts/windows_hotkeys.py) and mirrored by the production low-level hook.

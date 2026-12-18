# TRxYZ-TTS
Türkçe öncelikli, çevrimdışı ve erişilebilir TTS için deneysel Python projesi.
**Durum:** Erken geliştirme (0.1.0-dev). EMA Lightning bağımsız bağımlılıktır; kendi geliştirdiğimiz model değildir.

## Başlatma
Python 3.11–3.13. Windows PowerShell:
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[ema]"
.\.venv\Scripts\python -m trxyz_tts --gui
```
CUDA için PyTorch'un resmi kurulum seçicisini kullanın. İlk EMA çalıştırması model indirebilir; çevrimdışı kullanım için model önceden hazır olmalıdır. Mevcut TTS ortamını değiştirmeyin. `--fast` deneysel EMA derleme/graph optimizasyonudur.
```powershell
python -m trxyz_tts "Mevcut Durum: OCR ve TV" --out deneme.wav
python -m unittest discover -s tests -v
python -m trxyz_tts --benchmark
```
GUI: metin, dil modu, seslendirme, duraklat/devam, durdurma ve kişisel sözlük. Tab ile gezinilebilir; ses çıkışı için sounddevice gerekir.
İngilizce motor isteğe bağlı Windows SAPI; İngilizce sesi kurulmuş olmalıdır. Türkçe metin hiçbir zaman sessizce İngilizce motora geçirilmez.
Kişisel sözlük ve sesler kullanıcı veri dizininde kalır. Model ağırlıkları ve ses kayıtları dağıtılmaz.
## Sınırlar
Windows UIA ve OCR isteğe bağlı bağımlılıklar gerektirir; ekran okuyucu/hotkey, görsel betimleme ve VoiceStudio klonlama henüz tam entegre değildir. Kalite denetimi metin/çıktı bütünlüğü kontrolüdür; telaffuz doğruluğu dinleme ve ASR ile ayrıca ölçülmelidir.
## Kaynaklar
- https://github.com/canberk7/ema-lightning
- https://github.com/canberk7/ema-lightning/blob/main/docs/api.md
- https://github.com/debpalash/VoiceStudio (ayrı uygulama, AGPL-3.0; model lisansları ayrı)
- https://github.com/ApoBen/ses-studyosu (alternatif proje, GPL-3.0)
- https://github.com/nvaccess/nvda
- https://pytorch.org/get-started/locally/
Önce lisans incelemesi yapılmadan başka depolardan kod, ağırlık veya veri kopyalanmaz.

## Experimental LiteRT / ONNX
See docs/experiments-20261211.md and docs/model-licenses.json. Use a separate .venv-litert and explicit local bundle; no automatic downloads. Fetch with scripts/fetch-litert.py and use --litert-bundle PATH. ONNX is a separate experiment, not an EMA ONNX backend.

See docs/results-20261211.md for measured results, limitations and reproduction scripts. Select --litert-cache-limit 1 for experimental low-memory mode; default EMA remains unchanged.

## Native CUDA Graph experimental profile
Use --device cuda --graph-mode bounded --graph-budget-mib 1024 --gui and select the model preparation button. Experimental LiteRT low-memory option: --litert-bundle PATH --litert-cache-limit 1 --litert-compact. See docs/results-20261211-full-engine.md for reproducible measurements and caveats.

## Phase 3 experimental audio and resource policy
Use --persistent-audio with --gui for shared WASAPI. Optional --adaptive chooses engine at startup; --supervised is an experimental native EMA worker. See docs/results-20261211-phase3.md for feature-by-feature results and limits.

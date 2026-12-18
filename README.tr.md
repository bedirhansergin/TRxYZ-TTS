# Eriora

[English](README.md) | [Lisans](LICENSE) | [Yol haritasi](ROADMAP.md)

**Türkçe öncelikli, çevrimdışı, açık kaynaklı seslendirme ve dijital erişilebilirlik platformu.**

**Engelsiz zekâ.**

Eski adı TRxYZ-TTS. Python paketi ve komut satırı adları uyumluluk için korunmaktadır.

## Projenin amacı

Eriora, özellikle görme engelli ve az gören bireylerin bilgisayarları ve dijital içerikleri bağımsız, hızlı ve verimli kullanabilmelerini sağlamak amacıyla geliştirilmektedir. Türkçe doğal seslendirme, akıllı metin işleme ve yerel yardımcı teknolojileri ortak bir altyapıda birleştirir. Temel işlevlerde ücretli API, abonelik ve sürekli internet bağlantısı zorunluluğunu ortadan kaldırmayı hedefler.

## Özellikler ve geliştirme durumu

- Bağımsız EMA Lightning motoruyla Türkçe seslendirme, metin normalizasyonu, telaffuz sözlüğü ve dil yönlendirme.
- Klavyeyle kullanılabilir yüksek kontrastlı arayüz, ses kuyruğu, duraklatma, devam ve iptal.
- Deneysel Windows UI Automation, seçili metin okuma, OCR ve kısayollar.
- Deneysel yerel çeviri, konuşma tanıma, WASAPI, CUDA graph, LiteRT ve ONNX araştırmaları.
- Yerel kaynak yönetimi ve gizlilik odaklı mimari.

Bu sürüm geliştirme önizlemesidir; tamamlanmış bir ekran okuyucu değildir. Bluetooth uyumluluğu, uçtan uca erişilebilirlik, görsel betimleme ve farklı platform desteği geliştirme hedefleridir. Çevrimdışı kullanım için bağımlılıklar ve modeller önceden hazırlanmalıdır.

## Kurulum

Windows, Python 3.11-3.13 (CI hedefleri):

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[ema]"
.\.venv\Scripts\python -m trxyz_tts --gui
```

CUDA için resmi PyTorch kurulum talimatlarını izleyin. EMA ilk çalıştırmada model indirebilir. Windows entegrasyon bağımlılıkları windows ek paketiyle kurulabilir.

```powershell
python -m unittest discover -s tests -v
python -m trxyz_tts --help
```

[Deneysel kurulum](docs/legacy-setup.md), [erişilebilirlik](ACCESSIBILITY.md), [performans](BENCHMARKS.md) ve [harici lisanslar](THIRD_PARTY_NOTICES.md).

## İlkeler ve vizyon

Erişilebilirlik, gizlilik, ekonomik erişim, düşük kaynak tüketimi ve şeffaf geliştirme önceliklidir. Uzun vadede ekran okuma, akıllı çeviri, görsel betimleme ve bilgisayar etkileşimini bir araya getirmek; farklı dillere ve platformlara genişlemek hedeflenmektedir.

## Mimari ve geri bildirim

[Mimari rehberi](docs/architecture.md). Hata ve erişilebilirlik sorunlarını [GitHub Issues](https://github.com/bedirhansergin/TRxYZ-TTS/issues) üzerinden bildirebilirsiniz.

## Katkı ve lisans

Geliştiricilerin, erişilebilirlik uzmanlarının, dilbilimcilerin ve kullanıcıların katkıları memnuniyetle karşılanır. [Katkı rehberi](CONTRIBUTING.md).

Özgün proje kodu Apache 2.0 lisanslıdır. Harici modeller, veri kümeleri ve bağımlılıklar kendi lisanslarına tabidir. Model ağırlıkları ve kişisel ses kayıtları dağıtılmaz.
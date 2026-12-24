# Eriora

[English](README.md) · [Kurulum](#kurulum) · [Erişilebilirlik](ACCESSIBILITY.md) · [Değişiklikler](CHANGELOG.md) · [Apache 2.0](LICENSE)

**Windows için Türkçe öncelikli seslendirme ve klavyeyle okuma uygulaması.** Geliştirme önizlemesi.

Görme engelli bir yazılımcıyım. Eriora’yı tek başıma geliştiriyorum. Bir güncelleme listesini dinlerken her satırda “madde işareti” duymak istemiyorum. Bir onay kutusuna geldiğimde ise kutunun işaretli olup olmadığını mutlaka bilmem gerekiyor. Eriora’nın okuma kurallarını günlük hayatta karşılaştığım bu ayrımlara göre tasarlıyorum.

## Eriora nasıl okur?

| Ekrandaki metin | Seslendirme için hazırlanan metin |
| --- | --- |
| • **Yeni güncelleme** | Yeni güncelleme |
| Türkiye’nin | Türkiyenin |
| ☑ Bildirimler | işaretli kutu Bildirimler |
| 2560×1600 | iki bin beş yüz altmış çarpı bin altı yüz |
| 14:30'a kadar | saat on dört otuza kadar |
| server'ı restart et | sörvırı ristart et |
| II. Abdülhamid | ikinci Abdülhamid |
| 1.2M görüntülenme | bir virgül iki milyon görüntülenme |

Ekrandaki metin korunur. Örnekler ses motoruna giden metni gösterir. Gerçek telaffuz seçilen sese göre değişebilir.

## Kurulum

Windows ve Python 3.11–3.13 kullanın. Bu dalı indirdikten sonra proje klasöründe PowerShell’i açın. Uyumluluk için Python paketinin eski adı korunuyor.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[ema-preview,windows]"
.\.venv\Scripts\python -m trxyz_tts --gui
```

EMA ilk kullanımda model dosyalarını indirebilir. Çevrimdışı kullanmadan önce bir deneme yapın. GPU desteği için [PyTorch kurulum rehberine](https://pytorch.org/get-started/locally/) bakın.

## İlk okuma

1. Açılışta odak metin alanındadır. Metni yapıştırın. **Ctrl+Enter** ile mevcut okumayı kesip yeni metni okutun.
2. **Escape** okumayı durdurur. **Tab** ileri, **Shift+Tab** geri gider. **Sıraya ekle** mevcut okumanın bitmesini bekler.
3. **Sade** günlük okuma içindir. **Ayrıntılı** daha fazla işareti korur. **Teknik** metni Eriora katmanında olduğu gibi geçirir. Ses motoru kendi kurallarını uygulayabilir.
4. **Tanılama** dil seçiminin gerekçesini ve örnek metin dönüşümünü gösterir. Bu işlem yereldir.

Sayfa özeti oluşturulduktan sonra **Ctrl+Alt+Q** önceki bölümü, **Ctrl+Alt+E** sonraki bölümü okur. **Ctrl+Alt+D** imlecin üzerindeki görsel veya kontrolü ayrıntılı olarak betimler.

## Durum ve sınırlar

Panelde telaffuz sözlüğü, dil seçimi, kuyruk denetimi ve Türkçe ses akışı bulunur. Windows’tan metin alma, çeviri, sürekli ses çıkışı ve donanım hızlandırma deneyseldir. Ayrı Windows okuyucusuyla metin temizleme kodu, okunuş kuralları ve alıntı sözcük sözlüğü ortaktır. Bu paket onun sistem genelindeki kısayollarını kurmaz. Günlük ekran okuyucunuzu kullanıma hazır tutun.

## Test ve katkı

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
```

[Okuma sorunu bildirirken](https://github.com/bedirhansergin/TRxYZ-TTS/issues/new/choose) kısa ve kurgu bir örnek, beklediğiniz okuma ve duyduğunuz sonucu yazın. Özel metin, ekran görüntüsü, ses kaydı veya günlük eklemeyin. Türkçe ve İngilizce geri bildirim gönderebilirsiniz.

[Mimari](docs/architecture.md) · [Ölçümler](BENCHMARKS.md) · [Yol haritası](ROADMAP.md) · [Katkı rehberi](CONTRIBUTING.md) · [Güvenlik](SECURITY.md)

Özgün kod Apache 2.0 lisanslıdır. Modeller, veri kümeleri ve harici paketler [kendi koşullarına](THIRD_PARTY_NOTICES.md) tabidir. Kişisel sözlükler ve ses ağırlıkları depoya dahil edilmez.


Ekran okuma Windows OCR kullanır. Küçük, bulanık veya desenli yazılar için isteğe bağlı PP-OCR modellerini `python scripts/get_ppocr.py` ile ekleyin. İndirme 34 MB, kullanım çevrimdışıdır. `onnxruntime`, `numpy` ve `Pillow` gerekir.

İsteğe bağlı resim betimleme yerel bir görüntü modeli kullanır: `python scripts/get_vision.py`. İndirme 3 GB, kullanım çevrimdışıdır, ilk resimden sonra yaklaşık 4 GB ekran kartı belleği kullanır, başka program belleğe ihtiyaç duyarsa yer açar. Sayı gibi ayrıntılarda yanılabilir.

Use `scripts/sync-production.ps1` to preview and distribute shared files to the daily Windows installation. Preview is the default. Live copying requires `-Apply`. Personal settings and pronunciation dictionaries stay outside the repository.

Windows kısayol eşlemesi [windows_hotkeys.py](trxyz_tts/windows_hotkeys.py) içinde tek yerde tutulur. Üretim okuyucusundaki düşük seviye kanca bu eşlemeyi takip eder.

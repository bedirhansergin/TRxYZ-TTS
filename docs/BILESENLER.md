# Eriora bileşen değerlendirmesi

23 Aralık 2026. Kod, model kartı ve eğitim verisi ayrı incelenir. Tablodaki lisans adları yayımlayanın bildirimidir. İncelenen modellerin eğitim verileri için ayrı bir dağıtım izni doğrulanmadı. Bu dalda model dosyası dağıtılmıyor.

| Bileşen | Kod | Ağırlık veya varlık | Karar |
| --- | --- | --- | --- |
| [EMA Lightning](https://github.com/canberk7/ema-lightning) | Apache-2.0 | [Apache-2.0](https://huggingface.co/canberkkkkkk/ema-lightning) | Yerel e7c96f2 önbelleği ile 1.1.2 ve 1.2.0 sınandı. Uzak modelin 1ff3873 sürümü ayrıca indirilmedi. |
| [normalizer-tr](https://pypi.org/project/normalizer-tr/) | Apache-2.0 | Ayrı ses modeli yok | 0.8.2 ve 0.11.1 denendi. Genel sayı açılımı motor katmanında kalır. |
| [trnorm](https://github.com/ysdede/trnorm) | Apache-2.0 | Ayrı ses modeli yok | ASR sonuçlarını karşılaştırma adayı. Okuma önüne ikinci genel dönüştürücü eklenmedi. |
| [Zemberek](https://github.com/ahmetaa/zemberek-nlp) | Modül ve veri koşulları ayrıca denetlenmeli | Sözlükler ayrı incelenmeli | Kök ve ek çözümleme karşılaştırması için aday. Java çalışma zamanı eklenmedi. |
| [VoxCPM2](https://github.com/OpenBMB/VoxCPM) | Apache-2.0 | [Apache-2.0](https://huggingface.co/openbmb/VoxCPM2) | 2 milyar parametreli temel model. Hız ve bellek ölçülmedi. |
| [Ahenk](https://huggingface.co/ozgurguler/ahenk-tts-tr) | VoxCPM uygulaması ayrıca gerekli | CC BY 4.0 adaptör | Türkçe aday. Temel model koşulları ve atıf ayrıca takip edilmeli. |
| [Antalia Mini](https://huggingface.co/cloud0day3/antalia-mini) | Çalıştırıcı ayrı doğrulanmalı | Apache-2.0 kartı | Yerel kalite ve gecikme sınanmadı. |
| [Kokoro](https://github.com/hexgrad/kokoro) | Apache-2.0 | [Apache-2.0](https://huggingface.co/hexgrad/Kokoro-82M) | İngilizce karşılaştırma adayı. Türkçe varsayılan yapılmadı. |
| [Piper](https://github.com/OHF-Voice/piper1-gpl) | GPL-3.0 | Her sesin kartı ayrı | Kurulu okuyucudaki Türkçe ve İngilizce seslerin sentezi denendi. Bu pakete kod veya model eklenmedi. |
| [VoiceStudio](https://github.com/VoiceStudio-Labs/VoiceStudio) ve [RVC](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI) | AGPL-3.0 ve MIT | Modele ve ses iznine bağlı | Çevrim içi servis veya ses dönüştürme zinciri eklenmedi. |

[ONNX Runtime](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider) MIT lisanslıdır. CUDA Graphs için sabit giriş ve çıkış adresleri ile şekiller önemlidir. Değişken uzunlukta okumalarda bellek sınırları yeniden sınanmalıdır. [TensorRT-RTX](https://docs.nvidia.com/deeplearning/tensorrt-rtx/latest/installing-tensorrt-rtx/installing.html) NVIDIA koşullarına bağlıdır. [LiteRT](https://ai.google.dev/edge/litert) adayının kod koşulları, dönüştürülen modelin koşullarından ayrıdır. Yeni hızlandırma etkinleştirilmedi. Önceki deneyler için [ölçümlere](../BENCHMARKS.md) bakın.

[TDK noktalama rehberi](https://yazim.tdk.gov.tr/content/09-noktalama-isaretleri.html) yazılı biçim için başvuru kaynağıdır. Konuşma girdisinde özel ad ve ek birleşebilir. Ekrandaki yazım korunur. [Windows erişilebilirlik arayüzleri](https://learn.microsoft.com/windows/win32/winauto) için yerel seçim deneyi yapıldı. MSAA, tarayıcılar, Office ve NVDA birlikte kullanım sonuçları henüz doğrulanmadı.

[Önceki lisans envanteri](model-licenses.json) 11 Aralık tarihli anlık kayıttır. Güncel adaylar için bu notu da inceleyin.

## Son ekleme

[Zeyrek 1.1.0](https://pypi.org/project/zeyrek/) MIT lisanslı ve Windows üzerinde Python 3.13 ile kuruldu. Zeyrek-RS ikilisi yaklaşık 24 MB paket indirdi. Dört kısa örnekte ilk çözümleme yaklaşık 0,12–1,02 ms sürdü. Üretim yönlendiricisine yalnızca mevcut Türkçe kanıtı olan metinlerde isteğe bağlı morfoloji ipucu eklendi. İngilizce deneme cümlesi tekrar İngilizce kaldı. Zeyrek metni değiştirmiyor, yalnızca dil kararını destekliyor.

## Zemberek ve Zeyrek kararı

[Zemberek-NLP](https://github.com/ahmetaa/zemberek-nlp) yaklaşık 1.400 yıldızlı, Apache-2.0 lisanslı ve morfoloji, normalizasyon, sözcük üretimi ve bağımlılık çözümleme modülleriyle daha kapsamlıdır. Ancak Java ve Maven çalışma zamanı ister. Bu Windows Python kurulumunda Java/Maven yok ve Zemberek’i ayrı süreç olarak çalıştırmak ilk okuma gecikmesini, dağıtım boyutunu ve hata yüzeyini artırır.

[Zeyrek](https://pypi.org/project/zeyrek/) Zemberek morfoloji yaklaşımının Python/Rust portudur. MIT lisanslıdır, Windows wheel’i vardır ve mevcut EMA/Piper Python sürecine doğrudan eklenir. Bu nedenle aynı metin yolunda iki analizörü çalıştırmak yerine Zeyrek seçildi. Zemberek’in normalizasyon veya sözcük üretimi modülleri için ayrıca doğrulanmış bir ihtiyaç oluşmadıkça Java bağımlılığı eklenmeyecek.
[//]: # (TTS research appendix)

## Güncel Türkçe TTS taraması · 23 Aralık 2026

| Aday | Lisans | Bulgular | Eriora kararı |
| --- | --- | --- | --- |
| [EMA-TTS](https://huggingface.co/canberkkkkkk/ema-tts) | Apache-2.0 | 65M parametre, 48 kHz ve yayınlanan Türkçe değerlendirmede düşük WER/CER. | Mevcut EMA Lightning yoluyla karıştırılmadı. Ayrı ağırlık ve giriş hattı olarak sonraki karşılaştırma adayı. |
| [FreyaTTS-small](https://huggingface.co/freyavoice/freya-tts-small) | Apache-2.0 | 183M parametre, 48 kHz, tek ses, yaklaşık 733 MB ağırlık. | Ayrı ortamda incelenecek. Günlük anında okuma için ilk parça süresi ve VRAM ölçülmeli. |
| [Yazgı TTS 1](https://huggingface.co/erkamk/yazgi-tts-1) | Apache-2.0 | Sekiz ses ve sayılar/adresler için güçlü model kartı iddiaları. | Ağırlık indirilmedi. Gerçek cihaz ölçümü olmadan varsayılan yapılmadı. |
| [Enpe AI TTS](https://huggingface.co/Enpeai/enpe-ai-tts) | Apache-2.0 | 26,3M parametre, dokuz ses, ONNX ve çevrimdışı tarayıcı hattı. | Küçük model adayı. Model kartı bağımsız dinlemeyle doğrulanmalı. |
| [tiny-voca-turkish](https://huggingface.co/oddadmix/tiny-voca-turkish) | Kod Apache-2.0, eSpeak NG bağımlılığı GPL-3.0 | Küçük CPU modeli ve kapsamlı Türkçe sayı/ek normalizasyonu. | GPL bağımlılığı nedeniyle çekirdeğe eklenmedi. |
| [Pocket TTS Turkish](https://huggingface.co/alperiox/pocket-tts-turkish) | Model koşulları ayrıca incelenmeli | CPU ve ses referansı gerektiren öğrenci model. | Günlük okuma için referans ses bağımlılığı nedeniyle varsayılan yapılmadı. |

Bu turda Freya, Yazgı ve Enpe için metadata ve lisans taraması yapıldı. Ağırlık indirme ve üretim motoru değişikliği yapılmadı. Mevcut EMA 1.2.0 korunuyor.

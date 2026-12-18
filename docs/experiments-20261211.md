# 11 Aralık 2026 deney dalı
- Mevcut main ve üretim SmartBilingualReader değişmeden kalır.
- EMA 1.1.2'nin kamuya açık say/stream API'si ayrı normalizasyon kapatma seçeneği vermiyor; yazılı biçimde sayı/tarih dönüşümü artık yalnızca motorun kendi normalizer-tr katmanına bırakılır. Kişisel sözlük önce uygulanır. 500 sentetik vaka, gerçek normalizer mevcutsa aynı 500 girişin upstream oracle karşılaştırması. Bu test sesli telaffuz doğruluğunu kanıtlamaz.
- LiteRT ayrı, opt-in CPU backend; dört TFLite grafiği ve NPZ, sabit revizyon ve hash doğrulaması. Host kodu depoya kopyalanmaz. SHA-1 Git blob kimliği host/config için, SHA-256 ağırlıklar için. NumPy RNG ile PyTorch gerektirmez; aynı seed için bire bir dalga biçimi beklenmez. Akış şu an cümle/parça seviyesinde.
- ONNX deneyinde normal session.run ve I/O Binding karşılaştırılır; kopyalama/kurulum dahil, aynı çıktı kontrolü, sıcak medyan, CPU/GPU açıkça ayrılır. EMA ONNX grafiği bulunmadığından sentetik kontrol EMA hızlanması sayılmaz.
- Hedef: LiteRT süreç tepe RSS en az %30 düşük; GPU ONNX EMA sıcak uçtan uca medyanında en az %15 iyileşme. Bunlar testten önce vaat değildir.
- Lisans: manifestoda kaynak, revizyon, kod/ağırlık/veri ayrı. Belirsiz veri hakları veya revizyonlar açıkça kaydedilir.
- Kaynaklar: https://huggingface.co/litert-community/EMA-Lightning-LiteRT ; https://github.com/canberk7/ema-lightning/blob/main/docs/api.md ; https://onnxruntime.ai/docs/performance/tune-performance/iobinding.html ; https://pypi.org/project/ai-edge-litert/2.4.1/

Shared interpreter cache: one LiteRT interpreter per graph file, serial signature invocation. Legacy comparison via --legacy-cache; no performance claim without measurement.

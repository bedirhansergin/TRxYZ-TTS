# Eriora bağımsız inceleme raporu

23 Aralık 2026, temel sürüm `65973ef`. Bulgular bu sürüme aittir. Sonraki düzeltmeler için aynı koşullarda yeniden test gerekir.

## Tekrarlanan hatalar

1. **Ses akışı kilitlenebilir.** `audio_sink.py` içindeki `PersistentAudio.push`, parçanın tamamı sığana dek bekliyor. Geri çağırım ise başlangıç eşiğine ulaşmadan tüketmiyor. Kesintiler sonrasında eşik büyüdüğünde bu iki koşul birlikte sağlanamayabilir. Sahte aygıtta 1000 Hz, sınır 200, eşik 160, doluluk 120 ve yeni parça 100 örnekle denendi. Yirmi geri çağırımın ardından doluluk hâlâ 120 idi. Üretici 100 ms içinde dönmedi. İptalle serbest kaldı. Boş alan kadar yazıp kalanı sonraki döngüde sürdürmek gerekir.
2. **Geç iptal önbelleğe yansımıyor.** `PersistentPlayback._play_segment` tamamlanan sentezi çıkış onayından önce saklıyor. Sahte motorla “Hazır” için 10 adet float32 örnek üretildi. Gönderim başarılı, `finish` sonucu olumsuz olduğunda RAM önbelleğinde 40 bayt kaldı. Önceki başarılı kayıtları koruyarak yeni kayıtları yalnızca iş başarılı bittiğinde eklemek gerekir. Deneme kişisel veri içermedi. Bu önbellek beş sabit ifadeyle sınırlı.

## Erişilebilirlik ve iptal

- Gizli Tk penceresinde sınıf bağları sorgulandı. Düzenlenebilir metinde Tab sekme karakteri ekliyor, Ctrl+Tab sonraki denetime geçiyor. Panelde bu bilgiyi görünür ve okunabilir kılın veya Tab ile doğrudan geçiş sağlayın.
- Panelde Oku işlemi sıraya eklerken Ctrl+Enter önceki okumayı durduruyor. Farkı düğme adlarında belirtin. Escape durdurmaya bağlı.
- Standart çıkışta motorun sonraki parçayı üretmesi veya WAV kaydının bitmesi gecikirse eski iş tek işçiyi tutabilir. İptal işareti motorun bekleyen çağrısını kesmiyor. Gerçek aygıt gecikmesi ölçülmedi.
- `lab_bindings` yalnızca Ctrl+Alt+Shift+F9 ve F10 tanımlıyor. Üretim fare ve klavye komutları için bu dosya tek başına eşdeğerlik kanıtı sağlamıyor.

## Denetim kapsamı

Python unittest keşfiyle `test_stream_safety.py` ve `test_stock_cache.py` ayrı ayrı geçti. İki ek bellek içi deney yukarıdaki hataları gösterdi. Bu deneylerde hoparlör, Bluetooth, NVDA, Magnifique ve gerçek Windows kısayolları kullanılmadı. Üretim uygulaması değiştirilmedi.

## Düzeltme sonrası doğrulama

Geliştirme dalında boş tampon alanı kadar yazma ve iş başarıyla bitince önbelleğe aktarma uygulandı. Bekleyen sabit ifadeler için iş başına en çok 2 MiB ek RAM önbelleği kullanılıyor. Kişisel sesler kalıcı depolanmıyor.

Aynı sahte aygıt koşullarında tampon önce 200 örneğe ulaştı. Tek geri çağırım 20 örneği tüketti. Üretici kalan 20 örneği yazdı ve 100 ms bekleme sınırı içinde tamamlandı. Ayrı regresyon testi 220 örneğin sırasını da doğruladı. Geç iptal deneyinde önbellek 0 bayt kaldı. Başarılı eski kaydı koruma, yeniden kullanma ve kişisel örneği dışlama sınandı. İki test dosyasındaki üç test de geçti. İncelemeyi yapan kişi bu iki düzeltmeyi de uyguladı. Düzeltmeler ayrıca başka bir incelemeden geçirilmedi.

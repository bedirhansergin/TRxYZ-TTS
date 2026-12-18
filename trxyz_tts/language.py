"""Conservative Turkish-first routing; explicit language choices always win."""
import re
import unicodedata

TR=set("ve bir bu şu o için ile değil var yok mevcut durum arkaplan siyah yazı ayar ayarlar güncel uygulama dosya aç kapat merhaba türkçe teşekkür şimdi sonra önce lütfen hazır tamam hata uyarı işlem işlemi bağlantı bilgisayar bilgisayarınız dosyayı pencere pencereyi düğme düğmeye tıklayın kaydet kaydedildi sürüm dil ses seviyesi güncelleme açık kapalı seç seçim devam durdur tekrar yardım bulunamadı bağlı geçerli yeni eski".split())
TR_ASCII=set("icin degil su yazi guncel ac turkce tesekkur simdi lutfen hazir islem islemi baglanti bilgisayariniz dosyayi acmak pencereyi dugme dugmeye tiklayin surum sec secim guncelleme acik kapali bagli".split())
EN=set("the and is are this that you your with from open close settings current status background black please hello world can cannot could should would will not to of in on at for a an be been was were has have had click press select save button file window device error ready connected update finished available read continue stop".split())
# Strong function words, not technical nouns that also appear in Turkish UI.
EN_STRONG=set("the and is are this that you your with from please can cannot could should would will not to of in on at for a an be been was were has have had".split())
# Ambiguous short English fragments remain Turkish unless explicitly requested.
def route(text,mode="tr"):
    if mode in ("tr","en"):return mode
    if mode!="auto":raise ValueError("Bilinmeyen dil modu")
    text=unicodedata.normalize("NFC",text)
    # URLs, mail addresses and paths are not evidence for a language.
    text=re.sub(r"(?i:https?://[^\s]+|[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}|\b[A-Z]:\\[^\s]+)"," ",text)
    lower=text.lower().replace("\u0307","")
    words=re.findall(r"[^\W\d_]+",lower,re.UNICODE)
    if any(c in lower for c in "çğıöşü") or any(w in TR or w in TR_ASCII for w in words):return "tr"
    if len(words)>=3 and sum(w in EN_STRONG for w in words)>=2:return "en"
    # Imperative English UI instructions with at least three recognized words.
    if len(words)>=4 and words[0] in {"click","press","select","open","close","save","read"} and sum(w in EN for w in words)>=3:return "en"
    return "tr"

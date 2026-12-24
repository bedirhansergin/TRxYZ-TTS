"""Conservative Turkish-first routing; explicit language choices always win."""
import re
import unicodedata

TR=set("ve bir bu şu o için ile değil var yok mevcut durum arkaplan siyah yazı ayar ayarlar güncel uygulama dosya aç kapat merhaba türkçe teşekkür şimdi sonra önce lütfen hazır tamam hata uyarı işlem işlemi bağlantı bilgisayar bilgisayarınız dosyayı pencere pencereyi düğme düğmeye tıklayın kaydet kaydedildi sürüm dil ses seviyesi güncelleme açık kapalı seç seçim devam durdur tekrar yardım bulunamadı bağlı geçerli yeni eski".split())
TR_ASCII=set("icin degil su yazi guncel ac turkce tesekkur simdi lutfen hazir islem islemi baglanti bilgisayariniz dosyayi acmak pencereyi dugme dugmeye tiklayin surum sec secim guncelleme acik kapali bagli".split())
EN=set("the and is are this that you your with from open close settings current status background black please hello world can cannot could should would will not to of in on at for a an be been was were has have had click press select save button file window device error ready connected update finished available read continue stop".split())
# Strong function words, not technical nouns that also appear in Turkish UI.
EN_STRONG=set("the and is are this that you your with from please can cannot could should would will not to of in on at for a an be been was were has have had".split())
# Ambiguous short English fragments remain Turkish unless explicitly requested.
# Contractions that Turkish apostrophe suffixes cannot produce.
CONTRACTION=re.compile(r"\b(?:(?:do|does|did|is|are|was|were|has|have|had|ca|wo|could|should|would)n['’]t|(?:i|you|we|they)['’](?:m|re|ve|ll|d)|(?:he|she|it|that|there|what|who|where|how|let|here)['’](?:s|ll))\b")
def explain(text,mode="auto"):
    if mode in ("tr","en"):return mode,"elle seçildi"
    if mode!="auto":raise ValueError("Bilinmeyen dil modu")
    text=unicodedata.normalize("NFC",text)
    # URLs, mail addresses and paths are not evidence for a language.
    text=re.sub(r"(?i:https?://[^\s]+|[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}|\b[A-Z]:\\[^\s]+)"," ",text)
    lower=text.lower().replace("\u0307","")
    words=re.findall(r"[^\W\d_]+",lower,re.UNICODE)
    try:
        from .turkish_morphology import turkish_hint
        if turkish_hint(text):
            return "tr","Türkçe morfoloji ipucu"
    except Exception:
        pass
    if re.search(r"(?i)\w[’'](?:da|de|dan|den|nin|nın|nu[n]?|nün|ya|ye)\b", lower):return "tr","Türkçe ek"
    if any(c in lower for c in "çğıöşü") or any(w in TR or w in TR_ASCII for w in words):return "tr","Türkçe sözcük veya harf"
    if CONTRACTION.search(lower):return "en","İngilizce kısaltma"
    if len(words)>=3 and sum(w in EN_STRONG for w in words)>=2:return "en","İngilizce cümle"
    # Imperative English UI instructions with at least three recognized words.
    if len(words)>=4 and words[0] in {"click","press","select","open","close","save","read"} and sum(w in EN for w in words)>=3:return "en","İngilizce komut"
    return "tr","belirsiz, Türkçe varsayılan"

def route(text,mode="tr"):
    return explain(text,mode)[0]

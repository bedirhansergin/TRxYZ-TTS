import tempfile
import unittest
from pathlib import Path

from trxyz_tts.eriora_text import clean
from trxyz_tts.language import explain
from trxyz_tts.turkish import spoken_tr

NAMES = {
    "Türkiye":"nin", "İstanbul":"da", "Ankara":"ya", "Ahmet":"in",
    "Atatürk":"ün", "İzmir":"den", "Duru":"nun", "Burak":"tan",
    "Ece":"ye", "Gül":"ün", "Deniz":"de", "Zeynep":"ten",
    "Çorum":"da", "Bolu":"ya", "Muş":"ta", "Eskişehir":"den",
    "Ömer":"in", "Iğdır":"da", "Ülkü":"nün", "Bursa":"ya",
}


def examples():
    for stem, suffix in NAMES.items():
        for mark in "'’‘´ʼ＇`":
            for prefix in ("", "• ", "## ", "○ ", "◆ ", "▪ ", "→ ", "✨ "):
                yield prefix+stem+mark+suffix, stem+suffix
    yield from [
        ("• Yeni güncelleme yayımlandı.", "Yeni güncelleme yayımlandı."),
        ("**Önemli bilgiler**", "Önemli bilgiler"),
        ("2026'da", "iki bin yirmi altıda"), ("5'inci","beşinci"),
        ("3'üncü","üçüncü"), ("4'üncü","dördüncü"),
        ("TBMM'nin","te be me menin"), ("RTX 5060'ın","ar ti eks beş bin altmışın"),
        ("GitHub'da","GitHabda"), ("ChatGPT'nin","Çet Ci Pi Tinin"),
        ("Windows'un","Vindovsun"), ("%25","yüzde yirmi beş"), ("Yüzde 25","yüzde yirmi beş"),
        ("1.250 TL","bin iki yüz elli Türk lirası"),
        ("12,5 kg","on iki virgül beş kilogram"),
        ("23.12.2026","yirmi üç aralık iki bin yirmi altı"),
        ("10–15 dakika","on ila on beş dakika"),
        ("2560×1600","iki bin beş yüz altmış çarpı bin altı yüz"),
        ("120 Hz","yüz yirmi hertz"), ("50 Mbps","saniyede elli megabit"),
        ("3/4 litre","dörtte üç litre"), ("3/4","3/4"),
        ("2-1 maç skoru","iki bir maç skoru"),
        ("4,5/5 puan","beş üzerinden dört virgül beş puan"),
        ("192.168.1.1","yüz doksan iki nokta yüz altmış sekiz nokta bir nokta bir"),
        ("v1.2.3","sürüm bir nokta iki nokta üç"),
        ("Sayfa 3/4","toplam dört sayfa, sayfa üç"),
        ("0500 000 00 00","sıfır beş sıfır sıfır sıfır sıfır sıfır sıfır sıfır sıfır sıfır"),
        ("14:30","saat on dört otuz"), ("RTX 5060","ar ti eks beş bin altmış"),
        ("02:35 video süresi","iki dakika otuz beş saniye video süresi"),
        ("☐ Kaydet","işaretsiz kutu Kaydet"), ("☑ Etkin","işaretli kutu Etkin"),
        ("⚠ Hata!!!","uyarı Hata!"), ("I\u0307z\u200bmir","İzmir"),
        ("2+3=5","iki artı üç eşittir beş"), ("USB belleği aç","yu es bi belleği aç"),
        ("Merhaba. "*100, ("Merhaba. "*100).strip()),
    ]
    for literal in (r"C:\USB\2026\GitHub", "https://site.test/USB/123?q=4",
                    "test@GPU.org", "don't", "I'm",
                    "git checkout -- 123", "print('GPU  123')", "`2*3`"):
        yield literal,literal


class Turkish(unittest.TestCase):
    def test_cases(self):
        cases=list(examples())
        self.assertGreaterEqual(len(set(x for x,_ in cases)),1000)
        with tempfile.TemporaryDirectory() as d:
            for text, expected in cases:
                with self.subTest(text=text):
                    self.assertEqual(spoken_tr(text,Path(d)/"none.json"),expected)

    def test_profiles(self):
        raw="• **USB**"
        self.assertEqual(spoken_tr(raw,profile="technical"),raw)
        self.assertEqual(clean(raw,"detail"),raw)
        self.assertEqual(clean("☑ Kabul"),"☑ Kabul")
        self.assertEqual(clean("- 5 + 2"),"- 5 + 2")

    def test_route(self):
        for raw,lang in [("The file is ready","en"),("The file is GitHub'da","tr"),
                         ("Yeni update geldi","tr"),("Baglantiyi dene","tr")]:
            self.assertEqual(explain(raw)[0],lang)

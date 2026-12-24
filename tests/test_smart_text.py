import tempfile
import unittest
from pathlib import Path

from trxyz_tts.language import explain
from trxyz_tts.normalize import number
from trxyz_tts.pronunciation import save_rules
from trxyz_tts.smart_text import attach, enrich, loanwords, read_loanwords, spoken_links
from trxyz_tts.turkish import spoken_tr

SPOKEN = [
    ("14:30'a kadar", "saat on dört otuza kadar"),
    ("09:00'dan sonra", "saat dokuzdan sonra"),
    ("Saat 17:04'e kadar", "Saat on yedi sıfır dörde kadar"),
    ("00:00'da başlar", "gece yarısında başlar"),
    ("09:00-18:00 arası", "saat dokuz ile on sekiz arası"),
    ("1.250,50 TL'ye düştü", "bin iki yüz elli Türk lirası elli kuruşa düştü"),
    ("24.12.2026'da", "yirmi dört Aralık iki bin yirmi altıda"),
    ("2024-2026 yılları arasında", "iki bin yirmi dört ile iki bin yirmi altı yılları arasında"),
    ("0(212) 555 44 33", "sıfır iki yüz on iki, beş yüz elli beş, kırk dört, otuz üç"),
    ("Galatasaray 3-1 Fenerbahçe", "Galatasaray üç bir Fenerbahçe"),
    ("maç 90+3'te döndü", "maç doksan artı üçte döndü"),
    ("1.2M görüntülenme", "bir virgül iki milyon görüntülenme"),
    ("5 B takipçi", "beş bin takipçi"),
    ("3²=9", "üç üzeri iki eşittir dokuz"),
    ("5x5=25", "beş çarpı beş eşittir yirmi beş"),
    ("II. Abdülhamid", "ikinci Abdülhamid"),
    ("XIV. Louis", "on dördüncü Louis"),
    ("2. Dünya Savaşı", "ikinci Dünya Savaşı"),
    ("Sn. Ahmet Bey", "Sayın Ahmet Bey"),
    ("M.Ö. yazıldı", "milattan önce yazıldı"),
    ("ABC A.Ş.'nin", "ABC anonim şirketinin"),
    ("Haber | Spor", "Haber, Spor"),
    ("report_final_v2.pdf", "report final v iki nokta pe de fe"),
    ("@ahmet_can yazdı", "et ahmet can yazdı"),
    ("harika :)", "harika gülümseme"),
    ("★★★★☆", "beş üzerinden dört yıldız"),
    ("çoooook güzel", "çook güzel"),
]
UNCHANGED = [
    "3-4 kişi geldi", "Ekim 3-1 Kasım", "TR-2024-15", "25 M kablo", "Oran 1:2 olmalı",
    "Sonuç 5. Lütfen devam et", "Yaşım 30. Kişisel bilgiler", "Av. mevsimi", "Almanya (2)",
    "test@ornek.com", "x = 5", "19.99.2026'da", "Merhaba dünya",
]


class SmartText(unittest.TestCase):
    def test_spoken_forms(self):
        for raw, expected in SPOKEN:
            with self.subTest(raw=raw):
                self.assertEqual(enrich(raw, number), expected)

    def test_ambiguous_text_is_left_alone(self):
        for raw in UNCHANGED:
            with self.subTest(raw=raw):
                self.assertEqual(enrich(raw, number), raw)

    def test_second_pass_changes_nothing(self):
        for raw, _ in SPOKEN:
            once = enrich(raw, number)
            with self.subTest(raw=raw):
                self.assertEqual(enrich(once, number), once)

    def test_suffix_follows_the_heard_word(self):
        for word, suffix, expected in [("dört", "e", "dörde"), ("otuz", "a", "otuza"), ("üç", "de", "üçte"),
                                       ("altı", "nın", "altının"), ("sörvır", "ı", "sörvırı")]:
            self.assertEqual(attach(word, suffix), expected)

    def test_loanwords(self):
        self.assertEqual(read_loanwords("Lütfen update'i indir"), "Lütfen apdeyti indir")
        self.assertEqual(read_loanwords("Serverlar kapalı"), "sörvırlar kapalı")
        self.assertEqual(read_loanwords("update", {"update"}), "update")
        self.assertTrue(all(k == k.casefold() and v.strip() for k, v in loanwords().items()))
        # Everyday Turkish words that look English must never be respelled.
        self.assertFalse({"file", "on", "in", "an", "at", "ay", "pat", "site", "not", "test", "link"} & set(loanwords()))

    def test_user_dictionary_wins(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "dict.json"
            save_rules({"update": "güncelleme"}, path)
            self.assertEqual(spoken_tr("Yeni update geldi", path), "Yeni güncelleme geldi")

    def test_links_and_paths(self):
        self.assertEqual(spoken_links("https://www.ornek.com.tr/yardim-merkezi?x=1 sayfası", number),
                         "ornek nokta kom nokta te re bölü yardim merkezi, bağlantının devamı var sayfası")
        self.assertEqual(spoken_links(r"C:\Users\belge.txt", number), "C sürücüsü ters bölü Users ters bölü belge nokta te iks te")
        self.assertEqual(spoken_links("bağlantı yok", number), "bağlantı yok")

    def test_english_contractions(self):
        for raw in ("Don't close this", "Let's go!", "It's ready"):
            self.assertEqual(explain(raw)[0], "en")
        self.assertEqual(explain("Ali'nin dosyası")[0], "tr")


if __name__ == "__main__":
    unittest.main()

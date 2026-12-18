import unittest
from trxyz_tts.language import route
class ExtendedLanguage(unittest.TestCase):
    def test_ascii_turkish(self):
        for s in ("Bilgisayariniz hazir, open the file","Dosyayi acmak icin click the button","Guncelleme tamamlandi","Lutfen the settings ekranini ac","Ses seviyesi 30","Mevcut durum: Windows Settings"):
            with self.subTest(s=s):self.assertEqual(route(s,"auto"),"tr")
    def test_english_ui(self):
        for s in ("Press the button to open the file.","Your computer is connected to the internet.","Do not close this window.","Click the OK button.","The file was not saved.","Open the current settings.","This is the current status."):
            with self.subTest(s=s):self.assertEqual(route(s,"auto"),"en")
    def test_ambiguous_and_links(self):
        self.assertEqual(route("Windows Settings","auto"),"tr")
        self.assertEqual(route("https://example.org/the-and-is","auto"),"tr")
        self.assertEqual(route("Mevcut durum: https://example.org/the-and-is","auto"),"tr")
    def test_explicit(self):
        self.assertEqual(route("Türkçe metin","en"),"en")
        self.assertEqual(route("The file is ready","tr"),"tr")

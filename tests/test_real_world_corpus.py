import unittest

from trxyz_tts.turkish import spoken_tr
from trxyz_tts.mixed_language import segments


class RealWorldCorpusTests(unittest.TestCase):
    """Regression corpus drawn from everyday web, office and technical text."""

    def test_boundaries_and_symbols(self):
        text = "Başlık: Eriora\n\n• Birinci madde\n• İkinci madde\n☑ Tamamlandı. ⚠ Dikkat!"
        out = spoken_tr(text)
        self.assertIn("Birinci madde", out)
        self.assertIn("İkinci madde", out)
        self.assertNotIn("☑", out)
        self.assertNotIn("⚠", out)

    def test_realistic_numbers_dates_units(self):
        out = spoken_tr(
            "14:30'da toplantı var; %25 indirim, 1.234,56 TL ve 2,5 GB veri kaldı."
        )
        for expected in ("saat", "yüzde", "Türk lirası", "gigabayt"):
            self.assertIn(expected, out)

    def test_technical_identifiers_remain_readable(self):
        out = spoken_tr("RTX 5060, CUDA 12.4, GitHub ve https://example.org hazır.")
        self.assertIn("ar ti eks", out)
        self.assertIn("GitHab", out)
        self.assertIn("https://example.org", out)

    def test_mixed_language_segments(self):
        parts = segments("This is the settings page. Türkçe açıklama burada. This is the final status.")
        self.assertEqual([lang for lang, _ in parts], ["en", "tr", "en"])

    def test_apostrophes_and_paragraphs(self):
        out = spoken_tr("Türkiye’nin başkenti Ankara’da.\n\nİkinci paragraf hazır.")
        self.assertIn("Türkiyenin", out)
        self.assertIn("Ankarada", out)
        self.assertIn("İkinci paragraf", out)


if __name__ == "__main__":
    unittest.main()

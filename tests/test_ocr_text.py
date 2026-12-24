import asyncio
import importlib.util
import tempfile
import unittest
from pathlib import Path

from trxyz_tts.normalize import number
from trxyz_tts.ocr_text import better, choose, fuse, repair
from trxyz_tts.smart_text import enrich


def line(*words, top=0):
    """Words are (text, left, right) on one 12 pixel high line."""
    items = [{"text": t, "rect": (l, top, r, top + 12)} for t, l, r in words]
    return {"text": " ".join(w[0] for w in words), "words": items, "rect": (items[0]["rect"][0], top, items[-1]["rect"][2], top + 12)}


class OcrText(unittest.TestCase):
    def test_marks_win_over_lost_marks(self):
        self.assertEqual(choose(["guncelleyin", "güncelleyin"]), "güncelleyin")
        self.assertEqual(choose(["Windoıvs", "Windows", "Windows"]), "Windows")

    def test_numbers_are_never_blended(self):
        self.assertEqual(choose(["18Ş", "18,5"]), "18,5")
        self.assertEqual(choose(["1250", "1.250"]), "1250")

    def test_skipped_word_returns(self):
        first = [line(("Öğrencilerin", 0, 70), ("sınavı", 120, 150))]
        second = [line(("Öğrencilerin", 0, 70), ("%72,4'ü", 73, 117), ("sınavı", 120, 150))]
        self.assertEqual(fuse([first, second])[0]["text"], "Öğrencilerin %72,4'ü sınavı")
        self.assertEqual(fuse([first], second)[0]["text"], "Öğrencilerin %72,4'ü sınavı")

    def test_rough_pass_never_outvotes(self):
        self.assertEqual(fuse([[line(("güncel", 0, 40))]], [line(("gumcel", 0, 40))])[0]["text"], "güncel")

    def test_neighbouring_line_is_not_pulled_in(self):
        self.assertEqual(fuse([[line(("bir", 0, 20))], [line(("bir", 0, 20)), line(("iki", 0, 20), top=30)]])[0]["text"], "bir")

    def test_repair(self):
        for raw, expected in [("9618,5 arttı", "%18,5 arttı"), ("Olçülen değer", "Ölçülen değer"), ("Kullanıcı adl", "Kullanıcı adı"),
                              ("İstanbul 'da", "İstanbul'da"), ("14 : 30", "14:30"), ("VVindows", "Windows"), ("340, 15 TL", "340,15 TL")]:
            with self.subTest(raw=raw):
                self.assertEqual(repair(raw), expected)

    def test_repair_leaves_correct_text(self):
        for raw in ("969 kişi", "Once upon a time", "Otel ödemesi", "html ve url", "Ali 'tamam' dedi", "1, 2, 3", "96 sayfa", "2, 15 ve 20"):
            with self.subTest(raw=raw):
                self.assertEqual(repair(raw), raw)

    def test_second_reading_must_cover_the_first(self):
        self.assertTrue(better("Olçülen değer 18", "Ölçülen değer 18,5"))
        self.assertFalse(better("Ölçülen değer 18,5 arttı", "Ölçülen"))
        self.assertFalse(better("Ölçülen", ""))

    def test_breadcrumbs(self):
        self.assertEqual(enrich("Ayarlar > Gizlilik » Konum", number), "Ayarlar, Gizlilik, Konum")
        self.assertEqual(enrich("5 > 3", number), "5 > 3")


@unittest.skipUnless(importlib.util.find_spec("winrt") and importlib.util.find_spec("PIL"), "Windows OCR bindings missing")
class RealOcr(unittest.TestCase):
    def test_small_dim_turkish(self):
        from PIL import Image, ImageDraw, ImageFont
        from winrt.windows.globalization import Language
        from winrt.windows.media.ocr import OcrEngine
        font = Path("C:/Windows/Fonts/segoeui.ttf")
        if not font.exists() or not OcrEngine.is_language_supported(Language("tr")):
            self.skipTest("Turkish OCR or font missing")
        from trxyz_tts.windows_ocr import read_image
        text = "Bilgisayarınızı şimdi güncelleyin ve yeniden başlatın."
        image = Image.new("RGB", (600, 70), "#ffffff")
        ImageDraw.Draw(image).text((30, 25), text, font=ImageFont.truetype(str(font), 12), fill="#9a9a9a")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sample.png"
            image.save(path)
            self.assertEqual(read_image(path)["text"], text)


if __name__ == "__main__":
    unittest.main()

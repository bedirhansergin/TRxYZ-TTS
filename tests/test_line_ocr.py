import unittest

try:
    from trxyz_tts import line_ocr
    from trxyz_tts.ocr_text import fuse
    from PIL import Image, ImageDraw, ImageFont
except ImportError as exc:
    raise unittest.SkipTest(str(exc))


def merge(windows, other, sure=1.0):
    words = other.split()
    return line_ocr.merge(windows.split(), words, [sure] * len("".join(words)))


class Merge(unittest.TestCase):
    CASES = [
        ("Ağrı Dağıhun yüksekliği 5,137 metredir,", "Ağrı Dağı'nın yüksekliği 5.137 metredir.", "Ağrı Dağı'nın yüksekliği 5.137 metredir."),
        ("Kullanıcı adı veya şifre", "Kullanici adi veya șifre", "Kullanıcı adı veya şifre"),
        ("Çağrı merkezi: 0850 222 33 44", "Çağrı merkezi: 0850 222 3344", "Çağrı merkezi: 0850 222 33 44"),
        ("Dosya yüklenemedi: İnternet yok", "Dosya yüklenemedi: İInternet yok", "Dosya yüklenemedi: İnternet yok"),
        ("Google Drıve dosyaları", "Google Drive dosyaları", "Google Drive dosyaları"),
        ("Her 20 dakikada bir", "Her 2o dakikada bir", "Her 20 dakikada bir"),
        ("Şubemiz 09:30'da açılır", "Şubemiz o9:30'da açılır", "Şubemiz 09:30'da açılır"),
        ("Sınav sonuçları yarın", "Sınav sonuçlan yarın", "Sınav sonuçları yarın"),
        ("Fatura tutan 12 TL", "Fatura tutari 12 TL", "Fatura tutarı 12 TL"),
        ("İndirim kodu: KIŞ2026", "İndirim kodu: KI$2026", "İndirim kodu: KIŞ2026"),
        ("Nüfusun kentlerde yaşıyor", "Nüfusun %63,8'i kentlerde yaşıyor", "Nüfusun %63,8'i kentlerde yaşıyor"),
        ("Toplam 340 ₺ ödendi", "Toplam 340 ödendi", "Toplam 340 ₺ ödendi"),
    ]

    def test_pairs(self):
        for windows, other, expected in self.CASES:
            with self.subTest(windows):
                self.assertEqual(merge(windows, other), expected)

    def test_numbers_are_never_mixed(self):
        self.assertIn(merge("değer: %155 toplam", "değer: %18,5 toplam"), ("değer: %18,5 toplam", "değer: %155 toplam"))

    def test_one_side_empty(self):
        self.assertEqual(merge("", "yalnız bu"), "yalnız bu")
        self.assertEqual(merge("yalnız bu", ""), "yalnız bu")

    def test_missing_model_is_reported(self):
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {"PPOCR_DIR": os.path.dirname(__file__)}):
            self.assertFalse(line_ocr.ready())


class Vote(unittest.TestCase):
    @staticmethod
    def line(text, sure):
        words = [{"text": w, "p": [sure] * len(w), "rect": (i * 10, 0, i * 10 + 9, 9)} for i, w in enumerate(text.split())]
        return {"text": text, "rect": (0, 0, 100, 9), "words": words, "p": sure}

    def test_surer_model_wins_and_spaces_survive(self):
        self.assertEqual(line_ocr.vote(self.line("Kargonuz 3iş günü", .9), self.line("Kargonuz 3 iş gunu", .8))["text"], "Kargonuz 3 iş günü")
        self.assertEqual(line_ocr.vote(self.line("tutar 1.848", .6), self.line("tutar 1.846", .95))["text"], "tutar 1.846")


class Doubt(unittest.TestCase):
    @staticmethod
    def line(*words):
        out = [{"text": t, "rect": (l, 0, r, 10)} for t, l, r in words]
        return {"text": " ".join(w["text"] for w in out), "rect": (out[0]["rect"][0], 0, out[-1]["rect"][2], 10), "words": out}

    def test_agreement_is_sure(self):
        a = [self.line(("Merhaba", 0, 40), ("dünya", 45, 80))]
        self.assertTrue(fuse([a, a], a)[0]["sure"])

    def test_numbers_and_holes_are_not(self):
        number = [self.line(("Saat", 0, 40), ("12", 45, 60))]
        hole = [self.line(("Nüfusun", 0, 40), ("kentlerde", 90, 140))]
        self.assertFalse(fuse([number, number], number)[0]["sure"])
        self.assertFalse(fuse([hole, hole], hole)[0]["sure"])

    def test_unread_ink_is_noticed(self):
        image = Image.new("RGB", (500, 90), "white")
        draw = ImageDraw.Draw(image)
        for x in range(30, 300, 6):
            draw.rectangle((x, 30, x + 2, 39), fill="black")
        whole = {"rect": (30, 30, 300, 40)}
        piece = {"rect": (30, 30, 90, 40)}
        holes = {"rect": (30, 30, 300, 40), "words": [{"rect": (30, 30, 90, 40)}, {"rect": (240, 30, 300, 40)}]}
        self.assertTrue(line_ocr.fragmented(image, [holes], [holes["rect"]]))
        self.assertFalse(line_ocr.fragmented(image, [whole], [whole["rect"]]))
        self.assertTrue(line_ocr.fragmented(image, [piece], [piece["rect"]]))
        for x in range(30, 300, 6):
            draw.rectangle((x, 45, x + 2, 54), fill="black")
        self.assertTrue(line_ocr.fragmented(image, [whole], [whole["rect"]]))


@unittest.skipUnless(line_ocr.ready(), "PP-OCRv5 model files are not installed")
class Model(unittest.TestCase):
    def test_finds_and_reads_small_text(self):
        image = Image.new("RGB", (500, 80), "white")
        ImageDraw.Draw(image).text((30, 30), "Kargonuz 3 gün içinde gelir", font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 12), fill="#333333")
        self.assertEqual([l["text"] for l in line_ocr.search(image, 100, 38)], ["Kargonuz 3 gün içinde gelir"])
        self.assertEqual(line_ocr.search(Image.new("RGB", (500, 80), "white"), 100, 38), [])


if __name__ == "__main__":
    unittest.main()

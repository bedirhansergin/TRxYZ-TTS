import unittest
from types import SimpleNamespace as Bag

from trxyz_tts.smart_text import read_codes, spoken_result
from trxyz_tts.turkish import number, spoken_tr

KNOWN = {"ocr", "gpt", "utf-8"}


class Codes(unittest.TestCase):
    """The speech engine spells unknown codes sign by sign. Nothing of that kind may reach it."""
    CASES = [
        ("PP-OCRv6'nın hızı", "pe pe OCR versiyon altının hızı"),
        ("v6'nı kur", "versiyon altını kur"),
        ("PP-OCRv6 'nın hızı", "pe pe OCR versiyon altının hızı"),
        ("`PP-OCRv6`'nın hızı", "pe pe OCR versiyon altının hızı"),
        ("GPT-4o'nun hızı", "GPT dört onun hızı"),
        ("14santimetre uzun", "on dört santimetre uzun"),
        ("HTML5'i öğren", "he te me le beşi öğren"),
        ("COVID-19'un etkisi", "COVID on dokuzun etkisi"),
        ("ekran 60Hz", "ekran altmış hertz"),
        ("Python 3.13'ü kur", "Python üç nokta on üçü kur"),
        ("KIŞ2026 kodu", "KIŞ iki bin yirmi altı kodu"),
        ("aef435c'yi göster", "a e fe dört üç beş ceyi göster"),
        ("PP modeli", "pe pe modeli"),
        ("Yeni sürüm v2 çıktı, ver. 3 yolda", "Yeni sürüm iki çıktı, versiyon 3 yolda"),
        ("F5'e bas, S25'in ekranı, M4 işlemci", "ef beşe bas, es yirmi beşin ekranı, em dört işlemci"),
        ("claude.ai'ye gir, github.com adresi", "claude nokta ey aya gir, github nokta kom adresi"),
        ("DEL tuşu, Del'e bas, duvarı del", "dilit tuşu, dilite bas, duvarı del"),
        ("a@claude.ai ve https://claude.ai/new", "a@claude.ai ve https://claude.ai/new"),
    ]
    SAME = ["UTF-8 kodlaması", "Ağrı Dağı'nın karı", "16GB bellek", "TÜRK, ÜST, SPOR ve OK", "XIV. Louis", "24.12.2026", "1.250.000 kişi",
            "saat 14:30", "e-posta", "yarın 5 TL"]

    def test_codes(self):
        for text, expected in self.CASES:
            with self.subTest(text):
                self.assertEqual(read_codes(text, number, KNOWN), expected)

    def test_ordinary_text_is_untouched(self):
        for text in self.SAME:
            with self.subTest(text):
                self.assertEqual(read_codes(text, number, KNOWN), text)

    def test_whole_chain_has_no_sign_names(self):
        for text, _ in self.CASES:
            spoken = spoken_tr(text)
            self.assertNotRegex(spoken, r"[A-Za-zçğıöşü]\d|\d[A-Za-zçğıöşü]")


class Guard(unittest.TestCase):
    @staticmethod
    def result(source, spelled):
        """A normalizer result in which `spelled` maps source pieces to what the normalizer would say."""
        segments, at, plain = [], 0, ""
        for piece, text in spelled:
            size = len(piece.encode())
            segments.append(Bag(start_byte=at, end_byte=at + size, kind="fallback" if text != piece else "verbatim", text=text))
            at, plain = at + size, plain + text
        assert at == len(source.encode())
        return Bag(segments=segments, normalized_text=plain)

    def check(self, spelled, expected):
        source = "".join(p for p, _ in spelled)
        self.assertEqual(spoken_result(source, self.result(source, spelled), number), expected)

    def test_signs_are_not_named(self):
        self.check([("Şu ", "Şu "), ("X9'un", "iks dokuz kesme u ne"), (" hızı", " hızı")], "Şu iks dokuzun hızı")
        self.check([("GUI", "GUI"), ("/", " eğik çizgi "), ("OCR", "OCR")], "GUI OCR")
        self.check([("55-110", "elli beş tire yüz on"), (" ms", " ms")], "elli beş ila yüz on ms")
        self.check([("~35", "tilde otuz beş"), (" ad", " ad")], "yaklaşık otuz beş ad")

    def test_a_lone_sign_is_named(self):
        self.check([("'", "kesme işareti")], "kesme işareti")


if __name__ == "__main__":
    unittest.main()

import unittest
from unittest.mock import patch

from trxyz_tts.language import explain


class TurkishMorphology(unittest.TestCase):
    def test_optional_hint_is_not_required(self):
        with patch("trxyz_tts.turkish_morphology._analyzer", return_value=None):
            self.assertEqual(explain("Yeni güncelleme geldi")[0], "tr")

    def test_installed_hint_can_support_ascii_turkish(self):
        class FakeAnalyzer:
            def analyze(self, word):
                return [word] if word in {"baglantiyi", "denedim"} else []

        with patch("trxyz_tts.turkish_morphology._analyzer", return_value=FakeAnalyzer()):
            self.assertEqual(explain("baglantiyi denedim")[0], "tr")

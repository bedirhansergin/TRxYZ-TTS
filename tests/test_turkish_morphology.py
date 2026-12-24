import unittest
from types import SimpleNamespace
from unittest.mock import patch

from trxyz_tts.language import explain
from trxyz_tts.turkish_morphology import turkish_hint


class ZeyrekLike:
    """Same result shape as zeyrek 1.1: unknown words still return a parse."""
    def analyze(self, word):
        if word in {"geldi", "denedim"}:
            return [[SimpleNamespace(lemma="gelmek", formatted="[gelmek:Verb] gel:Verb")]]
        if word in {"window", "close"}:
            return [[SimpleNamespace(lemma=word.title(), formatted="[Window:Noun,Prop] window:Noun+A3sg")]]
        return [[SimpleNamespace(lemma="Unk", formatted="Unk")]]


class TurkishMorphology(unittest.TestCase):
    def test_optional_hint_is_not_required(self):
        with patch("trxyz_tts.turkish_morphology._analyzer", return_value=None):
            self.assertEqual(explain("Yeni güncelleme geldi")[0], "tr")

    def test_only_real_turkish_parses_count(self):
        with patch("trxyz_tts.turkish_morphology._analyzer", return_value=ZeyrekLike()):
            self.assertTrue(turkish_hint("geldi denedim"))
            self.assertFalse(turkish_hint("close window"))
            self.assertFalse(turkish_hint("asdf qwer"))
            self.assertEqual(explain("Please close the window")[0], "en")

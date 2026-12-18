import unittest
from trxyz_tts.toz_translate import TozTranslator
from unittest.mock import Mock
class Guard(unittest.TestCase):
    def test_length_limit(self):
        t=object.__new__(TozTranslator);t.tok=Mock();t.tok.encode.return_value=[1]*255
        try:import numpy
        except ImportError:self.skipTest("numpy absent")
        with self.assertRaises(ValueError):t.translate("test")
    def test_empty(self):
        t=object.__new__(TozTranslator)
        try:import numpy
        except ImportError:self.skipTest("numpy absent")
        self.assertEqual(t.translate(" "),"")

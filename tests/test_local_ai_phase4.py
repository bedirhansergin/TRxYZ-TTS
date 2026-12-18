import unittest
from unittest.mock import patch
from trxyz_tts.toz_translate import TozTranslator
from trxyz_tts.windows_ocr import read_image
class LocalAI(unittest.TestCase):
    def test_direction_guard(self):
        t=object.__new__(TozTranslator)
        try:import numpy
        except ImportError:self.skipTest("numpy unavailable")
        with self.assertRaises(ValueError):t.translate("test",to="fr")
    def test_no_missing_file_ocr(self):
        import sys
        if sys.platform!="win32":self.skipTest("Windows only")
        try:from winrt.windows.media.ocr import OcrEngine
        except ImportError:self.skipTest("WinRT unavailable")
        with self.assertRaises(FileNotFoundError):read_image("nonexistent-ocr-input-42.png")

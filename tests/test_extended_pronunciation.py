import unittest,tempfile
from pathlib import Path
from trxyz_tts.frontend import prepare_ema_text
from trxyz_tts.pronunciation import normalize,save_rules
from trxyz_tts.symbols import spoken_symbols
class ExtendedPronunciation(unittest.TestCase):
    def test_abbreviations(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"dict.json"
            self.assertEqual(prepare_ema_text("USB ve HDMI",p),"yu es bi ve eyç di em ay")
            self.assertEqual(prepare_ema_text("SSD'nin sürücüsü",p),"es es di'nin sürücüsü")
            self.assertEqual(prepare_ema_text("NVDA ve TTS",p),"en vi di ey ve ti ti es")
    def test_links_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"dict.json"
            self.assertEqual(normalize("https://example.org/CPU?GPU=1 CPU",p),"https://example.org/CPU?GPU=1 si pi yu")
            self.assertEqual(normalize("CPU@example.org ve CPU",p),"CPU@example.org ve si pi yu")
    def test_custom_rule(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"dict.json";save_rules({"USB":"özel okuma"},p)
            self.assertEqual(normalize("USB",p),"özel okuma")
    def test_symbols(self):
        self.assertIn("euro",spoken_symbols("€30"))
        self.assertIn("derece",spoken_symbols("23°C"))
        self.assertEqual(spoken_symbols("https://example.org/1+2"),"https://example.org/1+2")

import unittest
from trxyz_tts.symbols import spoken_symbols
from trxyz_tts.resources import Resources,choose_engine
from trxyz_tts.audio_sink import profile_for
from trxyz_tts.audio_cache import StockAudioCache
from trxyz_tts.selection import summarize_controls
class Phase3(unittest.TestCase):
    def test_symbols(self):
        self.assertIn("küçük veya eşit",spoken_symbols("2≤3"))
        self.assertIn("artı",spoken_symbols("2+3"))
        self.assertEqual(spoken_symbols("https://example.org/a+b"),"https://example.org/a+b")
        self.assertEqual(spoken_symbols("TV'nin"),"TV'nin")
        self.assertNotIn("\u200e",spoken_symbols("a\u200eb"))
    def test_policy(self):
        self.assertEqual(choose_engine(Resources(3000,10000,True),True),"cuda")
        self.assertEqual(choose_engine(Resources(100,10000,True),True),"litert")
        self.assertEqual(choose_engine(Resources(None,None,False),False),"cpu")
    def test_profile(self):
        self.assertEqual(profile_for("MOMENTUM TW 4").kind,"bluetooth")
        self.assertEqual(profile_for("USB headphones").kind,"headphones")
    def test_cache_private(self):
        c=StockAudioCache()
        self.assertFalse(c.put("private arbitrary text","a",None))
        self.assertIsNone(c.get("private arbitrary text","a"))
    def test_summary_password(self):
        self.assertEqual(summarize_controls([{"role":"Edit","name":"secret","password":True},{"role":"Button","name":"Tamam"}]),"Button: Tamam")

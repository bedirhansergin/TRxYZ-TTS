import unittest
from trxyz_tts.mixed_language import segments,spoken_plan
class More(unittest.TestCase):
    def test_mixed(self):
        self.assertEqual([x[0] for x in segments("Merhaba. This is the current status.")],["tr","en"])
    def test_uncertain_tr(self):
        self.assertEqual(segments("Windows Settings")[0][0],"tr")
    def test_spoken_symbols(self):
        self.assertIn("artı",spoken_plan("2+3","tr")[0][1])

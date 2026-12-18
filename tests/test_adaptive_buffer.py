import unittest
from trxyz_tts.audio_sink import next_buffer_target

class AdaptiveBufferTests(unittest.TestCase):
    def test_growth(self):
        self.assertEqual(next_buffer_target(60,60,300,10,True,100),100)
    def test_ceiling(self):
        self.assertEqual(next_buffer_target(295,60,300,10,True),300)
    def test_decay(self):
        self.assertEqual(next_buffer_target(100,60,300,5,False),95)
    def test_floor(self):
        self.assertEqual(next_buffer_target(62,60,300,5,False),60)
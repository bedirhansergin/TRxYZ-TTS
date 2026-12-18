import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from trxyz_tts.audio_sink import PersistentPlayback
class CacheIntegration(unittest.TestCase):
    def test_only_stock_cached(self):
        try:import numpy as np
        except ImportError:self.skipTest("numpy missing")
        class Engine:
            sample_rate=48000
            count=0
            def stream(self,text):
                self.count+=1
                yield np.ones(100,dtype="float32")
        class Sink:
            def push(self,*args):return True
        p=PersistentPlayback(None);p.sink=Sink();e=Engine()
        with tempfile.TemporaryDirectory() as d,patch("trxyz_tts.pronunciation.user_dictionary",return_value=Path(d)/"absent.json"):
            p._play_segment(e,"Motor hazır",1,lambda:True)
            p._play_segment(e,"Motor hazır",2,lambda:True)
            p._play_segment(e,"Personal sample",3,lambda:True)
            p._play_segment(e,"Personal sample",4,lambda:True)
        self.assertEqual(e.count,3);self.assertEqual(p.cache_hits,1)

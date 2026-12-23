import unittest,tempfile
from types import SimpleNamespace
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
            success=False
            def begin(self):return 1
            def push(self,*args):return True
            def finish(self,*args):return self.success
            def cancel(self):pass
        e=Engine()
        p=PersistentPlayback(SimpleNamespace(engine=lambda *_: e))
        p.sink=Sink()
        with tempfile.TemporaryDirectory() as d,patch("trxyz_tts.pronunciation.user_dictionary",return_value=Path(d)/"absent.json"),patch("trxyz_tts.mixed_language.spoken_plan",side_effect=lambda text,mode:[(mode,text)]):
            def play(text):
                p(SimpleNamespace(text=text,mode="tr"),lambda:True)
            play("Motor hazır")
            self.assertEqual(p.cache.size,0)
            p.sink.success=True
            play("Motor hazır")
            play("Motor hazır")
            play("Personal sample")
            play("Personal sample")
            self.assertEqual(e.count,4)
            self.assertEqual(p.cache_hits,1)
            p.sink.success=False
            play("Hazır")
            self.assertEqual(p.cache.size,400)

import unittest
from unittest.mock import MagicMock,patch
from trxyz_tts.gpu_graphs import configure
from trxyz_tts.engine import EmaEngine
from trxyz_tts.queue import SpeechQueue
from threading import Event
class PolicyTests(unittest.TestCase):
    def test_default_unchanged(self):
        self.assertIsNone(EmaEngine().graph_mode)
    def test_version_guard(self):
        with patch("importlib.metadata.version",return_value="9.0"):
            with self.assertRaises(RuntimeError):configure(MagicMock())
    def test_cpu_guard(self):
        m=MagicMock();m.device.type="cpu"
        with patch("importlib.metadata.version",return_value="1.1.2"):
            with self.assertRaises(RuntimeError):configure(m)
    def test_latest_replaces_pending(self):
        entered=Event();release=Event();done=Event();played=[]
        def play(job,ready):
            if job.text=="first":
                entered.set();release.wait(2)
            if ready():played.append(job.text)
            if job.text=="last":done.set()
        q=SpeechQueue(play);self.addCleanup(q.close)
        q.submit("first");self.assertTrue(entered.wait(2))
        for i in range(20):q.submit(str(i),replace=True)
        q.submit("last",replace=True);release.set()
        self.assertTrue(done.wait(2));self.assertEqual(played,["last"])
    def test_prewarm_reuses_model(self):
        e=EmaEngine()
        e.model=MagicMock()
        self.assertEqual(e.prewarm(),{"ready":True})
        self.assertIs(e.warmup(),e.model)

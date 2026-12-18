import unittest
import tempfile
import json
import threading
import wave
from pathlib import Path
from unittest.mock import MagicMock,patch
from trxyz_tts.pronunciation import normalize,save_rules,read_rules
from trxyz_tts.normalize import number,normalize_tr
from trxyz_tts.language import route
from trxyz_tts.engine import EmaEngine,Registry
from trxyz_tts.queue import SpeechQueue
from trxyz_tts.quality import word_error_rate,check_wav

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"dict.json"
    def test_dictionary(self):
        self.assertEqual(normalize("OCR ve TV",self.path),"o si ar ve tivi")
    def test_word_boundary(self):
        self.assertEqual(normalize("TVler IDENTITY",self.path),"TVler IDENTITY")
    def test_apostrophe(self):
        self.assertEqual(normalize("TV'nin",self.path),"tivi'nin")
    def test_personal_rules(self):
        save_rules({"TV":"te ve"},self.path)
        self.assertEqual(read_rules(self.path),{"TV":"te ve"})
        self.assertEqual(normalize("TV",self.path),"te ve")
    def test_invalid_rules(self):
        with self.assertRaises(ValueError):save_rules({"":""},self.path)
    def test_number(self):
        self.assertEqual(number(2026),"iki bin yirmi altı")
        self.assertEqual(number(19),"on dokuz")
        self.assertEqual(number(100),"yüz")
    def test_normalize(self):
        self.assertEqual(normalize_tr("10.12.2026 %30 3,14",self.path),"on aralık iki bin yirmi altı yüzde otuz üç virgül bir dört")
    def test_english_routing(self):
        self.assertEqual(route("This is the current status","auto"),"en")
    def test_turkish_routing(self):
        for t in ["Mevcut Durum","Arkaplan: Siyah","OCR","Türkçe","Windows Settings"]:
            self.assertEqual(route(t,"auto"),"tr")
    def test_force(self):
        self.assertEqual(route("This is English","tr"),"tr")
    def test_ema_lazy_reuse(self):
        import sys
        module=MagicMock()
        with patch.dict(sys.modules,{"ema_lightning":module}):
            e=EmaEngine()
            self.assertIsNone(e.model)
            e.save("OCR","out.wav");e.save("TV","out2.wav")
            module.EMA.assert_called_once_with(device="auto")
            self.assertEqual(module.EMA.return_value.say.call_count,2)
            self.assertEqual(e.sample_rate,48000)
    def test_registry(self):
        r=Registry();f=MagicMock();r.register("tr",f)
        self.assertIs(r.engine("Merhaba"),r.engine("Selam"))
        f.assert_called_once()
        with self.assertRaises(RuntimeError):r.engine("English","en")
    def test_queue_order(self):
        done=threading.Event();items=[]
        def play(job,ready):
            if ready():items.append(job.text)
            if len(items)==2:done.set()
        q=SpeechQueue(play);self.addCleanup(q.close)
        q.submit("a");q.submit("b")
        self.assertTrue(done.wait(2));self.assertEqual(items,["a","b"])
    def test_queue_cancel(self):
        played=[];q=SpeechQueue(lambda j,r:played.append(j.text));self.addCleanup(q.close)
        q.pause();q.submit("a");q.stop();q._q.join();self.assertEqual(played,[])
    def test_queue_recover(self):
        errors=[];done=threading.Event()
        def play(job,ready):
            if job.text=="bad":raise RuntimeError("test")
            done.set()
        q=SpeechQueue(play,errors.append);self.addCleanup(q.close)
        q.submit("bad");q.submit("good")
        self.assertTrue(done.wait(2));self.assertEqual(len(errors),1)
    def test_wer(self):
        self.assertEqual(word_error_rate("bir iki üç","bir üç"),1/3)
    def test_wav(self):
        p=Path(self.tmp.name)/"test.wav"
        with wave.open(str(p),"wb") as w:
            w.setparams((1,2,8000,0,"NONE","not compressed"));w.writeframes(b"\0\0"*8000)
        self.assertEqual(check_wav(p)["seconds"],1)

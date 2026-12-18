import unittest
from unittest.mock import MagicMock,patch
from pathlib import Path
import tempfile
import sys
from trxyz_tts.engine import EmaEngine
from trxyz_tts.litert import verify_asset,LiteRTEngine
from trxyz_tts.onnx_experiment import make_session

class ExperimentalTests(unittest.TestCase):
    def test_ema_delegates_numbers_once(self):
        fake=MagicMock()
        with patch.dict(sys.modules,{"ema_lightning":fake}):
            with patch("trxyz_tts.frontend.apply_dictionary",side_effect=lambda text,dictionary=None:text.replace("OCR","o si ar")):
                e=EmaEngine();e.save("OCR %30 10.12.2026","out.wav")
                fake.EMA.return_value.say.assert_called_once_with("o si ar %30 10.12.2026",sample_rate=48000,path="out.wav")
                fake.EMA.return_value.stream.return_value=iter([1])
                self.assertEqual(list(e.stream("OCR 42")),[1])
                fake.EMA.return_value.stream.assert_called_once_with("o si ar 42",sample_rate=48000)
    def test_hash_mismatch_stops(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ema_host.py";p.write_bytes(b"bad")
            with self.assertRaises(ValueError):verify_asset(p)
            with self.assertRaises(ValueError):LiteRTEngine(d).warmup()
    def test_cuda_no_fallback(self):
        fake=MagicMock();fake.get_available_providers.return_value=["CPUExecutionProvider"]
        with patch.dict(sys.modules,{"onnxruntime":fake}):
            with self.assertRaises(RuntimeError):make_session("unused.onnx","cuda")
            fake.InferenceSession.assert_not_called()

    def test_manifest(self):
        import json
        manifest=json.loads((Path(__file__).resolve().parents[1]/"docs/model-licenses.json").read_text(encoding="utf-8"))
        active=[c for c in manifest["components"] if "not integrated" not in c["status"]]
        for c in active:
            self.assertTrue(c["code"]["source"])
            self.assertTrue(c["code"]["license"])
            self.assertTrue(c["code"].get("revision") or c["code"].get("version"))
            if c["weights"]:
                self.assertTrue(c["weights"]["source"])
                self.assertTrue(c["weights"]["revision"])
                self.assertTrue(c["weights"]["license"])
                self.assertIsNone(c["data"]["license"])

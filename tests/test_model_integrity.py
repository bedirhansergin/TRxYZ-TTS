import hashlib
import tempfile
import unittest
from pathlib import Path
from trxyz_tts.model_integrity import verify_model

class ModelIntegrityTests(unittest.TestCase):
    def test_valid_and_corrupt(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "model.onnx"
            p.write_bytes(b"test")
            digest = hashlib.sha256(b"test").hexdigest()
            self.assertTrue(verify_model(folder, p.name, digest, 4))
            p.write_bytes(b"fail")
            self.assertFalse(verify_model(folder, p.name, digest, 4))
            self.assertFalse(verify_model(folder, p.name, digest, 3))
            self.assertFalse(verify_model(folder, p.name, digest, 5))

    def test_reject_escape(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("../outside", str(Path(folder).resolve() / "model")):
                with self.assertRaises(ValueError):
                    verify_model(folder, name, "0" * 64, 0)

    def test_invalid_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                verify_model(folder, "model", "bad", 1)
            with self.assertRaises(ValueError):
                verify_model(folder, "model", "0" * 64, -1)

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(FileNotFoundError):
                verify_model(folder, "missing", "0" * 64, 0)
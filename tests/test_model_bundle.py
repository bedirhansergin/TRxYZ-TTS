import hashlib
import tempfile
import unittest
from pathlib import Path
from trxyz_tts.model_bundle import ModelBundle, ModelFile

class BundleTests(unittest.TestCase):
    def test_bundle(self):
        with tempfile.TemporaryDirectory() as root:
            files = tuple(ModelFile(n, hashlib.sha256(n.encode()).hexdigest(), len(n))
                          for n in ("text.onnx", "sound.onnx", "decoder.onnx"))
            for f in files:
                (Path(root) / f.path).write_bytes(f.path.encode())
            bundle = ModelBundle("pinned-revision", files)
            self.assertEqual(bundle.verify(root), ())
            (Path(root) / files[0].path).unlink()
            (Path(root) / files[1].path).write_bytes(b"corrupt")
            self.assertEqual(bundle.verify(root), ("text.onnx", "sound.onnx"))

    def test_duplicate(self):
        f = ModelFile("text.onnx", "0"*64, 0)
        with self.assertRaises(ValueError):
            ModelBundle("revision", (f, f)).verify(".")

    def test_empty(self):
        with self.assertRaises(ValueError):
            ModelBundle("", ()).verify(".")
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from trxyz_tts.onnx_experiment import make_session

class SessionOptionsTests(unittest.TestCase):
    def test_cpu_threads(self):
        ort=Mock()
        ort.get_available_providers.return_value=["CPUExecutionProvider"]
        ort.InferenceSession.return_value.get_providers.return_value=["CPUExecutionProvider"]
        with patch.dict(sys.modules,{"onnxruntime":ort}):
            make_session("model",threads=2)
        self.assertEqual(ort.SessionOptions.return_value.intra_op_num_threads,2)
        self.assertEqual(ort.SessionOptions.return_value.inter_op_num_threads,1)
        ort.preload_dlls.assert_not_called()

    def test_cuda_directory(self):
        ort=Mock()
        ort.get_available_providers.return_value=["CUDAExecutionProvider"]
        ort.InferenceSession.return_value.get_providers.return_value=["CUDAExecutionProvider"]
        with tempfile.TemporaryDirectory() as folder, patch.dict(sys.modules,{"onnxruntime":ort}):
            make_session("model","cuda",cuda_dll_dir=folder)
        ort.preload_dlls.assert_called_once()

    def test_invalid_threads(self):
        ort=Mock()
        ort.get_available_providers.return_value=["CPUExecutionProvider"]
        with patch.dict(sys.modules,{"onnxruntime":ort}):
            with self.assertRaises(ValueError):
                make_session("model",threads=0)
import unittest
from unittest.mock import patch
from trxyz_tts.engine import default_registry, EmaEngine
from trxyz_tts.resources import Resources

class ProfileRegistryTests(unittest.TestCase):
    @patch("trxyz_tts.resources.probe", return_value=Resources(6000, 16000, True))
    def test_performance(self, probe):
        r = default_registry(resource_profile="performance")
        e = r.engine("Merhaba")
        self.assertIsInstance(e, EmaEngine)
        self.assertEqual((e.device, e.graph_mode, e.graph_budget_mib),
                         ("cuda", "bounded", 1024))
        self.assertIsNone(e.model)

    @patch("trxyz_tts.resources.probe", return_value=Resources(6000, 16000, True))
    def test_gaming(self, probe):
        e = default_registry(resource_profile="gaming").engine("Merhaba")
        self.assertEqual((e.device, e.graph_mode), ("cpu", None))

    def test_conflict(self):
        with self.assertRaises(ValueError):
            default_registry(device="cuda", resource_profile="gaming")

    def test_default_unchanged(self):
        e = default_registry().engine("Merhaba")
        self.assertEqual((e.device, e.graph_mode), ("auto", None))
    @patch("trxyz_tts.litert.LiteRTEngine")
    @patch("trxyz_tts.resources.probe", return_value=Resources(6000,16000,True))
    def test_litert_threads(self, probe, engine):
        default_registry(litert_bundle="fixture",resource_profile="gaming").engine("Merhaba")
        self.assertEqual(engine.call_args.kwargs["threads"],2)
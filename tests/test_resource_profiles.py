import unittest
from trxyz_tts.resources import Resources, plan_resources

class ResourceProfiles(unittest.TestCase):
    def test_performance(self):
        p = plan_resources(Resources(6000, 16000, True), "performance")
        self.assertEqual((p.engine, p.graph_budget_mib), ("cuda", 1024))

    def test_gaming_and_economy(self):
        for profile in ("gaming", "economy"):
            p = plan_resources(Resources(6000, 16000, True), profile,
                               litert_available=True)
            self.assertEqual((p.engine, p.graph_budget_mib, p.cpu_threads),
                             ("litert", 0, 2))
            self.assertFalse(p.preload_optional)

    def test_unknown_or_low_memory(self):
        for ram in (None, 1024):
            p = plan_resources(Resources(6000, ram, True), "performance")
            self.assertEqual(p.engine, "cpu")

    def test_gpu_reserve(self):
        p = plan_resources(Resources(2100, 8000, True))
        self.assertEqual(p.graph_budget_mib, 52)

    def test_invalid_profile(self):
        with self.assertRaises(ValueError):
            plan_resources(Resources(None, None, False), "invalid")
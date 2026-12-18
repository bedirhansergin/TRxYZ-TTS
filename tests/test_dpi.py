import unittest
from trxyz_tts.dpi import physical_crop
class Dpi(unittest.TestCase):
    def test_150_percent(self):
        self.assertEqual(physical_crop((100,100,200,200),(1707,1067),(2560,1600)),(150,150,300,300))
    def test_negative_origin(self):
        self.assertEqual(physical_crop((-1500,100,-1400,200),(1600,900),(2400,1350),(-1600,0)),(150,150,300,300))
    def test_empty(self):
        with self.assertRaises(ValueError):physical_crop((0,0,0,1),(100,100),(200,200))

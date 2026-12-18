import unittest
import tempfile
from pathlib import Path
from trxyz_tts.frontend import prepare_ema_text
from trxyz_tts.pronunciation import save_rules

# 10 distinct templates * 50 distinct input values = 500 expected cases.
TEMPLATES=[
("OCR raporu {i}","o si ar raporu {i}"),
("TV'nin ses seviyesi %{i}","tivi'nin ses seviyesi %{i}"),
("Ctrl ile {i} dosya seç","Kontrol ile {i} dosya seç"),
("Caps Lock: {i},5 saniye","Kepslok: {i},5 saniye"),
("ID: {i:03d}","aydi: {i:03d}"),
("VRAM {i} MB","viğ rem {i} MB"),
("Hacker sürüm 1.{i}.2","hekır sürüm 1.{i}.2"),
("Backspace {i:02d}:30","Silme tuşu {i:02d}:30"),
("GPU ve CPU: {i} TL","ci pi yu ve si pi yu: {i} TL"),
("OCRX ve IDENTITY: 10.12.{year}","OCRX ve IDENTITY: 10.12.{year}"),
]
def cases():
    for i in range(1,51):
        for raw,expected in TEMPLATES:
            yield raw.format(i=i,year=1975+i),expected.format(i=i,year=1975+i)

class FrontendRegression(unittest.TestCase):
    def test_500_exact_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"dict.json"
            samples=list(cases())
            self.assertEqual(len(set(x[0] for x in samples)),500)
            for raw,expected in samples:
                with self.subTest(raw=raw):
                    self.assertEqual(prepare_ema_text(raw,p),expected)
    def test_override_not_recursive(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"dict.json"
            save_rules({"OCR":"TV","TV":"tivi"},p)
            self.assertEqual(prepare_ema_text("OCR ve TV",p),"TV ve tivi")
    def test_real_upstream_if_available(self):
        try:from normalizer_tr import Normalizer
        except ImportError:self.skipTest("normalizer-tr not installed in this environment")
        n=Normalizer()
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"dict.json"
            for raw,expected in cases():
                with self.subTest(raw=raw):
                    result=n.normalize(prepare_ema_text(raw,p),ambiguity_policy="fallback").normalized_text
                    oracle=n.normalize(expected,ambiguity_policy="fallback").normalized_text
                    self.assertEqual(result,oracle)
                    self.assertTrue(result.strip())

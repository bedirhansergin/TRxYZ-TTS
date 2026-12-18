import unittest
from trxyz_tts.reading import word_tail
class ReadingTests(unittest.TestCase):
    def test_word(self):
        self.assertEqual(word_tail("Merhaba dünya. Son.",10),"dünya. Son.")
    def test_paragraph(self):
        self.assertEqual(word_tail("Birinci\nİkinci paragraf.",10,False),"İkinci paragraf.")
    def test_apostrophe(self):
        self.assertEqual(word_tail("Şimdi İstanbul'un yolları.",15),"İstanbul'un yolları.")
    def test_whitespace(self):
        self.assertEqual(word_tail("Bir iki",3),"iki")
    def test_invalid(self):
        with self.assertRaises(ValueError):word_tail("x",2)

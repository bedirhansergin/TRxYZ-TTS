import json
import unittest
from pathlib import Path

from trxyz_tts import english_words as e
from trxyz_tts.smart_text import loanwords
from trxyz_tts.turkish import spoken_tr


class Reading(unittest.TestCase):
    def check(self, pairs, own=None, sound=None):
        for written, spoken in pairs.items():
            with self.subTest(written):
                self.assertEqual(e.read_english(written, own, sound), spoken)

    def test_words_and_endings(self):
        self.check({
            "Yeni shortcut'ı dene": "Yeni şortkatı dene",
            "Knowledge base'in güncel": "nolıc beysin güncel",
            "privacy policy metni": "prayvısi polisi metni",
            "invoice'ı accounting'e gönder": "invoysu ekauntinge gönder",
            "influencerların": "influencerların",  # its stem belongs to the reader's dictionary
            "Case study'leri": "keys stadileri",
            "weekend'de": "vikendde",
            "I'm sorry, don't worry": "aym sori, dont vari",
        })

    def test_turkish_is_left_alone(self):
        for text in ("Partide pasta yedik, listede yangın yardımı vardı.", "Ben sana size göre bir on tane aldım.",
                     "Kasede kase, sende bende hangi benzin?", "sure doldu, once yemek, ask nedir", "Can ile Son Durak",
                     "Buysa burnunu sil, bomba gibi drama.", "Welat ile Xezal geldi", "Van'a gittik, isa ve Allah",
                     "Meme kanseri taraması, listen hazır, sense gelme.", "Hollanda duble yol, on ruble, element ve sponsor"):
            with self.subTest(text):
                self.assertEqual(e.read_english(text), text)

    def test_small_words_only_between_english(self):
        self.check({
            "What can I do about this": "vat ken ay du ebaut dis",
            "terms of use": "törmz of yuz",
            "size yeni bir şey": "size yeni bir şey",
            "Sign in sayfası": "sayn in sayfası",
        })

    def test_dictionary_words_are_left_to_the_dictionary(self):
        own = {"stream": "strim", "access point": "akses poynt"}
        self.check({"stream başladı": "stream başladı", "access point kur": "access point kur",
                    "streamler bitti": "strimler bitti"}, own)

    def test_words_made_into_turkish_verbs(self):
        self.check({"bypassladım": "bay pasladım", "deployladık ve resetledim": "deployladık ve risetledim", "updateliyorum": "updateliyorum",
                    "tooltipları": "tooltipları", "shortcutları": "şortkatları"})
        self.check({"deployladık, updateliyorum": "diployladık, apdeytliyorum"}, loanwords())
        self.assertEqual(e.read_english("mesajladı, listeledi, işlemler, denemeler, formatlamak"), "mesajladı, listeledi, işlemler, denemeler, formatlamak")

    def test_codes_paths_and_addresses_are_not_touched(self):
        for text in ("C:\\Users\\people\\history.txt", "people@history.com", "github.com/people/history", "people_history", "getHistory2"):
            with self.subTest(text):
                self.assertEqual(e.read_english(text), text)

    def test_unknown_words_by_sound(self):
        sound = {"withdrawal": ("wɪðdɹˈɔːəl", "wɪðdɹˈɔːəl"), "workaround": ("wˈɜːkɚɹˌaʊnd", "wˈɜːkɐɹˌaʊnd")}.__getitem__
        self.assertEqual(e.read_english("workaroundlar", None, sound)[-3:], "lar")
        self.assertTrue(e.read_english("withdrawal", None, sound).startswith("vitdr"))
        self.assertEqual(e.read_english("Welat", None, sound), "Welat")

    def test_endings_as_heard(self):
        for word, ending, out in (("apdeyt", "e", "apdeyte"), ("fayl", "ler", "fayllar"), ("fidbek", "lerine", "fidbeklerine"),
                                  ("strim", "da", "strimde"), ("flov", "unu", "flovunu"), ("geym", "ci", "geymci"), ("bas", "de", "basta")):
            with self.subTest(word + ending):
                self.assertEqual(e.join(word, ending), out)

    def test_whole_pipeline(self):
        self.assertEqual(spoken_tr("Pull request'i merge ettim."), "pul rikuesti mörc ettim.")


class Respelling(unittest.TestCase):
    def test_against_checked_words(self):
        for word, us, gb, out in (("update", "ˈʌpdeɪt", "ˈʌpdeɪt", "apdeyt"), ("water", "wˈɔːɾɚ", "wˈɔːtɐ", "votır"),
                                  ("box", "bˈɑːks", "bˈɒks", "boks"), ("account", "ɐkˈaʊnt", "ɐkˈaʊnt", "ekaunt"),
                                  ("image", "ˈɪmɪdʒ", "ˈɪmɪdʒ", "imıc"), ("window", "wˈɪndoʊ", "wˈɪndəʊ", "vindov")):
            with self.subTest(word):
                self.assertEqual(e.respell(word, us, gb), out)


class Table(unittest.TestCase):
    def test_shape(self):
        clear, mixed, keep = e.table()
        self.assertGreater(len(clear), 8000)
        self.assertFalse(set(clear) & set(mixed))
        self.assertFalse(set(clear) & set(loanwords()), "one word, one entry")
        for group in (clear, mixed):
            for word, spoken in group.items():
                self.assertRegex(word, r"^[a-z']+$")
                self.assertRegex(spoken, r"^[abcçdefgğhıijklmnoöprsştuüvyz ]+$", word)

    def test_file_has_no_duplicates(self):
        raw = Path(e.__file__).with_name("english_words.json").read_text(encoding="utf-8")
        json.loads(raw, object_pairs_hook=lambda p: self.assertEqual(len(p), len(dict(p))))


if __name__ == "__main__":
    unittest.main()

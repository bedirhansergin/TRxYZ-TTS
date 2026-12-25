import unittest

from trxyz_tts.block_text import GROUP, IMAGE, LINK, LIST, TEXT, join_lines, pick, pick_piece, pieces_of

ROW1, ROW2, ROW3 = (212, 158, 643, 192), (212, 196, 805, 231), (212, 234, 677, 269)


def child(role, name, box=ROW1, inner=""):
    return role, name, box, lambda: inner


class BlockText(unittest.TestCase):
    """The children are what Chromium reports for each kind of line break."""

    def test_line_breaks_stay_inside_the_paragraph(self):
        pieces = ["İlk satır burada.", "\n", "İkinci satır ", "kalın sözle", " sürüyor.", "\n", "Üçüncü satır bitiriyor."]
        whole = "İlk satır burada. İkinci satır kalın sözle sürüyor. Üçüncü satır bitiriyor."
        for line in ("İlk satır burada.", "İkinci satır kalın sözle sürüyor.", "Üçüncü satır bitiriyor."):
            self.assertEqual(pick(pieces, line), whole)

    def test_line_breaks_inside_one_text(self):
        self.assertEqual(pick(["Mesajın ilk satırı.\r\nİkinci satırı."], "İkinci satırı."), "Mesajın ilk satırı. İkinci satırı.")

    def test_an_empty_line_ends_the_paragraph(self):
        for pieces in (["Bir.", "\n", "İki.", "\n", "\n", "Üç."], ["Bir.\nİki.\n \nÜç."]):
            self.assertEqual(pick(pieces, "İki."), "Bir. İki.")
            self.assertEqual(pick(pieces, "Üç."), "Üç.")

    def test_another_block_ends_the_paragraph(self):
        self.assertEqual(pick(["Giriş.", "\n", "Devamı.", None, "Sonraki."], "Giriş."), "Giriş. Devamı.")

    def test_never_guesses(self):
        self.assertEqual(pick(["Tamam.\n\nTamam."], "Tamam."), "")
        self.assertEqual(pick(["Bir şey."], "Başka."), "")
        self.assertEqual(pick(["Bir şey."], ""), "")
        self.assertEqual(pick_piece(["Bir.\n\nİki."], 0), "")

    def test_piece_under_the_pointer(self):
        pieces = ["Bir.", "\n", "\n", "İki ", "kalın.", "\n", "Üç."]
        self.assertEqual(pick_piece(pieces, 0), "Bir.")
        self.assertEqual(pick_piece(pieces, 4), "İki kalın. Üç.")

    def test_list_marker_is_not_spoken_unless_it_was_read(self):
        self.assertEqual(pick(["• ", "Başlık:", " ilk.", "\n", "İkinci."], "Başlık: ilk."), "Başlık: ilk. İkinci.")
        self.assertEqual(pick(["Yalnız metin."], "Yalnız metin."), "Yalnız metin.")

    def test_new_line_without_a_stop(self):
        self.assertEqual(join_lines("Fiyat 100 TL\nKargo ücretsiz"), "Fiyat 100 TL. Kargo ücretsiz")
        self.assertEqual(join_lines("satır burada\nsürüyor"), "satır burada sürüyor")
        self.assertEqual(join_lines("Soru?\n\nYanıt"), "Soru? Yanıt")

    def test_styled_words_are_never_dropped(self):
        children = [child(TEXT, "Paragraf "), child(TEXT, "", inner="çok önemli"), child(TEXT, " söz ve "), child(GROUP, "", inner="kod_adi"), child(LINK, "bağ"), child(IMAGE, "gülen yüz")]
        self.assertEqual("".join(pieces_of(children)), "Paragraf çok önemli söz ve kod_adibağ ")

    def test_blocks_are_told_from_inline_boxes(self):
        children = [child(TEXT, "Üst yazı"), child(LIST, "", ROW2), child(GROUP, "", ROW3, "ayrı kutu")]
        self.assertEqual(pieces_of(children), ["Üst yazı", None, None])
        self.assertEqual(pieces_of([child(GROUP, "", ROW1, "bir"), child(GROUP, "", ROW2, "iki")]), [None, None])


if __name__ == "__main__":
    unittest.main()

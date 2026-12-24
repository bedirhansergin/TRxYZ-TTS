import unittest

from trxyz_tts import brief


class Target(unittest.TestCase):
    def test_link_that_pretends(self):
        where, warning = brief.link("www.bankam.com.tr", "https://baska.example/giris", "https://haber.example/a")
        self.assertIn("Dikkat", warning)
        spoken = brief.target({"label": "www.bankam.com.tr bağlantısı", "where": where, "warning": warning})
        self.assertEqual(spoken.count("baska.example"), 1)

    def test_honest_links(self):
        page = "https://www.haber.com.tr/bugun"
        for text, url, expected in (("Spor", "https://spor.haber.com.tr/x", "Aynı sitede kalır"), ("haber.com.tr", "https://www.haber.com.tr/", "Aynı sitede kalır"),
                                    ("Rapor", "https://www.haber.com.tr/a/rapor.pdf", "PDF dosyası açar"), ("Yaz", "mailto:bilgi@ornek.com", "E-posta yazma penceresi açar: bilgi@ornek.com"),
                                    ("Harita", "https://harita.example/", "harita.example sitesine gider"), ("Yukarı", page + "#ust", "Aynı sayfada başka bir yere götürür")):
            with self.subTest(text):
                self.assertEqual(brief.link(text, url, page), (expected, ""))
        self.assertEqual(brief.link("Kötü", "http://[bozuk", page), ("", ""))

    def test_short_first_then_more(self):
        facts = {"label": "Kaydet butonu", "help": "Belgeyi diske yazar", "keys": "Ctrl+S", "section": "Dosya"}
        self.assertEqual(brief.target(facts), "Kaydet butonu. Belgeyi diske yazar. Kısayolu: Kontrol S.")
        self.assertEqual(brief.target(facts, True), "Dosya bölümünde.")

    def test_field_states(self):
        self.assertEqual(brief.target({"label": "Telefon yazı alanı", "empty": True, "required": True}), "Telefon yazı alanı. Boş, doldurulması zorunlu.")

    def test_unnamed_item_is_placed(self):
        self.assertEqual(brief.target({"label": "Adı verilmemiş düğme", "unnamed": True, "near": ["Kaydet"]}), "Adı verilmemiş düğme. Yanında: Kaydet.")


class Situation(unittest.TestCase):
    FORM = {"kind": "form", "title": "Üyelik - Kitaplık", "heading": "Üyelik", "alerts": [], "actions": ["Üye ol"]}

    def test_form_names_what_is_missing(self):
        fields = [{"name": "Ad", "empty": False, "required": True}, {"name": "Telefon", "empty": True, "required": True}]
        self.assertEqual(brief.situation({**self.FORM, "fields": fields})[1:], ["Zorunlu ama boş: Telefon."])
        fields[1]["empty"] = False
        self.assertEqual(brief.situation({**self.FORM, "fields": fields})[1:], ["2 alanın hepsi dolu.", "Sıradaki işlem: Üye ol."])

    def test_field_contents_are_never_spoken(self):
        fields = [{"name": "Ad", "empty": False, "value": "gizli içerik"}, {"name": "Soyad", "empty": True}]
        for more in (False, True):
            self.assertNotIn("gizli", " ".join(brief.situation({**self.FORM, "fields": fields}, more)))

    def test_folder_results_panel(self):
        self.assertEqual(brief.situation({"kind": "folder", "name": "Faturalar", "items": ["a.pdf", "b.pdf"], "count": "2 öğe"}),
                         ["Faturalar klasörü, 2 öğe.", "İlk sırada: a.pdf, b.pdf."])
        self.assertEqual(brief.situation({"kind": "results", "title": "x - Arama", "results": ["A", "B", "C"], "count": "Yaklaşık 9 sonuç"})[1], "Yaklaşık 9 sonuç.")
        self.assertIn("Yedekleme, yüzde 64.", brief.situation({"kind": "panel", "title": "Yedek", "progress": [("Yedekleme", 64)]}))

    def test_unknown_window_is_left_to_the_caller(self):
        self.assertIsNone(brief.situation({"title": "Bir pencere"}))



class Changes(unittest.TestCase):
    def test_progress_and_alerts(self):
        old = {"kind": "panel", "progress": [("Yedekleme", 64)], "alerts": []}
        self.assertEqual(brief.changes(old, {**old, "progress": [("Yedekleme", 80)]}), ["Yedekleme yüzde 64 iken şimdi yüzde 80."])
        self.assertEqual(brief.changes(old, {**old, "alerts": ["Disk doldu"]}), ["Yeni uyarı: Disk doldu."])
        self.assertEqual(brief.changes(old, old), [])

    def test_form_says_what_is_left(self):
        def form(name_empty, mail_wrong):
            return {"kind": "form", "fields": [{"name": "Ad", "empty": name_empty, "required": True}, {"name": "E-posta", "empty": False, "invalid": mail_wrong}]}
        self.assertEqual(brief.changes(form(True, True), form(False, True)), ["Doldurulan: Ad.", "Kalan: E-posta."])
        self.assertEqual(brief.changes(form(False, True), form(False, False)), ["Düzelen: E-posta.", "Eksik kalmadı."])

    def test_scrolling_a_folder_is_not_a_change(self):
        old = {"kind": "folder", "count": "40 öğe", "items": ["a", "b"], "selected": []}
        self.assertEqual(brief.changes(old, {**old, "items": ["c", "d"]}), [])
        self.assertEqual(brief.changes(old, {**old, "count": "41 öğe", "items": ["a", "b", "c"]}), ["Klasörde 40 öğe vardı, şimdi 41 öğe.", "Yeni: c."])

    def test_next_goes_round_both_ways(self):
        marks = [0, 1, 0, 1, 0]
        self.assertEqual([brief.next_index(marks, i) for i in (-1, 1, 3)], [1, 3, 1])
        self.assertEqual([brief.next_index(marks, i, True) for i in (3, 1)], [1, 3])
        self.assertIsNone(brief.next_index([0, 0], 0))

    def test_place(self):
        self.assertEqual([brief.place(1, 1), brief.place(2, 3), brief.place(12, 14)], ["Tek eksik bu", "İkinci eksik, toplam 3", "12 numaralı eksik, toplam 14"])


if __name__ == "__main__":
    unittest.main()

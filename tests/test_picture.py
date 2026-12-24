import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

try:
    import numpy as np
    from PIL import Image, ImageDraw
    from trxyz_tts import picture
except ImportError:
    picture = None

from trxyz_tts import brief


def photo(size, seed=1):
    """Smooth colour noise: like a photograph, no two neighbouring places are alike."""
    small = np.random.default_rng(seed).integers(0, 255, (size[1] // 16 + 2, size[0] // 16 + 2, 3), np.uint8)
    return Image.fromarray(small).resize(size, Image.Resampling.BICUBIC)


@unittest.skipUnless(picture, "numpy and Pillow are optional")
class Where(unittest.TestCase):
    def page(self, colour="white"):
        page = Image.new("RGB", (1200, 800), colour)
        page.paste(photo((360, 240)), (100, 120))
        return page

    def near(self, box, expected, slack=8):
        self.assertIsNotNone(box)
        self.assertTrue(all(abs(a - b) <= slack for a, b in zip(box, expected)), (box, expected))

    def test_photo_on_light_and_dark_pages(self):
        for colour in ("white", "#1b1b1f"):
            with self.subTest(colour):
                self.near(picture.region(self.page(colour), 280, 240), (100, 120, 460, 360))

    def test_photo_inside_a_card(self):
        page = Image.new("RGB", (1200, 800), "white")
        ImageDraw.Draw(page).rectangle((80, 100, 480, 460), fill="#dfe6ef")
        page.paste(photo((360, 240)), (100, 120))
        self.near(picture.region(page, 280, 240), (100, 120, 460, 360))

    def test_small_icon_and_full_screen(self):
        page = Image.new("RGB", (900, 600), "white")
        ImageDraw.Draw(page).ellipse((400, 300, 428, 328), fill="navy")
        self.near(picture.region(page, 414, 314), (400, 300, 428, 328), 12)
        self.assertEqual(picture.region(photo((900, 600)), 400, 300), (0, 0, 900, 600))

    def test_empty_place_beside_things(self):
        page = self.page()
        ImageDraw.Draw(page).text((700, 500), "Uzakta bir yazı", fill="black")
        self.assertIsNone(picture.region(page, 900, 200))
        self.assertIsNone(picture.region(Image.new("RGB", (400, 300), "white"), 200, 150))

    def test_blank_and_busy(self):
        self.assertEqual([picture.blank(Image.new("RGB", (90, 60), c)) for c in ("black", "white", "red")], ["siyah", "beyaz", "tek renk"])
        self.assertEqual(picture.blank(photo((90, 60))), "")
        self.assertTrue(picture.busy(photo((400, 300))))
        self.assertFalse(picture.busy(Image.new("RGB", (400, 300), "white")))

    def test_words_are_hidden_and_the_rest_is_untouched(self):
        im = photo((400, 200))
        ImageDraw.Draw(im).rectangle((100, 80, 220, 100), fill="white")
        out = picture.hide(im, [(100, 80, 220, 100), (390, 190, 480, 260), (50, 50, 50, 50)])
        self.assertGreater(abs(int(np.asarray(im)[90, 104, 0]) - int(np.asarray(out)[90, 104, 0])), 0)
        self.assertTrue((np.asarray(im)[:70, :380] == np.asarray(out)[:70, :380]).mean() > .98)
        self.assertEqual(out.size, im.size)


def words(*items):
    return [{"text": " ".join(t for t, *_ in line), "rect": (0, 0, 1, 1), "words": [{"text": t, "rect": (l, y, r, y + 20)} for t, l, r, y in line]} for line in items]


@unittest.skipUnless(picture, "numpy and Pillow are optional")
class Written(unittest.TestCase):
    def test_table_is_read_by_row(self):
        lines = words([("08.30", 0, 50, 0)], [("09.15", 0, 50, 40)], [("Ankara", 200, 270, 1)], [("Muğla", 200, 260, 41)], [("Peron", 400, 450, 0), ("4", 456, 466, 0)], [("İptal", 400, 440, 40)])
        self.assertEqual(picture.layout(lines), "08.30, Ankara, Peron 4. 09.15, Muğla, İptal")

    def test_same_word_from_two_lines_is_read_once(self):
        lines = words([("Süt", 0, 30, 0), ("42,50", 200, 250, 0)], [("42,50", 201, 250, 1)])
        self.assertEqual(picture.layout(lines), "Süt, 42,50")

    def test_running_text_is_joined(self):
        lines = words([("Huzur,", 0, 60, 0), ("bazen", 66, 120, 0)], [("kıyıda", 0, 60, 30), ("oturmaktır", 66, 160, 30)])
        self.assertEqual(picture.layout(lines), "Huzur, bazen kıyıda oturmaktır")

    def test_dotted_leaders(self):
        self.assertEqual(picture.layout(words([("TOPLAM.............", 0, 190, 0), ("189,85", 196, 260, 0)])), "TOPLAM, 189,85")
        self.assertEqual(picture.layout([]), "")

    def test_two_columns(self):
        lines = []
        for i in range(5):
            for x, side in ((0, "sol"), (600, "sağ")):
                lines += words([(w, x + 60 * k, x + 60 * k + 54, i * 30) for k, w in enumerate((side + str(i), "bir", "iki", "üç", "dört"))])
        text = picture.layout(lines)
        self.assertLess(text.index("sol4"), text.index("sağ0"))

    def test_chart_and_repeats(self):
        self.assertTrue(picture.chart("Aylık satışlar. 71. 55. 42. 38. Ocak, Şubat"))
        self.assertFalse(picture.chart("08.30, Ankara. 09.15, Muğla. TOPLAM, 189,85"))
        self.assertTrue(picture.repeats("DİKKAT. Islak zemin", "Dikkat! Islak zemin var."))
        self.assertFalse(picture.repeats("Açıkhava Tiyatrosu, İzmir", "Konser Açıkhava Tiyatrosu'nda."))
        self.assertFalse(picture.repeats("", "Bir göl."))

    def test_choice_between_two_readings(self):
        self.assertEqual(picture.choose("Açıkhava Tiyatrosu, İzmir. Bilet 350 TL", "Açıkhave Tiyatrosu, İzmir. Bilet 350 TL"), "Açıkhava Tiyatrosu, İzmir. Bilet 350 TL")
        self.assertEqual(picture.choose("Ses siz olu n, sınav", "Sessiz olun, sınav var"), "Sessiz olun, sınav var")
        self.assertEqual(picture.choose("ıı", ""), "")


@unittest.skipUnless(picture, "numpy and Pillow are optional")
class Shown(unittest.TestCase):
    def test_clean(self):
        for raw, expected in (("Bu görselde **sakin** bir göl var.", "Sakin bir göl var."), ("Bu, mavi bir tabeladır.", "Mavi bir tabeladır."),
                              ("Sesli yönlendirme: Bir kedi.", "Bir kedi."), ("40x40 piksel boyutunda, beyaz bir tabela.", "Beyaz bir tabela."), ("Bir kedi 🐈 var.", "Bir kedi var."), ("itfaiye aracı", "İtfaiye aracı"),
                              ("Liste.\n- Bir\n- İki", "Liste. Bir. İki"), ("Huzur, bazen\nkıyıda", "Huzur, bazen kıyıda"), ("一只猫", ""), ("", "")):
            with self.subTest(raw):
                self.assertEqual(picture.clean(raw), expected)
        self.assertEqual(picture.clean("Bir kedi oturuyor, bakıyor. Arkada bir ma", True), "Bir kedi oturuyor, bakıyor.")
        self.assertEqual(picture.clean("Bir kedi var. Bir kedi var. Bir kedi var."), "Bir kedi var.")

    def test_sizes_for_the_model(self):
        self.assertEqual(max(picture.prepare(photo((40, 24))).size), 256)
        self.assertEqual(picture.prepare(photo((2560, 1440))).size, (1280, 720))
        self.assertEqual(picture.prepare(photo((640, 400))).size, (640, 400))

    def test_nothing_happens_without_model_files(self):
        with tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, VISION_DIR=empty):
            m = picture.Model()
            self.assertEqual(m.ask(photo((64, 64))), "")
            self.assertIsNone(m.process)


@unittest.skipUnless(picture, "numpy and Pillow are optional")
class Conversation(unittest.TestCase):
    """The client against a small stand-in for the model server."""
    def setUp(self):
        case = self
        self.asked, self.words, self.gate = [], ["Bir ", "kedi ", "var."], threading.Event()

        class Stub(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                case.asked.append((self.headers["Authorization"], body))
                self.send_response(200)
                self.end_headers()
                try:
                    for w in case.words:
                        self.wfile.write(b"data: " + json.dumps({"choices": [{"delta": {"content": w}}]}).encode() + b"\n\n")
                        self.wfile.flush()
                    self.wfile.write(b"data: [DONE]\n\n")
                except OSError:
                    pass

            def log_message(self, *a):
                pass
        self.server = HTTPServer(("127.0.0.1", 0), Stub)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.model = picture.Model()
        self.model.process = mock.Mock(poll=lambda: None)
        self.model.port, self.model.key = self.server.server_port, "anahtar"
        ready = mock.patch.object(picture, "ready", lambda: True)
        ready.start()
        self.addCleanup(ready.stop)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def test_answer_is_joined_and_remembered(self):
        im = photo((300, 200))
        self.assertEqual(self.model.ask(im), "Bir kedi var.")
        self.assertEqual(self.model.ask(im), "Bir kedi var.")
        self.assertEqual(len(self.asked), 1)
        key, body = self.asked[0]
        self.assertEqual(key, "Bearer anahtar")
        self.assertTrue(body["messages"][1]["content"][0]["image_url"]["url"].startswith("data:image/png;base64,"))

    def test_cancel_gives_nothing_and_is_not_remembered(self):
        calls = iter([False, False, False, False, True] + [True] * 50)
        self.assertEqual(self.model.ask(photo((300, 200)), cancelled=lambda: next(calls)), "")
        self.assertEqual(self.model.ask(photo((300, 200))), "Bir kedi var.")

    def test_no_text_answer(self):
        self.words = ["YOK"]
        self.assertEqual(self.model.ask(photo((300, 200)), "text"), "")

    def test_stays_ready_however_long_nobody_asks(self):
        self.model.used, self.model.wanted, self.model.free = -10_000_000, True, lambda: 3000
        for _ in range(50):
            self.model.look()
        self.model.process.kill.assert_not_called()
        self.assertTrue(self.model.running())

    def test_makes_room_for_another_program_and_comes_back(self):
        self.model.used, self.model.wanted = -10000, True
        process, free = self.model.process, [100]
        self.model.free = lambda: free[0]
        self.model.look()
        process.kill.assert_not_called()  # one short peak is not enough
        self.model.look()
        process.kill.assert_called_once()
        with mock.patch.object(self.model, "_start") as start:
            free[0] = 4000
            self.model.look()
            self.model.look()
            start.assert_not_called()
            free[0] = 7000
            self.model.look()
            self.model.look()
            start.assert_called_once()

    def test_unreadable_memory_changes_nothing(self):
        self.model.used, self.model.wanted, self.model.free = -10000, True, lambda: None
        self.model.look()
        self.model.look()
        self.model.process.kill.assert_not_called()


class Wording(unittest.TestCase):
    def test_label(self):
        self.assertEqual(brief.picture_label("Resim", "Göl manzarası"), "Resim: Göl manzarası.")
        for junk in ("IMG_2041.jpg", "image", "https://ornek.com/a.png", "resim 3", ""):
            with self.subTest(junk):
                self.assertEqual(brief.picture_label("Resim", junk), "Resim.")
        self.assertEqual(brief.picture_label("Resim", "", "Kedi mamaları"), "Resim. Kedi mamaları bağlantısı.")
        self.assertIn("Bakıyorum", brief.picture_label("Resim", waiting=True))

    def test_answer(self):
        self.assertEqual(brief.picture_answer("Sarı bir levha.", "DİKKAT"), "Sarı bir levha. Üzerindeki yazı: DİKKAT.")
        self.assertEqual(brief.picture_answer("", "DİKKAT"), "Yazılı bir resim: DİKKAT.")
        self.assertEqual(brief.picture_answer("Dikkat levhası.", "DİKKAT", said=True), "Dikkat levhası.")
        self.assertEqual(brief.picture_answer("Ocakta 42.", "42. 38. 55", chart=True), "Ocakta 42.")
        self.assertEqual(brief.picture_answer("Yazı dışında hiçbir şey yok.", "Fiş"), "Yazılı bir resim: Fiş.")
        self.assertEqual(brief.picture_answer("", ""), "")

    def test_blur_is_not_described(self):
        self.assertEqual(brief.without_blur("Bir göl var. Ortada bulanık bir alan var. Kıyıda ağaçlar var."), "Bir göl var. Kıyıda ağaçlar var.")
        self.assertEqual(brief.first_sentence("Bir tabela. Üzerinde saatler var."), "Bir tabela.")

    def test_icon(self):
        self.assertEqual(brief.icon("Yazıcı simgesi."), "Üzerinde yazıcı simgesi var.")
        self.assertEqual(brief.icon("Işık"), "Üzerinde ışık simgesi var.")
        self.assertEqual(brief.icon(""), "")


if __name__ == "__main__":
    unittest.main()

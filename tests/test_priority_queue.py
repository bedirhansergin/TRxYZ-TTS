import unittest
from threading import Event
from trxyz_tts.queue import SpeechQueue

class PriorityTests(unittest.TestCase):
    def test_priority_and_fifo(self):
        entered, release, done = Event(), Event(), Event()
        seen = []
        def play(job, ready):
            if job.text == "first":
                entered.set()
                release.wait(3)
            seen.append(job.text)
            if len(seen) == 4:
                done.set()
        q = SpeechQueue(play)
        try:
            q.submit("first")
            self.assertTrue(entered.wait(2))
            q.submit("normal")
            q.submit("urgent1", priority=10)
            q.submit("urgent2", priority=10)
            release.set()
            self.assertTrue(done.wait(2))
            self.assertEqual(seen, ["first", "urgent1", "urgent2", "normal"])
        finally:
            release.set()
            q.close()
            q._worker.join(2)

    def test_invalid_priority(self):
        q = SpeechQueue(lambda *args: None)
        try:
            with self.assertRaises(TypeError):
                q.submit("text", priority="urgent")
        finally:
            q.close()
            q._worker.join(2)
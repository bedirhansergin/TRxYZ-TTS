import unittest
from unittest.mock import patch
from pathlib import Path
from trxyz_tts.audio_sink import PersistentPlayback

class StreamSafety(unittest.TestCase):
    def test_cancelled_stream_is_closed_and_not_cached(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest('numpy missing')
        state = {'ready': True, 'closed': False}
        class Engine:
            sample_rate = 48000
            def stream(self, text):
                try:
                    yield np.ones(10, dtype='float32')
                    state['ready'] = False
                    yield np.ones(10, dtype='float32')
                finally:
                    state['closed'] = True
        class Sink:
            count = 0
            def push(self, *args):
                self.count += 1
                return True
        playback = PersistentPlayback(None)
        playback.sink = Sink()
        engine = Engine()
        with patch('trxyz_tts.pronunciation.user_dictionary', return_value=Path('nonexistent-test-dictionary.json')):
            self.assertFalse(playback._play_segment(engine, 'Motor haz\u0131r', 1, lambda: state['ready'], playback.cache))
        self.assertTrue(state['closed'])
        self.assertEqual(playback.sink.count, 1)
        self.assertEqual(playback.cache.size, 0)

    def test_restart_threshold_above_half_capacity(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy missing")
        from collections import deque
        from threading import Condition
        from types import SimpleNamespace
        from trxyz_tts.audio_sink import PersistentAudio
        sink = PersistentAudio.__new__(PersistentAudio)
        sink.np = np
        sink.stream = SimpleNamespace(active=True)
        sink.rate = 1000
        sink.cv = Condition()
        sink.buf = deque()
        sink.closed = False
        sink.generation = 0
        sink.limit = 200
        sink.target = 160
        token = sink.begin()
        output = np.empty((20, 1))
        def callback(timeout):
            self.assertEqual(sink.frames, sink.limit)
            sink._callback(output, 20, SimpleNamespace(outputBufferDacTime=1),
                           SimpleNamespace(output_underflow=False))
            self.assertEqual(sink.frames, 180)
        with patch.object(sink.cv, "wait", side_effect=callback):
            self.assertTrue(sink.push(token, np.arange(120), 1000))
            self.assertTrue(sink.push(token, np.arange(120, 220), 1000))
        self.assertEqual(sink.frames, 200)
        np.testing.assert_array_equal(output[:, 0], np.arange(20))
        np.testing.assert_array_equal(np.concatenate(sink.buf), np.arange(20, 220))
        sink.cancel()
        self.assertFalse(sink.push(token, np.ones(10), 1000))

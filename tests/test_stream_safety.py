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
            self.assertFalse(playback._play_segment(engine, 'Motor haz\u0131r', 1, lambda: state['ready']))
        self.assertTrue(state['closed'])
        self.assertEqual(playback.sink.count, 1)
        self.assertEqual(playback.cache.size, 0)

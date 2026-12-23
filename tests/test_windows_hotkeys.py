import unittest

from trxyz_tts.windows_hotkeys import action_for


class WindowsHotkeys(unittest.TestCase):
    def test_review_navigation(self):
        self.assertEqual(action_for(0x51), "review-prev")
        self.assertEqual(action_for(0x45), "review-next")

    def test_existing_smart_actions(self):
        self.assertEqual(action_for(0x44), "detail")
        self.assertEqual(action_for(0x53), "summary")

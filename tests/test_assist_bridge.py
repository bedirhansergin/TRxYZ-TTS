import unittest
from unittest.mock import patch,Mock
from pathlib import Path
import sys,json
from trxyz_tts.assist_bridge import LocalAssist
class Bridge(unittest.TestCase):
    def test_request_stdin(self):
        b=LocalAssist(sys.executable,Path.cwd(),persistent=False)
        with patch("subprocess.run",return_value=Mock(returncode=0,stdout='{"translation":"test"}')) as run:
            self.assertEqual(b.request("translate",text="private sample")["translation"],"test")
            self.assertNotIn("private sample",str(run.call_args.args[0]))
            self.assertEqual(json.loads(run.call_args.kwargs["input"])["text"],"private sample")
    def test_reject_unknown(self):
        b=LocalAssist(sys.executable)
        with self.assertRaises(ValueError):b.request("network")
    def test_size_limit(self):
        b=LocalAssist(sys.executable,Path.cwd())
        with self.assertRaises(ValueError):b.request("translate",text="a"*70000)

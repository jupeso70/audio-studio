import sys, unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import cd_metadata as m
class NetworkTest(unittest.TestCase):
    def test_retry(self):
        with patch.object(m,'fetch',side_effect=[HTTPError('url',503,'busy',{},None),b'{}']) as f, patch.object(m.time,'sleep') as sleep:
            self.assertEqual(m.mb('release',{}),{}); self.assertEqual(f.call_count,2); sleep.assert_any_call(2)
    def test_404(self):
        with patch.object(m,'fetch',side_effect=HTTPError('url',404,'missing',{},None)) as f, patch.object(m.time,'sleep'):
            with self.assertRaises(HTTPError):m.mb('release',{})
            self.assertEqual(f.call_count,1)
    def test_exhausted(self):
        with patch.object(m,'fetch',side_effect=HTTPError('url',503,'busy',{},None)) as f, patch.object(m.time,'sleep'):
            with self.assertRaisesRegex(RuntimeError,'4 attempts'):m.mb('release',{})
            self.assertEqual(f.call_count,4)

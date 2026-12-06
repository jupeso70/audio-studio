import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from session_state import encode_session, decode_session

class SessionTests(unittest.TestCase):
    def test_roundtrip(self):
        paths=[Path('ä.mp3'),Path('b.flac')]
        self.assertEqual(decode_session(encode_session(paths,paths[1],42)),(paths,paths[1],42))
    def test_invalid(self):
        for raw in ('','[]','null','{'):
            self.assertEqual(decode_session(raw),([],None,0))
    def test_duplicates(self):
        self.assertEqual(decode_session('{"paths":["a.mp3","a.mp3",null],"offset":-5}'),([Path('a.mp3')],None,0))
    def test_nonfinite(self):
        self.assertEqual(decode_session('{"offset":NaN}'),([],None,0))

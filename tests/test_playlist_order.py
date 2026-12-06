import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from playlist_manager import sort_key, move_rows, total_duration

class PlaylistOrderTests(unittest.TestCase):
    def test_numeric(self):
        self.assertLess(sort_key('9',0),sort_key('▶ 10',0))
        self.assertLess(sort_key('99 kbps',5),sort_key('320 kbps',5))
        self.assertLess(sort_key('1977',7),sort_key('2010',7))
    def test_text_and_duration(self):
        self.assertLess(sort_key('accept',2),sort_key('KISS',2))
        self.assertLess(sort_key('9:00',3,540),sort_key('10:00',3,600))
    def test_move(self):
        self.assertEqual(move_rows(5,[1,3],5),[0,2,4,1,3])
        self.assertEqual(move_rows(5,[3,4],0),[3,4,0,1,2])
        self.assertEqual(move_rows(5,[1,2],2),list(range(5)))
    def test_duration(self):
        self.assertEqual(total_duration(8226*60+24),'137:06:24')

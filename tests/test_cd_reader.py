import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from cd_reader import parse_toc
class TocTest(unittest.TestCase):
    def test_audio_and_data(self):
        data=bytes([0,26,1,2,0,0x10,1,0,0,0,2,0,0,0x14,2,0,0,3,2,0,0,0x10,170,0,0,4,2,0])
        tracks=parse_toc(data,'D:'); self.assertEqual(len(tracks),1); self.assertEqual(tracks[0].duration,180)
    def test_multisession(self):
        basic=bytes([0,26,1,2,0,0x10,1,0,0,0,2,0,0,0x14,2,0,0,9,46,0,0,0x10,170,0,0,12,0,0])
        full=bytes([0,24,1,2,1,0x10,0,1,0,0,0,0,0,2,0,1,0x10,0,0xA2,0,0,0,0,7,14,0])
        tracks=parse_toc(basic,'D:',full)
        self.assertEqual(len(tracks),1); self.assertEqual(tracks[0].duration,432)
    def test_invalid(self):
        with self.assertRaises(ValueError):parse_toc(b'', 'D:')
if __name__=='__main__':unittest.main()

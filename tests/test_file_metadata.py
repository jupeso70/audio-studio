import sys, tempfile, unittest, wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from file_metadata import read_file,write_file
from mutagen.wave import WAVE
class FileMetadataTests(unittest.TestCase):
    def test_wave_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.wav'
            with wave.open(str(p),'wb') as w:
                w.setparams((1,2,8000,0,'NONE','not compressed')); w.writeframes(b'\0'*1600)
            write_file(p,{'artist':'Artist','album':'Album','genre':'Rock'},'Title')
            fields,art=read_file(p)
            self.assertEqual(fields['album'],'Album'); self.assertEqual(fields['artist'],'Artist'); self.assertEqual(art,b'')
            write_file(p,{'genre':'Metal'},'New title')
            self.assertEqual(read_file(p)[0]['album'],'Album'); self.assertEqual(str(WAVE(p).tags['TIT2']),'New title')
            with wave.open(str(p),'rb') as w:self.assertEqual(w.readframes(800),b'\0'*1600)

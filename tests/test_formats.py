import sys, unittest, tempfile, wave, threading
from pathlib import Path
from unittest.mock import patch
import numpy as np
import soundfile as sf
from mutagen import File
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import cd_ripper as r
from cd_reader import Track
import cd_metadata as m
class Formats(unittest.TestCase):
    def test_rip_formats(self):
        t=Track('D:',1,0,75); pcm=np.arange(44100*2,dtype=np.int16).reshape(-1,2)
        class FakeCD:
            def __init__(self,*a): pass
            def __enter__(self): return self
            def __exit__(self,*a): pass
            def toc(self,*a): return [t]
            def read(self,start,count): return pcm[start*588:(start+count)*588].astype('<i2').tobytes()
        with tempfile.TemporaryDirectory() as d, patch.object(r,'CD',FakeCD):
            for fmt in ('MP3','FLAC','WAV'):
                with self.subTest(fmt=fmt):
                    args=([t],{t:dict(artist='Artist',album='Album',names={'1':'Title'})},{},d,320,False,True,True,threading.Event(),lambda *a:None,fmt,5)
                    self.assertEqual(r.rip_tracks(*args),(1,0,[],False))
                    p=Path(d)/('01 - Title.'+fmt.lower()); a=File(p)
                    self.assertAlmostEqual(a.info.length,1,delta=.1)
                    if fmt!='MP3':
                        samples,rate=sf.read(p,dtype='int16'); self.assertEqual(rate,44100); np.testing.assert_array_equal(samples,pcm)
                    self.assertEqual(r.rip_tracks(*args),(0,1,[],False))
    def test_partial(self):
        tracks=[Track('D:',1,0,75)]
        data={'releases':[{'id':'x','media':[{'tracks':[{'title':'A'},{'title':'B'}]}]}]}
        self.assertEqual(m.candidates(data,tracks),[])
        self.assertEqual(m.candidates(data,tracks,partial=True)[0]['track_count'],2)

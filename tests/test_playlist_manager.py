import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from playlist_manager import save_playlist, load_playlist

class PlaylistTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); a=root/'Ääni.mp3'; b=root/'#song.flac'; a.touch(); b.touch()
            p=root/'list.m3u8'; save_playlist(p,[b,a]); self.assertEqual(load_playlist(p),([b,a],[])); self.assertIn('./#song.flac',p.read_text())
    def test_missing_and_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); a=root/'a.wav'; a.touch(); p=root/'list.m3u8'; p.write_text('#EXTM3U\n#EXTINF:1,A\na.wav\na.wav\nmissing.mp3\nhttps://example.com/a.mp3\n')
            self.assertEqual(load_playlist(p),([a],['missing.mp3','https://example.com/a.mp3']))
    def test_empty(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'empty.m3u8'; save_playlist(p,[]); self.assertEqual(load_playlist(p),([],[]))
    def test_legacy(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); a=root/'Ä.mp3'; a.touch(); p=root/'list.m3u'; p.write_bytes('Ä.mp3\n'.encode('cp1252')); self.assertEqual(load_playlist(p),([a],[]))

    def test_multiple(self):
        from playlist_manager import load_playlists
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); a=root/'a.mp3'; b=root/'b.flac'; a.touch(); b.touch()
            x=root/'x.m3u8'; y=root/'y.m3u8'; save_playlist(x,[a]); save_playlist(y,[a,b]); self.assertEqual(load_playlists([x,y]),([a,b],[]))
    def test_filter(self):
        from playlist_manager import matches_filter
        fields=['Hells Bells','AC/DC','Back in Black','1980']
        self.assertTrue(matches_filter(fields,'ac/dc 1980')); self.assertTrue(matches_filter(fields,'')); self.assertFalse(matches_filter(fields,'1990'))

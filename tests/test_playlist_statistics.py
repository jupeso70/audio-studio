import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from playlist_manager import duplicate_rows, playlist_statistics, describe_statistics

class StatisticsTests(unittest.TestCase):
    def test_duplicates(self):
        rows=[('Song','Band','Album',120),('song','BAND','album',120.1),('Song','Band','Live',120),('Song','','Album',120)]
        self.assertEqual(duplicate_rows(rows),[1])
        self.assertEqual(duplicate_rows(rows,1),[0])
    def test_unknown(self):
        self.assertEqual(duplicate_rows([('a','b','c',None)]*2),[])
    def test_stats(self):
        s=playlist_statistics([('Band','Album','MP3',120),('band','album','FLAC',None),('Other','Album','MP3',60)])
        self.assertEqual(s,dict(tracks=3,artists=2,albums=2,formats={'MP3':2,'FLAC':1},duration=180,unknown=1))
    def test_empty(self):
        self.assertEqual(playlist_statistics([])['tracks'],0)

    def test_format_preferences(self):
        rows=[('Song','Band','Album',120,f) for f in ('MP3','WAV','FLAC')]
        for fmt, expected in [('MP3',[1,2]),('WAV',[0,2]),('FLAC',[0,1]),('OGG',[1,2])]:
            self.assertEqual(duplicate_rows(rows, preference=(fmt,)),expected)
        self.assertEqual(duplicate_rows(rows, preference=('FLAC','WAV')),[0,2])
        self.assertEqual(duplicate_rows(rows, playing=0, preference=('FLAC',)),[1,2])
    def test_duration_display(self):
        self.assertNotIn('Unknown durations',describe_statistics('Empty',[]))
        self.assertNotIn('Unknown durations',describe_statistics('Known',[('a','b','MP3',60)]))
        self.assertIn('Unknown durations: 1',describe_statistics('Unknown',[('a','b','MP3',None)]))

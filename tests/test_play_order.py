import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from play_order import PlayOrder
class OrderTests(unittest.TestCase):
    def test_cycle(self):
        o=PlayOrder(); o.reset(0); tracks=list(range(8)); current=0; seen=[0]
        for _ in range(7):
            current=o.step(tracks,current,1); seen.append(current)
        self.assertEqual(set(seen),set(tracks)); self.assertIsNone(o.step(tracks,current,1)); self.assertNotEqual(o.step(tracks,current,1,True),current)
    def test_history(self):
        o=PlayOrder(); o.reset(0); n=o.step([0,1],0,1); self.assertEqual(n,1); self.assertEqual(o.step([0,1],1,-1),0); self.assertEqual(o.step([0,1],0,1),1)
    def test_prune(self):
        o=PlayOrder(); o.reset(0); o.record(1); o.prune([1,2]); self.assertEqual(o.history,[1]); self.assertEqual(o.step([1,2],1,1),2)
    def test_single(self):
        o=PlayOrder(); o.reset(1); self.assertIsNone(o.step([1],1,1)); self.assertEqual(o.step([1],1,1,True),1)

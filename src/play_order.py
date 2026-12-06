"""Shuffle cycles and navigation history, independent of the GUI."""
import random

class PlayOrder:
    def __init__(self):
        self.history=[]; self.position=-1; self.seen=set()
    def reset(self, current=None):
        self.history=[] if current is None else [current]
        self.position=len(self.history)-1; self.seen=set(self.history)
    def record(self, track):
        if self.position>=0 and self.history[self.position]==track:return
        self.history=self.history[:self.position+1]+[track]
        self.position=len(self.history)-1; self.seen.add(track)
    def prune(self, tracks):
        allowed=set(tracks); old=self.history
        self.position=sum(t in allowed for t in old[:self.position+1])-1
        self.history=[t for t in old if t in allowed]; self.seen.intersection_update(allowed)
    def step(self, tracks, current, direction, repeat=False):
        self.prune(tracks)
        if not tracks:return None
        if direction<0:
            if self.position<=0:return None
            self.position-=1; return self.history[self.position]
        if self.position+1<len(self.history):
            self.position+=1; return self.history[self.position]
        if current is not None:self.seen.add(current)
        choices=[t for t in tracks if t not in self.seen]
        if not choices and repeat:
            self.seen.clear(); choices=[t for t in tracks if t!=current] or list(tracks)
            # Current belongs to the previous cycle; allow it later in this cycle.
        if not choices:return None
        track=random.choice(choices); self.record(track); return track

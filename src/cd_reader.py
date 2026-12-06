# Copyright (C) 2026 jupeso70
# SPDX-License-Identifier: GPL-3.0-only
"""Windows digital CD audio extraction (2352 bytes per sector)."""
import ctypes as C
from ctypes import wintypes as W
from dataclasses import dataclass
from array import array
import sys

@dataclass(frozen=True)
class Track:
    drive: str
    number: int
    start: int
    end: int
    @property
    def duration(self): return (self.end-self.start)/75
    @property
    def name(self): return f'CD Track {self.number:02d}'

def session_ends(data):
    """Full TOC: map each track to its session lead-out (MSF)."""
    if len(data)<4: return {}
    entries=[data[i:i+11] for i in range(4,len(data)-10,11)]
    ends={e[0]:(e[8]*60+e[9])*75+e[10]-150 for e in entries if e[3]==0xA2}
    return {e[3]:ends[e[0]] for e in entries if 1<=e[3]<=99 and e[0] in ends}

def parse_toc(data, drive, full_toc=b''):
    if len(data)<4: raise ValueError('Invalid CD table of contents')
    count=data[3]-data[2]+1
    if count<1 or len(data)<4+8*(count+1): raise ValueError('Incomplete CD table of contents')
    entries=[data[4+i*8:12+i*8] for i in range(count+1)]
    def lba(e): return (e[5]*60+e[6])*75+e[7]-150
    ends=session_ends(full_toc)
    tracks=[]
    for i,e in enumerate(entries[:-1]):
        if e[1]&4: continue
        start=lba(e); end=min(lba(entries[i+1]),ends.get(e[2],lba(entries[i+1])))
        if start>=0 and end>start: tracks.append(Track(drive,e[2],start,end))
    return tracks

def kernel():
    if sys.platform!='win32': raise OSError('CD access requires Windows')
    k=C.WinDLL('kernel32',use_last_error=True)
    k.CreateFileW.argtypes=[W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p,W.DWORD,W.DWORD,W.HANDLE]; k.CreateFileW.restype=W.HANDLE
    k.DeviceIoControl.argtypes=[W.HANDLE,W.DWORD,C.c_void_p,W.DWORD,C.c_void_p,W.DWORD,C.POINTER(W.DWORD),C.c_void_p]; k.DeviceIoControl.restype=W.BOOL
    k.CloseHandle.argtypes=[W.HANDLE]; k.CloseHandle.restype=W.BOOL
    k.GetDriveTypeW.argtypes=[W.LPCWSTR]; k.GetDriveTypeW.restype=W.UINT
    return k

def drives():
    if sys.platform!='win32': return []
    k=kernel(); return [f'{chr(i)}:' for i in range(65,91) if k.GetDriveTypeW(f'{chr(i)}:\\')==5]

class RawRead(C.Structure):
    _fields_=[('offset',C.c_int64),('count',W.ULONG),('mode',C.c_int)]

class CD:
    def __init__(self,drive):
        self.k=kernel(); self.handle=self.k.CreateFileW('\\\\.\\'+drive,0x80000000,3,None,3,0,None)
        if self.handle==C.c_void_p(-1).value: raise C.WinError(C.get_last_error())
    def __enter__(self): return self
    def __exit__(self,*args): self.close()
    def close(self):
        if self.handle is not None: self.k.CloseHandle(self.handle); self.handle=None
    def ioctl(self,code,inp=None,size=0):
        out=C.create_string_buffer(size) if size else None; n=W.DWORD()
        if not self.k.DeviceIoControl(self.handle,code,C.byref(inp) if inp is not None else None,C.sizeof(inp) if inp is not None else 0,out,size,C.byref(n),None): raise C.WinError(C.get_last_error())
        return out.raw[:n.value] if out is not None else b''
    def toc(self,drive):
        basic=self.ioctl(0x24000,size=804)
        full=b''
        if any(basic[i+1]&4 for i in range(4,len(basic)-8,8)):
            try: full=self.ioctl(0x24054,(C.c_ubyte*4)(2,0,0,0),4096)
            except OSError: pass
        return parse_toc(basic,drive,full)
    def read(self,sector,count):
        data=self.ioctl(0x2403e,RawRead(sector*2048,count,2),count*2352)
        if len(data)!=count*2352: raise OSError('Incomplete CD audio read')
        return data
    def eject(self): self.ioctl(0x2d4808)

def stream_track(track,offset=0):
    """Primed by caller; accepts frame counts, returns signed 16-bit stereo."""
    sector=track.start+offset//588; skip=(offset%588)*4; pending=b''
    requested=yield b''
    with CD(track.drive) as cd:
        while True:
            need=requested*4
            while len(pending)<need and sector<track.end:
                count=min(16,track.end-sector); data=cd.read(sector,count); sector+=count
                pending+=data[skip:]; skip=0
            if not pending: return
            data,pending=pending[:need],pending[need:]
            samples=array('h'); samples.frombytes(data)
            requested=yield samples

# SPDX-License-Identifier: GPL-3.0-only
import base64
from mutagen import File
from mutagen.id3 import TIT2,TPE1,TPE2,TALB,TDRC,TCON,APIC
from mutagen.flac import Picture

FIELDS={'artist':TPE2,'album':TALB,'date':TDRC,'genre':TCON}
KEYS={'artist':'albumartist','album':'album','date':'date','genre':'genre'}

def read_file(path):
    a=File(path)
    if a is None: raise ValueError(f'Unsupported audio: {path}')
    t=a.tags or {}
    id3=path.suffix.lower() in ('.mp3','.wav')
    def get(k):
        v=t.get(k,''); return str(v[0]) if isinstance(v,list) and v else str(v)
    fields={k:get(v.__name__ if id3 else KEYS[k]) for k,v in FIELDS.items()}
    fields['artist']=fields['artist'] or get('TPE1' if id3 else 'artist')
    pics=t.getall('APIC') if id3 and hasattr(t,'getall') else getattr(a,'pictures',[])
    if not pics and not id3:
        for value in t.get('metadata_block_picture',[]):
            try:pics.append(Picture(base64.b64decode(value)))
            except Exception:pass
    return fields, pics[0].data if pics else b''

def write_file(path,fields,title,art=None):
    a=File(path)
    if a is None:raise ValueError(f'Unsupported audio: {path}')
    if a.tags is None:a.add_tags()
    t=a.tags; id3=path.suffix.lower() in ('.mp3','.wav')
    if id3:
        for cls,value in [(TIT2,title)]+[(FIELDS[k],v) for k,v in fields.items()]:
            t.delall(cls.__name__)
            if value:t.add(cls(encoding=3,text=[value]))
        if 'artist' in fields and not t.get('TPE1') and fields['artist']:t.add(TPE1(encoding=3,text=[fields['artist']]))
        if art is not None:
            t.delall('APIC')
            if art:t.add(APIC(encoding=3,mime='image/png' if art.startswith(b'\x89PNG') else 'image/jpeg',type=3,desc='Cover',data=art))
    else:
        for k,v in [('title',title)]+[(KEYS[k],v) for k,v in fields.items()]:
            if v:t[k]=[v]
            elif k in t:del t[k]
        if 'artist' in fields and not t.get('artist') and fields['artist']:t['artist']=[fields['artist']]
        if art is not None:
            pic=Picture(); pic.type=3; pic.mime='image/png' if art.startswith(b'\x89PNG') else 'image/jpeg'; pic.data=art
            if hasattr(a,'clear_pictures'):
                a.clear_pictures()
                if art:a.add_picture(pic)
            else:
                for k in ('metadata_block_picture','coverart','coverartmime'):
                    if k in t:del t[k]
                if art:t['metadata_block_picture']=[base64.b64encode(pic.write()).decode('ascii')]
    a.save()

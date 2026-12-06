# Copyright (C) 2026 jupeso70
# SPDX-License-Identifier: GPL-3.0-only
import re, os, tempfile, wave
from contextlib import contextmanager
from pathlib import Path
from cd_reader import CD

class Cancelled(Exception): pass

def safe_name(value):
    value=re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', str(value)).strip(' .')[:100].rstrip(' .') or 'Unknown'
    if value.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}: value='_'+value
    return value

@contextmanager
def pcm_writer(path, fmt, bitrate, compression):
    if fmt == 'MP3':
        import lameenc
        encoder=lameenc.Encoder(); encoder.set_bit_rate(bitrate); encoder.set_in_sample_rate(44100); encoder.set_channels(2); encoder.set_quality(2)
        with open(path,'wb') as out:
            yield lambda pcm: out.write(encoder.encode(pcm))
            out.write(encoder.flush())
    elif fmt == 'WAV':
        with wave.open(str(path),'wb') as out:
            out.setparams((2,2,44100,0,'NONE','not compressed'))
            yield out.writeframesraw
    elif fmt == 'FLAC':
        import soundfile as sf
        import numpy as np
        with sf.SoundFile(str(path),'w',samplerate=44100,channels=2,format='FLAC',subtype='PCM_16',compression_level=compression/8) as out:
            yield lambda pcm: out.write(np.frombuffer(pcm,dtype='<i2').reshape(-1,2))
    else: raise ValueError('Unsupported output format')

def write_tags(path,fmt,fields,data,tags,picture):
    from mutagen.id3 import ID3,TIT2,TPE1,TALB,TRCK,TDRC,TCON,TPE2,APIC
    mime='image/png' if data and data.startswith(b'\x89PNG') else 'image/jpeg'
    if fmt=='FLAC':
        from mutagen.flac import FLAC,Picture
        audio=FLAC(path)
        if tags:
            for k,v in fields.items():
                if v: audio[k]=v
        if picture and data:
            pic=Picture(); pic.type=3; pic.mime=mime; pic.data=data; audio.add_picture(pic)
        audio.save(); return
    if fmt=='WAV':
        from mutagen.wave import WAVE
        audio=WAVE(path); audio.add_tags(); tag=audio.tags
    else: tag=ID3()
    if tags:
        for cls,k in [(TIT2,'title'),(TPE1,'artist'),(TALB,'album'),(TRCK,'tracknumber'),(TDRC,'date'),(TCON,'genre'),(TPE2,'albumartist')]:
            if fields.get(k): tag.add(cls(encoding=3,text=[fields[k]]))
    if picture and data: tag.add(APIC(encoding=3,mime=mime,type=3,desc='Cover',data=data))
    if fmt=='WAV': audio.save(v2_version=3)
    else: tag.save(path,v2_version=3)

def rip_tracks(tracks, metadata, art, folder, bitrate, organize, tags, picture, cancel, progress, fmt="MP3", compression=5):
    total=sum(t.end-t.start for t in tracks); done=0; saved=0; skipped=0; errors=[]
    for t in tracks:
        length=t.end-t.start; temp=None
        if cancel.is_set(): break
        m=metadata.get(t,{}); title=m.get('names',{}).get(str(t.number)) or t.name
        artist=m.get('artist') or 'Unknown artist'; album=m.get('album') or 'Unknown album'
        target=Path(folder)
        if organize: target=target/safe_name(artist)/safe_name(album)
        target=target/(f'{t.number:02d} - {safe_name(title)}.{fmt.lower()}')
        progress(t,title,0,int(100*done/total),"ripping",0)
        read=0; state="failed"
        try:
            if target.exists():
                skipped+=1; state="skipped"; continue
            target.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=target.parent,suffix='.part',delete=False) as out:
                temp=Path(out.name)
            with pcm_writer(temp,fmt,bitrate,compression) as write:
                with CD(t.drive) as cd:
                    if t not in cd.toc(t.drive): raise OSError('CD changed or track unavailable')
                    for sector in range(t.start,t.end,16):
                        if cancel.is_set(): raise Cancelled()
                        count=min(16,t.end-sector)
                        try: pcm=cd.read(sector,count)
                        except OSError as e: raise OSError(f'Audio read failed at LBA {sector}, count {count}, track end {t.end}: {e}') from e
                        if len(pcm)!=count*2352: raise OSError('Incomplete audio read')
                        write(pcm)
                        read=sector+count-t.start
                        progress(t,title,int(100*read/length),int(100*(done+read)/total),"ripping",count)
            if tags or picture:
                write_tags(temp,fmt,dict(title=title,artist=artist,album=album,tracknumber=str(t.number),date=m.get('date','')[:4],genre=m.get('genre',''),albumartist=artist),art.get(m.get('id')),tags,picture)
            if cancel.is_set(): raise Cancelled()
            # Hard link publishes atomically without replacing an existing file.
            # Windows rename also refuses replacement, including on FAT/exFAT.
            if os.name=='nt': os.rename(temp,target)
            else: os.link(temp,target)
            saved+=1; state="completed"
        except Cancelled: state="cancelled"; break
        except Exception as e: errors.append(f'{title}: {e}')
        finally:
            if temp is not None: temp.unlink(missing_ok=True)
            if state != "cancelled": done+=length
            progress(t,title,100 if state in ("completed","skipped") else int(100*read/length),int(100*done/total) if state != "cancelled" else int(100*(done+read)/total),state,0)
    return saved,skipped,errors,cancel.is_set()

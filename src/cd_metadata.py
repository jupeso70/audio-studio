# Copyright (C) 2026 jupeso70
# SPDX-License-Identifier: GPL-3.0-only
import base64, hashlib, json, os, time, threading
from urllib.parse import urlencode
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

CACHE=Path(os.getenv('LOCALAPPDATA',str(Path.home()))) / 'AudioStudio' / 'cd-cache'

def disc_id(tracks):
    if not tracks or [t.number for t in tracks]!=list(range(tracks[0].number,tracks[-1].number+1)):
        raise ValueError('Unsupported CD layout')
    offsets={t.number:t.start+150 for t in tracks}
    value=f'{tracks[0].number:02X}{tracks[-1].number:02X}{tracks[-1].end+150:08X}'
    value+=''.join(f'{offsets.get(i,0):08X}' for i in range(1,100))
    return base64.b64encode(hashlib.sha1(value.encode('ascii')).digest()).decode().translate(str.maketrans('+/=','._-'))

def fetch(url,limit=8_000_000):
    req=Request(url,headers={'User-Agent':'AudioStudio/0.4.1 (https://github.com/jupeso70)'})
    with urlopen(req,timeout=12) as response:
        data=response.read(limit+1)
    if len(data)>limit: raise ValueError('Response too large')
    return data

_last_request=0.0
_lock=threading.Lock()
def mb(path,params):
    global _last_request
    url='https://musicbrainz.org/ws/2/'+path+'?'+urlencode(params)
    for attempt in range(4):
        try:
            with _lock:
                time.sleep(max(0,1.1-(time.monotonic()-_last_request)))
                _last_request=time.monotonic()
                return json.loads(fetch(url))
        except (HTTPError, URLError, TimeoutError) as e:
            if isinstance(e,HTTPError) and e.code not in (429,500,502,503,504): raise
            if attempt==3:
                raise RuntimeError(f'MusicBrainz unavailable after 4 attempts ({e}). Please retry later.') from e
            delay=2**(attempt+1)
            if isinstance(e,HTTPError) and e.headers:
                retry=e.headers.get('Retry-After','')
                if retry.isdigit():
                    if int(retry)>60: raise RuntimeError('MusicBrainz requested a longer wait. Please retry later.') from e
                    delay=max(delay,int(retry))
            time.sleep(delay)

def candidates(data,tracks,key=None,partial=False):
    results=[]
    for release in data.get('releases',[]):
        for medium in release.get('media',[]):
            rows=medium.get('tracks',[])
            if key and not any(d.get('id')==key for d in medium.get('discs',[])): continue
            if not rows or (len(rows)!=len(tracks) and not partial): continue
            diffs=[abs((r.get('length') or r.get('recording',{}).get('length') or t.duration*1000)/1000-t.duration) for r,t in zip(rows,tracks)]
            artist=''.join(a.get('name',a.get('artist',{}).get('name',''))+a.get('joinphrase','') for a in release.get('artist-credit',[]))
            results.append(dict(id=release['id'],album=release.get('title',''),artist=artist,date=release.get('date',''),country=release.get('country',''),names={str(t.number):r.get('title') or r.get('recording',{}).get('title','') for r,t in zip(rows,tracks)},score=sum(diffs)+abs(len(rows)-len(tracks))*600,track_count=len(rows),group=release.get('release-group',{}).get('id')))
    return sorted(results,key=lambda r:r['score'])

def search_album(tracks,artist,album):
    query=' AND '.join(k+':"'+v.replace('"','')+'"' for k,v in [('artist',artist),('release',album)] if v.strip())
    data=mb('release',{'query':query,'fmt':'json','limit':12})
    results=[]
    for r in data.get('releases',[]):
        detail=mb('release/'+r['id'],{'inc':'recordings+artist-credits+release-groups','fmt':'json'})
        results.extend(candidates({'releases':[detail]},tracks,partial=True))
    return sorted(results,key=lambda r:r['score'])

def clear_cache(tracks=None):
    paths=CACHE.glob('*') if tracks is None else [CACHE/(disc_id(tracks)+suffix) for suffix in ('.json','.custom.json')]
    for path in paths:
        if path.is_file() and path.suffix in ('.json','.jpg'): path.unlink()


def lookup(tracks):
    global _last_request
    key=disc_id(tracks); path=CACHE/(key+'.json')
    if path.exists():
        try:return json.loads(path.read_text(encoding='utf-8'))
        except (ValueError,OSError):pass
    try: data=mb('discid/'+key,{'inc':'artists+recordings+release-groups','fmt':'json'})
    except HTTPError as e:
        if e.code!=404: raise
        data={}
    results=candidates(data,tracks,key)
    if not results:
        toc=' '.join(map(str,[tracks[0].number,tracks[-1].number,tracks[-1].end+150]+[t.start+150 for t in tracks]))
        try: data=mb('discid/-',{'toc':toc,'inc':'artists+recordings+release-groups','fmt':'json'})
        except HTTPError as e:
            if e.code!=404: raise
            data={}
        results=candidates(data,tracks)
        results=[r for r in results if r['score']<=30]
    if results:
        try:CACHE.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(results),encoding='utf-8')
        except OSError:pass
    return results

def cover(release):
    path=CACHE/(release['id']+'.jpg')
    if path.exists():return path.read_bytes()
    try:data=fetch(f"https://coverartarchive.org/release/{release['id']}/front-250")
    except HTTPError as e:
        if e.code==404:
            if release.get('group'):
                try: return fetch(f"https://coverartarchive.org/release-group/{release['group']}/front-250")
                except HTTPError as fallback:
                    if fallback.code!=404: raise
            return b''
        raise
    try:CACHE.mkdir(parents=True,exist_ok=True); path.write_bytes(data)
    except OSError:pass
    return data

def custom_metadata(tracks):
    path=CACHE/(disc_id(tracks)+'.custom.json')
    if not path.exists():return None
    data=json.loads(path.read_text(encoding='utf-8'))
    return data['metadata'],base64.b64decode(data['art'])

def save_custom(tracks,metadata,art):
    CACHE.mkdir(parents=True,exist_ok=True)
    path=CACHE/(disc_id(tracks)+'.custom.json'); temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps({'metadata':metadata,'art':base64.b64encode(art).decode('ascii')}),encoding='utf-8'); temp.replace(path)

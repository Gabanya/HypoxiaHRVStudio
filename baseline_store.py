import json, math, datetime, os
from pathlib import Path
from storage import DIRECTORY
def read(path):
    try:
        d=json.loads(path.read_text(encoding='utf8')); v=d['values']; datetime.datetime.fromisoformat(d['date'])
        if len(v)==4 and all(math.isfinite(float(x)) and float(x)>0 for x in v[:2]): return d
    except (OSError,ValueError,TypeError,KeyError): pass
    return None
def atomic(path,d):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(d,indent=2,allow_nan=False),encoding='utf8');os.replace(tmp,path)
def save(d, directory=DIRECTORY):
    directory.mkdir(parents=True,exist_ok=True)
    stamp=datetime.datetime.fromisoformat(d['date']).strftime('%Y-%m-%d_%H-%M-%S-%f')
    p=directory/('baseline_'+stamp+'.json'); n=1
    while p.exists():
        if read(p)==d: break
        p=directory/('baseline_'+stamp+'_'+str(n)+'.json');n+=1
    if not p.exists(): atomic(p,d)
    atomic(directory/'personal_baseline.json',d)
def load(directory=DIRECTORY, legacy=None):
    d=read(directory/'personal_baseline.json')
    if d:return d
    candidates=[read(p) for p in directory.glob('baseline_*.json')]
    if legacy: candidates.append(read(legacy))
    candidates=[d for d in candidates if d]
    if candidates:
        d=max(candidates,key=lambda d:d['date']);save(d,directory);return d
    return None

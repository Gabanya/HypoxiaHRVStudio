import csv, datetime as dt, json
from pathlib import Path
import numpy as np
from engine import Decoder, analyze
from report import oxygen

def summarize(path):
 d=Decoder(); v=[]; samples=[]; times=[]; targets=[]; start=stop=None; first=last=None
 with open(path,encoding='utf-8-sig') as f:
  for r in csv.DictReader(f):
   t=dt.datetime.fromisoformat(r['timestamp']).timestamp(); k=r['type']; val=r['value']
   if k=='event':
    if val=='session_start':start=t
    elif val=='session_stop':stop=t
    elif val.startswith('guide_start '):
     try:targets.append((t,1/sum(map(float,val.split()[1].split(';')[0].split(',')))))
     except (ValueError,ZeroDivisionError):pass
   elif k=='BLE':
    if first is None:first=t
    last=t
    for e in d.feed(bytes.fromhex(val)):
     if e[0]=='ppg':samples.append(e[1:]);times.append(t)
     else:
      _,n,s,p=e;v.append((t,s if 1<=s<=100 and 20<=p<=250 else 0,p))
 if first is None or not v:raise ValueError('No valid recording')
 complete=stop is not None; start=first if start is None else start; stop=last if stop is None else stop
 s=np.asarray(samples); ts=np.asarray(times); fs=d.n/max(1,last-first);fs=fs if 150<fs<250 else 200.; coh=coverage=0.
 # Non-overlapping 5-second accounting bins, trailing 120-second spectral estimate.
 for end in np.arange(first+120,last+1e-6,5):
  i,j=np.searchsorted(ts,[end-120,end]); a=analyze(s[i:j],fs,next((f for t,f in reversed(targets) if t<=end),.1))
  if a.get('coherence') is not None and j-i>=fs*110 and ts[j-1]-ts[i]>=115:
   coverage+=5;coh+=5 if a['coherence']>=70 else 0
 return dict(id=dt.datetime.fromtimestamp(start).isoformat(timespec='milliseconds'),duration=max(0,stop-start),hypoxia=oxygen(v,90)['below'],coherence=coh,coverage=coverage,complete=complete,path=str(path))

def scan(folder):
 folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);cachefile=folder/'reporting_cache_v1.json'
 try:cache=json.loads(cachefile.read_text(encoding='utf8'))
 except Exception:cache={}
 fresh={}; errors=[]; unique={}
 for p in sorted(folder.glob('*.csv')):
  try:
   st=p.stat();key=[st.st_size,st.st_mtime_ns];old=cache.get(p.name,{})
   row=old['row'] if old.get('key')==key else summarize(p)
   fresh[p.name]={'key':key,'row':row}; prior=unique.get(row['id']);
   if prior is None or row['duration']>prior['duration']:unique[row['id']]=row
  except Exception as e:errors.append(p.name+': '+str(e))
 try:cachefile.write_text(json.dumps(fresh,ensure_ascii=False),encoding='utf8')
 except OSError as e:errors.append(str(e))
 return sorted(unique.values(),key=lambda x:x['id'],reverse=True),errors


def archive_report(source,regenerate=False):
 from report import generate
 source=Path(source)
 out=source.with_suffix('.html')
 if out.is_file() and not regenerate:return out
 with source.open(encoding='utf-8-sig') as f:
  rows=[(r['timestamp'],r['type'],r['value']) for r in csv.DictReader(f)]
 if not rows:raise ValueError('Empty CSV')
 tmp=out.with_suffix('.html.tmp')
 try:
  generate(rows,str(tmp),90)
  tmp.replace(out)
 finally:
  if tmp.exists():tmp.unlink()
 return out

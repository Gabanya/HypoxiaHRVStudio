import numpy as np
from scipy.signal import find_peaks, welch, detrend
class Decoder:
 def __init__(self): self.buf=bytearray(); self.last=None; self.n=-1; self.gaps=0
 def feed(self,data):
  self.buf.extend(data); out=[]
  while len(self.buf)>=2:
   if self.buf[0]!=255 or self.buf[1] not in (170,187): del self.buf[0]; continue
   size=16 if self.buf[1]==170 else 6
   if len(self.buf)<size+1: break
   if self.buf[size]!=255: del self.buf[0]; continue
   p=self.buf[:size]; del self.buf[:size]
   if p[1]==187:
    seq=p[2]; step=1 if self.last is None else (seq-self.last)%256
    if not step: continue
    self.gaps+=step-1; self.n+=step; self.last=seq; out.append(('ppg',self.n,p[4]))
   else: out.append(('vital',self.n,p[3],p[4]))
  return out

def analyze(samples,fs=200,target=.1):
 a=np.asarray(samples,dtype=float); result={}
 if len(a)<fs*10:return result
 t=a[:,0]/fs; y=a[:,1]; peaks,_=find_peaks(y,distance=int(fs*.32),prominence=max(3,np.ptp(y)*.12),plateau_size=1)
 pt=t[peaks]; ibi=np.diff(pt)*1000; end=pt[1:]; start=pt[:-1]
 if len(ibi)<5:return result
 good=(ibi>=300)&(ibi<=2000)
 for i in range(len(ibi)):
  local=ibi[max(0,i-4):i+5]; med=np.median(local); good[i]&=abs(ibi[i]-med)<=.25*med
 # reject intervals spanning missing samples
 breaks=t[1:][np.diff(t)>1.5/fs]
 for b in breaks: good &= ~((start<b)&(end>=b))
 result.update(pt=pt, end=end, ibi=ibi, good=good, quality=100*good.mean())
 pairs=good[1:]&good[:-1]; vals=ibi[good]
 if len(vals)>=5 and pairs.sum()>=4 and good.mean()>=.8:
  # Raw pulse amplitude: median peak-to-trough, arbitrary device units.
  amp=[y[peaks[i+1]]-np.min(y[peaks[i]:peaks[i+1]+1]) for i in range(len(ibi)) if good[i]]
  bins=np.arange(0,max(vals)+50,50); counts,_=np.histogram(vals,bins=bins); mode=(bins[np.argmax(counts)]+25)/1000; spread=np.ptp(vals)/1000
  result.update(amplitude=float(np.median(amp)),stress_index=float(100*max(counts)/len(vals)/(2*mode*spread)) if spread>0 and len(vals)>=20 else None)
  result.update(mean_hr=60000/np.mean(vals),rmssd=np.sqrt(np.mean(np.diff(ibi)[pairs]**2)),sdnn=np.std(vals,ddof=1))
 if len(vals)>=20 and end[-1]-end[0]>=60 and good.mean()>=.9 and np.max(np.diff(end[good]))<5:
  x=np.arange(end[good][0],end[good][-1],.25); z=np.interp(x,end[good],vals); f,p=welch(detrend(z),fs=4,nperseg=min(len(z),512)); band=(f>=.04)&(f<=.4); focus=band&(abs(f-target)<=.02); total=p[band].sum()
  if total>0: result.update(f=f,p=p,coherence=100*p[focus].sum()/total,dominant=f[band][np.argmax(p[band])])
 return result


import datetime
zone_colors=['#21a675','#9caf36','#d4ad24','#e88732','#df4d42','#a72c42']
def session_name(rows):
 stamp=next((t for t,k,v in rows if k=='event' and v=='session_start'),rows[0][0]);return datetime.datetime.fromisoformat(stamp).strftime('%Y-%m-%d_%H-%M-%S-%f')[:-3]
def zone_segments(x,y):
 out={c:[] for c in zone_colors};bounds=[95,93,90,85,80]
 for i in range(1,len(x)):
  a,b=y[i-1],y[i];u,v=x[i-1],x[i]
  if not np.isfinite(a+b) or not 0<v-u<=2:continue
  cuts=sorted([0.,1.]+[(k-a)/(b-a) for k in bounds if min(a,b)<k<max(a,b)])
  for l,r in zip(cuts,cuts[1:]):
   m=a+(b-a)*(l+r)/2;c=zone_colors[sum(m<k for k in bounds)];out[c].append([(u+(v-u)*l,a+(b-a)*l),(u+(v-u)*r,a+(b-a)*r)])
 return out
def tendency_detail(base,rmssd,hr,v,controlled,quality,fresh):
 if not fresh:return 'Undetermined','Start live session'
 if not v:return 'Undetermined','Waiting for SpO2'
 recent=[s for t,s,p in v if t>=v[-1][0]-60]
 if not recent or min(recent)<95:return 'Undetermined','Low or invalid SpO2'
 if not rmssd or not hr or quality<90:return 'Undetermined','Need 60 s of clean PRV'
 if not base:return 'Undetermined','Set quiet 5 min baseline'
 r,h=base[:2]
 delta=f'RMSSD {100*(rmssd/r-1):+.0f}%, HR {hr-h:+.1f} bpm'
 if controlled:return 'Undetermined','Guided breathing: '+delta
 if rmssd>r*1.2 and hr<h-3:return 'Parasympathetic tendency',delta
 if rmssd<r*.8 and hr>h+3:return 'Sympathetic tendency',delta
 return 'Mixed response',delta

def tendency(*args):return tendency_detail(*args)[0]


def changes(base,rmssd,hr,amp=None,si=None):
 if not base:return [None]*4
 def pct(a,b):return 100*(a/b-1) if a is not None and b is not None and b>0 else None
 return [pct(rmssd,base[0]),hr-base[1] if hr is not None else None,pct(amp,base[2]) if len(base)>2 else None,pct(si,base[3]) if len(base)>3 else None]


def response_color(index, delta):
 """Directional display heuristic, not autonomic classification."""
 if delta is None or not np.isfinite(delta): return '#9aaabd'
 threshold = 3 if index == 1 else 10
 if abs(delta) <= threshold: return '#9aaabd'
 parasympathetic = delta > 0 if index in (0, 2) else delta < 0
 return '#80baff' if parasympathetic else '#ffad76'

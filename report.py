import csv,datetime,json,html
import numpy as np
from engine import Decoder,analyze,zone_segments,changes

def oxygen(v,limit):
 z=np.asarray(v,dtype=float).reshape(-1,3); dt=np.diff(z[:,0]); s=z[:-1,1]; ok=(dt>0)&(dt<=2)&(s>0)&(z[1:,1]>0); w=np.where(ok,dt,0); deficit=w*np.maximum(0,limit-s)/60
 zones=[float(w[(s>=a)&(s<b)].sum()) for a,b in [(95,101),(93,95),(90,93),(85,90),(80,85),(1,80)]]
 events=[]; start=None
 for i in range(len(w)):
  if ok[i] and s[i]<limit:
   if start is None:start=i
  elif start is not None:
   events.append((float(z[start,0]),float(w[start:i].sum()),float(min(s[start:i])),bool(ok[i] and s[i]>=limit)));start=None
 if start is not None:events.append((float(z[start,0]),float(w[start:].sum()),float(min(s[start:])),False))
 return dict(valid=float(w.sum()),below=float(w[s<limit].sum()),burden=float(deficit.sum()),zones=zones,events=events,cumulative=np.r_[0,np.cumsum(deficit)])

def generate(rows,path,limit=90):
 import plotly.graph_objects as go
 from plotly.subplots import make_subplots
 d=Decoder(); samples=[];v=[];marks=[];first=None;last=None; targets=[]; anchors=[]; bases=[]
 for stamp,k,val in rows:
  t=datetime.datetime.fromisoformat(stamp).timestamp()
  if k=='event':
   if val.startswith(('marker ','audio_marker ','guide_start','guide_stop','resonance_','audio_seek','audio_play','audio_pause','audio_stop')):marks.append((t,val))
   if val.startswith('baseline '):
    try:bases.append((t,json.loads(val[9:])))
    except (ValueError,TypeError):pass
   if val.startswith('guide_start '):
    try:targets.append((t,1/sum(map(float,val.split()[1].split(';')[0].split(',')))))
    except Exception:pass
   continue
  if k!='BLE':continue
  if first is None:first=t
  last=t
  for e in d.feed(bytes.fromhex(val)):
   if e[0]=='ppg':samples.append(e[1:]);anchors.append(t)
   else:
    _,n,s,p=e;v.append((t,s if 1<=s<=100 and 20<=p<=250 else 0,p if 1<=s<=100 and 20<=p<=250 else 0))
 if not samples or not v:raise ValueError('Nincs elegendő adat')
 fs=d.n/max(1,last-first);fs=fs if 150<fs<250 else 200.;s=np.asarray(samples);z=np.asarray(v);o=oxygen(v,limit);a=analyze(s,fs);tr=[]
 for end in np.arange(60,(s[-1,0]-s[0,0])/fs,5):
  idx=np.searchsorted(s[:,0],s[0,0]+end*fs); target=next((f for t,f in reversed(targets) if t<=first+end),.1); q=analyze(s[max(0,idx-int(fs*120)):idx],fs,target); stable=analyze(s[max(0,idx-int(fs*300)):idx],fs,target) if end>=300 else {};short=analyze(s[max(0,idx-int(fs*60)):idx],fs,target); base=next((b for t,b in reversed(bases) if t<=first+end),None); delta=changes(base,short.get('rmssd'),short.get('mean_hr'),short.get('amplitude'),short.get('stress_index')) if short.get('quality',0)>=90 else [None]*4;tr.append([end,q.get('rmssd',np.nan),q.get('sdnn',np.nan),q.get('coherence',np.nan),stable.get('coherence',np.nan),short.get('amplitude',np.nan),short.get('stress_index',np.nan),*delta])
 fig=make_subplots(rows=13,cols=1,shared_xaxes=True,subplot_titles=['SpO₂ (%)','Pulse (bpm)','Pulse intervals (ms)','RMSSD (ms)','SDNN (ms)','Coherence /100','Deficit (%point × min)','PPG amplitude (raw units)','Baevsky stress index','RMSSD change (%)','Pulse change (bpm)','PPG amplitude change (%)','Stress index change (%)'],vertical_spacing=.025)
 def line(x,y,r,name):fig.add_trace(go.Scattergl(x=x,y=y,name=name,mode='lines'),row=r,col=1)
 x=z[:,0]-first
 for color,segments in zone_segments(x,np.where(z[:,1]>0,z[:,1],np.nan)).items():
  xx=[];yy=[]
  for (u,a0),(v0,b0) in segments:xx.extend([u,v0,None]);yy.extend([a0,b0,None])
  if xx:fig.add_trace(go.Scattergl(x=xx,y=yy,mode='lines',line=dict(color=color,width=3),name='SpO₂',showlegend=False),row=1,col=1)
 fig.add_hline(y=limit,row=1,col=1,line_dash='dash',line_color='red');line(x,np.where(z[:,2]>0,z[:,2],np.nan),2,'Pulse')
 if 'ibi' in a:line(a['end']-s[0,0]/fs,np.where(a['good'],a['ibi'],np.nan),3,'IBI')
 if tr:
  tr=np.asarray(tr,dtype=float)
  for i in range(1,5):line(tr[:,0],tr[:,i],min(i+3,6),['','RMSSD','SDNN','Live coherence','Stable coherence'][i])
  for i,name in enumerate(['PPG amplitude','Stress index','RMSSD change','Pulse change','Amplitude change','Stress index change'],5):line(tr[:,0],tr[:,i],i+3,name)
 line(x,o['cumulative'],7,'Deficit')
 for t,label in marks:
  if first<=t<=last:fig.add_vline(x=t-first,line_width=1,line_dash='dot',opacity=.4);fig.add_annotation(x=t-first,y=1,xref='x',yref='paper',text=html.escape(label[:70]),showarrow=False,textangle=-90,yanchor='bottom')
 fig.update_layout(template='plotly_dark',font=dict(family='Inter, Segoe UI, Arial'),paper_bgcolor='#0b1018',plot_bgcolor='#151e2b',height=2600,hovermode='x unified',margin=dict(t=180));fig.update_xaxes(matches='x');fig.update_xaxes(title_text='Seconds',row=13,col=1)
 valid=z[z[:,1]>0,1]; summary=f'Átlagos SpO₂: {np.mean(valid):.1f}%; minimum: {min(valid):.0f}%. {limit}% alatt: {o["below"]:.1f} mp; deficit: {o["burden"]:.2f} százalékpont × perc. Érvényes lefedettség: {o["valid"]:.1f} mp. PPG hiány: {d.gaps}. PRV RMSSD: {a.get("rmssd",float("nan")):.1f} ms. A koherencia a célfrekvencia körüli spektrális koncentráció, nem közvetlen idegrendszeri mérés.'
 spec=go.Figure();spec.update_layout(template="plotly_dark",font=dict(family="Inter, Segoe UI, Arial"),paper_bgcolor="#0b1018",plot_bgcolor="#151e2b")
 if 'f' in a:spec.add_scatter(x=a['f'],y=a['p']);spec.update_xaxes(range=[.04,.4],title='Hz')
 zones=''.join(f'<li>{n}: {t:.1f} mp</li>' for n,t in zip(['95–100','93–94','90–92','85–89','80–84','<80'],o['zones']));events=''.join(f'<li>{t-first:.1f} mp: {dur:.1f} mp, minimum {m:.0f}%, visszatérés: {"igen" if rec else "nem igazolt"}</li>' for t,dur,m,rec in o['events'])
 with open(path,'w',encoding='utf-8') as f:f.write('<!doctype html><meta charset=utf-8><title>Session report</title><style>body{background:#0b1018;color:#dce6f2;font:16px Inter,Segoe UI,Arial;max-width:1200px;margin:30px auto;padding:20px}li{margin:5px}</style><h1>Session report</h1><p>'+html.escape(summary)+'</p><p>Nem klinikai mérés. A zónák nem edzési célok. A hiányos szakaszok nem számítanak bele.</p><p>A változások a mentett baseline-hoz viszonyítottak. A PPG amplitúdó nyers készülékegység; a stress index kísérleti, 50 ms-os hisztogrammal számolt érték. Egyik sem közvetlen autonóm aktivitásmérés. A régi baseline nem tartalmaz amplitúdó- és stress index referenciát.</p><h2>Zónák</h2><ul>'+zones+'</ul><h2>Események</h2><ul>'+events+'</ul>'+fig.to_html(full_html=False,include_plotlyjs=True)+'<h2>PRV spectrum</h2>'+spec.to_html(full_html=False,include_plotlyjs=False))
 return o

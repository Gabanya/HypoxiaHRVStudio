from storage import MEASUREMENTS, checked
import tkinter as tk
from tkinter import font as tkfont
import matplotlib as mpl
from baseline_history import build as build_baseline, smooth

from tkinter import ttk,filedialog,messagebox
from pathlib import Path
import asyncio,threading,queue,csv,time,datetime,math,json,os,webbrowser
from tkinter import simpledialog
from report import oxygen,generate
from reporting import scan
from baseline_store import DIRECTORY, load as load_baseline, save as save_baseline
from concurrent.futures import ThreadPoolExecutor
from collections import deque
import numpy as np
import pygame
from bleak import BleakScanner,BleakClient
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from engine import response_color,changes,Decoder,analyze,tendency_detail,zone_colors,zone_segments,session_name
from matplotlib.collections import LineCollection
UUID='49535343-1e4d-4bd9-ba61-23c647249616'
class Studio:
 def __init__(self,r):
  self.folder=str(MEASUREMENTS); self.r=r; r.title('Hypoxia & HRV Studio V0.9.2'); r.geometry('1500x980');r.minsize(1050,720); self.q=queue.Queue(); self.stop=threading.Event(); self.busy=False; self.record=False; self.session_started=None; self.session_elapsed=0; self.reset(); self.guide=None; self.lastbeat=None; self.audio=None; self.audio_ok=False; self.replay=False; self.frozen=False; self.audio_offset=0.; self.audio_duration=0.; self.audio_state="stopped"; self.seeking=False
  try: pygame.mixer.init(frequency=44100,size=-16,channels=2); self.audio_ok=True
  except Exception: pass
  self.status=tk.StringVar(value='Disconnected'); self.info=tk.StringVar(value='No measurement'); self.phase=tk.StringVar(value='Breathing guide stopped'); self.audio_label=tk.StringVar(value='No audio selected'); self.metrics={}; self.pool=ThreadPoolExecutor(max_workers=1); self.future=None; self.results={}; self.guide_token=0; self.tones={}; self.audio_markers=[]; self.marker_seen=set(); self.last_audio_pos=-1
  self.personal_path=DIRECTORY/'personal_baseline.json';self.personal=None;self.baseline_run=None;self.report_busy=False;self.archive_busy=False;self.archive_paths={}
  try:
   self.personal=load_baseline(legacy=Path(self.folder)/'personal_baseline.json')
  except OSError as e:messagebox.showwarning('Baseline storage',str(e))
  self.font='Inter' if 'Inter' in tkfont.families(r) else 'Segoe UI';mpl.rcParams['font.family']=[self.font,'DejaVu Sans'];self.baseline_source='not set';r.configure(bg='#0b1018');r.option_add('*Font','{'+self.font+'} 10');style=ttk.Style(r);style.theme_use('clam')
  style.configure('.',background='#151e2b',foreground='#dce6f2',fieldbackground='#202d3d',bordercolor='#29394b',lightcolor='#29394b',darkcolor='#29394b',font=(self.font,10));style.configure('TButton',padding=(6,3),background='#253546',borderwidth=1);style.configure('Horizontal.TScale',background='#54dfc5',troughcolor='#253546',bordercolor='#253546');style.configure('TLabelframe',background='#182432',borderwidth=1,relief='solid');style.configure('TLabelframe.Label',background='#182432');style.map('TButton',background=[('active','#30475e'),('disabled','#151e2b')],foreground=[('disabled','#65778b')]);style.configure('TLabelframe.Label',foreground='#aabbd0');style.configure('TCombobox',arrowcolor='#dce6f2');style.map('TCombobox',fieldbackground=[('readonly','#202d3d')],foreground=[('readonly','#dce6f2')]);style.configure('Accent.TButton',background='#176c72',foreground='#ffffff');style.map('Accent.TButton',background=[('active','#218b91')])
  style.configure('Running.TButton',background='#f2ce55',foreground='#201c12');style.map('Running.TButton',background=[('disabled','#f2ce55'),('active','#ffe18a')],foreground=[('disabled','#201c12')])
  style.configure('Treeview',background='#202d3d',fieldbackground='#202d3d',foreground='#e5edf7',rowheight=32,font=(self.font,11),borderwidth=0)
  style.map('Treeview',background=[('selected','#365b78')],foreground=[('selected','#ffffff')])
  style.configure('Treeview.Heading',background='#151e2b',foreground='#dce6f2',font=(self.font,11,'bold'),padding=7)
  style.map('Treeview.Heading',background=[('active','#30475e')])
  style.configure('TNotebook.Tab',background='#202d3d',foreground='#aabbd0',padding=(18,9))
  style.map('TNotebook.Tab',background=[('selected','#176c72'),('active','#30475e')],foreground=[('selected','#ffffff'),('active','#ffffff')])
  self.tabs=ttk.Notebook(r);self.tabs.pack(fill="both",expand=True);live=ttk.Frame(self.tabs);self.reporting=ttk.Frame(self.tabs);self.tabs.add(live,text="Live Monitor");self.tabs.add(self.reporting,text="Reporting");r=live
  top=ttk.Frame(r,padding=8); top.pack(fill='x'); ttk.Label(top,text='Hypoxia & HRV Studio',font=(self.font,20,'bold'),foreground='#58dfcf').pack(side='left'); ttk.Label(top,textvariable=self.status).pack(side='right')
  bar=ttk.Frame(r); bar.pack(fill='x'); self.connect=ttk.Button(bar,text='Connect Airvana',command=self.start_ble); self.connect.pack(side='left'); self.disconnect=ttk.Button(bar,text='Disconnect',command=self.stop.set); self.disconnect.pack(side='left')
  self.session_start_button=ttk.Button(bar,text='Start session',command=self.start_session,style='Accent.TButton');self.session_start_button.pack(side='left',padx=3)
  for name,fn in [('Stop & Save session',self.end_session),('Save CSV copy',self.save),('Open CSV',self.load),('HTML report',self.report)]: ttk.Button(bar,text=name,command=fn,style='Accent.TButton' if name=='Stop & Save session' else 'TButton').pack(side='left',padx=3)
  self.session_clock=ttk.Label(top,text='Session  00:00:00',font=(self.font,20,'bold'),foreground='#aabbd0');self.session_clock.pack(side='right',padx=18)
  ttk.Label(bar,textvariable=self.info).pack(side='right')
  opts=ttk.Frame(r);opts.pack(fill='x');self.threshold=tk.IntVar(value=90);self.window=tk.StringVar(value='5 min');ttk.Label(opts,text='SpO2 threshold (%)').pack(side='left');ttk.Spinbox(opts,from_=70,to=100,textvariable=self.threshold,width=5).pack(side='left');ttk.Label(opts,text='Graph range').pack(side='left',padx=8);ttk.Combobox(opts,textvariable=self.window,values=['1 min','5 min','10 min','30 min','All'],state='readonly',width=8).pack(side='left');ttk.Button(opts,text='Summary',command=self.summary).pack(side='left');ttk.Button(opts,text='Resonance test',command=self.resonance_start).pack(side='left');self.resonance_label=tk.StringVar(value='');ttk.Label(opts,textvariable=self.resonance_label).pack(side='left',padx=8);self.resonance=None
  counters=ttk.Frame(r,padding=(10,3));counters.pack(fill='x')
  self.hypoxia_clock=ttk.Label(counters,text='Hypoxia time  00:00',font=(self.font,17,'bold'),foreground='#ffad76');self.hypoxia_clock.pack(side='left',padx=(0,24))
  self.coherence_clock=ttk.Label(counters,text='Coherence time  00:00',font=(self.font,17,'bold'),foreground='#54dfc5');self.coherence_clock.pack(side='left')
  split=ttk.Panedwindow(r,orient='horizontal');split.pack(fill='both',expand=True,padx=10,pady=8)
  left_shell=ttk.Frame(split);right=ttk.Frame(split,padding=(8,0));split.add(left_shell,weight=1);split.add(right,weight=1)
  scroll=tk.Canvas(left_shell,bg='#0b1018',highlightthickness=0,width=650);scroll.pack(side='left',fill='both',expand=True);sb=ttk.Scrollbar(left_shell,orient='vertical',command=scroll.yview);sb.pack(side='right',fill='y');scroll.configure(yscrollcommand=sb.set)
  left=ttk.Frame(scroll,padding=3);wid=scroll.create_window((0,0),window=left,anchor='nw');left.bind('<Configure>',lambda e:scroll.configure(scrollregion=scroll.bbox('all')));scroll.bind('<Configure>',lambda e:scroll.itemconfigure(wid,width=e.width));
  def initial_split():
   self.r.update_idletasks();split.sashpos(0,split.winfo_width()//2);scroll.yview_moveto(0)
  self.r.after(350,initial_split)
  cards=ttk.Frame(left,padding=2); cards.pack(fill='x')
  for col in range(3):cards.columnconfigure(col,weight=1,uniform='metric')
  for idx,name in enumerate(['SpO2 %','Pulse bpm','RMSSD ms','RMSSD 5m','Coherence /100','Coherence 5m','Below limit sec','Deficit','Accepted IBI %']):
   f=ttk.LabelFrame(cards,text=name,padding=2); f.grid(row=idx//3,column=idx%3,sticky='nsew',padx=2,pady=1); v=tk.StringVar(value='--'); self.metrics[name]=v; ttk.Label(f,textvariable=v,font=(self.font,20,'bold'),foreground=('#58dfcf' if name in ('SpO2 %','Coherence /100') else '#ff9a79' if name=='Pulse bpm' else '#9fc5ff')).pack()
  ans=ttk.Frame(left,padding=2);ans.pack(fill="x");self.ans=tk.StringVar(value="Undetermined");ttk.Label(ans,text="ANS Response (experimental):").pack(anchor="w");self.ans_label=ttk.Label(ans,textvariable=self.ans,font=(self.font,12,"bold"));self.ans_label.configure(wraplength=540);self.ans_label.pack(anchor="w",pady=3);ab=ttk.Frame(ans);ab.pack(fill="x");ttk.Button(ab,text="Measure baseline (5 min)",command=self.set_baseline).pack(side="left");ttk.Button(ab,text="Use personal baseline",command=self.use_personal).pack(side="left");
  trends=ttk.Frame(left,padding=2);trends.pack(fill='x');self.trend_labels=[]
  for col in range(2):trends.columnconfigure(col,weight=1,uniform='trend')
  for idx,name in enumerate(['RMSSD change','Pulse change','PPG amplitude change','Stress index change']):
   f=ttk.LabelFrame(trends,text=name,padding=2);f.grid(row=idx//2,column=idx%2,sticky='nsew',padx=2,pady=1);label=ttk.Label(f,text='--',font=(self.font,20,'bold'));label.pack();self.trend_labels.append(label)
  self.base_label=ttk.Label(left,text='Baseline: not set',foreground='#aabbd0');self.base_label.pack(anchor='w',padx=10)
  bottom=ttk.Frame(left,padding=2); bottom.pack(fill='x'); bottom.columnconfigure(0,weight=1,uniform='controls');bottom.columnconfigure(1,weight=1,uniform='controls'); audio=ttk.LabelFrame(bottom,text='Audio player',padding=6); audio.grid(row=0,column=0,sticky='nsew',padx=(0,3),pady=3); ttk.Label(audio,textvariable=self.audio_label,wraplength=180).pack(anchor='w'); ar=ttk.Frame(audio); ar.pack(fill='x')
  for idx,(n,fn) in enumerate([('Import',self.open_audio),('Play',self.play),('Pause',self.pause),('Stop',self.audio_stop),('Marker',self.add_marker),('Edit markers',self.edit_markers)]): ttk.Button(ar,text=n,command=fn).grid(row=idx//3,column=idx%3,sticky='ew',padx=2,pady=2)
  for col in range(3):ar.columnconfigure(col,weight=1)
  self.volume=tk.DoubleVar(value=.6); ttk.Label(audio,text='Audio volume').pack(anchor='w'); ttk.Scale(audio,from_=0,to=1,variable=self.volume,command=lambda x:pygame.mixer.music.set_volume(float(x)) if self.audio_ok else None).pack(fill='x'); self.loop=tk.BooleanVar(); ttk.Checkbutton(audio,text='Loop',variable=self.loop).pack(anchor='w'); self.audio_pos=tk.StringVar(value='00:00'); ttk.Label(audio,textvariable=self.audio_pos).pack(anchor='w');self.seek=tk.DoubleVar();self.seekbar=ttk.Scale(audio,from_=0,to=1,variable=self.seek);self.seekbar.pack(fill='x');self.seekbar.bind('<ButtonPress-1>',lambda e:setattr(self,'seeking',True));self.seekbar.bind('<ButtonRelease-1>',self.seek_audio)
  g=ttk.LabelFrame(bottom,text='Breathing & metronome',padding=6); g.grid(row=0,column=1,sticky='nsew',padx=(3,0),pady=3); self.params={}; row=ttk.Frame(g); row.pack()
  for n,val in [('Inhale',5),('Hold',0),('Exhale',5),('Rest',0),('BPM',60)]:
   f=ttk.Frame(row); f.pack(side='left'); ttk.Label(f,text=n).pack(); v=tk.DoubleVar(value=val); self.params[n]=v; ttk.Spinbox(f,from_=0,to=120,increment=.5,textvariable=v,width=3).pack()
  self.click=tk.BooleanVar(value=True); self.cue=tk.BooleanVar(value=True); self.clickvol=tk.DoubleVar(value=.25); rr=ttk.Frame(g); rr.pack(); ttk.Button(rr,text='Start guide',command=self.start_guide).pack(side='left'); ttk.Button(rr,text='Stop guide',command=self.stop_guide).pack(side='left'); rr=ttk.Frame(g);rr.pack();ttk.Checkbutton(rr,text='Tick',variable=self.click).pack(side='left'); ttk.Checkbutton(rr,text='Phase tone',variable=self.cue).pack(side='left'); ttk.Scale(g,from_=0,to=1,variable=self.clickvol).pack(fill='x'); ttk.Label(g,textvariable=self.phase,font=(self.font,17,'bold'),foreground='#54dfc5').pack(); self.guide_elapsed=tk.StringVar(value='Elapsed 00:00');ttk.Label(g,textvariable=self.guide_elapsed).pack();self.orb=tk.Canvas(g,width=150,height=150,highlightthickness=0,bg="#151e2b"); self.orb.pack(); self.circle=self.orb.create_oval(48,48,102,102,fill='#409c91',outline='')
  self.fig=Figure(figsize=(7,8),dpi=100,layout='constrained'); self.fig.set_facecolor('#0b1018');gs=self.fig.add_gridspec(3,1);self.axes=[self.fig.add_subplot(gs[0,0]),self.fig.add_subplot(gs[1,0])];self.spec=self.fig.add_subplot(gs[2,0]); self.canvas=FigureCanvasTkAgg(self.fig,master=right); self.canvas.get_tk_widget().pack(fill='both',expand=True); self.draw(); r.after(50,self.poll); r.after(1000,self.refresh); self.r.protocol('WM_DELETE_WINDOW',self.close);self.build_reporting();build_baseline(self)
 def reset(self): self.baseline=None; self.decoder=Decoder(); self.samples=deque(maxlen=200*1800); self.vitals=[]; self.rows=[]; self.fs=200.; self.first=None; self.last=None; self.t90=0.; self.target=.1; self.history=[]; self.phases=[]; self.last_history=-1; self.coherence_seconds=0.; self.coherence_end=None; self.results={}; self.generation=getattr(self,"generation",0)+1
 def start_ble(self):
  if self.busy:return
  self.busy=True; self.stop.clear(); self.connect.config(state='disabled'); self.replay=False; self.frozen=False; self.reset(); threading.Thread(target=self.worker,daemon=True).start()
 def worker(self):
  async def run():
   self.q.put(('status','Scanning...')); ds=await BleakScanner.discover(timeout=10); d=next((x for x in ds if any(s in (x.name or '').lower() for s in ('berry','bm1300','bm1000','airvana'))),None)
   if not d:raise RuntimeError('Airvana not found')
   async with BleakClient(d) as c:
    await c.start_notify(UUID,lambda _,data:self.q.put(('data',(datetime.datetime.now().isoformat(timespec='milliseconds'),bytes(data)))))
    self.q.put(('status','Connected'))
    while not self.stop.is_set() and c.is_connected:await asyncio.sleep(.2)
    if c.is_connected:await c.stop_notify(UUID)
  try:asyncio.run(run())
  except Exception as e:self.q.put(('status',str(e)))
  finally:self.q.put(('done',None))
 def ingest(self,stamp,data):
  try: ts=datetime.datetime.fromisoformat(stamp).timestamp()
  except ValueError:return
  if self.first is None:self.first=ts
  self.last=ts
  if self.record or self.baseline_run is not None:self.rows.append((stamp,'BLE',data.hex(' ').upper()))
  for e in self.decoder.feed(data):
   if e[0]=='ppg':self.samples.append(e[1:])
   else:
    n,s,p=e[1:]; valid=1<=s<=100 and 20<=p<=250
    if self.vitals and valid and self.vitals[-1][1]<90 and self.vitals[-1][1]>0:self.t90+=min(2,max(0,ts-self.vitals[-1][0]))
    self.vitals.append((ts,s if valid else 0,p if valid else 0))
 def poll(self):
  for _ in range(500):
   try:k,v=self.q.get_nowait()
   except queue.Empty:break
   if k=='data' and not self.frozen:self.ingest(*v)
   elif k=='data':pass
   elif k=='reporting':self.show_reporting(v)
   elif k=='archive_done':
    self.archive_busy=False;self.report_status.set(v[1])
    if not v[0]:messagebox.showerror('Report',v[1])
   elif k=='done':
    self.busy=False; self.connect.config(state='normal'); self.status.set('Disconnected')
    if self.record:self.mark('connection_lost');self.end_session()
   else:self.status.set(v)
  self.update_session_clock();self.guide_tick(); self.r.after(50,self.poll)
 def start_session(self):
  if not self.busy or self.status.get()!='Connected':messagebox.showinfo('Session','Connect Airvana first');return
  if self.record or self.baseline_run is not None:return
  self.reset(); self.frozen=False; self.record=True; self.replay=False; self.mark('session_start');self.baseline_source='not set';self.last_audio_pos=-1;self.mark('reporting_threshold 90');
  self.session_started=time.monotonic();self.session_elapsed=0;self.session_start_button.configure(text='Session running',style='Running.TButton',state='disabled');self.update_session_clock();self.update_exposure_clocks()
  if self.personal:self.baseline=tuple(self.personal['values']);self.baseline_source='personal '+self.personal['date'];self.mark('baseline '+json.dumps(self.baseline));self.mark('baseline_source '+self.baseline_source)
 def end_session(self):
  if not self.record:return
  self.stop_guide();self.audio_stop();self.mark('session_stop');self.record=False;self.frozen=True;self.resonance=None;self.session_elapsed=int(time.monotonic()-self.session_started) if self.session_started is not None else 0;self.session_started=None;self.session_start_button.configure(text='Start session',style='Accent.TButton',state='normal');self.update_session_clock();self.update_exposure_clocks();self.save()

 def update_session_clock(self):
  elapsed=int(time.monotonic()-self.session_started) if self.record and self.session_started is not None else self.session_elapsed
  self.session_clock.configure(text=f'Session  {elapsed//3600:02d}:{elapsed//60%60:02d}:{elapsed%60:02d}',foreground='#f2ce55' if self.record else '#aabbd0')
 def mark(self,value):
  if self.record:self.rows.append((datetime.datetime.now().isoformat(timespec='milliseconds'),'event',value))
  if value.startswith('phase ') and self.first is not None and not self.frozen:self.phases.append((time.time(),int(value.split()[1])))
 def save(self):
  if not self.rows:messagebox.showinfo('Save','Start a session or open a CSV first');return
  os.makedirs(self.folder,exist_ok=True); p=os.path.join(self.folder,session_name(self.rows)+".csv")
  if p:
   with open(p,'w',newline='',encoding='utf-8-sig') as f:w=csv.writer(f);w.writerow(['timestamp','type','value']);w.writerows(self.rows)
   messagebox.showinfo('Saved',p);self.refresh_reporting()
 def choose_folder(self):
  p=filedialog.askdirectory(initialdir=self.folder)
  if p and self.allowed(p):self.folder=p
 def allowed(self,p):
  try:checked(p);return True
  except (ValueError,OSError):messagebox.showerror("Development","Select a path inside .test-data");return False
 def set_baseline(self):
  if self.baseline_run is not None:self.baseline_run=None;self.frozen=True;return
  if self.record or self.status.get()!='Connected' or self.guide or self.audio_state=='playing':messagebox.showinfo('Baseline','Connect first; stop session, guide and audio.');return
  self.reset();self.frozen=False;self.baseline_run=time.monotonic()
 def baseline_tick(self):
  if self.baseline_run is None:return
  if self.status.get()!='Connected' or self.guide or self.audio_state=='playing':self.baseline_run=None;self.frozen=True;messagebox.showwarning('Baseline','Measurement interrupted');return
  elapsed=time.monotonic()-self.baseline_run
  self.base_label.configure(text=f'Baseline measurement: {max(0,math.ceil(300-elapsed))} s remaining (click Measure baseline to cancel)')
  if elapsed<300:return
  self.baseline_run=None;self.frozen=True
  a=analyze(list(self.samples)[-int(self.fs*300):],self.fs,.1)
  if self.first is None or self.last-self.first<295 or time.time()-self.last>3 or a.get('quality',0)<90 or not a.get('rmssd') or not a.get('mean_hr') or len(self.samples)<self.fs*295:messagebox.showwarning('Baseline','Insufficient clean data. Please retry.');return
  self.baseline=(a['rmssd'],a['mean_hr'],a.get('amplitude'),a.get('stress_index'));self.baseline_source='personal';self.personal={'values':list(self.baseline),'date':datetime.datetime.now().isoformat(timespec='seconds')}
  try:
   save_baseline(self.personal);p=DIRECTORY/('baseline_'+self.personal['date'].replace(':','-')+'.csv');
   with p.open('w',newline='',encoding='utf-8-sig') as f:w=csv.writer(f);w.writerow(['timestamp','type','value']);w.writerows(self.rows)
   self.rows=[];messagebox.showinfo('Baseline','Personal baseline saved and archived.')
  except (OSError,ValueError) as e:messagebox.showerror('Baseline',str(e))
 def use_personal(self):
  if not self.record or not self.personal:messagebox.showinfo('Baseline','Start session and save a personal baseline first.');return
  if not messagebox.askyesno('Baseline','Use reference from '+self.personal['date']+'? Compare similar resting conditions.'):return
  self.baseline=tuple(self.personal['values']);self.baseline_source='personal';self.mark('baseline '+json.dumps(self.baseline));self.mark('baseline_source personal '+self.personal['date'])
 def load(self):
  if self.record or self.baseline_run is not None:messagebox.showinfo('Session','Stop recording or baseline before opening a CSV.');return
  if self.busy:messagebox.showinfo('Replay','Disconnect first');return
  p=filedialog.askopenfilename(initialdir=self.folder,filetypes=[('CSV','*.csv')]);
  if not p or not self.allowed(p):return
  self.reset();self.record=False;self.replay=True;self.frozen=True
  try:
   with open(p,encoding='utf-8-sig') as f:
    for row in csv.DictReader(f):
     self.rows.append((row['timestamp'],row['type'],row['value']))
     if row['type']=='BLE':self.ingest(row['timestamp'],bytes.fromhex(row['value']))
     elif row['type']=='event' and row['value'].startswith('phase '):self.phases.append((datetime.datetime.fromisoformat(row['timestamp']).timestamp(),int(row['value'].split()[1])))
     elif row['type']=='event' and row['value'].startswith('guide_start '):self.target=1/sum(map(float,row['value'].split(' ')[1].split(';')[0].split(',')))
   self.status.set('CSV replay');self.refresh_once()
  except Exception as e:messagebox.showerror('CSV',str(e))
 def open_audio(self):
  p=filedialog.askopenfilename(initialdir=self.folder,filetypes=[('Audio','*.mp3 *.wav *.flac *.ogg *.m4a'),('All','*.*')]);
  if p and self.allowed(p) and self.allowed(p+".markers.json"):
   self.audio_stop();self.audio=p;self.audio_label.set(p.split('/')[-1]);self.audio_duration=0
   try:
    from mutagen import File
    self.audio_duration=float(File(p).info.length)
   except Exception:pass
   self.seekbar.configure(to=max(1,self.audio_duration));self.seek.set(0); self.load_markers()
 def audio_position(self):
  if self.audio_state=='playing':
   pos=pygame.mixer.music.get_pos();return self.audio_offset+max(0,pos)/1000
  return self.audio_offset
 def seek_audio(self,event=None):
  self.seeking=False;pos=self.seek.get();old=self.audio_state
  if not self.audio_ok or not self.audio:return
  try:
   if old!='stopped':
    pygame.mixer.music.play(-1 if self.loop.get() else 0,start=pos)
    if old=='paused':pygame.mixer.music.pause()
   self.audio_offset=pos;self.last_audio_pos=pos;self.mark('audio_seek '+str(pos))
  except Exception as e:messagebox.showerror('Seek',str(e))
 def play(self):
  if self.baseline_run is not None:return
  if not self.audio_ok or not self.audio:return
  try:
   if self.audio_state=='paused':pygame.mixer.music.unpause();self.audio_offset-=max(0,pygame.mixer.music.get_pos())/1000
   else:
    pygame.mixer.music.load(self.audio);pygame.mixer.music.set_volume(self.volume.get());pygame.mixer.music.play(-1 if self.loop.get() else 0,start=self.audio_offset)
   self.audio_state='playing';self.mark('audio_play '+Path(self.audio).name)
  except Exception as e:messagebox.showerror('Audio',str(e))
 def pause(self):
  if self.audio_ok and self.audio_state=='playing':self.audio_offset=self.audio_position();pygame.mixer.music.pause();self.audio_state='paused';self.mark('audio_pause')
 def audio_stop(self):
  if self.audio_ok:pygame.mixer.music.stop();self.audio_state='stopped';self.audio_offset=0;self.last_audio_pos=-1;self.mark('audio_stop')
 def tone(self,hz):
  if not self.audio_ok:return
  t=np.arange(4410)/44100; a=(np.sin(2*np.pi*hz*t)*np.sin(np.pi*t/.1)**2*16000).astype(np.int16); s=pygame.sndarray.make_sound(np.column_stack((a,a)));s.set_volume(self.clickvol.get());s.play()
 def start_guide(self):
  if self.baseline_run is not None:return
  try:a,b,c,d,bpm=[self.params[k].get() for k in ('Inhale','Hold','Exhale','Rest','BPM')];assert a>0 and c>0 and b>=0 and d>=0 and bpm>0
  except Exception:messagebox.showerror('Guide','Invalid durations or BPM');return
  self.guide_token+=1; self.guide=(time.monotonic(),[a,b,c,d],bpm); self.launch_ticks(self.guide_token,self.guide); self.target=1/(a+b+c+d);self.lastbeat=None;self.lastphase=None;self.mark(f'guide_start {a},{b},{c},{d}; BPM={bpm}')
 def stop_guide(self):self.resonance=None;self.guide_token+=1;self.guide=None;self.phase.set('Breathing guide stopped');self.mark('guide_stop')
 def guide_tick(self):
  if not self.guide:return
  start,ds,bpm=self.guide;elapsed=time.monotonic()-start; x=elapsed%sum(ds); i=0
  for i,d in enumerate(ds):
   if x<d:break
   x-=d
  self.guide_elapsed.set(f'Elapsed {int(elapsed)//60:02d}:{int(elapsed)%60:02d}');self.phase.set(f'{["Inhale","Hold","Exhale","Rest"][i]}  {min(math.ceil(ds[i]),int(x)+1)} | {60/sum(ds):.2f}/min'); p=x/ds[i] if ds[i] else 0; scale=[p,1,1-p,0][i];rad=25+45*scale;self.orb.coords(self.circle,75-rad,75-rad,75+rad,75+rad)
  phase=(int(elapsed/sum(ds)),i)
  if phase!=self.lastphase:self.lastphase=phase;self.mark('phase '+str(i))
 def launch_ticks(self,token,guide):
  click,cue,vol=self.click.get(),self.cue.get(),self.clickvol.get(); start,ds,bpm=guide
  sounds={}
  if self.audio_ok:
   for hz in (660,440,330,880,550,220):
    t=np.arange(4410)/44100; a=(np.sin(2*np.pi*hz*t)*np.sin(np.pi*t/.1)**2*16000).astype(np.int16); sound=pygame.sndarray.make_sound(np.column_stack((a,a)));sound.set_volume(vol);sounds[hz]=sound
  def run():
   prev=None;beat=-1
   while self.guide_token==token:
    e=time.monotonic()-start;x=e%sum(ds);i=0
    for i,d in enumerate(ds):
     if x<d:break
     x-=d
    phase=(int(e/sum(ds)),i);b=int(e*bpm/60)
    hz=None
    if phase!=prev and cue:hz=[660,440,330,220][i]
    elif b!=beat and click:hz=[880,440,550,220][i]
    if hz in sounds:sounds[hz].play()
    prev=phase;beat=b;time.sleep(.005)
  threading.Thread(target=run,daemon=True).start()
 def refresh(self):self.refresh_once();self.r.after(1000,self.refresh)
 def refresh_once(self):
  if self.first is not None and self.last-self.first>10 and self.decoder.n>0:self.fs=self.decoder.n/(self.last-self.first)
  if self.audio_ok:
   pos=self.audio_position()
   if self.audio_state=='playing' and not pygame.mixer.music.get_busy():self.audio_state='stopped';self.audio_offset=0;pos=0
   if self.loop.get() and self.audio_duration:pos%=self.audio_duration
   if not self.seeking:self.seek.set(pos)
   self.audio_pos.set(f'{int(pos)//60:02d}:{int(pos)%60:02d} / {int(self.audio_duration)//60:02d}:{int(self.audio_duration)%60:02d}')
   if self.record and self.audio_state=='playing':self.mark('audio_position_ms '+str(int(pos*1000)))
  self.update_history();self.resonance_tick();self.check_markers()
  self.info.set(f'{"Recording" if self.record else "Preview / stopped"} | {max(0,(self.last or 0)-(self.first or 0)):.0f}s | {self.fs:.1f} Hz | missing {self.decoder.gaps}')
  self.draw();self.baseline_tick();self.update_exposure_clocks()
 def update_exposure_clocks(self):
  def fmt(seconds):
   n=int(max(0,seconds));return f'{n//60:02d}:{n%60:02d}'
  active=self.record or (self.frozen and not self.replay and self.session_elapsed>0)
  hyp=self.below()[0] if active else 0
  coh=self.coherence_seconds if active else 0
  self.hypoxia_clock.configure(text=f'Hypoxia time  {fmt(hyp)}  (<{self.limit()}%)')
  self.coherence_clock.configure(text=f'Coherence time  {fmt(coh)}  (≥70/100)')
 def limit(self):
  try:return max(70,min(100,self.threshold.get()))
  except Exception:return 90
 def below(self):
  if len(self.vitals)<2:return 0.,0.
  z=np.asarray(self.vitals);dt=np.diff(z[:,0]);valid=(dt>0)&(dt<=2)&(z[:-1,1]>0)&(z[1:,1]>0);return float(dt[valid&(z[:-1,1]<self.limit())].sum()),float(dt[valid].sum())
 def update_history(self):
  if self.future is not None and self.future.done():
   try:
    gen,t,res=self.future.result()
    if gen==self.generation:
     self.results=res;self.history.append((t,res.get('rmssd',np.nan),res.get('coherence',np.nan),res.get('coherence5',np.nan)))
     if self.record and self.first is not None and t-self.first>=120:
      previous=self.coherence_end;self.coherence_end=t
      if previous is not None and 0<t-previous<=7 and res.get('coherence') is not None and res['coherence']>=70 and res.get('quality',0)>=90:self.coherence_seconds+=min(5,t-previous)
   except Exception:pass
   self.future=None
  if self.first is None or self.last-self.first-self.last_history<5 or self.future is not None:return
  self.last_history=self.last-self.first; fs=self.fs; target=self.target; gen=self.generation;t=self.last; data=list(self.samples)[-int(fs*300):]
  def work():
   a=analyze(data[-int(fs*120):],fs,target); b=analyze(data,fs,target) if len(data)>=fs*299 else {}; c=analyze(data[-int(fs*60):],fs,target) if len(data)>=fs*59 else {};return gen,t,dict(a,rmssd=c.get('rmssd'),rmssd5=b.get('rmssd'),coherence5=b.get('coherence'),mean_hr5=b.get('mean_hr'),mean_hr60=c.get('mean_hr'),quality60=c.get('quality',0),amp60=c.get('amplitude'),si60=c.get('stress_index'),amp5=b.get('amplitude'),si5=b.get('stress_index'),quality5=b.get('quality',0))
  self.future=self.pool.submit(work)
 def summary(self):
  t,valid=self.below();v=[x for x in self.vitals if x[1]>0];messagebox.showinfo('Measurement summary',f'Duration: {(self.last or 0)-(self.first or 0):.0f} s\nValid SpO2 coverage: {valid:.1f} s\nBelow {self.limit()}%: {t:.1f} s ({100*t/valid if valid else 0:.1f}% of valid time)\nMinimum SpO2: {min((x[1] for x in v),default=0) or "--"}\nMissing PPG samples: {self.decoder.gaps}\nExperimental PRV; not a medical monitor.')
 def resonance_start(self):
  if not self.record:messagebox.showinfo('Resonance','Start a recording first');return
  if not messagebox.askokcancel('Resonance','Five 5-minute comfortable breathing stages, 6.5 to 4.5 breaths/min. Stop if uncomfortable. Continue?'):return
  self.rates=[6.5,6,5.5,5,4.5];self.resonance=(0,time.monotonic(),[]);self.resonance_stage(0)
 def resonance_stage(self,i):
  rate=self.rates[i];self.params['Inhale'].set(30/rate);self.params['Exhale'].set(30/rate);self.params['Hold'].set(0);self.params['Rest'].set(0);self.start_guide()
 def resonance_tick(self):
  if self.resonance is None:return
  i,start,results=self.resonance;elapsed=time.monotonic()-start;self.resonance_label.set(f'Test {i+1}/5 | {max(0,300-int(elapsed))} s left')
  if elapsed<300:return
  a=analyze(list(self.samples)[-int(self.fs*240):],self.fs,self.target);results.append((self.rates[i],a.get('coherence')));self.mark('resonance_result '+str(results[-1]))
  if i<4:self.resonance=(i+1,time.monotonic(),results);self.resonance_stage(i+1)
  else:
   self.resonance=None;self.stop_guide();self.resonance_label.set('Test complete'); valid=[(r,c) for r,c in results if c is not None]; best=max(valid,key=lambda x:x[1]) if valid else None; self.mark('resonance_best '+str(best));messagebox.showinfo('Resonance screening','\n'.join(f'{r}: {c:.1f}' if c is not None else f'{r}: insufficient data' for r,c in results)+('\nHighest coherence: '+str(best[0])+' breaths/min' if best else '')+'\nExperimental comparison, not a validated optimum.')
 def draw(self):
  v=self.vitals;a=self.results;o=oxygen(v,self.limit());vals={'RMSSD ms':a.get('rmssd'),'RMSSD 5m':a.get('rmssd5'),'Coherence /100':a.get('coherence'),'Coherence 5m':a.get('coherence5'),'Accepted IBI %':a.get('quality'),'Below limit sec':o['below'],'Deficit':o['burden']}
  if v:vals.update({'SpO2 %':v[-1][1] or None,'Pulse bpm':v[-1][2] or None})
  for k,m in self.metrics.items():
   x=vals.get(k);m.set('--' if x is None else f'{x:.1f}')
  ax,bx=self.axes;ax.clear();bx.clear();self.spec.clear();ax.set_title('SpO2 (%)');bx.set_title('Coherence: live / stable');span={'1 min':60,'5 min':300,'10 min':600,'30 min':1800,'All':float('inf')}[self.window.get()]
  if v:
   z=np.asarray(v);z=z[z[:,0]>=z[-1,0]-span];x=z[:,0]-z[-1,0];y=np.where(z[:,1]>0,z[:,1],np.nan);
   for color,segments in zone_segments(x,y).items():
    if segments:ax.add_collection(LineCollection(segments,colors=color,linewidths=2.2,capstyle='round',joinstyle='round'))
   ax.update_datalim(np.column_stack((x,y)));ax.autoscale_view();ax.axhline(self.limit(),color='red',ls='--')
  if self.history:
   z=np.asarray(self.history);z=z[z[:,0]>=z[-1,0]-span];
   for col,label,color in [(2,'Live','#58dfcf'),(3,'Stable','#a994ff')]:
    xx,yy=smooth(z[:,0]-self.last,z[:,col]);bx.plot(xx,yy,label=label,color=color,lw=2.5,solid_capstyle='round',solid_joinstyle='round');bx.fill_between(xx,yy,0,color=color,alpha=.08)
   bx.legend(loc='upper left',facecolor='#151e2b',labelcolor='#dce6f2')
  if hasattr(self,'ans'):
   controlled=self.guide is not None or self.audio_state=='playing' or (self.last is not None and any(k=="event" and val.startswith(("guide_start","guide_stop","audio_play","audio_stop","audio_pause","phase ")) and datetime.datetime.fromisoformat(stamp).timestamp()>=self.last-60 for stamp,k,val in self.rows))
   state,reason=tendency_detail(self.baseline,a.get('rmssd'),a.get('mean_hr60'),v,controlled,a.get('quality60',0),self.record and self.last is not None and time.time()-self.last<3)
   delta=changes(self.baseline,a.get('rmssd'),a.get('mean_hr60'),a.get('amp60'),a.get('si60')) if a.get('quality60',0)>=90 and self.record and self.last is not None and time.time()-self.last<3 else [None]*4
   for i,(label,d) in enumerate(zip(self.trend_labels,delta)):
    label.configure(text='--' if d is None else f'{d:+.1f}'+(' bpm' if i==1 else '%'),foreground=response_color(i,d))
   self.base_label.configure(text=('Personal baseline: '+self.personal['date'] if self.personal else 'Baseline: not set') if not self.baseline else f'Baseline ({self.baseline_source}): {self.baseline[0]:.1f} ms / {self.baseline[1]:.1f} bpm')
   self.ans.set(state+' | '+reason);self.ans_label.configure(foreground={'Parasympathetic tendency':'#16877a','Sympathetic tendency':'#d97732','Mixed response':'#5279b8'}.get(state,'#777777'))
  sp=self.spec;sp.set_title('PRV spectrum | live (120 s)');sp.set_xlim(.04,.4);sp.set_ylim(0,1.08);sp.set_xlabel('Frequency (Hz)');sp.set_ylabel('Relative power')
  if 'f' in a and 'p' in a:
   f,p=a['f'],a['p'];mask=(f>=.04)&(f<=.4);f,p=f[mask],p[mask]
   if len(p) and max(p)>0:
    p=p/max(p);f,p=smooth(f,p);sp.fill_between(f,p,color='#35c9ba',alpha=.18);sp.plot(f,p,color='#58dfcf',lw=2.5,solid_capstyle='round',solid_joinstyle='round');sp.axvline(a['dominant'],color='#a994ff',ls='--');sp.set_title(f"PRV spectrum | {a['dominant']:.3f} Hz · {a['dominant']*60:.1f}/min")
  else:sp.text(.5,.5,'Waiting for clean PRV data',transform=sp.transAxes,ha='center',color='#aabbd0')
  sp.axvspan(max(.04,self.target-.02),min(.4,self.target+.02),color='#58dfcf',alpha=.08)
  for axis in [*self.axes,sp]:
   axis.set_facecolor('#151e2b');axis.spines[['top','right']].set_visible(False);axis.tick_params(colors='#aabbd0');axis.title.set_color('#dce6f2');axis.title.set_fontsize(12);axis.title.set_fontweight('medium');axis.xaxis.label.set_color('#aabbd0');axis.yaxis.label.set_color('#aabbd0');axis.spines['bottom'].set_color('#35465b');axis.spines['left'].set_color('#35465b');axis.grid(color='#35465b',alpha=.25,linestyle='--')
   if axis is sp:continue
   if self.last is not None:
    for stamp,k,label in self.rows:
     if k=='event' and label.startswith(('marker ','audio_marker ')):
      t=datetime.datetime.fromisoformat(stamp).timestamp()-self.last
      if -span<=t<=0:axis.axvline(t,color='#9062b4',alpha=.5,ls=':')
  bx.set_ylim(0,100)
  self.canvas.draw_idle()
 def report(self):
  p=filedialog.askopenfilename(title='Choose saved CSV (Cancel = current session)',initialdir=self.folder,filetypes=[('CSV','*.csv')]); rows=list(self.rows)
  if p:
   if not self.allowed(p):return
   with open(p,encoding='utf-8-sig') as f:rows=[(r['timestamp'],r['type'],r['value']) for r in csv.DictReader(f)]
  if not rows:return
  os.makedirs(self.folder,exist_ok=True);out=os.path.join(self.folder,session_name(rows)+'.html');limit=self.limit()
  if not out:return
  def run():
   try:generate(rows,out,limit);webbrowser.open(os.path.abspath(out))
   except Exception as e:self.q.put(('status','Report error: '+str(e)))
  threading.Thread(target=run,daemon=True).start()
 def load_markers(self):
  try:
   with open(self.audio+'.markers.json',encoding='utf8') as f:self.audio_markers=json.load(f)
  except Exception:self.audio_markers=[]
  self.marker_seen=set();self.last_audio_pos=-1
 def save_markers(self):
  self.audio_markers.sort(key=lambda x:x[0])
  with open(self.audio+'.markers.json','w',encoding='utf8') as f:json.dump(self.audio_markers,f,ensure_ascii=False)
 def add_marker(self):
  if not self.audio:return
  pos=self.audio_position();name=simpledialog.askstring('Marker','Phase name')
  if name:self.audio_markers.append([pos,name]);self.save_markers();self.mark('marker '+name+' @ '+str(pos))
 def edit_markers(self):
  if not self.audio:return
  text=simpledialog.askstring('Markers','JSON list: [seconds, name] pairs',initialvalue=json.dumps(self.audio_markers,ensure_ascii=False))
  if text is not None:
   try:
    data=json.loads(text);self.audio_markers=[[float(t),str(n)] for t,n in data];self.save_markers()
   except Exception as e:messagebox.showerror('Markers',str(e))
 def check_markers(self):
  if self.audio_state!='playing':return
  pos=self.audio_position();prev=self.last_audio_pos
  if pos<prev:prev=pos-1
  for t,n in self.audio_markers:
   if prev<t<=pos:self.mark('audio_marker '+n+' @ '+str(t))
  self.last_audio_pos=pos
 def build_reporting(self):
  f=self.reporting;top=ttk.Frame(f,padding=12);top.pack(fill='x');ttk.Label(top,text='Practice history',font=(self.font,20,'bold')).pack(side='left');ttk.Button(top,text='Refresh',command=self.refresh_reporting).pack(side='right');ttk.Button(top,text='Regenerate report',command=lambda:self.open_archive(True)).pack(side='right',padx=4);ttk.Button(top,text='Open report',command=self.open_archive).pack(side='right',padx=4);self.report_status=tk.StringVar(value=self.folder);ttk.Label(f,textvariable=self.report_status,wraplength=1200).pack(anchor='w',padx=12)
  cards=ttk.Frame(f,padding=10);cards.pack(fill='x');self.period_labels=[]
  for name in ['Today','Last 7 days','Last 30 days']:
   box=ttk.LabelFrame(cards,text=name,padding=12);box.pack(side='left',fill='x',expand=True,padx=4);meta=ttk.Label(box,text='--',foreground='#aabbd0');meta.pack(anchor='w'); metrics=[]
   for title,color in [('Practice','#9fc5ff'),('SpO2 <90%','#ff9a79'),('Coherence','#58dfcf')]:
    line=ttk.Frame(box);line.pack(fill='x',pady=3);ttk.Label(line,text=title,width=15).pack(side='left');value=ttk.Label(line,text='--',font=(self.font,19,'bold'),foreground=color);value.pack(side='left');avg=ttk.Label(line,text='--',foreground='#aabbd0');avg.pack(side='right');metrics.append((value,avg))
   self.period_labels.append((meta,metrics))
  ttk.Label(f,text='Minutes | SpO2 below 90% | Coherence ≥70/100 (120 s window; first 2 min unclassified)',wraplength=1200).pack(anchor='w',padx=12)
  frame=ttk.Frame(f,padding=12);frame.pack(fill='both',expand=True);self.table=ttk.Treeview(frame,columns=('date','duration','hypoxia','coherence'),show='headings');scroll=ttk.Scrollbar(frame,orient='vertical',command=self.table.yview);self.table.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');self.table.pack(fill='both',expand=True)
  for key,title in zip(('date','duration','hypoxia','coherence'),('Date / time','Session (min)','SpO2 <90% (min)','Coherence (min)')):self.table.heading(key,text=title);self.table.column(key,anchor='center',width=180)
  self.table.tag_configure('even',background='#202d3d',foreground='#e5edf7');self.table.tag_configure('odd',background='#182432',foreground='#e5edf7')
  self.table.bind('<Double-1>',self.archive_double);self.table.bind('<Return>',lambda e:self.open_archive());
  self.tabs.bind('<<NotebookTabChanged>>',lambda e:self.refresh_reporting() if self.tabs.select()==str(f) else None)
 def archive_double(self,event):
  item=self.table.identify_row(event.y)
  if item and self.table.identify_region(event.x,event.y)=='cell':
   self.table.selection_set(item);self.open_archive()
 def open_archive(self,regenerate=False):
  if self.archive_busy:return
  selected=self.table.selection()
  if not selected or selected[0] not in self.archive_paths:
   messagebox.showinfo('Report','Select a session first');return
  source=Path(self.archive_paths[selected[0]])
  self.archive_busy=True;self.report_status.set('Opening report: '+source.name)
  def work():
   try:
    from reporting import archive_report
    out=archive_report(source,regenerate)
    if not webbrowser.open(out.resolve().as_uri()):raise RuntimeError('Report saved, but browser could not open: '+str(out))
    self.q.put(('archive_done',(True,'Report: '+str(out))))
   except Exception as e:self.q.put(('archive_done',(False,'Report error: '+str(e))))
  threading.Thread(target=work,daemon=True).start()
 def refresh_reporting(self):
  if self.report_busy:return
  self.report_busy=True;self.report_status.set('Reading CSV files...');folder=self.folder
  def work():
   try:self.q.put(('reporting',scan(folder)))
   except Exception as e:self.q.put(('reporting',([], [str(e)])))
  threading.Thread(target=work,daemon=True).start()
 def show_reporting(self,result):
  self.report_busy=False;rows,errors=result;self.table.delete(*self.table.get_children());today=datetime.date.today()
  self.archive_paths={}
  for i,x in enumerate(rows):
   item=self.table.insert('', 'end',tags=('odd' if i%2 else 'even',),values=(x['id'].replace('T',' ')[:19],f"{x['duration']/60:.2f}",f"{x['hypoxia']/60:.2f}",f"{x['coherence']/60:.2f}" if x['coverage'] else 'N/A'))
   self.archive_paths[item]=x['path']
  for days,(meta,metrics) in zip((1,7,30),self.period_labels):
   selected=[x for x in rows if 0<=(today-datetime.date.fromisoformat(x['id'][:10])).days<days]
   meta.configure(text=f'{len(selected)} sessions | Coherence coverage: {sum(x["coverage"] for x in selected)/60:.1f} min')
   for key,(value,avg) in zip(('duration','hypoxia','coherence'),metrics):
    total=sum(x[key] for x in selected)/60;value.configure(text=f'{total:.2f} min');avg.configure(text=f'{total/days:.2f} min/day')
  self.report_status.set(f'{len(rows)} sessions | {len(errors)} unreadable files | '+self.folder+(' | '+errors[0] if errors else ''))
 def close(self):
  if self.record:
   if not messagebox.askyesno('Session','Stop and save recording before closing?'):return
   self.end_session()
  self.stop.set();self.guide_token+=1;self.pool.shutdown(wait=False,cancel_futures=True);self.r.destroy()
if __name__=='__main__':
 root=tk.Tk();Studio(root);root.mainloop()

import datetime as dt
import numpy as np
from scipy.interpolate import PchipInterpolator
from baseline_store import DIRECTORY, read, atomic
from tkinter import ttk, StringVar, messagebox
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.dates as md

def smooth(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float)
    if len(x)<3 or not np.all(np.isfinite(y)) or np.any(np.diff(x)<=0): return x,y
    xx=np.linspace(x[0],x[-1],min(2000,len(x)*12)); return xx,PchipInterpolator(x,y)(xx)

def build(app):
    f=ttk.Frame(app.tabs);app.tabs.add(f,text='Baseline History');app.baseline_tab=f
    top=ttk.Frame(f,padding=12);top.pack(fill='x');ttk.Label(top,text='Baseline History',font=(app.font,22,'bold')).pack(side='left')
    app.baseline_period=StringVar(value='All'); c=ttk.Combobox(top,textvariable=app.baseline_period,values=['7','30','90','All'],state='readonly',width=8);c.pack(side='right');c.bind('<<ComboboxSelected>>',lambda e:refresh(app));ttk.Button(top,text='Refresh',command=lambda:refresh(app)).pack(side='right');ttk.Button(top,text='Use selected reference',command=lambda:select(app)).pack(side='right')
    app.bfig=Figure(figsize=(10,5),layout='constrained',facecolor='#0b1018');app.baxes=app.bfig.subplots(2,2).ravel();app.bcanvas=FigureCanvasTkAgg(app.bfig,master=f);app.bcanvas.get_tk_widget().pack(fill='both',expand=True)
    frame=ttk.Frame(f,padding=8);frame.pack(fill='x');cols=('date','rmssd','hr','amp','si');app.btable=ttk.Treeview(frame,columns=cols,show='headings',height=5);s=ttk.Scrollbar(frame,command=app.btable.yview);s.pack(side='right',fill='y');app.btable.configure(yscrollcommand=s.set);app.btable.pack(fill='x')
    for k,t in zip(cols,['Date / time','RMSSD (ms)','Pulse (bpm)','PPG amplitude','Stress index']):app.btable.heading(k,text=t);app.btable.column(k,width=130,anchor='center')
    app.tabs.bind('<<NotebookTabChanged>>',lambda e:refresh(app) if app.tabs.select()==str(f) else None,add='+');refresh(app)

def refresh(app):
    data=[read(p) for p in DIRECTORY.glob('baseline_*.json')]+[read(DIRECTORY/'personal_baseline.json')]; data=sorted({d['date']:d for d in data if d}.values(),key=lambda d:d['date']); period=app.baseline_period.get()
    if period!='All':data=[d for d in data if dt.datetime.fromisoformat(d['date'])>=dt.datetime.now()-dt.timedelta(days=int(period))]
    app.bdata=data;app.btable.delete(*app.btable.get_children())
    for i,d in enumerate(data):app.btable.insert('',0,iid=str(i),values=[d['date'].replace('T',' ')+(' *' if app.personal and d==app.personal else '')]+['--' if v is None else f'{v:.1f}' for v in d['values']])
    for i,(ax,name,color) in enumerate(zip(app.baxes,['RMSSD (ms)','Resting pulse (bpm)','PPG amplitude','Baevsky stress index'],['#54dfc5','#83b9ff','#b9a1ff','#ffac78'])):
        ax.clear();ax.set_facecolor('#151e2b');ax.spines[['top','right']].set_visible(False);ax.spines[['bottom','left']].set_color('#35465b');ax.tick_params(colors='#aabbd0',labelsize=9);ax.grid(alpha=.18,linestyle='--');ax.set_title(name,color=color,loc='left',fontweight='medium'); pairs=[(md.date2num(dt.datetime.fromisoformat(d['date'])),float(d['values'][i])) for d in data if d['values'][i] is not None];
        if pairs:
            x,y=np.array(pairs).T;xx,yy=smooth(x,y);ax.plot(xx,yy,color=color,lw=2.3,solid_capstyle='round');ax.scatter(x,y,color=color,s=20,zorder=3);ax.fill_between(xx,yy,min(y)*.95,color=color,alpha=.12);ax.set_title(f'{y[-1]:.1f}',loc='right',color=color);ax.xaxis.set_major_formatter(md.DateFormatter('%m.%d'))
            for days,ls in [(7,'--'),(30,':')]:
                avg=[np.mean(y[(x<=t)&(x>t-days)]) for t in x];ax.plot(x,avg,color='#aabbd0',ls=ls,alpha=.65,label=f'{days}d avg')
            if len(x)>1:ax.legend(facecolor='#151e2b',labelcolor='#dce6f2',fontsize=8)
        else:ax.text(.5,.5,'No data',transform=ax.transAxes,ha='center',color='#aabbd0')
    app.bcanvas.draw_idle()

def select(app):
    s=app.btable.selection()
    if not s:return
    if app.record or app.baseline_run is not None:messagebox.showinfo('Baseline','Stop measurement first.');return
    d=app.bdata[int(s[0])];atomic(DIRECTORY/'personal_baseline.json',d);app.personal=d;refresh(app)

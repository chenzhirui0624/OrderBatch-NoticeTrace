"""Figures 10–11 and S2–S3. Derived directly from the decision and timing tables."""
from pathlib import Path
from math import sqrt
import csv,json,sys,os
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
import numpy as np

base=Path(__file__).resolve().parents[1]
report=json.loads((base/'results/summary.json').read_text())
out=Path(sys.argv[1])
out.mkdir(exist_ok=True,parents=True)
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,'axes.unicode_minus':True,
    'mathtext.fontset':'dejavusans','pdf.fonttype':42,'ps.fonttype':42,
    'text.color':'#162838','axes.labelcolor':'#162838','xtick.color':'#162838',
    'ytick.color':'#162838','svg.fonttype':'path','svg.hashsalt':'orderbatch5','savefig.facecolor':'white'})
navy='#162838'
blue='#114E94'
teal='#05665F'
rust='#AA411C'
grid='#ACB8C2'
grey='#556775'
order=['flask','pytest','tz','mime']
names={'flask':'Flask','pytest':'pytest','tz':'tzdata','mime':'mime-db','ucd':'Unicode'}
def save(f,name):
    target=out/name
    f.savefig(target.with_suffix('.png'),dpi=375)
    f.savefig(target.with_suffix('.tiff'),dpi=800,pil_kwargs={'compression':'tiff_lzw'})
    for suffix in ['.eps','.svg']:f.savefig(target.with_suffix(suffix))
    plt.close(f)

def canvas(height):
    fig=plt.figure(figsize=(6.5,height))
    a=fig.add_axes([0,0,1,1])
    a.set(xlim=(0,468),ylim=(height*72,0))
    a.axis('off')
    def label(x,y,text,size=8.5,ha='center',bold=False,color=navy,**kw):
        a.text(x,y,text,ha=ha,va='center',fontsize=size,color=color,
               weight='bold' if bold else 'normal',**kw)
    def line(x1,y1,x2,y2,color=grid,width=.55,style='-',z=2):
        a.plot([x1,x2],[y1,y2],color=color,lw=width,ls=style,zorder=z,solid_capstyle='butt')
    def box(x,y,w,h,c='white',edge='none',lw=.55,z=0):
        a.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=lw,zorder=z))
    return fig,a,label,line,box


def heat():
    f,ax,label,line,box=canvas(4.04)
    rows=report['sensitivity']
    for j,(field,head) in enumerate([('fixed_save','(a)   Same prior groups'),('own_save','(b)   Separate histories')]):
        x=79+198*j
        label(x+94.5,10,head,9.7,bold=True)
        for i,w in enumerate([1,4]):
            for z,s in enumerate([0,2,8]):
                label(x+96*i+15.45+30.9*z,44,str(s),8.2)
            label(x+96*i+46.35,27,'W = '+str(w),8.3,bold=True)
            line(x+96*i+1,35,x+96*i+91.7,35,grey)
        for h,project in enumerate(order):
            y=54+h*55.5
            if not j:
                label(1,y+25,names[project],8.35,ha='left',bold=True)
            caps=sorted({r['cap']for r in rows if r['project']==project})
            for i,cap in enumerate(caps):
                yt=y+i*16.5
                if not j:label(71,yt+8.25,str(cap if h<2 else cap//1024),8.35,ha='right')
                for u,w in enumerate([1,4]):
                    for z,s in enumerate([0,2,8]):
                        r,=[r for r in rows if r['project']==project and r['cap']==cap and
                             r['depth']==w and r['slack']==s]
                        v=r[field]
                        xx=x+96*u+30.9*z
                        txt='0'if v==0 else ('<0.1'if 0<v<.05 else f'{v:.1f}'.replace('-','−'))
                        c=('#9C3919' if v<=-2 else '#F4D1BC'if v<0 else '#F3F4F4'if v==0 else
                           '#DBEBF3'if v<1 else '#AECFE1'if v<3 else '#699EBE'if v<6 else
                           '#266387'if v<10 else '#123F64')
                        box(xx+.35,yt+.35,30.2,15.8,c)
                        label(xx+15.45,yt+8.3,txt,8.0,bold=v<0,
                              color='white' if v>=6 or v<=-2 else navy)
                        if u==z==i==1:box(xx+.18,yt+.18,30.54,16.14,'none','#101A1C',1.05,z=4)
    label(1,44,'Series',8.2,ha='left',bold=True)
    label(71,44,'Cap',8.2,ha='right',bold=True)
    label(75,27,'Slack s',8.3,ha='right',bold=True)
    line(0,275,466,275,grey,.6)
    label(234,284,'Reduction in fresh bytes relative to Count (%)',8.7)
    save(f,'Figure_10')


def writer():
    f,ax,label,line,box=canvas(4.31)
    desc=[('tz','tzdata'),('mime','mime-db'),('ucd','Unicode')]
    rows=['fill','landmark','local','count','volume']
    spec=[(82,100,0,100,[0,50,100],'(a)   Input','% of Single'),
          (217,101,0,100,[0,50,100],'(b)   Elapsed time','% of Single'),
          (350,88,0,18,[0,9,18],'(c)   Output','% above Single')]
    for j,(x,dx,lo,hi,ticks,title,subtitle)in enumerate(spec):
        label(x+dx/2,9,title,9.7,bold=True)
        label(x+dx/2,22,subtitle,8.3)
        for t in ticks:
            p=x+dx*(t-lo)/(hi-lo)
            label(p,38,str(t),8)
            line(p,45,p,306,grid,.54,(0,(1.3,1.9)))
        line(x,45,x+dx,45,grey,.75)
    for b,(key,title) in enumerate(desc):
        y=57+b*86
        info=report['writer'][key]
        label(0,y,title,8.8,ha='left',bold=True)
        line(54,y,466,y,'#D9DEE1',.63)
        for ix,k in enumerate(rows):
            d=info[k]
            yt=y+14+13.65*ix
            col=blue if k=='volume' else teal if k=='count' else grey
            label(8,yt,k.capitalize(),8.2,ha='left',bold=k=='volume',color=col)
            for j,(x,dx,lo,hi,*_)in enumerate(spec):
                if j==0:v=d['volume']/info['single']['total']*100
                if j==1:v=d['ms'][1]/info['single']['ms'][1]*100
                if j==2:v=d['vs_single']['space_pct']
                assert 0<=v<=hi
                p=x+dx*(v-lo)/(hi-lo)
                line(x,yt,p,yt,'#D4DADF',.62,z=1)
                ax.plot(p,yt,marker='s'if k=='volume' else 'D'if k=='count'else 'o',
                     ms=4.1 if k in ('volume','count')else 3.45,
                     mfc=col if k=='volume'else 'white',mec=col,mew=.9,zorder=5)
                label(x+dx+25.7,yt,f'{v:.1f}',7.85,ha='right',color=col,bold=k=='volume')
    save(f,'Figure_11')


def history():
    f,ax,label,line,box=canvas(3.46)
    label(1,10,'(a)   Two cycles of reuse',9.5,ha='left',bold=True)
    label(249,10,'(b)   Cumulative fresh volume',9.5,ha='left',bold=True)
    label(1,31,'Input',8.4,ha='left',bold=True)
    for i,t in enumerate(['Count','Volume']):
        label(80+96*i,31,t,8.7,bold=True)
    # W=2, s=2 with the final lookup ABD. Recheck the exact events.
    from feedback import choose_seq
    from orderbatch import Window
    modes=('count','volume')
    mass={'A':1,'B':1,'C':2,'D':3}
    for i,k in enumerate(modes):
        win=Window(lambda x,c:choose_seq(x,c,k,2),depth=2)
        for h,query in enumerate(('AB','BC','ABC','ABCD','ABD','ABC','ABCD','ABD')):
            q=win.quote(query,h)
            win.commit(q)
            y=51+20.4*h
            if not i:label(1,y,query,8.6,ha='left')
            left=48+i*96
            for g,hit in zip(q.groups,q.hit):
                width=13.3*len(g)+2
                box(left,y-7.1,width,14.2,'#DFECF6' if hit else '#F8DCC8',
                    blue if hit else rust,.7)
                label(left+width/2,y,''.join(g),8.2,color=blue if hit else '#842C0E')
                left+=width+2
            charge=sum(mass[z]for g in q.missing for z in g)
            label(127+i*97,y,str(charge),8.15,ha='right',color=rust if charge else grey)
    for y in [40,81.5,142.8,204.2]:line(0,y,226,y,grid,.65)
    for j,(label0,c,l) in enumerate([('Reused','#DFECF6',blue),('Fresh','#F8DCC8',rust)]):
        xx=4+84*j
        box(xx,218,13,9,c,l,.7)
        label(xx+19,222.5,label0,8.4,ha='left')
    label(222,222.5,'Cost at right',7.95,ha='right',color=grey)
    bx=f.add_axes([.601,.206,.379,.633])
    with open(base/'results/feedback.csv',newline='')as z:
        rows=[r for r in csv.DictReader(z)if r['depth']=='2'and r['slack']=='2'and
              r['last']=='AB'and r['four']=='1']
    for name,col,marker in [('volume',rust,'s'),('count',blue,'o')]:
        seq=[r for r in rows if r['policy']==name]
        bx.plot([int(r['cycles'])for r in seq],[int(r['volume'])for r in seq],lw=1.18,
                color=col,marker=marker,ms=4.3,mfc='white',mec=col,mew=1.1)
    bx.set(xscale='log',xlim=(0.8,75),ylim=(0,80),xticks=[1,2,4,8,16,32,64],yticks=[0,20,40,60,80])
    bx.set_xticklabels(['1','2','4','8','16','32','64'])
    bx.minorticks_off()
    bx.set_xlabel('Completed cycles',labelpad=5)
    bx.text(13,56,'Volume',color=rust,ha='center',size=8.6)
    bx.text(22,16,'Count',ha='center',color=blue,size=8.6)
    bx.spines[['right','top','left']].set_visible(False)
    bx.spines['bottom'].set_color(grey)
    bx.yaxis.grid(True,ls=':',lw=.65,color=grid)
    bx.tick_params(axis='both',labelsize=8.1,length=2.2,color=grey)
    save(f,'Figure_S2')


def probe():
    f,axs=plt.subplots(1,2,figsize=(6.5,2.96))
    f.subplots_adjust(left=.091,right=.973,wspace=.38,bottom=.20,top=.815)
    with open(base/'results/probe.csv',newline='')as z:
        rows=[r for r in csv.DictReader(z)if r['slack']=='2' and int(r['matches'])>0]
    for i,(obj,title,col,m)in enumerate([('count','Count',teal,'D'),('fixed','Volume',blue,'s')]):
        th=np.array([int(r['threshold'])for r in rows if r['objective']==obj])
        assert len(th)==198
        xy=range(0,max(32,int(th.max()))+1)
        axs[0].step(xy,[100*(th<=s).mean()for s in xy],where='post',color=col,lw=1.4,label=title)
        obs=[b for b in report['probes']if b['objective']==obj]
        p=[r['slack'] for r in obs]
        for sl in p:
            assert int((th<=sl).sum())==next(r['saturation']for r in obs if r['slack']==sl)
        axs[0].plot(p,[(th<=s).mean()*100 for s in p],marker=m,mfc='white',mec=col,ls='',ms=4.6)
        y=[r['ms']['bounded'][1]/r['ms']['sparse'][1] for r in obs]
        axs[1].plot(p,y,marker=m,mfc='white',mec=col,lw=1.25,color=col,ms=4.6,label=title)
    for j,ax in enumerate(axs):
        ax.spines[['right','top','left']].set_visible(False)
        ax.spines['bottom'].set_color(grey)
        ax.grid(True,ls=':',color=grid,lw=.62)
        ax.set_xlabel('Extra groups allowed',labelpad=5.5)
        ax.tick_params(axis='both',labelsize=8.1,color=grey,length=2)
        ax.set_title(['(a)   Budget sufficient (%)','(b)   Time without / with probe'][j],size=9.55,fontweight='bold',loc='left',pad=8)
    axs[0].set(xlim=(-.6,33),ylim=(-1,104),xticks=[0,2,8,16,24,32],yticks=[0,25,50,75,100])
    axs[1].set(xlim=(1.5,38),ylim=(.95,1.4),xscale='log',xticks=[2,4,8,16,32],yticks=[1,1.1,1.2,1.3,1.4])
    axs[1].set_xticklabels(['2','4','8','16','32'])
    axs[1].minorticks_off()
    axs[1].axhline(1,color=grey,lw=.68)
    axs[1].legend(loc='upper left',frameon=False,fontsize=8.3)
    save(f,'Figure_S3')

if __name__=='__main__':
    for method in (heat,writer,history,probe):method()

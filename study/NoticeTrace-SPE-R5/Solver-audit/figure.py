"""Redraw Figure S4 from the 288 complete process timings."""
from pathlib import Path
import csv,statistics,sys
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,'axes.unicode_minus':True,
 'mathtext.fontset':'dejavusans','pdf.fonttype':42,'ps.fonttype':42,
 'text.color':'#162838','svg.fonttype':'path','svg.hashsalt':'orderbatch5','savefig.facecolor':'white'})
with (Path(__file__).parent/'results/rounds.csv').open() as fh:
    rows=list(csv.DictReader(fh))
def vals(field,s,prj,exp):
    data={(r["solver"],int(r["rep"])):int(r[field+"_ns"]) for r in rows
          if r["slack"]==str(s)and r['project']==prj}
    return [100*(1-data['sparse'+exp,t]/data['range'+exp,t])for t in range(1,13)]
navy='#162838'
blue='#124D91'
teal='#05665F'
grey='#556775'
g='#B3C1CC'
rust='#AB3D15'
height=195
f=plt.figure(figsize=(6.5,height/72))
ax=f.add_axes((0,0,1,1))
ax.axis('off')
ax.set(xlim=(0,468),ylim=(height,0))
def text(x,y,t,size=8.5,weight='normal',ha='center',color=navy):
    ax.text(x,y,t,fontsize=size,ha=ha,va='center',weight=weight,color=color)
def line(x0,y0,x1,y1,col,w=.5,ls='-',z=1):
    ax.plot([x0,x1],[y0,y1],lw=w,color=col,ls=ls,zorder=z,solid_capstyle='butt')
text(226,9,'(a)   Solver',9.3,'bold')
text(384,9,'(b)   Complete build',9.3,'bold')
text(12,27,'s',8.5,'bold')
text(27,27,'Series',8.5,'bold','left')
text(106,27,'Probe',8.5,'bold')
line(4,37,460,37,grey,.7)
line(4,103,460,103,grey,.65)
line(4,169,460,169,grey,.7)
for x0,x1,ticks,field in [(146,285,(60,70,80,90,100),'solver'),(309,454,(-30,-10,10,30,50),'wall')]:
    def X(v):return x0+(x1-x0)*(v-ticks[0])/(ticks[-1]-ticks[0])
    if field=='wall':
        line(X(0),37,X(0),169,navy,.7)
    for v in ticks:
        line(X(v),37,X(v),169,g,.48,(0,(2,2)))
        text(X(v),27,str(v).replace('-','−'),8,color=grey)
    for i,s in enumerate((2,32)):
        top=37+i*66
        if field=='solver':text(12,top+33,str(s),8.6,'bold')
        for j,(prj,name)in enumerate([('tz','tzdata'),('mime','mime-db'),('ucd','Unicode')]):
            y=top+11+22*j
            if j:
                if field=='solver':line(25,y-11,460,y-11,'#D3DBE1',.4)
            if field=='solver':text(27,y,name,8.4,'normal','left')
            for exp,off,c,label in [('',-5,teal,'Off'),('_probe',5,blue,'On')]:
                if field=='solver':text(106,y+off,label,8.2,'bold'if exp else'normal',color=c)
                p=vals(field,s,prj,exp)
                assert min(p)>=ticks[0] and max(p)<=ticks[-1]
                o=y+off
                line(X(min(p)),o,X(max(p)),o,c,.65)
                q=statistics.quantiles(p,n=4,method='inclusive')
                line(X(q[0]),o,X(q[2]),o,c,3.5)
                for v in p:
                    ax.plot(X(v),o,marker='|',ms=3.0,mew=.46,color=c if v>=0 else rust,linestyle='none',zorder=3)
                ax.plot(X(q[1]),o,marker='o'if exp else's',ms=4.2,markeredgecolor=c,
                        markeredgewidth=1.1,markerfacecolor='white',linestyle='none',zorder=5)
text(297,183,'Time saved relative to Range (%)',8.8,'bold')
directory=Path(sys.argv[1])
directory.mkdir(exist_ok=True,parents=True)
for suffix,kwargs in [('png',dict(dpi=375)),('tiff',dict(dpi=800,pil_kwargs={'compression':'tiff_lzw'})),('eps',{}),('svg',{})]:
    f.savefig(directory/('Figure_S4.'+suffix),**kwargs)
plt.close(f)


"""Small vector primitives for the scientific figures. Only local TrueType fonts are used."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from math import cos,sin,atan2,pi

INK="#191F2C";TXT="#313A4A";MUT="#535F71";RULE="#A5AEBE";GRID="#DBE0E9";LIGHT="#F3F5F8";WHITE="#FFFFFF"
NAVY="#263D64";BLUE="#146E81";BLUE_L="#E6F1F4";AQUA="#9FD0DA";COBALT="#265DCF";COBALT_L="#E7EFFF";CORNFLOWER="#8EB2F0"
OCHRE="#AD431E";AMBER="#D9703D";HONEY="#FBE6DA";PURPLE="#664B97";LILAC="#EEEAF8"
def fonts(folder):
    folder=Path(folder)
    for key,name in (('R','NTReportSans-Text'),('B','NTReportSans-Semibold'),('M','PlexMono'),('MB','PlexMono')):
        fm.registerFont(TTFont(key,str(folder/(name+'.ttf'))))
def width(s,size=8,font='R'):return fm.stringWidth(str(s),font,size)
class Figure:
    def __init__(self,dest,height,subject,w=468):
        self.h=height;self.w=w
        self.out=dest
        self.c=Canvas(str(dest),pagesize=(w,height),initialFontName='R',pageCompression=1,invariant=True)
        self.c.setCreator('NoticeTrace | ReportLab');self.c.setTitle(subject);self.c.setAuthor('NoticeTrace')
        self.c.setLineJoin(1);self.c.setLineCap(1)
        self.bounds=[]
    def style(self,fill=None,stroke=None,lw=.7,dash=None):
        c=self.c
        if fill:c.setFillColor(HexColor(fill))
        if stroke:c.setStrokeColor(HexColor(stroke))
        c.setLineWidth(lw);c.setDash(dash or [])
        return dict(fill=int(bool(fill)),stroke=int(bool(stroke)))
    def rect(self,x,y,w,h,fill=None,stroke=None,lw=.6,rad=0,dash=None):
        t=self.style(fill,stroke,lw,dash)
        self.c.roundRect(x,self.h-y-h,w,h,rad,**t) if rad else self.c.rect(x,self.h-y-h,w,h,**t)
    def path(self,pts,color=TXT,lw=.7,fill=None,dash=None,close=False):
        c=self.c;p=c.beginPath()
        for i,a in enumerate(pts):
            if not i:p.moveTo(a[0],self.h-a[1])
            elif len(a)==2:p.lineTo(a[0],self.h-a[1])
            else:p.curveTo(a[0],self.h-a[1],a[2],self.h-a[3],a[4],self.h-a[5])
        if close:p.close()
        c.drawPath(p,**self.style(fill,color,lw,dash))
    def line(self,x,y,x2,y2,col=RULE,lw=.6,dash=None):self.path([(x,y),(x2,y2)],col,lw,dash=dash)
    def text(self,x,y,s,size=8.4,font='R',col=INK,align='l',maximum=None):
        s=str(s);v=width(s,size,font)
        if maximum and v>maximum+.05:print('TEXT OVER',self.out.name,round(v,1),maximum,s)
        left=x if align=='l'else x-v/2 if align=='c'else x-v
        if left<-.08 or left+v>self.w+.08 or y<size*.62 or y>self.h-0.65:print('EDGE',self.out.name,round(left,1),y,round(left+v,1),s)
        c=self.c;c.setFillColor(HexColor(col));c.setFont(font,size);c.drawString(left,self.h-y,s)
        self.bounds.append((left,y-size*.70,left+v,y+size*.16,s))
    def mid(self,x,y,s,size=8.4,font='R',col=INK,m=None):self.text(x,y,s,size,font,col,'c',m)
    def end(self,x,y,s,size=8.4,font='R',col=INK,m=None):self.text(x,y,s,size,font,col,'r',m)
    def dot(self,x,y,r=2.8,fill=COBALT,stroke=None,lw=.7):
        self.c.circle(x,self.h-y,r,**self.style(fill,stroke,lw))
    def mark(self,x,y,which,fill,r=3.3,stroke=None,lw=.6):
        if which=='o':self.dot(x,y,r,fill,stroke,lw)
        if which=='s':self.rect(x-r,y-r,r*2,r*2,fill,stroke,lw)
        if which=='d':self.path([(x,y-r*1.25),(x+r*1.25,y),(x,y+r*1.25),(x-r*1.25,y)],stroke,lw,fill,close=True)
        if which=='t':self.path([(x,y-r*1.25),(x+r*1.12,y+r*.92),(x-r*1.12,y+r*.92)],stroke,lw,fill,close=True)
        if which=='+':self.line(x-r,y,x+r,y,fill,1.35);self.line(x,y-r,x,y+r,fill,1.35)
        if which=='x':self.line(x-r,y-r,x+r,y+r,fill,1.35);self.line(x+r,y-r,x-r,y+r,fill,1.35)
    def arrow(self,pts,col=TXT,lw=.9,head=4,dash=None,both=False):
        self.path(pts,col,lw,dash=dash)
        def tip(x,y,a,b):
            t=atan2(y-b,x-a);p=[(x,y)]+[(x-head*cos(t+k),y-head*sin(t+k))for k in [.48,-.48]]
            self.path(p,col,.38,col,close=True)
        tip(*pts[-1][-2:],*(pts[-2][-2:] if len(pts[-1])==2 else pts[-1][2:4]))
        if both:tip(*pts[0],*pts[1][:2])
    def label(self,x,y,letter,name,w=None):
        self.text(x+.3,y+9.6,letter,10.2,'B',COBALT)
        self.text(x+16,y+9.6,name,10,'B',INK,maximum=w)
    def file(self,x,y,stroke=BLUE,fill=BLUE_L):
        self.path([(x,y),(x+8,y),(x+12,y+4),(x+12,y+15),(x,y+15)],stroke,.74,fill,close=True)
        self.path([(x+8,y),(x+8,y+4),(x+12,y+4)],stroke,.7)
        for j in range(3):self.line(x+2.3,y+6.5+j*2.4,x+(8 if j==2 else 9.8),y+6.5+j*2.4,stroke,.7)
    def data(self,x,y,w=18,h=18,stroke=BLUE,fill=BLUE_L):
        c=self.c
        self.path([(x,y+h-1),(x+.6,y+h+2.6,x+w-.6,y+h+2.6,x+w,y+h-1)],stroke,.75,fill)
        self.rect(x,y+2,w,h-1,fill)
        for X in [x,x+w]:self.line(X,y+2,X,y+h-1,stroke,.75)
        c.ellipse(x,self.h-y-5,x+w,self.h-y+.4,**self.style(WHITE,stroke,.75))
        for yy in [y+6,y+10]:self.path([(x,yy),(x+w*.14,yy+3,x+w*.86,yy+3,x+w,yy)],stroke,.55)
    def ribbon(self,x,y,b,z,h,col):
        e=(b-x)*.48
        self.path([(x,y),(x+e,y,b-e,z,b,z),(b,z+h),(b-e,z+h,x+e,y+h,x,y+h)],None,0,col,close=True)
    def done(self,check=True):
        if check:
            for i,(a,b,c,d,s) in enumerate(self.bounds):
                for u,v,w,z,t in self.bounds[:i]:
                    if min(c,w)-max(a,u)>0.1 and min(d,z)-max(b,v)>0.22:print('OVERLAP',self.out.name,s,t)
        self.c.showPage();self.c.save()

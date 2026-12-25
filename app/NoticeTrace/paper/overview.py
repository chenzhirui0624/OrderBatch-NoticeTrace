"""Create a vector visual abstract from the two exact matches in the trace."""
from datetime import date
from pathlib import Path
import csv
import sys

from drawing import Figure,fonts,INK,TXT,MUT,RULE,GRID,COBALT,COBALT_L,NAVY,OCHRE,WHITE

src, dest=Path(sys.argv[1]),Path(sys.argv[2])
dest.mkdir(parents=True,exist_ok=True)
fonts(Path(__file__).parent/'fonts')
with src.open(encoding='utf-8-sig',newline='') as f:
    rows=list(csv.DictReader(f))
pairs={r['quantity']:r for r in rows if r['match'] in ('revised','prior')}
a,b=pairs["reference"],pairs["estimate"]
assert len(rows)==4 and len(pairs)==2 and len({x['article_doi'] for x in rows})==1
assert a['match']=='revised' and b['match']=='prior'
assert a['med_date']<a['edition']==b['edition']<b['med_date']
assert a['value']==a['after'] and b['value']==b['before']
assert a['unit']==b['unit']=='ng/day'
def fmt(x):return f'{int(x):,}'
def short(d):
    t=date.fromisoformat(d)
    return f'{t.day} '+('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[t.month-1])+f' {t.year}'
def lag(r):return f'{abs(int(r["edition_minus_notice_days"]))} days'

f=Figure(dest/'Graphical_Abstract.pdf',200,'NoticeTrace | Two corrections and the date of a news update',w=500)
f.text(6,18,'NoticeTrace',14.8,'B',INK)
f.line(97,7,97,19,RULE,.7)
f.text(109,18,'One paper, two corrections and a news update',12.4,'B',TXT)
f.line(6,30,494,30,GRID,.74)
f.rect(255,34,105,139,COBALT_L)
# Event columns are ordered, with the exact time intervals labelled explicitly.
for x,what,when,col in [(163,'First correction',a['med_date'],NAVY),(307.5,'News update',a['edition'],COBALT),(436,'Second correction',b['med_date'],NAVY)]:
    f.mid(x,48,what,9.6,'B',col)
    f.mid(x,61,short(when),9.15,'R',TXT)
for x,t,z,d in [(163,234,307.5,lag(a)),(307.5,383,436,lag(b))]:
    f.line(x,75,z,75,RULE,.8)
    f.rect(t-19,67,38,13,WHITE)
    f.mid(t,78,d,8.45,'B',MUT)
f.dot(163,75,3.2,WHITE,NAVY,1.2)
f.mark(307.5,75,'d',COBALT,3.2)
f.dot(436,75,3.2,WHITE,NAVY,1.2)
f.text(6,54,'Quantities',9.3,'B',INK)
f.text(6,67,'ng/day',9.15,'R',MUT)
f.line(6,88,494,88,GRID,.62)
f.line(6,130,494,130,GRID,.62)
for x,y,row,name,sign in [(163,108,a,'Reference amount',1),(436,151,b,'Transfer estimate',-1)]:
    colour=COBALT if sign==1 else OCHRE
    f.text(6,y+3.2,name,10.1,'B',INK)
    f.end(x-12,y+3.5,fmt(row['before']),10.4,'B' if sign==-1 else 'R',colour if sign==-1 else MUT)
    f.arrow([(x-7,y),(x+7,y)],TXT,.95,3.8)
    f.text(x+12,y+3.5,fmt(row['after']),10.4,'B' if sign==1 else 'R',colour if sign==1 else MUT)
    f.mid(307.5,y+1.1,fmt(row['value']),13.6,'B',colour)
    f.mid(307.5,y+14,'Revised value' if sign==1 else 'Earlier value',8.7,'B',colour)
f.path([(223,108),(234,108),(244,103),(270,103)],COBALT,1.1)
f.dot(270,103,2.25,COBALT)
f.path([(344,147),(363,147),(372,151),(383,151)],OCHRE,1.05,dash=[3,2])
f.mark(344,147,'d',OCHRE,2.25)
f.line(6,174,494,174,GRID,.72)
f.mid(250,191,"The estimate was revised "+lag(b)+" after the displayed update.",10.8,'B',INK)
f.done()

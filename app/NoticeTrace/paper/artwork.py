"""Regenerate numbered vector figures using ReportLab.
Usage: python3 artwork.py study.json output-directory font-directory
"""
import json,sys
from drawing import *

def system(dest):
    """The index snapshot is a join input. Some local operations do not read it."""
    f=Figure(dest,320,'Network requests, command inputs and the passage–notice join')
    f.label(1,1,'A','From article identifiers to a reusable snapshot')
    f.end(466,10.5,'Article text stays local',8.0,'R',MUT)
    f.rect(1,21,94,46,LIGHT)
    f.text(8,34,'Source records',8.75,'B',INK)
    f.text(8,46,'intake, mentions',7.75,'M',NAVY)
    f.text(8,59,'Article DOIs',8.55,'R',TXT)
    f.arrow([(95,44),(115,44)],NAVY,.9,4)
    f.rect(116,32,47,24,COBALT_L)
    f.mid(139.5,47,'follow',8.9,'MB',COBALT)
    f.path([(163,44),(175,44),(175,30),(189,30)],NAVY,.85)
    f.arrow([(175,44),(175,58),(189,58)],NAVY,.85,3.7)
    f.arrow([(179,30),(189,30)],NAVY,.85,3.7)
    f.dot(175,44,1.6,NAVY)
    for i,(provider,fields) in enumerate([('Europe PMC','MED links by PMID'),('Crossref','Typed DOI updates')]):
        y=30+28*i
        f.rect(190,y-10.8,140,21.6,'#F5F7FA')
        f.text(196,y+3,provider,8.05,'B',INK)
        f.text(253,y+3,fields,7.95,'R',TXT)
        f.line(330,y,345,y,NAVY,.85)
    f.line(345,30,345,58,NAVY,.85);f.dot(345,44,1.6,NAVY)
    f.arrow([(345,44),(360,44)],NAVY,.85,3.7)
    f.rect(361,21,106,46,COBALT_L);f.rect(361,21,2.3,46,COBALT)
    f.text(370,34,'JSON snapshot',8.8,'B',COBALT)
    f.text(370,46,'Article–notice pairs',8.25,'R',TXT)
    f.text(370,59,'URL, time, digest',8.25,'R',TXT)
    f.line(1,77,467,77,RULE,.56)
    f.label(1,85,'B','Offline analysis')
    for x,c,status in [(251,'full','Required'),(327,'empty','Optional'),(402,'minus','Unused')]:
        if c=='full':f.dot(x,91,3,COBALT)
        elif c=='empty':f.dot(x,91,2.9,WHITE,COBALT,1)
        else:f.line(x-3,91,x+3,91,MUT,1)
        f.text(x+8,94,status,8,'R',TXT)
    for x,t in [(6,'Command'),(111,'Local material'),(310,'Output for inspection')]:
        f.text(x,111,t,8.15,'B',MUT)
    f.mid(268,111,'Snapshot',8.15,'B',MUT)
    f.line(1,116,467,116,RULE,.58)
    jobs=[
        ('audit, evaluate','Index or reference pairs',1,'Direction and pair recovery'),
        ('diff','Two saved snapshots',1,'Changes in recorded links'),
        ('leads, jats','Title catalogue or XML',0,'Proposals and typed relations'),
        ('pdf-links, history','PDF geometry or captures',-1,'Click targets or dated matches'),
        ('locate','Passages, HTML or JATS',0,'Ranked passages and citations'),
        ('desk, trace','Source uses and values',1,'Passage and notice comparisons')]
    for i,(cmd,inp,dep,out) in enumerate(jobs):
        y=125+i*14.6
        if i%2:f.rect(1,y-7.3,466,14.6,'#F6F8FB')
        f.text(6,y+2.8,cmd,8.15,'M',NAVY)
        f.text(111,y+2.8,inp,8.25,'R',TXT)
        if dep==1:f.dot(268,y,2.95,COBALT)
        elif dep==0:f.dot(268,y,2.7,WHITE,COBALT,1)
        else:f.line(265,y,271,y,MUT,1)
        f.text(310,y+2.8,out,8.22,'R',TXT,maximum=156)
    f.line(1,207,467,207,RULE,.58)
    f.label(1,215,'C','Two passages linked to two notices for the same article')
    f.text(5,243,'Passage ID',8.15,'B',MUT)
    f.mid(120,243,'Article DOI',8.15,'B',MUT)
    f.mid(230,243,'Notice DOI',8.15,'B',MUT)
    f.mid(402,243,'Passage × notice',8.15,'B',MUT)
    for i in range(2):
        y=262+i*31
        f.mark(11,y,'s',COBALT,3.2);f.text(19,y+3,'L0'+str(i+1),8.8,'MB',COBALT)
        f.path([(42,y),(53,y),(71,277.5)],TXT,.8)
        f.dot(206,y,3.6,BLUE)
        f.text(215,y+3,['143903','144552'][i],8.65,'MB',NAVY)
        f.arrow([(151,275+i*5),(175,y),(201,y)],NAVY,.86,3.6,both=True)
    f.arrow([(71,277.5),(89,277.5)],TXT,.84,3.9)
    f.rect(90,267,60,21,COBALT_L)
    f.mid(120,280.5,'143319',9,'MB',NAVY)
    f.mid(159,309.5,'Both link directions checked',7.8,'R',MUT)
    f.path([(259,256),(264,256),(264,298),(259,298)],TXT,.68)
    f.arrow([(264,277),(308,277)],TXT,.92,4)
    f.mid(286,270,'Join',8.1,'B')
    for i in range(2):
        x=348+54*i;f.mid(x+25,256,['143903','144552'][i],8,'MB',NAVY)
        y=262+i*19
        f.end(340,y+11,'L0'+str(i+1),8.35,'MB',COBALT)
        for j in range(2):
            x=348+54*j
            f.rect(x,y,51,16.5,COBALT_L if i==j else LIGHT)
            if i==j:f.mark(x+25.5,y+8.25,'o',COBALT,3.2)
            else:f.line(x+22,y+8.25,x+29,y+8.25,MUT,1)
    f.mid(401,311,'Two comparable quantities',7.9,'R',COBALT)
    f.done()


def routes(dest,d):
    rows=d['samples']
    f=Figure(dest,452,'Disjoint retrieval routes and reference targets recovered by two Crossref output policies')
    f.label(1,1,'A','Retrieval route for each reference pair')
    f.label(297,1,'B','Crossref targets retained')
    opt=[('both',NAVY,'Both'),('med',AQUA,'MED only'),('crossref',COBALT,'Crossref only'),('neither',HONEY,'Neither')]
    for (k,c,s),x in zip(opt,[5,53,120,199]):
        f.rect(x,24,10,7,c,'#BE5B32' if k=='neither'else None,.45)
        if k=='neither':
            for j in range(2):f.line(x+1+j*4,30,x+4+j*4,25,'#BE5B32',.5)
        f.text(x+14,30.8,s,8.1,'R',TXT)
    f.mark(301,27.5,'o',WHITE,3.2,PURPLE,1.15);f.text(308,30.4,'One per code',8,'R',TXT)
    f.mark(376,27.5,'d',COBALT,3.2);f.text(384,30.4,'All targets',8,'R',TXT)
    f.line(1,41,467,41,RULE,.6);f.line(283,0,283,194,GRID,.7)
    f.text(5,54,'Reference set',8.25,'B',MUT)
    f.end(85,54,'n',8.25,'B',MUT)
    a,b=104,271
    for k in range(5):
        x=a+(b-a)*k/4
        f.mid(x,54,str(k*25)+'%',7.6,'R',MUT)
        f.line(x,59,x,191,GRID,.55,[1,2])
    f.mid(317,54,'One',8.25,'B',MUT);f.mid(390,54,'All',8.25,'B',MUT);f.mid(445,54,'Gain',8.25,'B',MUT)
    f.line(423,44,423,194,GRID,.6)
    for i,r in enumerate(rows):
        y=71+i*25
        if i:f.line(4,y-12.5,88,y-12.5,GRID,.42)
        f.text(5,y+2.9,r['name'],8,'B',INK,maximum=68);f.end(87,y+2.9,r['pairs'],8.3,'R',TXT)
        x=a
        for k,c,_ in opt:
            count=r[k]
            if not count:continue
            w=(b-a)*count/r['pairs']
            f.rect(x,y-7.4,w,14.8,c)
            if k=='neither':
                for j in range(7,int(w)-4,5) if w>28 else []:
                    f.line(x+j-4,y+7.1,x+j+4,y-7.1,'#E7A887',.55)
                bg=min(20,w-2)
                f.rect(x+(w-bg)/2,y-7.4,bg,14.8,HONEY)
            if w < 9:
                assert k=='med' and i==len(rows)-1
                centre=x+w/2
                f.line(centre,y+5,centre,y+16,MUT,.65)
                f.line(centre-6,y+16,centre,y+16,MUT,.65)
                f.end(centre-9,y+18.5,f'MED only  {count}',7.6,'B',MUT)
            else:
                f.mid(x+w/2,y+2.9,count,8.4,'B',WHITE if k in ['both','crossref']else INK)
            x+=w
        f.arrow([(344,y),(362,y)],MUT,.78,3.4)
        f.mark(338,y,'o',WHITE,3.3,PURPLE,1.1);f.mark(369,y,'d',COBALT,3.3)
        f.end(329,y+3.1,r['one'],9.1,'B',PURPLE)
        f.text(379,y+3.1,r['all'],9.1,'B',COBALT)
        f.mid(445,y+3.1,('+' if r['gains']else '')+str(r['gains']),9.3,'B',OCHRE if r['gains']else MUT)
    f.line(1,194,467,194,RULE,.62)
    f.label(1,201,'C','Effect of reversing update order on papers with multiple targets')
    f.text(5,227,'Reference set',8.2,'B',MUT)
    f.mid(107,227,'Target changed',8.1,'B',MUT)
    f.mid(193,227,'Links lost',8.2,'B',OCHRE)
    f.mid(250,227,'0',7.8,'B',MUT)
    f.mid(310,227,'Links gained',8.2,'B',COBALT)
    f.mid(420,227,'Total recovered',8.1,'B',MUT)
    f.line(250,232,250,286,RULE,.8)
    for j,(name,row)in enumerate([('calendar_discovery',rows[0]),('publisher',rows[1]),('prompts',rows[4])]):
        y=242+18*j
        q=d['order'][name];z=q['transitions'];a=z['loss'];b=z['gain']
        assert q['reversed']==q['as_received']+b-a and q['as_received']==row['one']
        f.text(5,y+3,row['name'],8.2,'B',INK)
        f.mid(107,y+3,f"{q['changed']} / {q['multiple']}",8.65,'B',TXT)
        for n,t,sgn in [(a,OCHRE,-1),(b,COBALT,1)]:
            w=n*5.5
            f.rect(250-(w if sgn<0 else 0),y-5,w,10,t)
            f.mid(250+sgn*(w+10),y+3.1,n,8.5,'B',t)
        f.end(406,y+3,q['as_received'],8.65,'B',PURPLE)
        f.arrow([(411,y),(427,y)],MUT,.78,3.4)
        f.text(433,y+3,q['reversed'],8.65,'B',NAVY)
    f.line(1,290,467,290,RULE,.55)
    vis=d['visibility']['full'];N=vis['marked']
    f.label(1,298,'D','Notice counts for papers with multiple displayed corrections')
    f.end(466,307,f'n = {N}',8.5,'B',MUT)
    f.text(5,329,'Index',8.15,'B',MUT)
    cols=[106,143,180,217]
    f.mid(161.5,320,'Distinct notice DOIs per paper',7.85,'R',MUT)
    for x,s in zip(cols,['0','1','2','3+']):f.mid(x,331,s,8.25,'B',MUT)
    f.text(254,326,'At least two notice DOIs',8.15,'B',MUT)
    f.end(464,326,'Papers, n (%)',8.15,'B',MUT)
    f.line(244,316,244,393,GRID,.6)
    for j,(s,kind,shade) in enumerate([('Crossref','crossref',COBALT),('MED','med',BLUE),('Union','union',NAVY)]):
        q=vis['routes'][kind]
        y=344+18*j
        f.text(5,y+3,s,8.4,'B',INK)
        for x,n in zip(cols,q['among_marked']):
            bg=LIGHT if n<10 else BLUE_L if n<60 else NAVY
            f.rect(x-17.5,y-7.8,35,15.6,bg)
            f.mid(x,y+3,n,8.6,'B',WHITE if bg==NAVY else TXT)
        n=q['marked_two_plus'];pct=n/N*100
        f.rect(254,y-4.3,136,8.6,LIGHT)
        f.rect(254,y-4.3,136*n/N,8.6,shade)
        f.line(390,y-6,390,y+6,RULE,.6)
        f.end(464,y+3,f'{n}  ({pct:.1f}%)',8.4,'B',shade)
    f.line(1,393,467,393,RULE,.6)
    summary={r['category']:r for r in d['added_summary'] if r['order']=='received'}
    added=summary['added']['pairs'];hits=summary['added_specified']['pairs']
    assert added==summary['all']['pairs']-summary['first']['pairs']
    assert hits==vis['routes']['crossref']['exact']-vis['single_exact']
    f.label(1,400,'E',f'Keeping all Crossref targets on {vis["papers"]:,} papers')
    f.end(465,409,f'{added} additional pairs',8.35,'B',MUT)
    f.line(210,417,210,449,GRID,.65)
    for j,(key,lab) in enumerate([('pairs','Pairs to inspect'),('specified','Specified pairs found')]):
        y=423+j*18
        f.text(5,y+3,lab,8.25,'B',TXT)
        f.end(137,y+3,f'{summary["first"][key]:,}',8.8,'B',PURPLE)
        f.arrow([(145,y),(162,y)],MUT,.7,3.5)
        f.text(170,y+3,f'{summary["all"][key]:,}',8.8,'B',COBALT)
    x=222
    for name,cat,colour in [('specified','added_specified',NAVY),('unlisted','added_unlisted',COBALT)]:
        value=summary[cat]['pairs'];w=244*value/added
        f.rect(x,422,w,19.8,colour,WHITE,.6)
        f.mid(x+w/2,435,f'{value} {name}',8.65,'B',WHITE)
        x+=w
    f.done()


def extension(dest,d):
    f=Figure(dest,291,'Matching paths and DOI targets of unpaired notice titles')
    f.label(1,1,'A','Notice titles in five communication journals')
    f.end(465,10.3,'Band width counts titles',7.95,'R',MUT)
    s={a['journal']:a for a in d['journals']if a['group']=='extension'}
    rows=[('IJPOR',s['International Journal of Public Opinion Research']),('CCC',s['Communication, Culture and Critique']),('HCR',s['Human Communication Research']),('JMCQ',s['Journalism & Mass Communication Quarterly']),('JP',s['Journalism Practice'])]
    f.text(4,29,'Journal',8.2,'B',MUT)
    f.end(76,29,'n',8.2,'B',MUT)
    f.mid(202,29,'Exact title rule',8.2,'B',MUT)
    f.text(350,29,'Route membership',8.2,'B',MUT)
    unit=3.05;start=38
    y1=[start,start+26*unit+27]
    y2=[start,start+23*unit+9,start+26*unit+18,start+34*unit+27]
    dests=y1.copy();current=start
    for (name,r)in rows:
        num=r['prefixed'];height=num*unit
        mid=current+height/2
        f.text(4,mid+2.9,name,8.75,'B',NAVY)
        f.end(77,mid+2.9,num,8.75,'B',INK)
        f.rect(82,current,5.5,height,NAVY)
        for j,count in enumerate([r['leads'],num-r['leads']]):
            if count:
                f.ribbon(87.5,current,169,dests[j],unit*count,['#ABC5F7','#F4B591'][j])
                dests[j]+=unit*count;current+=unit*count
        current+=6.75
    both=sum(r['both']for name,r in rows)
    only=sum(r['leads']-r['both']for name,r in rows)
    typed=sum(r['typed']-r['both']for name,r in rows);residual=len(d['residual'])
    assert [only,both,typed,residual]==[23,3,8,8]
    offsets=y1.copy()
    labels=['Title only','Both routes','Crossref only','Neither route']
    # The remaining two blocks share the same "no title match" stratum.
    for j,n in enumerate([only,both,residual,typed]):
        a=0 if j<2 else 1
        h=n*unit
        col=[CORNFLOWER,'#BEADDD',AMBER,'#9ACBD2'][j];dark=[COBALT,PURPLE,OCHRE,BLUE][j]
        f.ribbon(234,offsets[a],332,y2[j],h,col)
        offsets[a]+=h
        f.rect(332,y2[j],6,h,dark)
        y=y2[j]+h/2
        f.text(350,y+2.7,labels[[0,1,3,2][j]],8.9,'B',dark)
        f.end(462,y+2.9,n,9.65,'B',dark)
    for a,(q,n,c)in enumerate([('Matched',26,COBALT),('Unpaired',16,OCHRE)]):
        h=n*unit;mid=y1[a]+h/2
        f.rect(169,y1[a],4,h,c)
        f.rect(230,y1[a],4,h,c)
        f.mid(201.5,mid-2.5,q,8.15,'R',TXT)
        f.mid(201.5,mid+10,str(n),10.4,'B',c)
    f.line(1,201,467,201,GRID,.6)
    f.label(1,209,'B','Eight notices outside both routes')
    for x,lbl,style,colour in [(230,'Paper','o',NAVY),(291,'Earlier notice','d',PURPLE),(374,'Unresolved','?',OCHRE)]:
        if style=='?':f.mid(x,218,'?',9.3,'B',colour)
        else:f.mark(x,215,style,colour,2.9)
        f.text(x+7,218,lbl,8,'R',TXT)
    for i,r in enumerate(d['residual']):
        x=29+i*58.5;k=len(r['targets'])
        if i:f.line(x-29,230,x-29,286,GRID,.5)
        f.mid(x,238,r['case'],8.2,'MB',TXT)
        f.mark(x,249,'s',OCHRE,3.4)
        if not k:
            f.line(x,254,x,264,'#B6532B',.9,[1,1.5]);f.mid(x,274,'?',10.4,'B',OCHRE)
            f.mid(x,287,'Open',7.5,'R',MUT)
        else:
            for j,a in enumerate(r['targets']):
                t=x+(j-(k-1)/2)*9.65
                f.line(x,253,t,268,RULE,.9)
                typ='d' if a.endswith('hqz021')else 'o'
                f.mark(t,270,typ,NAVY if typ=='o'else PURPLE,3.25)
            f.mid(x,287,str(k)+(' link' if k==1 else ' links'),7.7,'R',TXT)
    f.done()

def mismatch(dest,d):
    f=Figure(dest,534,'Publisher type conflicts across XML, DOI metadata and HTML')
    docs=d['documents']
    signals=[r for r in docs if r['comparison']=='TP']
    assert [r['id']for r in signals]==['F005','F006','F007']
    f.label(1,1,'A','What each representation calls a correction')
    f.end(466,10,'Communication   /   50 documents',8.2,'B',MUT)
    labels=['XML pair','Crossref pair','Title proposal','Page genre']
    samples=[]
    for r in docs:
        key=tuple(bool(r[k])for k in ['typed_targets','crossref','title_leads'])+(r['html_type'] in ['erratum','correction','corrigendum'],)
        samples.append(key)
    counts=[samples.count((1,1,1,1)),samples.count((1,1,0,0)),samples.count((0,0,1,1)),samples.count((0,0,0,0))]
    assert counts==[46,2,1,1]
    # A column stands for a stratified signature. Its horizontal width is constant, not proportional.
    f.rect(1,24,466,18,LIGHT)
    axes=[148,237,326,415]
    f.text(5,36,'Indicator',8.3,'B',TXT)
    for j,(key,n,s) in enumerate(zip([(1,1,1,1),(1,1,0,0),(0,0,1,1),(0,0,0,0)],counts,['Concordant','Typed only','Displayed only','Research'])):
        x=axes[j]
        f.mid(x,36,s+'  ('+str(n)+')',8.1,'B',TXT)
        if j in (1,2):f.rect(x-38,43,76,67,'#FCF1EC')
        if sum(key)>1:
            active=[a for a in range(4) if key[a]]
            f.line(x,51+active[0]*17,x,51+active[-1]*17,COBALT if j==0 else OCHRE,1.75)
        for i,hit in enumerate(key):
            y=51+i*17
            shade=COBALT if j==0 else OCHRE
            if hit:f.dot(x,y,4,shade,WHITE,.45)
            else:f.dot(x,y,3.2,WHITE,'#92a7b8',.8)
    for i,s in enumerate(labels):
        y=51+i*17;f.text(5,y+2.8,s,8.4,'R',INK)
        if i!=3:f.line(2,y+8.5,100,y+8.5,GRID,.45)
    f.line(1,111,467,111,RULE,.65)
    f.dot(6,122,3.1,COBALT);f.text(13,125,'Present',7.85,'R',TXT)
    f.dot(66,122,3.1,OCHRE);f.text(73,125,'Present in a discordant case',7.85,'R',TXT)
    f.dot(205,122,3,WHITE,'#92a7b8',.8);f.text(212,125,'Absent',7.85,'R',TXT)
    f.label(1,137,'B','Three documents behind the disagreement')
    for x,title in [(5,'DOI ending'),(102,'Document type'),(189,'Relation in XML'),(302,'Targets'),(360,'Publisher heading')]:
        f.text(x,165,title,8.2,'B',MUT)
    f.line(2,170,466,170,RULE,.7)
    for i,r in enumerate(signals):
        y=182+19*i
        if i==2:f.rect(1,y-11,466,19,BLUE_L)
        f.text(5,y,r['id'],7.8,'MB',MUT)
        f.text(32,y,r['doi'].split('.')[-1],8.6,'MB',NAVY)
        f.text(102,y,r['xml_type'],8.35,'R',INK)
        label=', '.join(sorted(set(r['relations'].split(' | '))))
        f.text(189,y,label,8.35,'R',INK)
        links=r['typed_targets'].split('|') if r['typed_targets'] else [r['title_leads']]
        for j in range(len(links)):
            f.mark(317+9*(j-(len(links)-1)/2),y-2.8,'o',NAVY if r['typed_targets']else WHITE,3.1,NAVY,.9)
        f.arrow([(334,y-2.5),(351,y-2.5)],MUT,.8,3.3)
        f.text(360,y,r['html_type'].capitalize(),8.4,'B',OCHRE if i<2 else COBALT)
        f.line(1,y+7.5,467,y+7.5,GRID,.47)
    f.label(1,239,'C','Two paths from a notice to the same article')
    f.arrow([(278,245),(294,245)],PURPLE,.9,3.4,[2.4,1.8]);f.text(299,247.6,'Page button',7.9,'R',TXT)
    f.arrow([(370,245),(386,245)],NAVY,.95,3.4);f.text(391,247.6,'XML relation',7.9,'R',TXT)
    groups=d["rep_docs"]+d["dia_docs"]
    links=[r for r in groups if r['via_notice']]
    assert len(links)==3
    for x,label in [(5,'Journal'),(144,'Later notice'),(280,'Earlier notice'),(420,'Research article')]:
        if x==5:f.text(x,267,label,8.15,'B',MUT)
        else:f.mid(x,267,label,8.15,'B',MUT)
    for i,r in enumerate(links):
        y=283+i*35
        mid,a=r['via_notice'].split(' -> ')
        assert mid==r['html_button'] and a==r['typed_targets'] and a in r['page_resolvers'].split('|')
        pre=next(q for q in groups if q['doi']==mid)
        assert pre['typed_targets']==a
        if i:f.line(1,y-11.5,467,y-11.5,GRID,.45)
        f.text(5,y+3,r['journal'].capitalize(),8.65,'B',NAVY)
        f.text(5,y+14,r['id']+' / '+pre['id'],7.8,'MB',MUT)
        f.arrow([(184,y),(239,y)],PURPLE,.95,3.8,[3,1.8])
        f.arrow([(320,y),(379,y)],NAVY,.95,3.8)
        f.arrow([(144,y+8),(144,y+18),(420,y+18),(420,y+8)],NAVY,.95,3.8)
        for x,doi,fill,col in [(144,r['doi'],LILAC,PURPLE),(280,mid,BLUE_L,NAVY),(420,a,COBALT_L,COBALT)]:
            f.rect(x-40,y-8,80,16,fill,col,.45,2)
            f.mid(x,y+2.8,'.'.join(doi.split('.')[-2:]),8.65,'MB',col)
    f.line(1,378,467,378,RULE,.65)
    f.label(1,386,'D','Which paper does each source identify?')
    f.dot(286,392,3.4,OCHRE);f.text(293,394.8,'Link attribute',7.85,'R',TXT)
    f.mark(369,392,'d',COBALT,3.6);f.text(377,394.8,'Embedded DOI',7.85,'R',TXT)
    f.text(5,413,'Notice',8.2,'B',MUT)
    f.text(5,426,'Candidate subject',8.2,'B',MUT)
    f.text(5,438,'DOI ending',8.2,'B',MUT)
    rows=['XML link attribute','Index retrieval from paper','PDF link destination','PDF printed identifier','Original-article button','Embedded XML identifier','Title after normalization']
    for i,heading in enumerate(rows):
        y=450+i*12
        if i%2==0:f.rect(1,y-6,466,12,LIGHT)
        f.text(5,y+2.9,heading,8.1,'R',TXT)
    f.line(128,403,128,529,GRID,.7);f.line(298,403,298,529,GRID,.7)
    for j,x in enumerate(d['forks']):
        assert x['id']==['D057','M040'][j]
        cx=213+169.5*j
        f.rect(cx-82,402,164,14,BLUE_L)
        f.mid(cx,412,x['id']+'   /   '+x['doi'].split('/')[-1],8.25,'MB',NAVY)
        for k,(lbl,doi) in enumerate(zip([('Exercise','Adolescence'),('Riboflavin','Dialysis')][j],[x['link'],x['embedded']])):
            a=cx-40.5+81*k
            f.mid(a,426,lbl,8.15,'B',TXT)
            f.mid(a,438,doi.split('.')[-1],8.2,'MB',OCHRE if k==0 else COBALT)
        assert x['link_routes']=='Crossref+MED' and x['object_routes']=='no_candidate' and x['object_title']=='equal'
        src=[x['link'],x['link'],x['annotation'],x['printed'],x['button'],x['embedded'],x['embedded']]
        for k in [0,1]:
            a=cx-40.5+81*k
            key=[x['link'],x['embedded']][k]
            col=[OCHRE,COBALT][k]
            yy=[450+12*i for i,v in enumerate(src) if v==key]
            f.line(a,min(yy),a,max(yy),col,1.25)
            for i,v in enumerate(src):
                y=450+12*i
                if key==v:f.mark(a,y,'o' if k==0 else 'd',col,3.6 if k==0 else 4.1,WHITE,.48)
                else:f.line(a-2,y,a+2,y,'#a1b2be',.62)
    f.line(1,529,467,529,RULE,.5)
    f.done()


def directions(dest,d):
    f=Figure(dest,514,'Directional links, page geometry and split identifiers')
    data=d['pages']
    f.label(1,1,'A','Evidence on the article and notice pages')
    f.end(466,10,'One column = one DOI pair',8,'R',MUT)
    options={'direct':('o',COBALT,'Direct link',COBALT_L),'indexed':('d',BLUE,'Indexed link',BLUE_L),'mention':('t',PURPLE,'Mention',LILAC),'indirect':('s',OCHRE,'Indirect',HONEY),'not_seen':('x',MUT,'Not seen',LIGHT),'unknown':('?',TXT,'Unknown',LIGHT)}
    def symbol(x,y,k,r=3.6):
        m,c,s,bg=options[k]
        if m=='?':f.mid(x,y+3.3,'?',10.1,'B',TXT)
        else:f.mark(x,y,m,c,r)
    for j,(group,caption)in enumerate([('both','Links in both Crossref directions'),('neither','No Crossref link in either direction')]):
        cases=[r for r in data if r['cr']==group]
        y=26+62*j;f.text(5,y,caption,8.6,'B',NAVY)
        n=sum('direct'in [r['article'],r['notice']]for r in cases)
        f.end(465,y,f'{n} / 13 with a direct link',8.15,'R',COBALT)
        f.end(89,y+22,'Article to notice',7.95,'R',TXT)
        f.end(89,y+39,'Notice to article',7.95,'R',TXT)
        for i,row in enumerate(cases):
            x=107+28.68*i
            f.mid(x,y+10.8,row['id'],7.65,'MB',TXT)
            for v,k in enumerate(['article','notice']):
                a=y+19.3+v*17
                f.rect(x-13.5,a-7.6,27,15.2,options[row[k]][3])
                symbol(x,a,row[k])
    f.line(1,143,467,143,RULE,.62)
    f.label(1,151,'B','Number of observations by direction')
    f.text(5,198,'Article to notice',8.05,'R',TXT)
    f.text(5,217,'Notice to article',8.05,'R',TXT)
    for i,(key,(m,c,label,bg))in enumerate(options.items()):
        x=120+i*62
        symbol(x,171.5,key,3.2)
        f.mid(x,185,label,7.8,'B',c)
        for j,direction in enumerate(['article','notice']):
            y=195+j*19;n=sum(b[direction]==key for b in data)
            f.rect(x-22,y-3,30,5.5,LIGHT)
            if n:f.rect(x-22,y-3,30*n/14,5.5,c)
            f.end(x+22,y+3,n,8.35,'B',TXT)
    f.line(1,224,467,224,RULE,.6)
    f.label(1,232,'C','Screening a PDF by the position of the printed DOI')
    r=d['pdf_example']
    f.end(465,241,'M040    /    p. 1',8.35,'MB',MUT)
    f.text(5,260,'Printed word',8.15,'B',BLUE)
    f.text(5,275,'Link annotation',8.15,'B',OCHRE)
    f.text(88,260,r['printed'],8.8,'MB',BLUE)
    f.text(88,275,r['destinations'],8.8,'MB',OCHRE)
    x0,y0,x1,y1=r['word_box'];x,y,z,h=r['overlays'][0]['box']
    assert x0<x<float(r['centre_x'])<x1<=z and y<y0<float(r['centre_y'])<h<=y1
    k=197/(z-x0);b=256
    f.rect(260+k*(x-x0),b,k*(z-x),k*(h-y),HONEY,OCHRE,1.05,dash=[3,1.7])
    f.rect(260,b+k*(y0-y),k*(x1-x0),k*(y1-y0),None,BLUE,1.05)
    a=260+k*(x1-x0)/2;v=b+k*((y0+y1)/2-y)
    f.line(a,249,a,278,NAVY,.72,[1.6,1.7]);f.mark(a,v,'o',NAVY,3.4,WHITE,.65)
    f.mid(358,288,'Centre at ('+f"{float(r['centre_x']):.2f}, {float(r['centre_y']):.2f}"+') pt',7.8,'R',MUT)
    f.line(1,297,467,297,RULE,.6)
    f.label(1,305,'D','How the screening rule changes the result')
    f.end(465,314,'Page 1 only',8.1,'R',MUT)
    for x,label in [(5,'PDF set'),(83,'Printed string')]:f.text(x,333,label,8.05,'B',MUT)
    for x,label in [(180,'Included'),(230,'No link'),(276,'Equal'),(322,'Different'),(436,'Assessed')]:f.mid(x,333,label,8,'B',MUT)
    for i,r in enumerate(d['screen']):
        y=347+i*14.5+int(i>=3)*5
        assert not r['multiple'] and r['same']+r['different']==r['assessed']
        if i==0:f.rect(1,y-7.5,466,44,LIGHT)
        if i in (0,3):
            f.text(5,y+3,'Initial' if i==0 else 'Follow-up',8.5,'B',INK)
            f.text(5,y+18,str(r['set_size'])+' files',8.0,'R',MUT)
        f.text(83,y+3,['All tokens','Format only','With joins'][i%3],8.25,'R',TXT)
        for x,k in [(180,'included'),(230,'no_link'),(276,'same'),(322,'different'),(436,'assessed')]:
            f.mid(x,y+3,r[k],8.5,'B'if k in ('different','assessed')else 'R',OCHRE if k=='different'and r[k] else COBALT if k=='same' else TXT)
        for k in range(5):
            f.mark(351+k*10.3,y,'s',OCHRE if k<r['different'] else WHITE,2.65,OCHRE if k<r['different']else '#90a4b4',.6)
    f.line(1,435,467,435,RULE,.7)
    f.label(1,443,'E','When an identifier wraps onto the next line')
    f.end(465,452,'R006    /    p. 1',8.35,'MB',MUT)
    r=next(r for r in d['example_hits'] if r['file']=='R006.pdf')
    assert r['first_actions']==r['second_actions']==r['document_doi']!=r['printed']
    f.text(5,469,'Printed segments',8,'B',MUT)
    for x,l in [(169,'Reassembled DOI'),(337,'Both actions point to')]:
        f.text(x,469,l,8,'B',MUT)
    f.rect(4,475,135,31,LIGHT)
    f.line(8,483,59,483,'#a4b6c6',.65)
    f.line(67,498,134,498,'#a4b6c6',.65)
    f.end(134,486,r['first_print'],8.1,'MB',BLUE)
    f.text(8,501,r['second_print'],8.1,'MB',BLUE)
    f.arrow([(143,490),(163,490)],NAVY,.9,3.7)
    f.text(169,487,r['printed'],8.5,'MB',BLUE)
    f.text(169,501,'Original paper',8.0,'R',TXT)
    f.line(321,474,321,506,GRID,.7)
    f.text(337,487,r['document_doi'],8.5,'MB',OCHRE)
    f.text(337,501,'Correction notice itself',8,'R',TXT)
    f.line(1,512,467,512,RULE,.65)
    f.done()


def location(dest,d):
    """First-choice comparisons, reused labels, and blinded inputs within the query."""
    f=Figure(dest,411,'Passage and section retrieval using article titles')
    people=d['passage_retrieval']
    sections=d['section_retrieval']
    rows=d['outlet_scores']
    f.label(1,1,'A','First choices matching the published assignment')
    for x,c,s,lab in [(258,MUT,'+','Uniform'),(319,PURPLE,'s','Overlap'),(386,COBALT,'d','BM25')]:
        f.mark(x,7,s,WHITE if s=='s'else c,3,c,.97);f.text(x+7,10,lab,8,'R',TXT)
    f.text(5,30,'Outlet',8.3,'B',MUT)
    f.end(109,30,'Queries',8.3,'B',MUT)
    x0,L=128,245
    for i in range(5):
        x=x0+L*i/4
        f.mid(x,30,str(i*25)+'%',8.1,'R',MUT)
        f.line(x,36,x,167,GRID,.59,[]if i in (0,4)else [2,2])
    f.end(462,30,'BM25, n (%)',8.3,'B',MUT)
    f.line(1,35,467,35)
    for i,row in enumerate(rows):
        y=43+16*i
        name={'Wired.com':'Wired','Iflscience':'IFLScience','Health Day':'HealthDay'}.get(row['group'],row['group'])
        n=row['queries'];f.text(5,y+2.8,name,8.45,'R',INK)
        f.end(109,y+2.8,n,8.5,'B',TXT)
        x,y0,z=[x0+L*row[k]/n for k in ('uniform_hits','overlap_assigned','bm25_assigned')]
        # A small vertical dodge preserves the horizontal scale at tied positions.
        a,b,c=y,y,y
        if abs(x-y0)<8 and abs(y0-z)<8:a,b,c=y-4.5,y,y+4.5
        elif abs(x-y0)<8:a,b=y-3.5,y+3.5
        elif abs(y0-z)<8:b,c=y-3.5,y+3.5
        elif abs(x-z)<8:a,c=y-3.5,y+3.5
        if i < 7:f.line(2,y+8,110,y+8,GRID,.36)
        f.line(x,a,y0,b,RULE,.92)
        f.line(y0,b,z,c,COBALT,1.05)
        if a==b==c:
            f.mark(x,a,'+',MUT,2.8)
            f.mark(y0,b,'s',WHITE,2.85,PURPLE,1.06)
            f.mark(z,c,'d',COBALT,3.15)
        else:
            close=(a!=y and b==y)
            k=1.82 if close else 2.45
            f.mark(x,a,'+',MUT,k)
            f.mark(y0,b,'s',WHITE,k,PURPLE,.95)
            f.mark(z,c,'d',COBALT,k)
        m=row['bm25_assigned']
        f.end(462,y+2.8,f'{m} ({100*m/n:.1f})',8.55,'B',COBALT)
    f.line(1,167,467,167)
    f.label(1,176,'B','Paired first choices')
    f.label(209,176,'C','Where both rules miss the assignment')
    f.end(464,185.8,'F073',8.3,'MB',MUT)
    f.line(199,176,199,304,RULE)
    f.text(5,206,'Overlap',8,'B',MUT)
    f.mid(123,199,'BM25',8.3,'B',MUT)
    f.line(64,203,193,203)
    cats=['assigned','other','withheld']
    for i,t in enumerate(['Match','Other','Held']):
        f.mid(85+i*43,214,t,8.2,'B',TXT)
        f.text(5,231+i*20,t,8.2,'B',TXT)
    for i,k in enumerate(cats):
        for j,l in enumerate(cats):
            v=people['transitions'].get(k+' to '+l,0)
            x,y=64+43*j,218+20*i
            fill=LIGHT if not v else NAVY if i==j and v>15 else BLUE_L if i==j else COBALT_L if j==0 else HONEY
            f.rect(x,y,41.5,18.5,fill)
            f.mid(x+20.75,y+12.9,str(v),9.9,'B',WHITE if fill==NAVY else INK)
    f.line(4,281,193,281)
    f.text(5,294,'Of 101 withheld by term overlap,',8.05,'R',TXT)
    f.text(5,304,'BM25 selected 46 matches and 46 others.',8.05,'R',TXT)
    f.text(211,213,'ID',8,'B',MUT)
    f.end(264,213,'Tokens',7.9,'B',MUT)
    focus=d['focus'];source=next(r for r in focus if r['coded'])
    terms=['the','auris','candida','from','hospital']
    assert set(terms)==set(t for r in focus for t in r['terms'].split('|'))
    for i,(w,x)in enumerate(zip(terms,[278,299,327,354,383])):
        f.mid(x,213,w,7.95,'R',MUT)
    f.mid(439,213,'BM25',8,'B',MUT)
    f.line(209,216,466,216)
    vmax=max(float(t['bm25'])for t in focus)
    for i,r in enumerate(focus):
        y=228+20*i
        col=COBALT if r['coded'] else OCHRE if r['bm25_position']=='1' else MUT
        if r['coded']:f.rect(209,y-9.1,258,18.5,COBALT_L)
        f.text(211,y+3,r['passage_id'],8.45,'MB',col)
        f.end(264,y+3,r['tokens'],8.15,'R',TXT)
        for t,x in zip(terms,[278,299,327,354,383]):
            hit=t in r['terms'].split('|')
            f.dot(x,y,2.85,BLUE if hit else WHITE,BLUE if hit else RULE,.7)
        f.rect(405,y-3,22*float(r['bm25'])/vmax,6,col)
        f.end(464,y+3,f"{float(r['bm25']):.3f}",8.35,'B',col)
    f.line(209,281,466,281)
    f.text(211,294,'P002',8.2,'MB',COBALT)
    f.text(235,294,'Published assignment',8.1,'R',TXT)
    f.text(350,294,'P003',8.2,'MB',OCHRE)
    f.text(374,294,'First on both rules',8.1,'R',TXT)
    f.text(211,304,'Filled circles indicate a shared title term.',8.05,'R',TXT)
    f.line(1,312,467,312)
    f.label(1,320,'D','BM25 first-choice agreement within individual documents')
    f.end(466,329,'Mean by document',8.0,'R',MUT)
    for j,(sample,name,check)in enumerate([('Stories','news stories',90),('Digests','climate digests',145),('Primers','Primers',44)]):
        units=[r for r in d['within_document'] if r['sample']==sample]
        vals=sorted([r['matched']/r['queries'] for r in units],reverse=True)
        assert len(vals)==check and all(0<=v<=1 for v in vals)
        x=30+150*j;w=132;baseline=392;height=39
        f.text(x,345,f'{len(vals)} {name}',8.35,'B',INK)
        f.end(x+w,345,f'{100*sum(vals)/len(vals):.1f}%',8.6,'B',COBALT)
        for t,s in [(1,'100%'),(.5,'50%'),(0,'0%')]:
            y=baseline-height*t
            f.line(x,y,x+w,y,GRID,.6,[2,1.7]if t==.5 else None)
            if not j:f.end(x-6,y+2.6,s,7.65,'R',MUT)
        step=w/len(vals)
        stairs=[]
        for i,v in enumerate(vals):
            y=baseline-height*v
            stairs.extend([(x+i*step,y),(x+(i+1)*step,y)])
        f.path([(x,baseline)]+stairs+[(x+w,baseline)],None,0,COBALT_L,close=True)
        f.line(x,baseline-height/2,x+w,baseline-height/2,'#B6C8E3',.44,[2,2])
        f.path(stairs,COBALT,1.18)
        f.line(x,baseline+3.4,x+w,baseline+3.4,RULE,.5)
        f.text(x,407,'All queries matched',7.8,'R',MUT)
        f.end(x+w,407,f'{sum(v==1 for v in vals)} / {len(vals)}',8.2,'B',INK)
    f.done()


if __name__=='__main__':
    d=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True);fonts(sys.argv[3])
    system(out/'Figure_1.pdf')
    directions(out/'Navigation_checks.pdf',d)
    for i,fn in [(3,routes),(4,extension),(5,mismatch),(6,location)]:
        fn(out/f'Figure_{i}.pdf',d)

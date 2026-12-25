"""Recompute descriptive statistics. Optionally check all deterministic outputs offline."""
import argparse,subprocess,tempfile
from statistics import median,quantiles
from collections import Counter,defaultdict
from build import MODES,HERE,ROOT,APP
from replay import BUDGETS,SOURCES,order,run
from shared import *

def iq(v):return [round(q*1e-6,6)for q in quantiles(v,n=4,method='inclusive')]

def compute(d):
    rows=read_csv(d/'paired.csv')
    timings=read_csv(d/'rounds.csv')
    phase=read_csv(d/'phases.csv')
    assert (len(rows),len(timings),len(phase))==(560,288,6720)
    def identifier(r):return r['project'],int(r['slack']),r['solver'],int(r['rep']),int(r['position'])
    grouped=defaultdict(list)
    for f in phase:grouped[identifier(f)].append(f)
    assert len(grouped)==288
    timing={identifier(f):f for f in timings}
    assert set(timing)==set(grouped)
    printed=[]
    for ix,project in enumerate(SOURCES):
        for s in BUDGETS:
            pick=[r for r in rows if r['project']==project and int(r['slack'])==s]
            control=[r for r in pick if r['solver']=='range']
            n={'tz':39,'mime':22,'ucd':9}[project]
            assert len(control)==n
            rows0=list(order(ix,s))
            assert len(rows0)==12
            assert all(set(v)==set(MODES)for v in rows0)
            assert all(all(c==3 for c in Counter(v[j]for v in rows0).values())for j in range(4))
            assert set(Counter((a,b)for q in rows0 for a,b in zip(q,q[1:])).values())=={3}
            values={}
            for m in MODES:
                rr=[r for r in pick if r['solver']==m]
                assert len(rr)==n
                for i,(r,u) in enumerate(zip(rr,control)):
                    assert all(r[a]==u[a]for a in r if a not in ('solver','repairs','threshold','sweeps'))
                    ends=tuple(map(int,r['ends'].split('.')))
                    assert len(ends)==int(r['groups']) and digest(ends)==r['end_sha256']
                    assert int(r['step'])==i and 0<int(r['total']) and 0<int(r['max_raw'])<=16384
                phases=[(project,s,m,rep,q.index(m)+1)for rep,q in enumerate(rows0,1)]
                for lab in phases:
                    h=timing[lab]
                    sub=grouped[lab]
                    assert [r['version']for r in sub]==[r['version']for r in rr]
                    assert all(int(h[t])==sum(int(r[t]) for r in sub)for t in sub[0] if t.endswith('_ns'))
                    assert 0<int(h['solver_ns'])<=int(h['plan_ns'])<int(h['wall_ns'])
                    assert sum(int(h[t+'_ns']) for t in ('read','plan','build','write'))<=int(h['wall_ns'])
                values[m]={k:[int(timing[lab][k+'_ns']) for lab in phases]for k in ('wall','plan','solver','build')}
                other=values[m.replace('sparse','range')]
                def vs(k):
                    a=values[m][k]
                    b=other[k]
                    return dict(wins=sum(x<y for x,y in zip(a,b)),
                                ties=sum(x==y for x,y in zip(a,b)),rel=round(100*(1-median(a)/median(b)),6),
                                differences=iq([x-y for x,y in zip(a,b)]))
                printed.append(dict(project=project,slack=s,method=m,versions=n,volume=sum(int(r['volume'])for r in rr),
                        passes=sum(int(r['sweeps'])for r in rr),calls=sum(int(r['calls']) for r in rr),
                        **{k:iq(v)for k,v in values[m].items()},vs_wall=vs('wall'),vs_solver=vs('solver')))
    return printed

def verify(d):
    rows=compute(d)
    expected=(json.dumps(rows,indent=2,sort_keys=True)+'\n').encode()
    assert (d/'summary.json').read_bytes()==expected
    print('Checked 560 version outputs, matched all 288 measured sequences and 6,720 measured builds to round totals.')
    for r in rows:
        print(r['project'],r['slack'],r['method'],'solver and elapsed ms',r['solver'][1],r['wall'][1],
           'wins vs matched Range',r['vs_wall']['wins'])

def identical(new,orig,strict=False):
    r=read_csv(new/'paired.csv')
    rr=read_csv(orig/'paired.csv')
    assert len(r)==len(rr)==560
    if (new/'paired.csv').read_bytes()==(orig/'paired.csv').read_bytes():
        print('paired.csv is byte-identical.')
        return
    if strict:raise AssertionError('Different compressed output or planning decisions')
    for x,y in zip(r,rr):
        assert x.keys()==y.keys()
        assert all(x[k]==y[k] for k in x if k not in ('emitted','index_bytes','stored','output_sha256','index_sha256'))
    print('All plans and decoded inputs match. Native compressed bytes or indexes differ from the reference archive.')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Need assertions')
    p=argparse.ArgumentParser()
    p.add_argument('--full',action='store_true')
    p.add_argument('--strict',action='store_true')
    p.add_argument('--summarize',type=Path)
    a=p.parse_args()
    d=HERE/'results'
    if a.summarize:
        d=a.summarize
        with (d/'summary.json').open('x')as f:json.dump(compute(d),f,indent=2,sort_keys=True);f.write('\n')
    verify(d)
    if a.full:
        with tempfile.TemporaryDirectory(prefix='pairs ')as tmp:
            out=Path(tmp)/'computed'
            run(out,False,a.strict)
            identical(out,d,a.strict)


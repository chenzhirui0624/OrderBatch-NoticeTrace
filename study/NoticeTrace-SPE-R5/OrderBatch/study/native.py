"""Physical replay of released inputs using Git and gzip. No network."""
import argparse, gc, platform, random, shutil, subprocess, time
from collections import OrderedDict
from adapters import fixtures_ok,open_source,standard_check
from shared import *

ORDERED=('fill','landmark','local','count','volume')
def methods(name):
    return ORDERED+('single',)+(('objects',)if name in GIT else ())


def first_fit(x,w,cache,name):
    """Earliest reachable reusable interval whose selection allows completion."""
    r=reach(name,tuple(w[k]for k in x),cap_for(name))
    n=len(r)
    d=[0]*(n+1)
    for a in range(n-1,-1,-1):d[a]=1+d[r[a]]
    candidates={}
    for a,b in occurrences(x,r,cache):
        candidates[a]=max(candidates.get(a,0),b)
    out=[]
    at=0
    left=d[0]+2
    while at<n:
        for a in range(at,min(n,r[at]+1)):
            b=candidates.get(a)
            if b and 1+int(a!=at)+d[b]<=left:
                if at!=a:out.append(a)
                out.append(b)
                at=b
                break
        else:
            at=r[at]
            out.append(at)
        left=d[0]+2-len(out)
    assert left>=0
    return tuple(out)


class Retain:
    """Payload capacity ignores metadata. A lookup reads a fixed prior state."""
    def __init__(self,budget):
        self.cache=OrderedDict()
        self.when={}
        self.budget=budget
        self.size=0
    def pop(self):
        g,b=self.cache.popitem(last=False)
        del self.when[g]
        self.size-=len(b)
    def update(self,t,manifest,pieces):
        # Cache after t is the eligible snapshot for t+1.
        while self.cache and self.when[next(iter(self.cache))]<=t-4:
            self.pop()
        for g,buf in zip(manifest,pieces):
            if g in self.cache:
                self.cache.move_to_end(g)
            else:
                if self.budget is not None:
                    if len(buf)>self.budget:continue
                    while self.size+len(buf)>self.budget:self.pop()
                self.cache[g]=buf
                self.size+=len(buf)
            self.when[g]=t


def invoke(name,method,x,obj,source,ret,t):
    """Timed portion. Return bytes and counters. No checksums inside."""
    w=obj['weight']
    cache=ret.cache
    calls=volume=output=0
    if method=='single':
        buf=source(x)
        return buf,(len(x),),1,sum(w[i]for i in x),len(buf),0,1
    if method=='objects':
        # Relaxed comparator. Deduplicate even within the current step.
        unique=tuple(dict.fromkeys(x))
        missing=tuple(k for k in unique if k not in cache)
        fresh={}
        for a in range(0,len(missing),32):
            g=missing[a:a+32]
            reply=source(g)
            p=0
            for k in g:
                fresh[k]=reply[p:p+w[k]]
                p+=w[k]
            calls+=1
            volume+=len(reply)
        pieces=[fresh[k] if k in fresh else cache[k]for k in x]
        buf=b''.join(pieces)
        ret.update(t,x,pieces)
        return buf,(),calls,volume,volume,len(set(x))-len(missing),len(unique)
    if method=='local':ends=first_fit(x,w,cache,name)
    else:ends=choose(name,method,x,w,obj['mark'],cache,cap_for(name),2)
    manifest=groups(x,ends)
    pieces=[]
    for g in manifest:
        reply=cache.get(g)
        if reply is None:
            reply=source(g)
            calls+=1
            volume+=len(reply) if name in GIT else sum(w[k]for k in g)
            output+=len(reply)
        pieces.append(reply)
    buf=b''.join(pieces)
    ret.update(t,manifest,pieces)
    return buf,ends,calls,volume,output,len(ends)-calls,len(ends)


def trace(name,obj,shots,source,expected,method,budget=None,external=False,node='node'):
    ret=Retain(budget)
    for t,(ver,x)in enumerate(shots):
        before=ret.size
        keys=len(ret.cache)
        start=time.perf_counter_ns()
        buf,ends,calls,volume,output,hits,units=invoke(name,method,x,obj,source,ret,t)
        delta=time.perf_counter_ns()-start
        # Validation and reporting separated from timing.
        assert ret.size==sum(map(len,ret.cache.values()))
        assert budget is None or ret.size<=budget
        assert not ret.when or min(ret.when.values())>=t-3
        raw=buf if name in GIT else gzip.decompress(buf)
        assert sha(raw)==expected[ver]
        w=tuple(obj['weight'][k]for k in x)
        assert len(raw)==sum(w)
        if method in ORDERED:
            r=reach(name,w,cap_for(name))
            assert ends[-1]==len(w)and len(ends)<=len(greedy(r))+2
            assert all(i<j<=r[i]for i,j in zip((0,)+ends,ends))
        info=dict(project=name,version=ver,step=t,method=method,mode='age'if budget is None else 'bytes',
                  budget=''if budget is None else budget,records=len(x),total=len(raw),calls=calls,
                  volume=volume,fresh_output=output,emitted=len(buf),reused_units=hits,units=units,
                  eligible=keys,before=before,after=ret.size,entries=len(ret.cache),
                  end_sha256=digest(ends),cuts='.'.join(map(str,ends)),identity=sha(raw),
                  output_sha256=sha(buf))
        consumer=None
        if external and method=='volume' and name not in GIT:
            original,_=source.fresh(x)
            consumer=dict(project=name,version=ver,mode=info['mode'],stream=sha(buf),
                          reference=sha(original),**standard_check(name,original,buf,node))
        yield info,consumer,delta


def check_against_structure(trace_rows,folder):
    key=lambda r:(r['project'],r['version'])
    ref={key(a):a for a in read_csv(folder/'transfer.csv')if a['primary']=='1'}
    checked=0
    for row in trace_rows:
        if row['mode']!='age'or row['method']not in ('count','volume'):continue
        c='count_'if row['method']=='count'else'own_'
        expected=ref[key(row)]
        assert int(expected['total'])==row['total']
        assert expected[c+'ends']==row['end_sha256']and expected[c+'cuts']==row['cuts']
        assert int(expected[c+'calls'])==row['calls'] and int(expected[c+'volume'])==row['volume']
        assert int(expected[c+'cache'])==row['eligible']
        checked+=1
    assert checked==2*len(ref)


def run(folder,out,structural,timed,node,consumers):
    fixtures_ok(folder)
    results=[]
    times=[]
    checks=[]
    for i,name in enumerate(PROJECTS):
        obj,shots=data(name)
        rng=random.Random(20261223+i)
        with open_source(folder,name,obj,shots)as (source,expected):
            frozen={}
            order=list(methods(name))
            # One unmeasured full-history run for each policy.
            for m in order:
                rows=list(trace(name,obj,shots,source,expected,m))
                frozen[m]=[row for row,_,_ in rows]
                results.extend(frozen[m])
                print(name,'warm',m,sum(r['volume']for r in frozen[m]),sum(r['calls']for r in frozen[m]),flush=True)
            if timed:
                for rep in range(1,8):
                    rng.shuffle(order)
                    for seq,m in enumerate(order,1):
                        gc.collect()
                        records=list(trace(name,obj,shots,source,expected,m))
                        assert [row for row,_,_ in records]==frozen[m]
                        for row,_,duration in records:
                            times.append(dict(project=name,version=row['version'],step=row['step'],method=m,
                                              repetition=rep,order=seq,ns=duration))
                    print(name,'paired round',rep,flush=True)
            budget=frozen['fill'][0]['emitted']
            for m in methods(name):
                if m=='single':continue
                for row,detail,_ in trace(name,obj,shots,source,expected,m,budget,consumers,node):
                    results.append(row)
                    if detail:checks.append(detail)
            if consumers and name not in GIT:
                for row,detail,_ in trace(name,obj,shots,source,expected,'volume',None,True,node):
                    assert row==frozen['volume'][row['step']]
                    checks.append(detail)
    assert len(results)==158*(7+6)+61*(6+5)
    check_against_structure(results,structural)
    write(out/'native.csv',results)
    if timed:
        assert len(times)==7*(158*7+61*6)
        write(out/'native_times.csv',times)
    if consumers:
        assert len(checks)==122
        write(out/'consumers.csv',checks)
    print('outputs',len(results),'timed',len(times),'external',len(checks),flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('--fixtures',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--structure',type=Path,default=APP/'results')
    parser.add_argument('--node',default='node')
    parser.add_argument('--timed',action='store_true')
    parser.add_argument('--skip-external',action='store_true')
    a=parser.parse_args()
    run(a.fixtures,a.out,a.structure,a.timed,a.node,not a.skip_external)

"""Finite checks of a worst-case family. The proof is by induction, not fitting."""
from shared import *
from orderbatch import Window
from exhaust import partitions
from functools import lru_cache
import argparse,itertools

MASS=dict(A=1,B=1,C=2,D=3)

@lru_cache(None)
def choose_seq(x,cache,mode,s):
    w=[MASS[k]for k in x]
    r=limits(w,count=2,volume=3)
    h=occurrences(x,r,cache)
    p=prepare(r,h) if mode=='count'else prepare(r,h,setup=0,weights=w)
    z=plan(p,s)
    opts=[]
    paths=partitions(r)
    cap=min(len(e)for e,_ in paths)+s
    for ends,_ in paths:
        if len(ends)>cap:continue
        gs=groups(x,ends)
        bill=[g for g in gs if g not in cache]
        cost=len(bill)if mode=='count'else sum(MASS[k]for g in bill for k in g)
        opts.append((cost,len(ends),tuple(-j for j in ends),gs))
    best=min(opts)
    assert (z.cost,groups(x,z.ends))==(best[0],best[3])
    return best[3]


def one(w,s,extra,last,cycles,mode):
    solve=lambda x,c:choose_seq(x,c,mode,s)
    guarded=Window(solve,depth=w)
    direct=Window(solve,depth=w,guard='never')
    block=['ABCD'if extra and j%2==0 else 'ABC' for j in range(1,w+1)]
    block.append(last+('D' if extra else ''))
    inputs=['AB','BC']+cycles*block
    if extra:assert all(a!=b for a,b in zip(inputs,inputs[1:]))
    volume=misses=saved=0
    for t,q in enumerate(inputs):
        a=guarded.quote(q,t)
        b=direct.quote(q,t)
        assert (a.groups,a.hit,a.observed)==(b.groups,b.hit,b.observed)
        guarded.commit(a)
        direct.commit(b)
        saved+=int(a.reused_cuts)
        volume+=sum(MASS[k]for g in b.missing for k in g)
        misses+=len(b.missing)
    if mode=='count':
        assert misses==3+extra+cycles*(last=='BC')
        assert volume==7+extra*3+cycles*3*(last=='BC')
    else:
        assert misses==3+extra+cycles*(last=='AB')
        assert volume==6+extra*3+cycles*(1+int(s==0))*(last=='AB')
    return dict(depth=w,slack=s,four=extra,last=last,cycles=cycles,policy=mode,
                lookups=len(inputs),volume=volume,misses=misses,saved=saved)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    opt=parser.parse_args()
    rows=[one(*args)for args in itertools.product(range(2,17),(0,1,2,8),(0,1),('AB','BC'),
                                                 (1,2,4,8,16,64),('count','volume'))]
    assert len(rows)==2880
    print('Constructed policy runs',len(rows),'decisions',sum(x['lookups']for x in rows))
    write(opt.out,rows)

"""Study-only helpers. The package orderbatch itself has no study dependencies."""
from pathlib import Path
import csv, gzip, hashlib, json, os, sys, zlib
from collections import defaultdict
from dataclasses import dataclass
from itertools import accumulate
APP = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(APP))
from orderbatch.core import evaluate,greedy,limits,occurrences,plan,prepare

PROJECTS = ('flask','pytest','tz','mime')
GIT = PROJECTS[:2]
POLICIES = ('fill','landmark','count','volume')
def sha(buf):
    return hashlib.sha256(buf).hexdigest()
def read_csv(f):
    with Path(f).open(encoding='utf-8-sig',newline='')as src:
        return list(csv.DictReader(src))
def write(f,rows):
    rows=list(rows)
    f=Path(f)
    f.parent.mkdir(parents=True,exist_ok=True)
    with f.open('x',encoding='utf-8',newline='')as dst:
        w=csv.DictWriter(dst,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def digest(ends):
    return sha(','.join(map(str,ends)).encode('ascii'))
def data(name):
    if name not in PROJECTS:raise ValueError(name)
    obj=json.loads(gzip.decompress((APP/'inputs'/(name+'.json.gz')).read_bytes()))
    assert obj['project']==name and (obj['format']=='git')==(name in GIT)
    rows=[r for r in read_csv(APP/'inputs/versions.csv')if r['project']==name]
    assert len(rows)==len(obj['snapshots'])>1
    w=obj['weight']
    assert len(obj['mark'])==len(w)
    snapshots=[]
    for row,s in zip(rows,obj['snapshots']):
        assert row['version']==s['version']
        x=tuple(s['tokens'])
        assert len(x)==int(row['records']) and len(set(x))==int(row['distinct'])
        assert all(0<=k<len(w) for k in x) and sum(w[k]for k in x)==int(row['volume'])
        snapshots.append((row['version'],x))
    return obj,snapshots

def cap_for(name):
    return 32 if name in GIT else 16384

def reach(name,w,cap):
    if name in GIT:
        return tuple(min(i+cap,len(w))for i in range(len(w)))
    if max(w,default=0) <= cap:
        return limits(w,volume=cap)
    # When a single record exceeds cap, isolate it and never combine it.
    return limits([min(b,cap)for b in w],volume=cap)

def overlap(hits):
    # Equal starts or a nonempty intersection suffice.
    right=-1
    for a,b in sorted(hits):
        if a<right:return 1
        right=max(right,b)
    return 0

def groups(x,ends):
    return tuple(x[i:j] for i,j in zip((0,)+ends,ends))

def assess(x,w,ends,cache):
    batches=groups(x,ends)
    fresh=[g for g in batches if g not in cache]
    cost=sum(sum(w[k]for k in g)for g in fresh)
    return len(fresh),cost

def landmark(x,r,marks,slack):
    """A bounded content-based cut rule. No cache inspection or parameter search.

    Pick a minimum fingerprint of the final record in the last half of the
    reachable *positions*, breaking ties rightwards. Require a feasible suffix
    under the remaining budget. Do not cut a tail which fits in one batch.
    """
    n=len(x)
    d=[0]*(n+1)
    for a in range(n-1,-1,-1):d[a]=1+d[r[a]]
    left=d[0]+slack
    pos=0
    ends=[]
    while pos<n:
        j=r[pos]
        if j<n:
            start=pos+(j-pos+1)//2
            best=(marks[x[j-1]],-j)
            for z in range(j-1,start-1,-1):
                if d[z]>=left:break
                key=(marks[x[z-1]],-z)
                if key<best:best=key
            j=-best[1]
        ends.append(j)
        pos=j
        left-=1
    assert left>=0
    return tuple(ends)

def choose(name,policy,x,w,marks,history,cap,slack):
    sizes=tuple(w[i]for i in x)
    r=reach(name,sizes,cap)
    if policy=='fill':return greedy(r)
    if policy=='landmark':return landmark(x,r,marks,slack)
    if policy not in ('count','volume'):raise ValueError(policy)
    hits=occurrences(x,r,history)
    p=prepare(r,hits)if policy=='count'else prepare(r,hits,setup=0,weights=sizes)
    return plan(p,slack).ends


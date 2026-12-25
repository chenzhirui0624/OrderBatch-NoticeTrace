"""Selected diagnostic. Restore two actual policy paths, then mix their prior manifests."""
from collections import deque
from bisect import bisect_left
from itertools import product
from shared import *
from adapters import Members
from oracle import Oracle
from summary import metrics
from orderbatch import requirements
import argparse


def run(folder,out):
    table=read_csv(APP/'results/transfer.csv')
    batches=defaultdict(list)
    for row in table:
        batches[row['project'],int(row['limit']),int(row['depth']),int(row['slack'])].append(row)
    assert len(batches)==72
    label=min(batches,key=lambda k:metrics(batches[k])['own_save'])
    assert label==('tz',16384,4,0)
    project,limit,depth,s=label
    trace=batches[label]
    at=max(range(len(trace)),key=lambda i:int(trace[i]['own_volume'])-int(trace[i]['count_volume']))
    assert trace[at]['version']=='2023c'
    obj,shots=data(project)
    driver=Members(folder,project,obj,None)
    w=obj['weight']
    arms=[]
    for policy,key in [('count','count'),('volume','own')]:
        history=deque(maxlen=depth)
        for i,(v,x) in enumerate(shots[:at]):
            cache=dict.fromkeys(t for groups0 in history for t in groups0)
            ends=choose(project,policy,x,w,obj['mark'],cache,limit,s)
            assert trace[i]['version']==v and digest(ends)==trace[i][key+'_ends']
            history.append(groups(x,ends))
        arms.append(list(history))
    prior=shots[at-depth:at]
    version,x=shots[at]
    raw=driver.fresh(x)[0]
    assert sha(raw)==next(r for r in read_csv(APP/'inputs/versions.csv')
                          if r['project']==project and r['version']==version)['input_sha256']
    weights=tuple(w[i]for i in x)
    r=reach(project,weights,limit)
    filled=greedy(r)
    rows=[]
    with Oracle()as oracle:
        for mask in product([0,1],repeat=4):
            cache={g:driver(g) for j,k in enumerate(mask)for g in arms[k][j]}
            hits=occurrences(x,r,cache)
            d=prepare(r).distance
            for s in [0,1,2]:
                viable=[(a,b)for a,b in hits
                        if bisect_left((0,)+filled,a)+1+d[b]<=len(filled)+s]
                assert set(viable)=={(a,b)for a,b,e in requirements(prepare(r,hits))if e<=s}
                for c in [True,False]:
                    p=prepare(r,hits)if c else prepare(r,hits,setup=0,weights=weights)
                    z=plan(p,s)
                    q=prepare(r,viable)if c else prepare(r,viable,setup=0,weights=weights)
                    assert plan(q,s).ends==z.ends
                    ref=oracle.solve(r,[0]*len(x)if c else weights,hits,int(c),s)
                    assert ref==(z.cost,z.ends)
                    calls,vol=assess(x,w,z.ends,cache)
                    keys=groups(x,z.ends)
                    stream=b''.join(cache[g] if g in cache else driver(g)for g in keys)
                    assert gzip.decompress(stream)==raw and len(keys)<=len(filled)+s
                    rows.append(dict(version=version,history=''.join('CV'[i]for i in mask),
                        chronological='|'.join(v for v,_ in prior),slack=s,method='count'if c else'volume',
                        eligible=len(cache),matches=len(hits),individual=len(viable),compatible=q.max_disjoint,
                        minimum=len(filled),groups=len(keys),calls=calls,volume=vol,emitted=len(stream),
                        raw_sha256=sha(raw),cuts='.'.join(map(str,z.ends))))
    assert oracle.checked==len(rows)==96
    write(out/'rollback.csv',rows)
    for v in rows:
        if v['slack']==0 and v['method']=='volume' or v['history']in ('VVVV','CCCC') and v['slack']>0:
            print(*[v[k]for k in ('history','slack','method','matches','individual','compatible','minimum','groups','calls','volume')])


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    p=argparse.ArgumentParser()
    p.add_argument('--fixtures',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    opts=p.parse_args()
    run(opts.fixtures,opts.out)

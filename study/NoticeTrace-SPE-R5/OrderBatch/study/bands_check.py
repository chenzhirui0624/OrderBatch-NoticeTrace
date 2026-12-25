"""All cut sets, all eligible subsets and a nonmonotone length surcharge."""
import argparse,itertools
from collections import Counter
from exhaust import partitions,case_gen
from shared import *
from orderbatch import banded

def sweep(n):
    log=Counter()
    digest=hashlib.sha256()
    for r in itertools.combinations_with_replacement(range(1,n+1),n):
        if any(i>=v for i,v in enumerate(r)):continue
        log['reach']+=1
        paths=partitions(r)
        base=min(len(p) for p,_ in paths)
        w=[(3*i+2)%7 for i in range(n)]
        setup=2
        def cost(i,j):
            k=j-i
            return setup+sum(w[i:j])+(0 if k<2 else (6 if k<4 else 1))
        for offered in case_gen(r,False):
            log['cases']+=1
            overlap=any(j>a for (_,j),(a,_)in zip(offered,offered[1:]))
            offers=[(i,j,(5*i+11*j+3)%13)for i,j in offered]
            fees={(i,j):f for i,j,f in offers}
            opts=[]
            for ends,edges in paths:
                charge=sum(min(cost(i,j),fees.get((i,j),cost(i,j))) for i,j in edges)
                opts.append((charge,len(ends),tuple(-j for j in ends),ends))
            for slots in range(base,n+1):
                log['decisions']+=1
                log['overlap']+=overlap
                best=min(a for a in opts if a[1]<=slots)
                chk=banded(r,offers,weights=w,setup=setup,bands=((1,0),(2,6),(4,1)),slack=slots-base)
                assert (chk.cost,chk.ends)==(best[0],best[-1]),(r,w,offers,slots,chk,best)
                digest.update(bytes((slots-base,len(chk.ends),*chk.ends)))
    row={'n':n}
    row.update({k:log[k]for k in ('reach','cases','decisions','overlap')})
    row['cuts_sha256']=digest.hexdigest()
    return row

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    args=p.parse_args()
    records=[sweep(n)for n in range(6)]
    assert sum(a['decisions']for a in records)==431375
    print('Checked',sum(a['decisions']for a in records))
    write(args.output,records)

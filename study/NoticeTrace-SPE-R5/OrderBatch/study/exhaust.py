"""Independent all-cut enumeration. The decisions under test are in orderbatch.core."""
import argparse, csv, hashlib, itertools, sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from orderbatch import prepare,plan,evaluate
from orderbatch.core import _sparse


def partitions(r):
    n = len(r)
    if not n:
        return [((), ())]
    choices=[]
    for mask in range(1 << (n-1)):
        cuts=tuple(j for j in range(1,n) if mask & (1 << (j-1)))+(n,)
        steps=tuple(zip((0,)+cuts,cuts))
        if all(j<=r[i] for i,j in steps):
            choices.append((cuts,steps))
    return choices


def case_gen(r,disjoint_only):
    n=len(r)
    pairs=[(a,b)for a in range(n)for b in range(a+1,r[a]+1)]
    if not disjoint_only:
        for mask in range(1<<len(pairs)):
            yield [p for bit,p in enumerate(pairs)if mask>>bit&1]
    else:
        def visit(a,chosen):
            yield chosen
            for i in range(a,n):
                for b in range(i+1,r[i]+1):
                    yield from visit(b,chosen+[(i,b)])
        yield from visit(0,[])


def profile(cost,n,t):
    if cost=='unit':
        return 1, [0]*n, [(i,j,0)for i,j in t]
    if cost=='volume':
        return 0, [1+8*(i%2)for i in range(n)], [(i,j,0)for i,j in t]
    if cost=='prices':
        w=[(7*i+2)%10 for i in range(n)]
        return 3, w, [(i,j,(3*i+5*j+1)%(4+sum(w[i:j])))for i,j in t]
    raise ValueError(cost)


def check(n,cost):
    c=Counter()
    h=hashlib.sha256()
    for r in itertools.combinations_with_replacement(range(1,n+1),n):
        if any(i>=j for i,j in enumerate(r)):continue
        c['reach']+=1
        paths=partitions(r)
        base=min(len(p[0])for p in paths)
        for offered in case_gen(r,n>5):
            c['patterns']+=1
            overlap=any(j>a for (_,j),(a,_)in zip(offered,offered[1:]))
            lam,w,offers=profile(cost,n,offered)
            lower={(i,j):v for i,j,v in offers}
            # Explicitly evaluate the full price of each group in each feasible sequence.
            options=[]
            for ends,steps in paths:
                total=sum(min(lam+sum(w[i:j]),lower.get((i,j),lam+sum(w[i:j]))) for i,j in steps)
                options.append((total,len(ends),tuple(-j for j in ends),ends))
            optimum=min(options)
            threshold=optimum[1]-base
            p=prepare(r,offers,weights=w,setup=lam)
            assert p.distance[0]==base and p.cap>=threshold
            if threshold>p.matches:c['threshold_above_H']+=1
            for budget in range(base,n+1):
                s=budget-base
                expected=min(o for o in options if o[1]<=budget)
                result=plan(p,s)
                bounded=plan(p,s,method='bounded')
                dense=plan(p,s,method='dense')
                for obj in [result,bounded,dense]:
                    assert (obj.cost,obj.ends)==(expected[0],expected[3]),(r,offers,s,cost,obj,expected)
                assert evaluate(p,result.ends)==result.cost
                if s>0:
                    assert result.threshold==threshold
                    assert (result.ends==optimum[3])==(s>=threshold)
                if s>p.matches and min(o for o in options if o[1]<=base+p.matches)!=expected:
                    c['old_cap_wrong']+=1
                c['decisions']+=1
                c['overlap']+=overlap
                c['repairs']+=int(result.repairs>0)
                if overlap:
                    unrepaired=_sparse(p,s,probe=False,repair=False)
                    assert result.cost==unrepaired.cost and len(result.ends)==len(unrepaired.ends)
                    assert evaluate(p,unrepaired.ends)==result.cost
                    c['ablation_changes']+=int(unrepaired.ends!=result.ends)
                h.update(bytes((s,len(result.ends),*result.ends)))
    row={'profile':cost,'n':n}
    for key in ['reach','patterns','decisions','overlap','threshold_above_H','old_cap_wrong','repairs','ablation_changes']:
        row[key]=c[key]
    row['cuts_sha256']=h.hexdigest()
    return row


def run(destination,profile_name):
    data=[]
    for n in range(8 if profile_name=='unit'else 6):
        row=check(n,profile_name)
        print(row,flush=True)
        data.append(row)
    total=Counter()
    for r in data:
        total.update({k:v for k,v in r.items()if isinstance(v,int)and k!='n'})
    assert total['overlap']==421353
    if profile_name=='unit':
        assert total['decisions']==1324587 and total['ablation_changes']==14056 and total['old_cap_wrong']==0
    if profile_name=='volume':
        assert total['old_cap_wrong']>0
    print('Totals',profile_name,dict(total))
    with destination.open('x',encoding='utf-8',newline='')as f:
        writer=csv.DictWriter(f,list(data[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Keep assertions enabled.')
    parser=argparse.ArgumentParser()
    parser.add_argument('profile',choices=['unit','volume','prices'])
    parser.add_argument('out',type=Path)
    opt=parser.parse_args()
    run(opt.out,opt.profile)


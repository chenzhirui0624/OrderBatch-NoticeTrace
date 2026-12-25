"""Apply the new solver to frozen Ordered growth states. No HTTP calls."""
import argparse
from urllib.parse import quote_plus, urlsplit
from shared import *
from oracle import Oracle
from orderbatch import banded


def compare(r4,oracle):
    root=r4/'NoticeTrace-R2'/'R2'
    sys.path[:0]=[str(root/'verification'/'scripts'),str(root/'engineering'/'private')]
    from history_timing import cases
    from planner import constants,prepare as archive,Profile,url,wire_bytes
    from reference import target
    for idx,row,x,profile,cache,expected in cases():
        k,count,limit=profile
        old=frozenset(cache)
        _,r,h,d,runs=archive(x,Profile(*profile),cache)
        hits=tuple((i,j)for i,t in enumerate(h)for j in t)
        assert set(hits)==set(occurrences(x,r,old))
        unit=plan(prepare(r,hits),2)
        assert unit.ends==expected and unit.cost==int(row['misses'])
        setup,extra=constants(k)
        w=[len(quote_plus(t,safe=''))+extra for t in x]
        problem=prepare(r,hits,setup=setup,weights=w)
        affine=plan(problem,2)
        assert (affine.cost,affine.ends)==oracle.solve(r,w,hits,setup,2)
        if k=='CR':
            price,best=oracle.solve(r,w,hits,setup,2,digit=True)
        else:price,best=affine.cost,affine.ends
        steps=((1,0),(10,1)) if k=='CR' else ((1,0),)
        exact=banded(r,hits,weights=w,setup=setup,bands=steps,slack=2)
        assert (exact.cost,exact.ends)==(price,best)
        def measure(ends,key):
            calls=volume=delta=0
            for g in groups(x,ends):
                out=url(k,g)
                value=wire_bytes(out)
                check=target(k,g)
                u=urlsplit(out)
                assert check==u.path+'?'+u.query and value==len(check.encode('ascii'))
                assert len(g)<=count and value<=limit
                if g not in old:
                    calls+=1
                    volume+=value
                    delta+=int(k=='CR'and len(g)>=10)
            assert len(ends)<=d[0]+2
            assert volume==evaluate(problem,ends)+delta
            return {key+'_calls':calls,key+'_bytes':volume,key+'_delta':delta,
                    key+'_groups':len(ends),key+'_cuts':'.'.join(map(str,ends))}
        result={f:row[f]for f in ('source','service','depth','step','keys','eligible','matches','overlap')}
        for key,ends in (('unit',expected),('affine',affine.ends),('direct',best)):
            result.update(measure(ends,key))
        gap=result['affine_bytes']-price
        assert price==result['direct_bytes']<=result['unit_bytes']
        assert 0<=gap<=result['affine_delta'] and affine.cost<=price
        assert result['unit_calls']<=min(result['direct_calls'],result['affine_calls'])
        assert k=='CR'or gap==0
        result.update(row=idx,base=setup,extra=extra,lower=affine.cost,gap=gap,
                      affine_changed=int(affine.ends!=best),unit_changed=int(expected!=best),
                      min_calls=unit.cost,banded_cost=exact.cost,banded_ends=digest(exact.ends))
        yield result


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('--r4',type=Path,required=True,help='Unpacked NoticeTrace-R4 directory')
    parser.add_argument('--out',type=Path,required=True)
    arg=parser.parse_args()
    with Oracle()as oracle:
        result=list(compare(arg.r4,oracle))
        assert len(result)==1002 and oracle.checked==1503
        write(arg.out/'wire.csv',result)
        for k in ('CR','MED'):
            part=[r for r in result if r['service']==k]
            print(k,len(part),{f:sum(r[f]for r in part)for f in ('unit_bytes','affine_bytes',
                'direct_bytes','unit_calls','affine_calls','direct_calls','gap','affine_changed','unit_changed')},
                'losses',sum(r['gap']>0 for r in part))

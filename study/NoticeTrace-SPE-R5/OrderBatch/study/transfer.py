"""Version histories. Identical Count histories vs each solver's own feedback."""
import argparse,itertools
from collections import deque
from shared import *
from oracle import Oracle


def state(history):
    return dict.fromkeys(g for row in history for g in row)


def solve_row(x,r,w,weights,cache,s,byte,oracle,extra):
    hits=occurrences(x,r,cache)
    if extra:
        # Independent scan via every position of each admissible first token.
        byfirst=defaultdict(list)
        for g in cache:byfirst[g[0]].append(g)
        simple={(i,i+len(g))for i,k in enumerate(x)for g in byfirst[k]
                if i+len(g)<=r[i] and x[i:i+len(g)]==g}
        assert simple==set(hits) and len(simple)==len(hits)
    p=prepare(r,hits,weights=w,setup=0) if byte else prepare(r,hits)
    best=plan(p,s)
    bounded=plan(p,s,method='bounded')
    assert (best.ends,best.cost)==(bounded.ends,bounded.cost)
    if extra:
        # Different successor enumeration. No compressed chain or slack cap.
        reference=oracle.solve(r,w if byte else (0,)*len(w),hits,int(not byte),s)
        assert reference==(best.cost,best.ends)
        matrix=plan(p,s,method='dense')
        assert (best.ends,best.cost)==(matrix.ends,matrix.cost)
        if best.threshold is not None and s>0:
            if best.threshold<=s:
                assert best.groups-p.distance[0]==best.threshold
                assert best.passes in (0,1)
            else:assert best.passes==bounded.passes+1
    calls,volume=assess(x,weights,best.ends,cache)
    assert best.cost==evaluate(p,best.ends)==(volume if byte else calls)
    info=dict(matches=len(hits),overlap=overlap(hits),compatible=p.max_disjoint,
        cap=p.cap,threshold=''if best.threshold is None else best.threshold,
        passes=best.passes,bounded=bounded.passes,repairs=best.repairs,
        groups=best.groups,calls=calls,volume=volume,ends=digest(best.ends))
    return info,best.ends


def replay(name,oracle):
    obj,snaps=data(name)
    weights=obj['weight']
    base=cap_for(name)
    for cap,depth,s in itertools.product((base,base//2,2*base),(4,1),(2,0,8)):
        primary=(cap,depth,s)==(base,4,2)
        ch,vh=deque(maxlen=depth),deque(maxlen=depth)
        for step,(v,x) in enumerate(snaps):
            w=tuple(weights[i] for i in x)
            r=reach(name,w,cap)
            assert all(i<end<=len(x) for i,end in enumerate(r))
            assert all(a<=b for a,b in zip(r,r[1:]))
            cs,vs=state(ch),state(vh)
            ci,ce=solve_row(x,r,w,weights,cs,s,False,oracle,primary)
            fi,fe=solve_row(x,r,w,weights,cs,s,True,oracle,primary)
            vi,ve=solve_row(x,r,w,weights,vs,s,True,oracle,primary)
            assert fi['calls']>=ci['calls'] and fi['volume']<=ci['volume']
            row=dict(project=name,version=v,step=step,primary=int(primary),limit=cap,depth=depth,slack=s,
                     records=len(x),distinct=len(set(x)),total=sum(w),minimum=len(greedy(r)),
                     count_cache=len(cs),own_cache=len(vs),same_cache=int(cs.keys()==vs.keys()),
                     fixed_changed=int(fe!=ce),own_changed=int(ve!=ce))
            for policy,info,ends in (('count',ci,ce),('fixed',fi,fe),('own',vi,ve)):
                row.update({policy+'_'+k:t for k,t in info.items()})
                row[policy+'_cuts']='.'.join(map(str,ends)) if primary else ''
            ch.append(groups(x,ce))
            vh.append(groups(x,ve))
            yield row


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    rows=[]
    with Oracle()as oracle:
        for name in PROJECTS:
            sub=list(replay(name,oracle))
            rows.extend(sub)
            p=[r for r in sub if r['primary']]
            print(name,'records',len(sub),'primary',len(p),'direct checks',oracle.checked,
                  'count, fixed, own',*[sum(r[k+'_volume']for r in p)for k in ('count','fixed','own')],flush=True)
        assert len(rows)==219*18 and oracle.checked==219*3
    write(args.out/'transfer.csv',rows)


if __name__=='__main__':main()

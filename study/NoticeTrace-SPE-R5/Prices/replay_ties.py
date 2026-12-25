"""Compare the new byte tie rule against the unchanged Count plan on both paths."""
from collections import deque
from replay import *
from price_map import keep_counts
from itertools import groupby

def verified(args,oracle):
    r,hits,w,s,base,bands=args
    hits=tuple(hits)
    selected=keep_counts(r,hits,w,s,base,bands)
    size=len(r)
    minimum,old=oracle.solve(r,(0,)*size,hits,1,s)
    slots=len(old)-len(greedy(r))
    # A separate second solve gives zero priority to the extra group
    # criterion because the original optimal number is already the cap.
    price=1+sum(w)+size*(base+bands[-1][-1])
    cost,ends=oracle.solve(r,w,hits,price+base,slots,int(len(bands)>1))
    prior=set(hits)
    def measure(cuts):
        a=calls=v=0
        for b in cuts:
            if (a,b)not in prior:
                calls+=1
                v+=base+sum(w[a:b])+int(len(bands)>1 and b-a>=10)
            a=b
        return Choice(v,calls,tuple(cuts))
    original=measure(old)
    assert selected==measure(ends)
    assert len(selected.ends)==len(original.ends)
    assert original.calls==selected.calls==minimum
    assert cost==price*minimum+selected.volume and selected.volume<=original.volume
    return selected,original

def run_ties(out):
    rows=[]
    with tempfile.TemporaryDirectory()as td,reference()as (oracle,_):
        for stream in (releases(True),bibliographies(Path(td),True)):
            histories={}
            for tag,base,vol,args,x in stream:
                r,h,w,s,u,fees=args
                key=tag['source'],tag['series'],tag['depth']
                if key not in histories:
                    histories[key]=(deque(maxlen=tag['depth']),deque(maxlen=tag['depth']))
                oldhist,ownhist=histories[key]
                def current(q):return occurrences(x,r,dict.fromkeys(g for row in q for g in row))
                assert set(current(oldhist))==set(h)
                if tag['series']!='release':assert len(oldhist)==min(int(tag['version']),tag['depth'])
                fixed,old=verified(args,oracle)
                assert old==base
                matches=current(ownhist)
                own,candidate=verified((r,matches,w,s,u,fees),oracle)
                assert own.volume<=candidate.volume
                details=dict(item=len(rows),**tag)
                for k,y in [('count',base),('fixed',fixed),('own',own),('own_reference',candidate)]:
                    details.update({k+'_calls':y.calls,k+'_bytes':y.volume,k+'_groups':len(y.ends),k+'_ends':digest(y.ends)})
                if tag['source']in ('CR','MED'):
                    from reference import target
                    from planner import url,wire_bytes
                    # Reconstruct the request targets independently on both caches.
                    for choice,hist in ((fixed,oldhist),(own,ownhist)):
                        eligible=dict.fromkeys(g for ls in hist for g in ls)
                        total=0
                        for g in groups(x,choice.ends):
                            t=target(tag['source'],g)
                            a=wire_bytes(url(tag['source'],g))
                            assert len(t.encode('ascii'))==a
                            if g not in eligible:total+=a
                        assert total==choice.volume
                rows.append(details)
                oldhist.append(groups(x,base.ends))
                ownhist.append(groups(x,own.ends))
                if len(rows)%200==0:print('Verified',len(rows),'of 1221',flush=True)
            assert len(histories)in (4,18)
        assert len(rows)==1221 and oracle.checked==4*len(rows)
        print('Matched the direct two-stage checker on every original and new history.',oracle.checked,'checks.',flush=True)
        write(out/'ties.csv',rows)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Need assertions')
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    q=p.parse_args()
    run_ties(q.out)


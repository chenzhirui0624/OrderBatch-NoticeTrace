"""How often can a client keep the previous cuts under age-sensitive reuse?"""
from shared import *
from orderbatch import Window
import argparse,itertools,time,random

RULES=('never','same','all','either','surviving')


def run(old,out,timed):
    root=old/'NoticeTrace-R2'/'R2'
    sys.path[:0]=[str(root/'verification'/'scripts'),str(root/'engineering'/'private')]
    from history import histories
    from workloads import PROFILES,ROOT,read
    from planner import Profile,cuts,reach as compute
    from sparse import ordered
    archive={(r['source'],r['mode'],r['service'],int(r['depth']),int(r['step'])):r
             for r in read('multi',ROOT/'results')if r['mode']in ('frozen','clock')}
    pilot={(r['source'],r['mode'],r['service'],int(r['depth']),int(r['step'])):r
           for r in read_csv(APP/'results/repeat.csv')}
    assert len(archive)==len(pilot)==14400
    observations=[]
    times=[]
    rng=random.Random(881228)
    for page,steps in histories():
        for (kind,count,limit),depth,mode in itertools.product(PROFILES,(1,4,16),('frozen','clock')):
            lifetime=1800 if mode=='clock'else None
            profile=Profile(kind,count,limit)
            def solve(x,c):return ordered(x,c,profile,2).batches
            def one(guard):
                window=Window(solve,depth=depth,lifetime=lifetime,guard=guard)
                log=[]
                for _,now,x,_ in steps:
                    z=window.quote(x,now)
                    window.commit(z)
                    log.append(z)
                return log
            def project(history):
                return [(u.keys,u.groups,u.hit,u.observed,u.lookup_time)for u in history]
            warm={k:one(k)for k in RULES}
            gold=project(warm['never'])
            assert all(project(x)==gold for x in warm.values())
            key=dict(source=page,mode=mode,service=kind,depth=depth)
            for i,(id0,tm,x,event)in enumerate(steps):
                label=page,mode,kind,depth,i
                row=archive[label]
                prior=pilot[label]
                q=warm['surviving'][i]
                assert row['item']==id0 and row['event']==event
                lengths='.'.join(str(len(g))for g in q.groups)
                assert lengths==row['cuts'] and len(q.missing)==int(row['misses'])
                assert int(row['sent'])==sum(map(len,q.missing))
                assert int(row['keys'])==len(x)
                assert '.'.join(map(str,q.observed))==prior['observed']
                assert ''.join(str(int(k))for k in q.hit)==prior['flags']
                picked={k:int(warm[k][i].reused_cuts)for k in RULES}
                assert int(prior['saved'])==picked['all']
                assert not picked['never'] and max(picked['all'],picked['same'])<=picked['surviving']
                assert picked['either']==max(picked['all'],picked['same'])
                if q.reused_cuts:assert event=='unchanged'
                if lifetime is None:assert q.reused_cuts==(event=='unchanged')
                ends=tuple(accumulate(map(len,q.groups)))
                fill=tuple(cuts(compute(x,profile)))
                observations.append(dict(**key,step=i,revision=id0,event=event,records=len(x),
                    overlap=row['overlap'],matches=row['matches'],misses=len(q.missing),groups=len(q.groups),
                    sent=row['sent'],cuts=lengths,extra=len(ends)-len(fill),different=int(ends!=fill),**picked))
            if timed:
                order=list(RULES)
                for rep in range(1,12):
                    rng.shuffle(order)
                    for position,rule in enumerate(order,1):
                        start=time.perf_counter_ns()
                        result=one(rule)
                        ns=time.perf_counter_ns()-start
                        assert project(result)==gold
                        assert all(a.reused_cuts==b.reused_cuts for a,b in zip(result,warm[rule]))
                        del result
                        times.append(dict(**key,rep=rep,order=position,rule=rule,ns=ns))
        print('completed',page,len(observations),flush=True)
    assert len(observations)==len(archive)
    assert sum(z['event']=='unchanged'for z in observations)==1058*12
    write(out/'guard.csv',observations)
    if timed:
        assert len(times)==7920
        write(out/'guard_times.csv',times)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    p=argparse.ArgumentParser()
    p.add_argument('--r4',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--timed',action='store_true')
    opt=p.parse_args()
    run(opt.r4,opt.out,opt.timed)

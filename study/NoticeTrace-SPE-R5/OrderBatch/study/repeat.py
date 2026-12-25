"""Exact repeat guard on archived revision membership, including the age check."""
from shared import *
from pilot.window import Window
import argparse,itertools,time,random


def run(old,out,timed):
    root=old/'NoticeTrace-R2'/'R2'
    sys.path[:0]=[str(root/'verification'/'scripts'),str(root/'engineering'/'private')]
    from history import histories
    from workloads import PROFILES,ROOT,read
    from planner import Profile
    from sparse import ordered
    archive={(r['source'],r['mode'],r['service'],int(r['depth']),int(r['step'])):r
             for r in read('multi',ROOT/'results')if r['mode']in ('frozen','clock')}
    assert len(archive)==14400
    observations=[]
    times=[]
    rng=random.Random(881226)
    for page,steps in histories():
        for (kind,count,limit),depth,mode in itertools.product(PROFILES,(1,4,16),('frozen','clock')):
            lifetime=1800 if mode=='clock'else None
            profile=Profile(kind,count,limit)
            def fullsolve(x,c):return ordered(x,c,profile,2).batches
            def one(reuse):
                window=Window(fullsolve,depth=depth,lifetime=lifetime,reuse_cuts=reuse)
                log=[]
                for idx,now,x,event in steps:
                    z=window.quote(x,now)
                    window.commit(z)
                    log.append(z)
                return log
            def project(history):
                return [(u.keys,u.groups,u.hit,u.observed,u.lookup_time)for u in history]
            base=one(False)
            new=one(True)
            gold=project(base)
            assert gold==project(new)
            key=dict(source=page,mode=mode,service=kind,depth=depth)
            for i,(id0,tm,x,event)in enumerate(steps):
                row=archive[page,mode,kind,depth,i]
                q=new[i]
                assert row['item']==id0 and row['event']==event
                stops='.'.join(str(len(g))for g in q.groups)
                assert stops==row['cuts'] and len(q.missing)==int(row['misses'])
                assert int(row['sent'])==sum(map(len,q.missing))
                assert len(x)==int(row['keys'])
                if q.reused_cuts:assert event=='unchanged' and not q.missing
                if lifetime is None:assert q.reused_cuts==(event=='unchanged')
                if event=='unchanged':
                    assert q.reused_cuts==all(lifetime is None or tm-t<=lifetime for t in new[i-1].observed)
                observations.append(dict(**key,step=i,revision=id0,event=event,records=len(x),
                    overlap=row['overlap'],matches=row['matches'],misses=len(q.missing),groups=len(q.groups),
                    saved=int(q.reused_cuts),sent=row['sent'],cuts=stops,
                    observed='.'.join(map(str,q.observed)),flags=''.join(str(int(j))for j in q.hit)))
            if timed:
                versions=[False,True]
                for rep in range(1,12):
                    rng.shuffle(versions)
                    for position,flag in enumerate(versions,1):
                        start=time.perf_counter_ns()
                        result=one(flag)
                        ns=time.perf_counter_ns()-start
                        assert project(result)==gold
                        del result
                        times.append(dict(**key,rep=rep,order=position,reuse=int(flag),ns=ns))
        print('completed',page,len(observations),flush=True)
    assert len(observations)==len(archive)
    assert sum(z['event']=='unchanged'for z in observations)==1058*12
    write(out/'repeat.csv',observations)
    if timed:
        assert len(times)==3168
        write(out/'repeat_times.csv',times)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    p=argparse.ArgumentParser()
    p.add_argument('--r4',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--timed',action='store_true')
    opt=p.parse_args()
    run(opt.r4,opt.out,opt.timed)

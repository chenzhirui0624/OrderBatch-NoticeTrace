"""Diagnose saturation on fixed states. Rebuild ranks and events on each call."""
from shared import *
from collections import deque
import argparse,time,random


def run(dest,timed):
    refs={(z['project'],z['version']):z for z in read_csv(APP/'results/transfer.csv')if z['primary']=='1'}
    observations=[]
    recordings=[]
    order=random.Random(290104)
    for project in PROJECTS:
        obj,shots=data(project)
        history=deque(maxlen=4)
        for step,(version,x)in enumerate(shots):
            source=refs[project,version]
            old=dict.fromkeys(g for blocks in history for g in blocks)
            weights=tuple(obj['weight'][k]for k in x)
            reach_vec=reach(project,weights,cap_for(project))
            hits=occurrences(x,reach_vec,old)
            assert len(hits)==int(source['count_matches'])
            for target in ['count','fixed']:
                p=prepare(reach_vec,hits)if target=='count'else prepare(reach_vec,hits,weights=weights,setup=0)
                threshold=None
                for slack in [2,8,32]:
                    key=dict(project=project,version=version,step=step,objective=target,slack=slack)
                    methods=['sparse','bounded']+(['dense']if slack==2 else [])
                    answers={k:plan(p,slack,method=k)for k in methods}
                    a=answers['sparse']
                    if threshold is None:threshold=a.threshold
                    assert a.threshold==threshold and p.cap>=threshold
                    assert all((k.ends,k.cost)==(a.ends,a.cost)for k in answers.values())
                    if slack==2:assert digest(a.ends)==source[target+'_ends']
                    if p.matches:
                        assert a.passes==(1 if threshold<=slack else 1+answers['bounded'].passes)
                    observations.append(dict(**key,matches=p.matches,cap=p.cap,threshold=threshold,
                        saturated=int(threshold<=slack),sparse=a.passes,bounded=answers['bounded'].passes,
                        decisions=digest(a.ends),cost=a.cost,groups=a.groups))
                    if not timed:continue
                    for rep in range(1,8):
                        order.shuffle(methods)
                        for seq,k in enumerate(methods,1):
                            start=time.perf_counter_ns()
                            ans=plan(p,slack,method=k)
                            duration=time.perf_counter_ns()-start
                            assert ans==answers[k]
                            recordings.append(dict(**key,method=k,rep=rep,order=seq,ns=duration))
                            del ans
            history.append(groups(x,tuple(map(int,source['count_cuts'].split('.')))))
        print(project,len(observations),len(recordings),flush=True)
    assert len(observations)==219*6
    write(dest/'probe.csv',observations)
    if timed:
        assert len(recordings)==219*2*7*7
        write(dest/'probe_times.csv',recordings)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--timed',action='store_true')
    args=ap.parse_args()
    run(args.out,args.timed)

"""Check exact setup-charge intervals on the previously saved states."""
import argparse,zipfile,tempfile,sys,subprocess,shutil
from pathlib import Path
from collections import deque
from contextlib import contextmanager
from urllib.parse import quote_plus
from fractions import Fraction
from price_map import prices,Choice
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'OrderBatch'/'study'))
from shared import *
from oracle import Oracle

@contextmanager
def reference():
    """Give the independent all-successor checker an integer digit fee."""
    with tempfile.TemporaryDirectory()as td:
        code=(APP/'study/oracle.cpp').read_text()
        src=Path(td)/'verify.cpp'
        a='(digit && j-i>=10 ? 1:0)'
        if code.count(a)!=1:raise ValueError('Unexpected oracle.cpp')
        src.write_text(code.replace(a,'(j-i>=10 ? digit:0)'))
        exe=src.with_suffix('')
        driver=shutil.which('clang++')or shutil.which('g++')
        if not driver:raise RuntimeError('C++17 compiler needed')
        subprocess.run([driver,'-std=c++17','-Wall','-Wextra','-O3',str(src),'-o',str(exe)],check=True)
        obj=Oracle()
        obj.checked=0
        obj.proc=subprocess.Popen([str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        def confirm(x,r,scaled,hits,fixed,slack,steps,raw):
            assert steps in (((1,0),),((1,0),(10,x.denominator)))
            digit=steps[-1][1]
            assert 0<=fixed<=10**9 and max(scaled,default=0)<=10**10
            assert (raw.cost,raw.ends)==obj.solve(r,scaled,hits,fixed,slack,digit)
        try:yield obj,confirm
        finally:
            obj.proc.stdin.close()
            obj.proc.stdout.close()
            if obj.proc.wait(timeout=30):raise RuntimeError('Direct checker failed')

def bibliographies(where,include_input=False):
    archive=ROOT/'NoticeTrace-SPE-R4-replication-candidate.zip'
    if sha(archive.read_bytes())!='5dbca4ef2ab148cc6eb85f3d5c153fc93e0267fc1c2d94189d5e01c7ad85cd15':
        raise ValueError('Unexpected R4 archive')
    with zipfile.ZipFile(archive)as z:
        if not all((where/p).resolve().is_relative_to(where.resolve())for p in z.namelist()):
            raise ValueError('Path in archive')
        z.extractall(where)
    cls=where/'NoticeTrace-R4/NoticeTrace-R2/R2'
    sys.path[:0]=[str(cls/'verification/scripts'),str(cls/'engineering/private')]
    from history_timing import cases
    from planner import constants,Profile,prepare as restore
    reference=read_csv(APP/'results/wire.csv')
    for (idx,row,x,profile,cache,ce),line in zip(cases(),reference,strict=True):
        k=profile[0]
        _,r,h,d,runs=restore(x,Profile(*profile),cache)
        a,w=constants(k)
        weights=tuple(len(quote_plus(t,safe=''))+w for t in x)
        hits=tuple((i,j)for i,t in enumerate(h)for j in t)
        assert int(line['row'])==idx and tuple(map(int,line['unit_cuts'].split('.')))==ce
        unit=Choice(int(line['unit_bytes']),int(line['unit_calls']),ce)
        target=Choice(int(line['direct_bytes']),int(line['direct_calls']),tuple(map(int,line['direct_cuts'].split('.'))))
        tag=dict(source=k,series=line['source'],version=line['step'],depth=int(line['depth']),overlap=int(line['overlap']))
        row1=tag,unit,target,(tuple(r),hits,weights,2,a,((1,0),(10,1))if k=='CR'else((1,0),))
        yield row1+(tuple(x),)if include_input else row1

def releases(include_input=False):
    records=read_csv(APP/'results/transfer.csv')
    for name in PROJECTS:
        rows=[r for r in records if r['project']==name and r['primary']=='1']
        obj,snaps=data(name)
        prev=deque(maxlen=4)
        for rec,(v,x)in zip(rows,snaps,strict=True):
            assert v==rec['version']
            weights=tuple(obj['weight'][i]for i in x)
            r=reach(name,weights,cap_for(name))
            hits=occurrences(x,r,dict.fromkeys(g for row in prev for g in row))
            def saved(kk):
                return Choice(int(rec[kk+'_volume']),int(rec[kk+'_calls']),tuple(map(int,rec[kk+'_cuts'].split('.'))))
            ref=saved('count')
            row1=dict(source=name,series='release',version=v,depth=4,overlap=int(rec['count_overlap'])),ref,saved('fixed'),(r,hits,weights,2,0,((1,0),))
            yield row1+(tuple(x),)if include_input else row1
            prev.append(groups(x,ref.ends))

def run(out):
    rows=[]
    sols=[]
    with tempfile.TemporaryDirectory()as temp,reference()as (oracle,confirm):
        for stream in (releases(),bibliographies(Path(temp))):
            for tag,old,target,args in stream:
                item=len(rows)
                z=prices(*args,check=confirm)
                low,high=z.after[0],z.after[-1]
                assert z.at[0]==target and low.volume==target.volume
                assert high.calls==old.calls and high.volume<=old.volume
                assert old.volume>=high.volume>=low.volume and old.calls<=low.calls<=target.calls
                assert len(z.nodes)-1<=low.calls-high.calls
                assert (low.calls!=high.calls)==(len(z.nodes)>1)
                special=0
                for j,x in enumerate(z.nodes):
                    if j:
                        assert z.after[j-1].cost(x)==z.at[j].cost(x)==z.after[j].cost(x)
                        assert z.after[j-1].calls>z.after[j].calls
                        special+=int(z.at[j]not in(z.after[j-1],z.after[j]))
                    for label,answer in [('at',z.at[j]),('above',z.after[j])]:
                        sols.append(dict(item=item,x=str(x),where=label,calls=answer.calls,volume=answer.volume,
                                         groups=len(answer.ends),cuts='.'.join(map(str,answer.ends))))
                rows.append(dict(item=item,**tag,n=len(args[0]),old_calls=old.calls,old_volume=old.volume,
                        byte_calls=target.calls,minimum=low.volume,least_calls_at_min=low.calls,
                        least_volume_at_calls=high.volume,free_saving=old.volume-high.volume,
                        additional_saving=high.volume-low.volume,price_changes=len(z.nodes)-1,
                        tie_zero=int(low!=target),isolated=special,solves=z.solves))
                if len(rows)%100==0:print('Progress',len(rows),oracle.checked,flush=True)
        assert len(rows)==1221 and oracle.checked==sum(r['solves']for r in rows)
        print('Completed',len(rows),'snapshot maps.',oracle.checked,'independent successor checks.',flush=True)
        write(out/'states.csv',rows)
        write(out/'choices.csv',sols)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Need assertions')
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    q=p.parse_args()
    if q.out.exists():p.error('Use a new output path')
    run(q.out)


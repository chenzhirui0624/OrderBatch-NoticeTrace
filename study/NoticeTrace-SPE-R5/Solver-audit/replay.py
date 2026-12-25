"""Actual file histories with the objective and all output bytes held fixed."""
import argparse,io,random,tempfile,shutil,subprocess,sys,time
from collections import deque
from build import build,check,MODES,HERE,ROOT,APP
from shared import *
from writer import dataset,SOURCES,inspect
from oracle import Oracle

BUDGETS=(2,32)
def order(k,s):
    rng=random.Random(772919+k*100+s)
    for _ in range(3):
        names=list(MODES)
        rng.shuffle(names)
        rows=[[names[(i+j)%4]for j in (0,1,3,2)]for i in range(4)]
        rng.shuffle(rows)
        yield from rows

def direct(name,series,s,oracle):
    hist=deque(maxlen=4)
    ref=[]
    tokens={}
    widths=[]
    for v,raw in series:
        lines=raw.splitlines(keepends=True)
        assert all(g.endswith(b'\n')for g in lines)
        for g in lines:
            if g not in tokens:
                tokens[g]=len(tokens)
                widths.append(len(g))
        x=tuple(tokens[g]for g in lines)
        w=tuple(widths[k]for k in x)
        eligible=dict.fromkeys(g for row in hist for g in row)
        r=reach(name,w,16384)
        hits=occurrences(x,r,eligible)
        cost,ends=oracle.solve(r,w,hits,0,s)
        calls,volume=assess(x,widths,ends,eligible)
        assert cost==volume
        ref.append((ends,calls,volume))
        hist.append(groups(x,ends))
    return ref

def run(out,timed=False,strict=False):
    total=[]
    phases=[]
    records=[]
    history={(r['project'],r['version']):r for r in read_csv(APP/'results/writer.csv')if r['method']=='volume'}
    assert len(history)==70
    fixtures=ROOT/'Native-fixtures'
    for f in read_csv(APP/'inputs/fixtures.csv'):
        assert sha((fixtures/f['filename']).read_bytes())==f['sha256']
    with tempfile.TemporaryDirectory(prefix='same writer ')as tmp:
        wd=Path(tmp)
        check(wd)
        exe=build(wd)
        series={k:dataset(fixtures,k)for k in SOURCES}
        refs={}
        with Oracle()as oracle:
            for k in SOURCES:
                for s in BUDGETS:
                    refs[k,s]=direct(k,series[k],s,oracle)
                    print('Reference complete',k,s,oracle.checked,flush=True)
            assert oracle.checked==140
        for k,name in enumerate(SOURCES):
            src=series[name]
            filenames=[]
            for v,raw in src:
                f=wd/(name+'-'+v+'.txt')
                f.write_bytes(raw)
                filenames.append(str(f))
            for s in BUDGETS:
                ref=refs[name,s]
                warm={}
                orders=[MODES]
                if timed:orders.extend(order(k,s))
                for rep,procedures in enumerate(orders):
                    for pos,mode in enumerate(procedures,1):
                        dest=wd/'new archive'
                        args=[str(exe),'volume','16384','4',str(s),str(dest),*filenames]
                        env=dict(os.environ,ORDER_BATCH_MODE=mode)
                        tic=time.perf_counter_ns()
                        p=subprocess.run(args,env=env,capture_output=True,check=True,timeout=240)
                        wall=time.perf_counter_ns()-tic
                        data0=list(csv.DictReader(io.StringIO(p.stdout.decode('ascii'))))
                        assert len(data0)==len(src)
                        common=dict(project=name,slack=s,solver=mode)
                        runid=dict(**common,rep=rep,position=pos)
                        for i,((v,raw),r)in enumerate(zip(src,data0)):
                            assert int(r['step'])==i and r['method']=='volume' and r['solver']==mode
                            checks=inspect(dest/str(i),raw,ref[i],r,False)
                            if s==2:
                                original=history[name,v]
                                for j in ('input_sha256','end_sha256')+(('output_sha256','index_sha256') if strict else ()):
                                    assert checks[j]==original[j],(name,v,j)
                                for j in ('groups','matches','calls','volume'):
                                    assert r[j]==original[j]
                            row=dict(**common,step=i,version=v)
                            row.update({a:b for a,b in r.items() if not a.endswith('_ns') and a not in row})
                            row.update(checks)
                            row['ends']='.'.join(map(str,ref[i][0]))
                            if rep:
                                assert row==warm[mode,i]
                                phases.append(dict(**runid,step=i,version=v,**{a:b for a,b in r.items() if a.endswith('_ns')}))
                            else:
                                if mode!=MODES[0]:
                                    base=warm[MODES[0],i]
                                    assert all(base[f]==row[f]for f in row if f not in ('solver','repairs','threshold','sweeps'))
                                if mode.startswith('sparse'):
                                    base=warm[mode.replace('sparse','range'),i]
                                    assert (base['threshold'],base['sweeps'])==(row['threshold'],row['sweeps'])
                                warm[mode,i]=row
                                records.append(row)
                            assert 0<=int(r['solver_ns'])<=int(r['plan_ns'])
                        if rep:
                            sums={a:sum(int(r[a])for r in data0)for a in data0[0] if a.endswith('_ns')}
                            assert 0<sums['solver_ns']<=sums['plan_ns']<wall
                            total.append(dict(**runid,wall_ns=wall,**sums))
                        shutil.rmtree(dest)
                    print('One complete block',name,s,rep,flush=True)
    assert len(records)==560
    write(out/'paired.csv',records)
    if timed:
        assert len(phases)==6720 and len(total)==288
        write(out/'phases.csv',phases)
        write(out/'rounds.csv',total)
    print('Complete.',len(records),'version-level checks and',len(total),'timed histories',flush=True)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--timed',action='store_true')
    p.add_argument('--strict',action='store_true')
    q=p.parse_args()
    if q.out.exists():p.error('Output path must not exist')
    run(q.out,q.timed,q.strict)


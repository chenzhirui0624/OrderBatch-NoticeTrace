"""End-to-end tests of ordergz on raw files. Includes one new release series."""
import argparse,io,random,shutil,subprocess,tempfile,time
from collections import deque
from shared import *
from adapters import Members
from oracle import Oracle
from native import ORDERED,first_fit
from unicode_inputs import read_ucd
sys.path.insert(0,str(APP/'native'))
from read_member import lines

SOURCES=('tz','mime','ucd')
M=ORDERED+('single',)


def build(dest):
    compiler=shutil.which('clang++') or shutil.which('g++')
    if not compiler:raise RuntimeError('A C++17 compiler with zlib is needed')
    exe=dest/'ordergz'
    subprocess.run([compiler,'-std=c++17','-O3','-Wall','-Wextra','-Wpedantic',
                   str(APP/'native/ordergz.cpp'),'-o',str(exe),'-lz'],check=True)
    print(subprocess.check_output([str(exe),'--version']).decode('ascii').strip(),flush=True)
    return exe


def dataset(fixtures,name):
    if name=='ucd':
        return list(read_ucd(fixtures))
    obj,shots=data(name)
    s=Members(fixtures,name,obj,None)
    return [(v,s.fresh(x)[0])for v,x in shots]


def expected(name,series,oracle):
    """Python verification from raw inputs. Validate optimized cuts by scanning successors."""
    tokens={}
    w=[]
    marks=[]
    histories={k:deque(maxlen=4)for k in M}
    refs={(u['version'],u['method']):u for u in read_csv(APP/'results/native.csv')
          if u['project']==name and u['mode']=='age'}
    answers={}
    for v,raw in series:
        entries=raw.splitlines(keepends=True)
        assert all(g.endswith(b'\n')for g in entries)
        ids=[]
        for line in entries:
            if line not in tokens:
                tokens[line]=len(tokens)
                w.append(len(line))
                marks.append(zlib.crc32(line))
            ids.append(tokens[line])
        x=tuple(ids)
        wt=tuple(w[i]for i in x)
        r=reach(name,wt,16384)
        for method in M:
            cache=dict.fromkeys(g for row in histories[method]for g in row)
            if method=='single':
                ends=(len(x),)
                calls,volume=1,len(raw)
            else:
                if method=='local':ends=first_fit(x,w,cache,name)
                else:ends=choose(name,method,x,w,marks,cache,16384,2)
                calls,volume=assess(x,w,ends,cache)
                if method in ('count','volume'):
                    hits=occurrences(x,r,cache)
                    count=method=='count'
                    direct=oracle.solve(r,[0]*len(x)if count else wt,hits,int(count),2)
                    assert direct==(calls if count else volume,ends)
                histories[method].append(groups(x,ends))
            if name!='ucd':
                ref=refs[v,method]
                assert digest(ends)==ref['end_sha256']and calls==int(ref['calls'])and volume==int(ref['volume'])
                assert sha(raw)==ref['identity']
            answers[method,v]=ends,calls,volume
    return answers


def inspect(prefix,raw,ref,details,selection):
    compressed=prefix.with_suffix('.gz').read_bytes()
    idx=prefix.with_suffix('.csv')
    rows=read_csv(idx)
    ends,calls,volume=ref
    assert len(raw)==int(details['total']) and len(compressed)==int(details['emitted'])
    assert idx.stat().st_size==int(details['index_bytes']) and len(rows)==int(details['groups'])
    assert calls==int(details['calls']) and volume==int(details['volume'])
    assert tuple(int(r['end_line'])for r in rows)==ends
    assert gzip.decompress(compressed)==raw
    a=b=k=ss=big=0
    for z in rows:
        i,j,l=int(z['end_raw']),int(z['end_gzip']),int(z['end_line'])
        assert 0<i<=len(raw) and 0<j<=len(compressed) and l>k
        mem=compressed[b:j]
        decoder=zlib.decompressobj(31)
        result=decoder.decompress(mem)+decoder.flush()
        assert decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
        assert result==raw[a:i] and result.count(b'\n')==l-k
        if details['method']!='single':
            assert i-a<=16384 or l==k+1
        ss+=(i-a)**2
        big=max(big,i-a)
        a,b,k=i,j,l
    assert a==len(raw) and b==len(compressed)
    if selection:
        # A separate range reader covers a prefix, a tail and a boundary crossing.
        text=raw.splitlines(keepends=True)
        at=ends[len(ends)//2-1] if len(ends)>1 else len(text)//2
        for lo,hi in ((0,1),(len(text)-2,len(text)),(at-1,at+1)):
            assert lines(prefix.with_suffix('.gz'),lo,hi)==b''.join(text[lo:hi])
    return dict(input_sha256=sha(raw),output_sha256=sha(compressed),index_sha256=sha(idx.read_bytes()),
                max_raw=big,weighted_raw=ss,end_sha256=digest(ends))


def test_run(exe,name,series,files,root,answers,method,rep,order):
    dest=root/f'build-{name}-{method}-{rep}'
    cmd=[str(exe),method,'16384','4','2',str(dest),*files]
    started=time.perf_counter_ns()
    run=subprocess.run(cmd,capture_output=True,check=True,timeout=180)
    duration=time.perf_counter_ns()-started
    rows=list(csv.DictReader(io.StringIO(run.stdout.decode('ascii'))))
    assert len(rows)==len(series)
    results=[]
    phases=[]
    for t,((v,raw),detail)in enumerate(zip(series,rows)):
        assert int(detail['step'])==t and detail['method']==method
        checks=inspect(dest/str(t),raw,answers[method,v],detail,rep==0)
        identifying=dict(project=name,version=v)
        results.append({**identifying,**{k:x for k,x in detail.items() if not k.endswith('_ns')},**checks})
        phases.append({**identifying,'method':method,'step':t,'rep':rep,'order':order,
                       **{k:x for k,x in detail.items() if k.endswith('_ns')}})
    shutil.rmtree(dest)
    return results,phases,dict(project=name,rep=rep,order=order,method=method,ns=duration)


def run(fixtures,out,timed):
    for f in read_csv(APP/'inputs/fixtures.csv'):
        assert sha((fixtures/f['filename']).read_bytes())==f['sha256']
    obs=[]
    times=[]
    phases=[]
    with tempfile.TemporaryDirectory(prefix='ordergz writer ')as tmp, Oracle()as oracle:
        root=Path(tmp)
        exe=build(root)
        for i,name in enumerate(SOURCES):
            series=dataset(fixtures,name)
            answers=expected(name,series,oracle)
            files=[]
            for v,body in series:
                path=root/(name+'-'+v+'.txt')
                path.write_bytes(body)
                files.append(str(path))
            methods=list(M)
            fixed={}
            rng=random.Random(64901+i)
            for rep in range(8 if timed else 1):
                if rep:rng.shuffle(methods)
                for j,m in enumerate(methods,1):
                    rows,sections,one=test_run(exe,name,series,files,root,answers,m,rep,j)
                    if rep:
                        assert rows==fixed[m]
                        phases.extend(sections)
                        times.append(one)
                    else:
                        fixed[m]=rows
                        obs.extend(rows)
                        print(name,m,sum(int(r['volume']) for r in rows),sum(int(r['emitted']) for r in rows),flush=True)
                print(name,'round',rep,flush=True)
        assert oracle.checked==140 and len(obs)==420
    write(out/'writer.csv',obs)
    if timed:
        assert len(times)==126 and len(phases)==2940
        write(out/'writer_times.csv',times)
        write(out/'writer_phases.csv',phases)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    p=argparse.ArgumentParser()
    p.add_argument('--fixtures',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--timed',action='store_true')
    args=p.parse_args()
    run(args.fixtures,args.out,args.timed)

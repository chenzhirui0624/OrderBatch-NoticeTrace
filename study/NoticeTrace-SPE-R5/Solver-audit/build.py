"""One writer, four execution paths. Only instrument a private temporary copy."""
from pathlib import Path
import io,shutil,subprocess,sys,tempfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
APP=ROOT/'OrderBatch'
sys.path[:0]=[str(APP/'study'),str(APP/'tests'),str(APP)]
MODES=('range','sparse','range_probe','sparse_probe')

def one(src,a,b):
    if src.count(a)!=1:raise ValueError('writer version mismatch')
    return src.replace(a,b)

def compile_cpp(directory,base,text,libraries=(),sanitize=False):
    cc=shutil.which('clang++')or shutil.which('g++')
    if not cc:raise RuntimeError('Need C++17 and zlib')
    cpp=directory/(base+'.cpp')
    exe=directory/base
    cpp.write_text(text)
    flags=['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer']if sanitize else['-O3']
    subprocess.run([cc,'-std=c++17',*flags,'-Wall','-Wextra','-Wpedantic','-I',str(APP/'native'),
                    '-I',str(HERE),str(cpp),'-o',str(exe),*libraries],check=True)
    return exe

def check(directory,sanitize=False):
    from test_planner import generated
    from orderbatch import prepare,plan
    t=(APP/'tests/solve.cpp').read_text()
    t=one(t,'#include "../native/ordered.hpp"','#include "range.hpp"')
    t=one(t,'auto result=ob::solve(r,h,lam,s);','''auto result=ob::solve(r,h,lam,s);
        auto dense=ob::range(r,h,lam,s);
        auto plain=ob::range(r,h,lam,s,false);
        if (dense.delta!=result.delta || dense.ends!=result.ends ||
            dense.threshold!=result.threshold || dense.sweeps!=result.sweeps ||
            plain.ends!=result.ends || plain.delta!=result.delta) return 5;''')
    exe=compile_cpp(directory,'check',t,sanitize=sanitize)
    stream=io.StringIO()
    answers=[]
    for r,w,lam,h,s in generated(5000):
        p=prepare(r,h,weights=w,setup=lam)
        z=plan(p,s)
        print(len(r),p.matches,s,lam,file=stream)
        print(*r,file=stream)
        for a,edges in enumerate(p.edge):
            for b,v in edges:print(a,b,v,file=stream)
        answers.append((z.cost-p.volume-lam*p.distance[0],-1 if z.threshold is None else z.threshold,*z.ends))
    out=subprocess.check_output([str(exe)],input=stream.getvalue().encode(),timeout=60)
    assert len(answers)==5000 and answers==[tuple(map(int,row.split()))for row in out.splitlines()]
    print('Matched on 5,000 original generated cases, four implementations, with full cut checks.',flush=True)

def build(directory):
    t=(APP/'native/ordergz.cpp').read_text()
    t=one(t,'#include "ordered.hpp"',r'''#include "range.hpp"
#include <cstdlib>
#include <string>
namespace audit {
    static const std::string selection=std::getenv("ORDER_BATCH_MODE")?std::getenv("ORDER_BATCH_MODE"):"sparse_probe";
    static const bool probed=selection=="range_probe" || selection=="sparse_probe";
    static const bool dense=selection=="range_probe" || selection=="range";
}''')
    t=one(t,'auto start=Clock::now();','std::int64_t solver_ns=0; auto start=Clock::now();')
    t=one(t,'auto plan=ob::solve(rows->r,hits,volume?0:1,slack);','''const auto begin=Clock::now();
                    auto plan = audit::dense ? ob::range(rows->r,hits,volume?0:1,slack,audit::probed)
                                             : ob::solve(rows->r,hits,volume?0:1,slack,audit::probed);
                    solver_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-begin).count();''')
    t=one(t,'<<dt(assembled,done)','<<dt(assembled,done)<<\',\'<<solver_ns<<\',\'<<audit::selection')
    t=one(t,'build_ns,write_ns','build_ns,write_ns,solver_ns,solver')
    return compile_cpp(directory,'paired',t,('-lz',))

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Need assertions')
    with tempfile.TemporaryDirectory()as tmp:
        check(Path(tmp),'--sanitize'in sys.argv)
        exe=build(Path(tmp))
        subprocess.run([str(exe),'--version'],check=True)


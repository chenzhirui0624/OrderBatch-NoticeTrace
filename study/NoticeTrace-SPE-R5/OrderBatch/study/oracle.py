"""Small streaming interface to a separate all-successor implementation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,shutil
from functools import lru_cache

class Oracle:
    def __enter__(self):
        self.dir=TemporaryDirectory(prefix='ordered-reference-')
        driver=shutil.which('clang++')or shutil.which('g++')
        if not driver:raise RuntimeError('A C++17 compiler is needed for direct verification.')
        exe=Path(self.dir.name)/'direct'
        subprocess.run([driver,'-std=c++17','-O3','-Wall','-Wextra','-pedantic',str(Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
        self.proc=subprocess.Popen([str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.checked=0
        return self
    def solve(self,r,w,hits,setup,slack,digit=False):
        assert len(w)==len(r)
        assert not digit or all(j-i<=36 for i,j in enumerate(r))
        head=f'{len(r)} {slack} {len(hits)} {setup} {int(digit)}\n'
        body=''.join(f'{j} {wt}\n'for j,wt in zip(r,w))
        tail=''.join(f'{p[0]} {p[1]} {p[2] if len(p)>2 else 0}\n' for p in hits)
        self.proc.stdin.write((head+body+tail).encode('ascii'))
        self.proc.stdin.flush()
        row=self.proc.stdout.readline()
        if not row:raise RuntimeError('Direct checker did not return a plan.')
        values=tuple(map(int,row.split()))
        self.checked+=1
        return values[0],values[1:]
    def __exit__(self,kind,error,tb):
        self.proc.stdin.close()
        self.proc.stdout.close()
        status=self.proc.wait(timeout=60)
        self.dir.cleanup()
        if not error and status:raise RuntimeError('C++ validation returned '+str(status))


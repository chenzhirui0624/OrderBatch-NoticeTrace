#!/usr/bin/env python3
"""Verify all three evidence modules from this copy. Does not use the network."""
from pathlib import Path
import argparse,hashlib,subprocess,sys

BASE=Path(__file__).resolve().parent

def headers():
    paths=set()
    for line in (BASE/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        h,name=line.split('  ',1)
        f=BASE/name
        if (not f.resolve().is_relative_to(BASE) or not f.is_file() or f.is_symlink()
                or name in paths or hashlib.sha256(f.read_bytes()).hexdigest()!=h):
            raise ValueError('Check failed for '+name)
        paths.add(name)
    print('Matched',len(paths),'stored file digests in the R5 offline archive.',flush=True)

def main():
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--full',action='store_true',help='Re-run deterministic studies and validate native outputs')
    p.add_argument('--strict-native',action='store_true',help='Also require native gzip, index and timezone bytes to agree')
    p.add_argument('--old-tables',action='store_true',help='Check the R4 table source in the earlier ZIP')
    p.add_argument('--node',default='node',help='Path to the Node executable for the JSON consumer')
    q=p.parse_args()
    if not q.full and (q.strict_native or q.old_tables):
        p.error('Use --full with native checks or the older table check.')
    headers()
    for name in ('OrderBatch','Solver-audit','Prices'):
        print('\nChecking',name,flush=True)
        cmd=[sys.executable,'-B','verify.py']
        if q.full:
            cmd+=['--full']
            if name=='OrderBatch':
                cmd+=['--node',q.node]
                if q.strict_native:cmd+=['--strict-native']
                if q.old_tables:cmd+=['--old-tables']
            if name=='Solver-audit' and q.strict_native:cmd+=['--strict']
        subprocess.run(cmd,cwd=BASE/name,check=True)
    headers()
    if q.full:print('All deterministic comparisons passed. Timings were aggregated from the archived runs.')
    else:print('All recorded checks passed. Run --full to regenerate the deterministic comparisons.')

if __name__=='__main__':main()


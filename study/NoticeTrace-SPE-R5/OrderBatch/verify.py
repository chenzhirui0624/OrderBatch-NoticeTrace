#!/usr/bin/env python3
"""Read-only checks and deterministic reconstruction. Timing is never compared by equality."""
from pathlib import Path
import argparse,contextlib,csv,gzip,hashlib,io,json,os,platform,shutil,subprocess,sys,tempfile,zipfile

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'study'))
from shared import read_csv,sha,PROJECTS,data
from summary import aggregate,serialize
OLD='NoticeTrace-SPE-R4-replication-candidate.zip'
DIGEST='5dbca4ef2ab148cc6eb85f3d5c153fc93e0267fc1c2d94189d5e01c7ad85cd15'


def inventory(dir0):
    listing=dir0/'SHA256SUMS.txt'
    if not listing.exists():raise RuntimeError('Missing '+listing.name)
    count=0
    for line in listing.read_text(encoding='utf8').splitlines():
        h,t=line.split('  ',1)
        f=dir0/t
        if not f.is_file()or f.is_symlink()or not f.resolve().is_relative_to(dir0.resolve())or sha(f.read_bytes())!=h:
            raise ValueError('Manifest mismatch '+t)
        count+=1
    print('Verified',count,'file digests in',dir0.name,flush=True)


def compare(old,new,name):
    original=old/name
    recent=new/name
    if original.read_bytes()==recent.read_bytes():
        print('identical',name,flush=True)
        return
    if name not in ('consumers.csv','native.csv','writer.csv'):
        raise AssertionError('deterministic mismatch in '+name)
    # Different zlib/zic versions can change compressed content, a payload
    # budget and compressed sizes. Never silently declare full equivalence.
    left,right=map(read_csv,(original,recent))
    assert len(left)==len(right)
    if name=='consumers.csv':
        keep=('project','version','mode','reference','consumer')
    elif name=='writer.csv':
        keep=('project','version','method','step','total','groups','calls','volume',
              'raw_keys','matches','threshold','sweeps','repairs','input_sha256',
              'max_raw','weighted_raw','end_sha256')
    else:
        keep=('project','version','mode','method','records','total','identity')
    diffs=0
    for a,b in zip(left,right):
        assert all(a[k]==b[k]for k in keep),(name,a['project'],a['version'])
        if name=='native.csv' and (a['mode']=='age' or a['project']in ('flask','pytest')):
            assert all(a[k]==b[k]for k in ('calls','volume','end_sha256','cuts'))
        diffs+=a!=b
    print('PLATFORM DIFFERENCE',name,diffs,'rows. Core identity checks passed. Compare compressed '
          'sizes, payload-capped decisions or compiler output in the original environment.',flush=True)
    return name


def command(path,*args):
    print('Running',path.name,*[Path(str(t)).name for t in args],flush=True)
    subprocess.run([sys.executable,'-B',str(path),*map(str,args)],cwd=path.parent,check=True)


def full(args,work):
    expected=ROOT/'results'
    new=work/'rerun'
    new.mkdir()
    arch=args.archive.resolve()
    if sha(arch.read_bytes())!=DIGEST:raise ValueError('Unexpected R4 ZIP')
    with zipfile.ZipFile(arch)as pack:
        assert pack.testzip()is None
        for it in pack.namelist():
            if not (work/it).resolve().is_relative_to(work):raise ValueError(it)
        pack.extractall(work)
    base=work/'NoticeTrace-R4'
    command(base/'verify.py',*(['--tables']if args.old_tables else []))
    print('Running all R5 tests',flush=True)
    subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','tests','-v'],cwd=ROOT,check=True)
    allfiles=[]
    def step(script,*options,files):
        command(ROOT/'study'/(script+'.py'),*options)
        for file in files:
            note=compare(expected,new,file+'.csv')
            if note:allfiles.append(note)
    dest=['--out',new]
    old=['--r4',base]+dest
    fixtures=['--fixtures',args.fixtures.resolve()]+dest
    step('wire',*old,files=['wire'])
    step('repeat',*old,files=['repeat'])
    step('guard4',*old,files=['guard4'])
    step('guard',*old,files=['guard'])
    step('feedback',new/'feedback.csv',files=['feedback'])
    step('transfer',*dest,files=['transfer'])
    step('probe',*dest,files=['probe'])
    step('native',*fixtures,'--structure',new,'--node',args.node,files=['native','consumers'])
    step('writer',*fixtures,files=['writer'])
    step('rollback',*fixtures,files=['rollback'])
    for k in ('volume','prices','unit'):
        step('exhaust',k,new/('small_'+k+'.csv'),files=['small_'+k])
    step('bands_check',new/'small_bands.csv',files=['small_bands'])
    if allfiles:
        print('Structural assertions passed with file-level differences:',', '.join(allfiles))
        if args.strict_native:raise SystemExit('Strict equality requested')
    else:
        print('All 15 deterministic study files are byte-identical.',flush=True)


def main():
    if not __debug__:raise RuntimeError('Do not disable assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full',action='store_true',help='Recompute every deterministic R5 output')
    parser.add_argument('--archive',type=Path,default=ROOT.parent/OLD)
    parser.add_argument('--fixtures',type=Path,default=ROOT.parent/'Native-fixtures')
    parser.add_argument('--node',default='node')
    parser.add_argument('--strict-native',action='store_true',help='Require exact gzip streams and zic trees')
    parser.add_argument('--old-tables',action='store_true',help='Also check R4 frozen Word rows. Requires R4 Python packages.')
    args=parser.parse_args()
    if args.old_tables and not args.full:parser.error('Specify --full --old-tables')
    inventory(ROOT)
    assert sha((ROOT/'protocol/DESIGN.md').read_bytes())=='1998df621edb9f6be5852675f542f439798d93d1e365f693cfcc8ae63043ea47'
    assert sha((ROOT/'protocol/TOOL.md').read_bytes())=='d0142ee3cb740fe8eba1386c5f2f4a32451391324740c07f66ec81ace7a6fbd4'
    for name in PROJECTS:data(name)
    for r in read_csv(ROOT/'provenance/notices.csv'):
        assert sha((ROOT/'provenance/notices'/r['file']).read_bytes())==r['sha256']
    assert (ROOT/'results/summary.json').read_text(encoding='utf8')==serialize(aggregate(ROOT/'results'))
    if args.fixtures.exists():
        for row in read_csv(ROOT/'inputs/fixtures.csv'):
            b=(args.fixtures/row['filename']).read_bytes()
            assert len(b)==int(row['bytes'])and sha(b)==row['sha256']
    if args.archive.exists():assert sha(args.archive.read_bytes())==DIGEST
    print('R5 counts, distributions, trial totals and cuts checked against recorded rows.',flush=True)
    if args.full:
        with tempfile.TemporaryDirectory(prefix='NoticeTrace R5 offline ')as work:full(args,Path(work).resolve())
    inventory(ROOT)
    print('Done. No network access or new measurement claims.')


if __name__=='__main__':main()

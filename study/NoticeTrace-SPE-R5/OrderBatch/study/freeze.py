"""Build record sequences and minimal native fixtures from local release caches.

One token per distinct line (gzip) or object id (Git) within a project. Tokens
are interned using exact comparisons. CRC is used only by the cut heuristic.
"""
import argparse, collections, csv, hashlib, json, os, re, subprocess, tempfile, zlib
from pathlib import Path
import gzip
from acquire import PROJECTS, ZONES, TAGS, archive_records, git_records, git, sha

def write_csv(path,entries):
    with path.open('x',encoding='utf-8',newline='')as f:
        w=csv.DictWriter(f,list(entries[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(entries)

def json_write(path,data):
    raw=json.dumps(data,separators=(',',':'),ensure_ascii=True,sort_keys=True).encode()
    with path.open('xb') as dst:
        with gzip.GzipFile(filename='',fileobj=dst,mode='wb',mtime=0,compresslevel=9) as z:
            z.write(raw)

def freeze(base,inputs,fixtures):
    inputs.mkdir(exist_ok=True,parents=True)
    fixtures.mkdir(exist_ok=True,parents=True)
    allrows=[]
    def make(name,records):
        blob=name in PROJECTS
        weights=[]
        marks=[]
        intern={}
        snapshots=[]
        for info,raw in records:
            assert info['project']==name
            items=raw if blob else [(k,len(k))for k in raw.splitlines(keepends=True)]
            token=[]
            for part,size in items:
                k=part.encode('ascii') if blob else part
                # Default git cat-file header, body, and separator LF.
                volume=(len(k)+6+len(str(size))+1+size+1 if blob else size)
                ix=intern.get(k)
                if ix is None:
                    ix=len(intern)
                    intern[k]=ix
                    marks.append(zlib.crc32(k))
                    weights.append(volume)
                assert weights[ix]==volume
                token.append(ix)
            assert token
            extra=len(token)-len(set(token))
            snapshots.append(dict(version=info['version'],tokens=token))
            allrows.append(dict(**info,records=len(token),distinct=len(token)-extra,
                                repeated=extra,volume=sum(weights[t]for t in token)))
        data={'project':name,'format':'git'if blob else'gzip','snapshots':snapshots,'weight':weights,'mark':marks}
        if blob:data['oid']=[k.decode('ascii')for k in intern]
        json_write(inputs/(name+'.json.gz'),data)
        print(name,len(snapshots),'snapshots',len(intern),'distinct tokens',len(weights),'weights',flush=True)
        if blob:
            # Selected public blobs only. No refs, branches or commit histories.
            pack=git(base/'git'/(name+'.git'),'-c','pack.threads=1','pack-objects','--stdout',
                     stdin=b''.join(k+b'\n' for k in intern))
            assert pack.startswith(b'PACK') and int.from_bytes(pack[8:12],'big')==len(intern)
            with (fixtures/(name+'.pack')).open('xb')as f:
                f.write(pack)
        else:
            # Losslessly retain line endings, invalid UTF-8 or binary anomalies.
            with (fixtures/(name+'.lines.gz')).open('xb')as dst:
                with gzip.GzipFile(filename='',fileobj=dst,mode='wb',mtime=0,compresslevel=9)as z:
                    for k in intern:
                        z.write(k)
    for name in PROJECTS:
        tagfile=base/'sources'/(name+'.tags')
        if tagfile.is_file():
            listed={x.split('\t')[1].split('/')[-1]:x.split('\t')[0]for x in tagfile.read_text().splitlines()}
            current=dict(x.split() for x in git(base/'git'/(name+'.git'),'for-each-ref','--format=%(refname:strip=2) %(objectname)','refs/tags').decode().splitlines())
            assert all(current.get(k)==v for k,v in listed.items()if TAGS.fullmatch(k)),name
        make(name,git_records(base,name))
    releases=collections.defaultdict(list)
    for info,body in archive_records(base):
        releases[info['project']].append((info,body))
    for name in ['tz','mime']:
        make(name,releases[name])
    write_csv(inputs/'versions.csv',allrows)
    print('Sources',len(allrows),collections.Counter(r['project'] for r in allrows))
    write_csv(inputs/'native_fixtures.csv',[{'filename':f.name,'bytes':f.stat().st_size,'sha256':sha(f.read_bytes())}
                                             for f in sorted(fixtures.iterdir())if f.suffix in ('.pack','.gz')])

if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions.')
    parser=argparse.ArgumentParser()
    for k in ['base','inputs','fixtures']:parser.add_argument(k,type=Path)
    b=parser.parse_args()
    freeze(b.base,b.inputs,b.fixtures)


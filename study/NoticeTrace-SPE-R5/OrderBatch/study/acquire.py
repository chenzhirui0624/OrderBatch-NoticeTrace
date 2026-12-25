"""Public archive reader for the selected dates. No repository checkout, imports or package installs.
The main offline verifier does not call this program. Use it only for independent source checks.
"""
from pathlib import Path
import base64, csv, datetime as dt, gzip, hashlib, io, json, os, re, subprocess, sys, tarfile, time
from urllib.parse import urlparse
ARCHIVE = 'https://data.iana.org/time-zones/releases/'
MIME = 'https://registry.npmjs.org/mime-db'
PROJECTS = {'flask': 'pallets/flask','pytest':'pytest-dev/pytest'}
ZONES = ('africa','antarctica','asia','australasia','europe','northamerica','southamerica','etcetera')
TAGS = re.compile(r'[0-9]+\.[0-9]+(?:\.[0-9]+)?')
HTTP_CAT = 'release_inputs'
def sha(data):
    return hashlib.sha256(data).hexdigest()
def git(repo,*args,stdin=None):
    env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_NOSYSTEM='1',
             GIT_OPTIONAL_LOCKS='0',GIT_NO_REPLACE_OBJECTS='1',LC_ALL='C')
    return subprocess.check_output(['git','--git-dir='+str(repo),'-c','credential.helper=',*args],input=stdin,env=env)
def request(url,path):
    if path.is_file():
        return path.read_bytes()
    if not url.startswith('https://') or urlparse(url).netloc not in ('data.iana.org','registry.npmjs.org'):
        raise ValueError(url)
    path.parent.mkdir(exist_ok=True,parents=True)
    for delay in [0.9,8,24]:
        time.sleep(delay)
        v=subprocess.run(['curl','--proto','=https','--compressed','--max-time','65','--connect-timeout','15','-sS','-A','OrderedBatching/1.0 (archival release comparison)','-w','\n%{http_code}',url],capture_output=True)
        data,sep,status=v.stdout.rpartition(b'\n')
        if status in (b'429',b'401',b'403'):
            raise SystemExit('Access limited. Stopped at '+url)
        if not v.returncode and status==b'200' and data:
            path.write_bytes(data)
            return data
        if not v.returncode and status not in (b'502',b'503',b'504'):
            raise SystemExit('HTTP '+str(status)+' for '+url)
    raise SystemExit('Request failed. No more retries for '+url)
def available(directory):
    path=directory/'sources'
    tz=request(ARCHIVE,path/'tz.html').decode()
    versions=sorted(set(re.findall(r'href="tzdata(20(?:1[89]|2[0-5])[a-z])\.tar\.gz"',tz)))
    if not versions:raise ValueError('No timezone releases found')
    for v in versions:
        yield 'tz',v,'',ARCHIVE+'tzdata'+v+'.tar.gz',''
    mime=json.loads(request(MIME,path/'mime-db.json'))
    for v in sorted(mime['versions'],key=mime['time'].__getitem__):
        if TAGS.fullmatch(v)and '2018'<=mime['time'][v]<'2026':
            d=mime['versions'][v]['dist']
            yield 'mime',v,mime['time'][v],d['tarball'],d['integrity']
def source_text(kind,v,data):
    if len(data)>10_000_000:raise ValueError('Oversized archive')
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz')as arc:
        def load(name):
            m=arc.getmember(name)
            if not m.isfile() or m.size>5_000_000:raise ValueError(name)
            return arc.extractfile(m).read()
        if kind=='tz':
            if 'version'in arc.getnames():
                assert load('version').decode().strip()==v
            parts=[load(n)for n in ZONES]
            assert all(c.endswith(b'\n') for c in parts)
            return b''.join(parts)
        assert kind=='mime'and json.loads(load('package/package.json'))['version']==v
        result=load('package/db.json')
        assert isinstance(json.loads(result),dict)
        return result
def archive_records(root,online=False):
    for name,v,tstamp,url,sri in available(root):
        dest=root/HTTP_CAT/(name+'-'+v+'.tgz')
        data=request(url,dest)if online else dest.read_bytes()
        if sri:
            assert sri=='sha512-'+base64.b64encode(hashlib.sha512(data).digest()).decode()
        raw=source_text(name,v,data)
        assert raw.splitlines(keepends=True) and b''.join(raw.splitlines(keepends=True))==raw
        meta={'project':name,'version':v,'time_utc':tstamp,'origin':url,'commit':'','source_sha256':sha(data),'input_sha256':sha(raw)}
        yield meta,raw
def git_records(root,name):
    folder=root/'git'/(name+'.git')
    refs=git(folder,'for-each-ref','--format=%(refname:strip=2)','refs/tags').decode().splitlines()
    chosen=[]
    for ver in refs:
        if not TAGS.fullmatch(ver):continue
        output=git(folder,'show','--no-patch','--format=%ct %H','refs/tags/'+ver+'^{commit}').decode().strip()
        epoch,rev=output.split()
        when=dt.datetime.fromtimestamp(int(epoch),dt.timezone.utc).isoformat().replace('+00:00','Z')
        if '2018'<=when<'2026':
            chosen.append((when,ver,rev))
    seen=set()
    for when,v,rev in sorted(chosen):
        if rev in seen:continue
        seen.add(rev)
        tree=git(folder,'ls-tree','-r','-z','-l',rev)
        entries=[]
        for row in tree.split(b'\0')[:-1]:
            spec,path=row.split(b'\t',1)
            mode,kind,oid,size=spec.split()
            if kind==b'blob':
                entries.append((oid.decode('ascii'),int(size)))
        assert entries
        url='https://github.com/'+PROJECTS[name]+'/tree/'+rev
        material=''.join('%s %d\n'%p for p in entries).encode()
        meta={'project':name,'version':v,'time_utc':when,'origin':url,'commit':rev,
              'source_sha256':sha(tree),'input_sha256':sha(material)}
        yield meta,entries
if __name__=='__main__':
    if not __debug__:raise SystemExit('Use assertions.')
    if sys.argv[1:3]!=['--online','--public-releases'] or len(sys.argv)!=4:
        raise SystemExit('To download public release archives, run acquire.py --online --public-releases NEW_CACHE_DIRECTORY')
    base=Path(sys.argv[3]).resolve()
    for meta,raw in archive_records(base,True):
        print(meta['project'],meta['version'],meta['source_sha256'],len(raw),flush=True)

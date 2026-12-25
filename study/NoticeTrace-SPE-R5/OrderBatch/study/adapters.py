"""Real byte-level adapters and checks. No project code is run or checked out."""
from shared import *
import re,shutil,subprocess,tempfile
from contextlib import contextmanager


def fixtures_ok(folder):
    for row in read_csv(APP/'inputs/native_fixtures.csv'):
        blob=(folder/row['filename']).read_bytes()
        if len(blob)!=int(row['bytes']) or sha(blob)!=row['sha256']:
            raise ValueError('Unexpected fixture '+row['filename'])


class GitStream:
    """Read full, preidentified blob frames. Use a new local object store."""
    def __init__(self,folder,name,obj,base):
        self.w=obj['weight']
        self.oid=[t.encode('ascii')for t in obj['oid']]
        assert all(re.fullmatch(b'[0-9a-f]{40}',k) for k in self.oid)
        assert list(map(zlib.crc32,self.oid))==obj['mark']
        self.cmd=[b'contents '+t+b'\n' for t in self.oid]
        target=base/'objects.git'
        env={k:v for k,v in os.environ.items()if not k.startswith('GIT_')}
        env.update(GIT_TERMINAL_PROMPT='0',GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_NOSYSTEM='1',
                   GIT_NO_REPLACE_OBJECTS='1',LC_ALL='C')
        self.env=env
        self.git=['git','--git-dir='+str(target)]
        subprocess.run(['git','init','--bare','--object-format=sha1','-q',str(target)],
                       env=env,check=True,timeout=60)
        with (folder/(name+'.pack')).open('rb')as pack:
            subprocess.run(self.git+['index-pack','--stdin','--strict'],stdin=pack,stdout=subprocess.PIPE,
                           env=env,check=True,timeout=120)
        self.proc=None

    def fresh(self,x):
        """Reference protocol, fresh process. Validate every frame and object."""
        stdin=b''.join(self.oid[k]+b'\n'for k in x)
        buf=subprocess.check_output(self.git+['cat-file','--batch'],input=stdin,
                                    env=self.env,timeout=60)
        a=0
        manifest=[]
        for k in x:
            b=a+self.w[k]
            hdr,sep,body=buf[a:b].partition(b'\n')
            oid,kind,num=hdr.split()
            assert oid==self.oid[k] and kind==b'blob' and sep and body[-1:]==b'\n'
            assert int(num)==len(body)-1 and num==str(len(body)-1).encode()
            assert hashlib.sha1(b'blob '+num+b'\0'+body[:-1]).hexdigest().encode('ascii')==oid
            manifest.extend((oid,b' ',num,b'\n'))
            a=b
        assert a==len(buf)
        return buf,sha(b''.join(manifest))

    def start(self):
        self.proc=subprocess.Popen(self.git+['cat-file','--batch-command','--buffer'],
                                  stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=self.env)
    def __call__(self,g):
        expected=sum(self.w[k]for k in g)
        command=b''.join(self.cmd[k]for k in g)+b'flush\n'
        self.proc.stdin.write(command)
        self.proc.stdin.flush()
        buf=self.proc.stdout.read(expected)
        if len(buf)!=expected:raise RuntimeError('Truncated Git output')
        return buf
    def close(self):
        if not self.proc:return
        self.proc.stdin.close()
        try:
            extra=self.proc.stdout.read(1)
            self.proc.stdout.close()
            status=self.proc.wait(timeout=30)
            if status or extra:raise RuntimeError('Trailing Git data')
        finally:
            if self.proc.poll()is None:
                self.proc.kill()
                self.proc.wait(timeout=30)


class Members:
    def __init__(self,folder,name,obj,base):
        buf=gzip.decompress((folder/(name+'.lines.gz')).read_bytes())
        w=obj['weight']
        assert sum(w)==len(buf)
        self.keys=[buf[a:b]for a,b in zip(accumulate([0]+w),accumulate(w))]
        assert list(map(zlib.crc32,self.keys))==obj['mark'] and len(set(self.keys))==len(w)
    def fresh(self,x):
        buf=b''.join(self.keys[k]for k in x)
        return buf,sha(buf)
    def start(self):pass
    def __call__(self,g):
        return gzip.compress(b''.join(self.keys[k]for k in g),compresslevel=6,mtime=0)
    def close(self):pass


@contextmanager
def open_source(folder,name,obj,snaps):
    """Produce reference digests before any wall-time comparison."""
    with tempfile.TemporaryDirectory(prefix='batch-io-')as tmp:
        source=(GitStream if name in GIT else Members)(folder,name,obj,Path(tmp))
        rows=[r for r in read_csv(APP/'inputs/versions.csv')if r['project']==name]
        expected={}
        for info,(v,x) in zip(rows,snaps):
            buf,signature=source.fresh(x)
            assert info['input_sha256']==signature and len(buf)==int(info['volume'])
            expected[v]=sha(buf)
        source.start()
        try:
            yield source,expected
        finally:
            source.close()


def standard_check(name,raw,out,node='node'):
    """External consumers, outside timed paths. Record comparable outputs."""
    decoded=subprocess.check_output(['gzip','-dc'],input=out,timeout=45)
    assert raw==decoded
    if name=='tz':
        def compile_tz(blob):
            with tempfile.TemporaryDirectory(prefix='batch-tz-')as work:
                target=Path(work)
                ans=subprocess.run(['zic','-d',str(target),'-'],input=blob,check=True,
                                   capture_output=True,timeout=60)
                files=sorted(path for path in target.rglob('*')if path.is_file())
                assert files and all(path.read_bytes().startswith(b'TZif')for path in files)
                pairs=[(f.relative_to(target).as_posix(),sha(f.read_bytes()))for f in files]
                return len(pairs),sha(json.dumps(pairs).encode('ascii')),sha(ans.stderr)
        first=compile_tz(raw)
        second=compile_tz(decoded)
        assert first==second
        return dict(consumer='gzip + zic',entries=first[0],consumer_sha256=first[1],diagnostics=first[2])
    assert name=='mime'
    program="""const zlib=require('node:zlib'),crypto=require('node:crypto'),fs=require('node:fs');
const buf=zlib.gunzipSync(fs.readFileSync(0));
const obj=JSON.parse(buf.toString('utf8'));
process.stdout.write(JSON.stringify([Object.keys(obj).length,crypto.createHash('sha256').update(buf).digest('hex')]));"""
    count,digest=json.loads(subprocess.check_output([node,'-e',program],input=out,timeout=30))
    assert digest==sha(raw)and count==len(json.loads(raw))
    return dict(consumer='gzip + Node.js gunzipSync and JSON.parse',entries=count,consumer_sha256=digest,diagnostics='')

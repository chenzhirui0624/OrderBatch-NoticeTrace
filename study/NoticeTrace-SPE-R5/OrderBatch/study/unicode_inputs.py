"""Optional public data refresh. No network in the reproduction path."""
from pathlib import Path
import csv,gzip,hashlib,subprocess,sys,time
from shared import APP,read_csv,sha,write

UCD=('11.0.0','12.0.0','12.1.0','13.0.0','14.0.0','15.0.0','15.1.0','16.0.0','17.0.0')
BASE='https://www.unicode.org/'


def obtain(url,path):
    if path.exists():return path.read_bytes()
    time.sleep(1)
    response=subprocess.run(['curl','--proto','=https','--max-time','70','--connect-timeout','15',
                             '-sS','--fail','-A','OrderedBatching/1.0 (archival software release study)',url],
                             stdout=subprocess.PIPE,check=True)
    path.write_bytes(response.stdout)
    return response.stdout


def pack(local,dest,inputs):
    local.mkdir(exist_ok=True,parents=True)
    dest.mkdir(exist_ok=True,parents=True)
    inputs.mkdir(exist_ok=True,parents=True)
    notice=obtain(BASE+'license.txt',local/'Unicode-LICENSE.txt')
    assert b'COPYRIGHT AND PERMISSION NOTICE'in notice
    (dest/'Unicode-LICENSE.txt').write_bytes(notice)
    rows=[]
    total=[]
    for ver in UCD:
        url=BASE+'Public/'+ver+'/ucd/UnicodeData.txt'
        buf=obtain(url,local/('ucd-'+ver+'.txt'))
        lines=buf.splitlines(keepends=True)
        assert not buf.count(b'\r') and len(lines)>10000
        assert all(line.count(b';')==14 and line.endswith(b'\n') for line in lines)
        codes=[int(line.split(b';')[0],16)for line in lines]
        assert codes==sorted(set(codes))
        total.append(buf)
        rows.append(dict(project='ucd',version=ver,origin=url,input_sha256=sha(buf),volume=len(buf),
                         records=len(lines),distinct=len(set(lines)),max_line=max(map(len,lines))))
        print(ver,len(buf),len(lines),sha(buf),flush=True)
    write(inputs/'unicode.csv',rows)
    with (dest/'UnicodeData.gz').open('xb')as f:
        with gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0,compresslevel=9)as z:
            for buf in total:z.write(buf)


def read_ucd(fixtures):
    data=gzip.decompress((fixtures/'UnicodeData.gz').read_bytes())
    a=0
    rows=read_csv(APP/'inputs/unicode.csv')
    assert list(UCD)==[r['version']for r in rows]
    for r in rows:
        b=a+int(r['volume'])
        buf=data[a:b]
        assert sha(buf)==r['input_sha256'] and buf.count(b'\n')==int(r['records'])
        yield r['version'],buf
        a=b
    assert a==len(data)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:2]!=['--online']or len(sys.argv)!=5:
        raise SystemExit('Usage: unicode_inputs.py --online new_cache_dir fixtures_dir inputs_dir')
    pack(*map(Path,sys.argv[2:]))

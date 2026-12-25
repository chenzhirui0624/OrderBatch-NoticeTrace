"""Recreate every R5 aggregate from single-decision records. No inference across releases."""
from shared import *
from statistics import quantiles,median
import argparse,itertools,math


def S(r,k):return sum(int(t[k])for t in r)
def Max(r,k):return max(int(t[k])for t in r)
def subset(rows,**want):
    return [r for r in rows if all(str(r[k])==str(v)for k,v in want.items())]
def paired(rows,a,b):
    d=[int(r[a])-int(r[b])for r in rows]
    return [sum(u<0 for u in d),d.count(0),sum(u>0 for u in d)]
def savings(a,b):return 100.0*(1-b/a)
def quarts(vals):
    return [round(x,6)for x in quantiles(vals,n=4,method='inclusive')]
def totals(times,k='rep'):
    out=defaultdict(int)
    for r in times:out[int(r[k])]+=int(r['ns'])
    assert sorted(out)==list(range(1,8)) and min(out.values())>0
    return [out[i]/1e6 for i in range(1,8)]
def metrics(rows,a='count',b='fixed'):
    x,y,z=[S(rows,k+'_volume')for k in ('count','fixed','own')]
    d=dict(n=len(rows),repeat=sum(1 for r in rows if r['records']!=r['distinct']),
           records=S(rows,'records'),distinct=S(rows,'distinct'),total=S(rows,'total'),
           overlap=S(rows,'count_overlap'),hits=sum(1 for r in rows if int(r['count_matches'])>0),
           fixed_changed=S(rows,'fixed_changed'),own_changed=S(rows,'own_changed'),same_cache=S(rows,'same_cache'),
           fixed_save=savings(x,y),own_save=savings(x,z))
    for k in ('count','fixed','own'):
        for f in ('volume','groups','calls','matches','repairs'):
            d[k+'_'+f]=S(rows,k+'_'+f)
    for k in ('fixed','own'):
        d[k+'_outcomes']=paired(rows,k+'_volume','count_volume')
        d[k+'_calls_outcomes']=paired(rows,k+'_calls','count_calls')
    assert d['fixed_outcomes'][-1]==d['fixed_calls_outcomes'][0]==0
    return d
def group_history(table):
    final={}
    for name in PROJECTS:
        sub=subset(table,project=name)
        ar=subset(sub,primary=1)
        d=metrics(ar)
        win=[r for r in ar if r['count_overlap']=='1']
        d['overlap_only']=metrics(win)
        d['no_overlap']=metrics([r for r in ar if r['count_overlap']=='0'])
        d['changes']=[]
        for x in ar:
            d['changes'].append([x['version']]+[int(x[f])for f in
                ('records','count_matches','count_overlap','count_volume','fixed_volume','own_volume',
                 'count_calls','fixed_calls','own_calls')])
        final[name]=d
    return final
def aggregate(root):
    get=lambda k:read_csv(root/(k+'.csv'))
    res={}
    res['small']={}
    for name in ['unit','volume','prices','bands']:
        rows=get('small_'+name)
        keys=[k for k in rows[0]if k not in ('profile','n','cuts_sha256')]
        res['small'][name]={k:S(rows,k)for k in keys}
    rows=get('transfer')
    assert len(rows)==219*18 and S(rows,'primary')==219
    res['primary']=group_history(rows)
    q=[r for r in rows if r['primary']=='1']
    res['cut_outcomes']={k:dict(zip(['wins','ties','losses'],paired(q,k+'_volume','count_volume'))) for k in ('fixed','own')}
    res['sensitivity']=[]
    for name in PROJECTS:
        base=cap_for(name)
        for cap,depth,slack in itertools.product((base//2,base,2*base),(1,4),(0,2,8)):
            part=subset(rows,project=name,limit=cap,depth=depth,slack=slack)
            z=metrics(part)
            res['sensitivity'].append(dict(project=name,cap=cap,depth=depth,slack=slack,**z))
    assert len(res['sensitivity'])==72
    res['wire']={}
    for kind in ['CR','MED']:
        data0=subset(get('wire'),service=kind)
        assert len(data0)==501
        assert all(r['direct_bytes']==r['banded_cost']and
                   digest(list(map(int,r['direct_cuts'].split('.'))))==r['banded_ends']for r in data0)
        ks=['unit_bytes','affine_bytes','direct_bytes','unit_calls','affine_calls','direct_calls',
            'unit_changed','affine_changed','gap','overlap']
        val={k:S(data0,k) for k in ks}
        val.update(different=paired(data0,'direct_bytes','unit_bytes'),large_calls=paired(data0,'direct_calls','unit_calls'),
               ratio=savings(val['unit_bytes'],val['direct_bytes']),cases=len(data0),
               lower_gap=sum(int(r['gap'])>0 for r in data0))
        val['overlap_only']={k:S(subset(data0,overlap=1),k)for k in ks}
        res['wire'][kind]=val
    timings=get('native_times')
    obs=get('native')
    outputs=get('writer')
    ends=get('writer_times')
    phases=get('writer_phases')
    res['native']={}
    res['writer']={}
    assert len(timings)==10304 and len(obs)==2725 and len(get('consumers'))==122
    assert len(ends)==126 and len(outputs)==420 and len(phases)==2940
    for src,rec,times,profiles,rk in [('native',obs,timings,PROJECTS,'repetition'),
                                  ('writer',outputs,ends,('tz','mime','ucd'),'rep')]:
        for name in profiles:
            block=subset(rec,project=name)
            methods=list(dict.fromkeys(u['method']for u in block))
            info={}
            for m in methods:
                part=subset(block,method=m)
                if src=='native':
                    primary=subset(part,mode='age')
                    limited=subset(part,mode='bytes')
                else:
                    primary=part
                ts=subset(times,project=name,method=m)
                shot=totals(ts,rk)
                assert len(ts)==7*(len(primary)if src=='native'else 1)
                val={k:S(primary,k)for k in ['total','calls','volume','emitted']}
                val.update(n=len(primary),ms=quarts(shot),round_ms=shot)
                if src=='native':
                    assert not limited or len(limited)==len(primary)
                    val.update(peak=Max(primary,'after'),peak_entries=Max(primary,'entries'),
                           budget=int(limited[0]['budget'])if limited else None,limited=S(limited,'volume')if limited else None,
                           limited_calls=S(limited,'calls')if limited else None,limited_peak=Max(limited,'after') if limited else None)
                    if m in ('count','volume'):
                        ref=res['primary'][name]
                        target='count'if m=='count'else'own'
                        assert val['volume']==ref[target+'_volume'] and val['calls']==ref[target+'_calls']
                else:
                    p=subset(phases,project=name,method=m)
                    assert len(p)==len(primary)*7
                    val.update(index=S(primary,'index_bytes'),written=val['emitted']+S(primary,'index_bytes'),
                           maximum=Max(primary,'max_raw'),expected=S(primary,'weighted_raw')/S(primary,'total'),
                           stored=Max(primary,'stored'),raw_keys=Max(primary,'raw_keys'),groups=S(primary,'groups'),
                           combined=max(int(x['raw_keys'])+int(x['stored'])for x in primary),
                           phases={k:quarts([S(subset(p,rep=j),k)/1e6 for j in range(1,8)]) for k in
                                   ['read_ns','plan_ns','build_ns','write_ns']})
                    if name in ('tz','mime'):
                        old=res['native'][name][m]
                        assert val['calls']==old['calls'] and val['volume']==old['volume']
                info[m]=val
            for m,val in info.items():
                for baseline in ['single','count','fill','landmark','local']:
                    cmp=info[baseline]
                    stats=dict(volume_pct=savings(cmp['volume'],val['volume']),
                               speed=cmp['ms'][1]/val['ms'][1],
                               time_pct=savings(cmp['ms'][1],val['ms'][1]),
                               paired_wins=sum(y<x for x,y in zip(cmp['round_ms'],val['round_ms'])))
                    if src=='writer':stats['space_pct']=-savings(cmp['written'],val['written'])
                    val['vs_'+baseline]=stats
            res[src][name]=info
    res['probes']=[]
    pr=get('probe')
    tr=get('probe_times')
    assert len(pr)==1314 and len(tr)==21462
    for obj,s in itertools.product(['count','fixed'],(2,8,32)):
        rows=subset(pr,objective=obj,slack=s)
        hits=[e for e in rows if int(e['matches'])]
        assert len(rows)==219 and len(hits)==198
        ts=subset(tr,objective=obj,slack=s)
        mt={k:quarts(totals(subset(ts,method=k)))for k in dict.fromkeys(e['method']for e in ts)}
        res['probes'].append(dict(objective=obj,slack=s,n=len(rows),hits=len(hits),saturation=S(hits,'saturated'),
                           sparse=S(hits,'sparse'),bounded=S(hits,'bounded'),ms=mt))
    hist=get('guard')
    ht=get('guard_times')
    pilot=get('repeat')
    pt=get('repeat_times')
    assert len(hist)==len(pilot)==14400 and len(ht)==7920 and len(pt)==3168
    assert all(a['all']==b['saved']and all(a[k]==b[k]for k in
          ('source','mode','service','depth','step','revision','event','records','matches','cuts','misses'))
               for a,b in zip(hist,pilot))
    earlier=get('guard4')
    ht4=get('guard4_times')
    assert len(ht4)==6336 and len(earlier)==14400
    assert all(all(a[k]==v for k,v in b.items())for a,b in zip(hist,earlier))
    res['guard']=[]
    for mode,depth in itertools.product(('frozen','clock'),(1,4,16)):
        q=subset(hist,mode=mode,depth=depth)
        t=subset(ht,mode=mode,depth=depth)
        u=subset(pt,mode=mode,depth=depth)
        assert len(q)==2400
        used=subset(q,surviving=1)
        g={k:S(q,k)for k in ['misses','overlap','all','same','either','surviving','sent']}
        g.update(mode=mode,depth=depth,saved_misses=S(used,'misses'),overlap_used=S(used,'overlap'),
                 nonfill=S(used,'different'),extra=sum(int(r['extra'])>0 for r in used),
                 pattern_same_all=sum(r['same']==r['all']=='1'for r in q),
                 unchanged=sum(r['event']=='unchanged'for r in q))
        g['ms']={}
        for rule in ['never','same','all','either','surviving']:
            v=subset(t,rule=rule)
            assert len(v)==11*24
            g['ms'][rule]=quarts([S(subset(v,rep=j),'ns')/1e6 for j in range(1,12)])
        g['pilot']=[quarts([S(subset(u,rep=j,reuse=flag),'ns')/1e6 for j in range(1,12)])for flag in (0,1)]
        g['four']={}
        for rule in ['never','same','all','surviving']:
            v=subset(ht4,mode=mode,depth=depth,rule=rule)
            g['four'][rule]=quarts([S(subset(v,rep=j),'ns')/1e6 for j in range(1,12)])
        assert g['all']+g['same']-g['pattern_same_all']==g['either']
        res['guard'].append(g)
    fb=get('feedback')
    assert len(fb)==2880 and S(fb,'lookups')==461760
    res['feedback']=dict(runs=len(fb),steps=S(fb,'lookups'))
    roll=get('rollback')
    assert len(roll)==96 and len({r['raw_sha256']for r in roll})==1
    assert {r['chronological']for r in roll}=={'2022f|2022g|2023a|2023b'}
    res['rollback']=[]
    for pair in sorted(set(r['history']for r in roll)):
        block=subset(roll,history=pair)
        one,two=[subset(block,slack=k,method='volume')[0]for k in [0,1]]
        low=subset(block,slack=0,method='count')[0]
        assert low['volume']==one['volume'] and low['calls']==one['calls']
        assert (one['volume']=='16322')==('C'in pair[-2:])
        res['rollback'].append(dict(history=pair,matches=int(one['matches']),
                  viable=int(one['individual']),calls=int(one['calls']),volume=int(one['volume']),
                  extra=int(two['volume']),viable_extra=int(two['individual'])))
    return res

def serialize(d):
    return json.dumps(d,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n'

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,default=APP/'results')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    report=aggregate(args.root)
    with args.out.open('x',encoding='utf-8')as f:f.write(serialize(report))
    print('Summary validated from',args.root)

"""Cross-check all tables or regenerate the three deterministic records."""
import argparse,tempfile,subprocess
from collections import Counter,defaultdict
from statistics import median
from fractions import Fraction
from replay import *
from replay_ties import run_ties
from test_map import run as small
from examples import example

def values(d):
    states=read_csv(d/'states.csv')
    ties=read_csv(d/'ties.csv')
    chosen=read_csv(d/'choices.csv')
    assert len(states)==len(ties)==1221
    crossed=defaultdict(list)
    levels=defaultdict(list)
    for a in chosen:
        i=int(a['item'])
        cuts=list(map(int,a['cuts'].split('.')))
        assert len(cuts)==int(a['groups']) and cuts[-1]==int(states[i]['n'])
        assert all(b>c for c,b in zip([0]+cuts,cuts))
        if a['where']=='at'and Fraction(a['x'])>0:
            crossed[i].append(Fraction(a['x']))
        levels[i].append(a)
    orig={k:read_csv(APP/'results'/(k+'.csv'))for k in ('wire','transfer')}
    earlier=[r for name in PROJECTS for r in orig['transfer'] if r['project']==name and r['primary']=='1']+orig['wire']
    merged=[]
    integer=('old_volume','old_calls','least_volume_at_calls','free_saving','additional_saving','minimum','byte_calls','solves','price_changes','tie_zero','isolated','least_calls_at_min')
    for i,(a,b,ref)in enumerate(zip(states,ties,earlier,strict=True)):
        assert int(a['item'])==i and all(a[k]==b[k]for k in a.keys() & b.keys())
        k='unit'if a['source']in ('CR','MED')else 'count'
        assert a['old_volume']==b['count_bytes']==ref[k+('_bytes' if k=='unit'else '_volume')]
        assert b['count_groups']==b['fixed_groups']==ref[k+'_groups']
        assert a['old_calls']==b['count_calls']==b['fixed_calls']==ref[k+'_calls']
        assert b['own_calls']==b['own_reference_calls']and b['own_groups']==b['own_reference_groups']
        assert int(b['own_bytes'])<=int(b['own_reference_bytes'])
        assert digest(tuple(map(int,ref[k+'_cuts'].split('.'))))==b['count_ends']
        nums={k:int(a[k])for k in integer}
        assert nums['minimum']<=nums['least_volume_at_calls']<=int(b['fixed_bytes'])<=nums['old_volume']
        assert nums['old_volume']-nums['minimum']==nums['free_saving']+nums['additional_saving']
        assert nums['price_changes']==len(crossed[i])and len(levels[i])==2*len(crossed[i])+2
        c=levels[i]
        assert c[0]['volume']==a['minimum'] and c[0]['calls']==a['byte_calls']
        assert c[-1]['volume']==a['least_volume_at_calls'] and c[-1]['calls']==a['old_calls']
        assert c[1]['calls']==a['least_calls_at_min']
        for j,x in enumerate(crossed[i],1):
            triple=c[2*j-1:2*j+2]
            assert len({int(u['volume'])+int(u['calls'])*x for u in triple})==1
        m=dict(**nums,source=a['source'],version=a['version'],series=a['series'],depth=int(a['depth']),
                 fixed=int(b['fixed_bytes']),own=int(b['own_bytes']),oc=int(b['own_calls']),
                 cg=int(b['count_groups']),og=int(b['own_groups']),
                 different=int(b['fixed_ends']!=b['count_ends']),knots=crossed[i])
        assert m['different']==int(m['fixed']<m['old_volume'])
        merged.append(m)
    def group(l):
        add=lambda x:sum(t[x]for t in l)
        both=lambda x:sum(int(x(t))for t in l)
        grid=sorted(q for row in l for q in row['knots'])
        return dict(n=len(l),count=add('old_calls'),volume=add('old_volume'),byte_min=add('minimum'),
            possible=add('old_volume')-add('minimum'),call_only=add('free_saving'),
            improved=both(lambda t:t['old_volume']>t['minimum']),free=both(lambda t:t['free_saving']>0),
            cost_trade=both(lambda t:t['price_changes']>0),more_than_one=both(lambda t:t['price_changes']>1),
            knots=[str(q)for q in grid],ties_zero=add('tie_zero'),ties_positive=add('isolated'),
            solves=add('solves'),at_fixed=add('different'),saved=add('old_volume')-add('fixed'),
            feedback_bytes=add('own')-add('old_volume'),feedback_calls=add('oc')-add('old_calls'),
            feedback_groups=add('og')-add('cg'))
    sources={k:group([r for r in merged if r['source']==k])for k in ('CR','MED',*PROJECTS)}
    codes=list(dict.fromkeys((r['source'],r['series'],r['depth'])for r in merged))
    traces=[]
    for k,s,w in codes:
        sub=[r for r in merged if (r['source'],r['series'],r['depth'])==(k,s,w)]
        traces.append(dict(source=k,series=s,depth=w,**group(sub)))
    assert len(traces)==22
    return dict(sources=sources,paths=traces,wire=group(merged[219:]),releases=group(merged[:219]))

def main():
    if not __debug__:raise RuntimeError('Need assertions')
    p=argparse.ArgumentParser()
    p.add_argument('--full',action='store_true')
    p.add_argument('--summarize',action='store_true')
    q=p.parse_args()
    dr=HERE/'results'
    summary=values(dr)
    text=json.dumps(summary,indent=2,sort_keys=True)+'\n'
    if q.summarize:
        with (dr/'summary.json').open('x')as f:f.write(text)
    assert text.encode()==(dr/'summary.json').read_bytes()
    print('1221 fixed snapshots and 22 complete paths checked against the original archives.')
    z=summary['wire']
    print('Target bytes available, calls fixed, calls and groups fixed, own history delta and call delta',
          *[z[k]for k in ('possible','call_only','saved','feedback_bytes','feedback_calls')])
    if q.full:
        assert small()==[10543,21492,0]
        example()
        with tempfile.TemporaryDirectory()as td:
            out=Path(td)/'new tables'
            run(out)
            # Reset the imported R4 workload module before opening a new temporary archive.
            subprocess.run([sys.executable,'-B',str(HERE/'replay_ties.py'),'--out',str(out)],check=True)
            for filename in ('states.csv','choices.csv','ties.csv'):
                assert (out/filename).read_bytes()==(dr/filename).read_bytes(),filename
                print('Byte-identical',filename,flush=True)
            assert values(out)==summary

if __name__=='__main__':main()


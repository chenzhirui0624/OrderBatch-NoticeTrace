"""Exact one-lookup sensitivity for V + x M using the Eisner–Severance method.

This module uses only the standard library and OrderBatch. A repeated matching
group is free at every eligible occurrence. Prices have units of volume/call.
Use Fraction or integer values. A choice at one exact price can differ from
both neighboring choices even though they all share the same optimum cost.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction
from bisect import bisect_left,bisect_right
from itertools import accumulate
from pathlib import Path
import sys
if not __package__ and (Path(__file__).resolve().parents[1]/'OrderBatch').is_dir():
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OrderBatch'))
from orderbatch import prepare,plan,banded

@dataclass(frozen=True,slots=True)
class Choice:
    volume:int
    calls:int
    ends:tuple

    def cost(self,price):
        return self.volume+self.calls*price

@dataclass(frozen=True,slots=True)
class PriceMap:
    # 0 and all positive breakpoints. Each node stores the exact choice
    # and the right-hand choice up to the next breakpoint or infinity.
    nodes:tuple[Fraction,...]
    at:tuple[Choice,...]
    after:tuple[Choice,...]
    solves:int

    def lookup(self,price):
        if type(price)not in (int,Fraction) or price<0:
            raise ValueError('Price must be a nonnegative integer or Fraction')
        i=bisect_right(self.nodes,price)-1
        return self.at[i] if self.nodes[i]==price else self.after[i]

def trace(query,upper):
    """query returns the canonical optimum. At upper the final slope must hold."""
    if type(upper)is not int or upper<=0:raise ValueError('Need a positive integer bound')
    saved={}
    def value(x):
        if x not in saved:saved[x]=query(x)
        return saved[x]
    zero=Fraction(0)
    last=Fraction(upper)
    lo=value(zero)
    hi=value(last)
    todo=[(lo,hi)]
    knots={zero}
    while todo:
        a,b=todo.pop()
        if a==b:continue
        if a.calls<=b.calls:raise ValueError('Inconsistent endpoint decisions')
        x=Fraction(b.volume-a.volume,a.calls-b.calls)
        if not zero<=x<last:raise ValueError('Invalid crossing or upper bound')
        c=value(x)
        if c.cost(x)==a.cost(x):
            knots.add(x)
        else:
            if c.cost(x)>a.cost(x) or not a.calls>c.calls>b.calls:
                raise ValueError('Inconsistent weighted solution')
            todo.extend(((a,c),(c,b)))
    nodes=tuple(sorted(knots))
    at=tuple(value(x)for x in nodes)
    after=tuple(value((x+y)/2)for x,y in zip(nodes,nodes[1:]))+(hi,)
    return PriceMap(nodes,at,after,len(saved))

def prices(reach,hits,weights,slack=2,setup=0,bands=((1,0),),check=None):
    """Return a PriceMap. Reach and all eligibility constraints must be price independent.

    hits contains free (start, exclusive end) pairs. The band schedule encodes
    an optional ordered list of (first length, per-group surcharge) pairs.
    check, when given, is an optional study hook called for each oracle query.
    """
    r,w,steps=tuple(reach),tuple(weights),tuple(bands)
    hits=tuple(sorted(set((i,j)for i,j in hits)))
    if len(w)!=len(r) or type(setup)is not int or setup<0:raise ValueError('Check weights and setup')
    if any(type(v)is not int or v<0 for v in w):raise ValueError('Expected nonnegative volume')
    prev=0
    for i,fee in steps:
        if type(i)is not int or type(fee)is not int or fee<0 or i<=prev:raise ValueError('Invalid fee step')
        prev=i
    if not steps or steps[0][0]!=1:raise ValueError('Bands must start at one')
    keys=tuple(k for k,_ in steps)
    maximum=sum(w)+len(r)*(setup+max(v for _,v in steps))
    lookup=set(hits)
    prefix=tuple(accumulate(w,initial=0))
    def solve(x):
        p,q=x.numerator,x.denominator
        a=q*setup+p
        scaled=tuple(f*q for f in w)
        fees=tuple((i,v*q)for i,v in steps)
        if steps==((1,0),):
            z=plan(prepare(r,hits,weights=scaled,setup=a),slack)
        else:
            z=banded(r,hits,weights=scaled,setup=a,bands=fees,slack=slack)
        i=vol=calls=0
        for j in z.ends:
            if (i,j)not in lookup:
                vol+=setup+prefix[j]-prefix[i]+steps[bisect_right(keys,j-i)-1][1]
                calls+=1
            i=j
        if z.cost!=q*vol+p*calls:raise RuntimeError('Mismatched price')
        if check:check(x,r,scaled,hits,a,slack,fees,z)
        return Choice(vol,calls,z.ends)
    return trace(solve,maximum+1)


def keep_counts(reach,hits,weights,slack=2,setup=0,bands=((1,0),)):
    """Minimize fresh calls, then total groups, then fresh bytes, then longest first.

    Reuse must be free in the physical model. A base cost on every group, even
    a hit, encodes the group count. Python integers handle the exact scaling.
    This is an explicit policy change. It does not promise identical cuts.
    """
    r,w,steps=tuple(reach),tuple(weights),tuple(bands)
    if len(r)!=len(w) or type(setup)is not int or setup<0:raise ValueError('Check weights and setup')
    prev=0
    for i,fee in steps:
        if type(i)is not int or type(fee)is not int or fee<0 or i<=prev:raise ValueError('Invalid fee step')
        prev=i
    if not steps or steps[0][0]!=1:raise ValueError('Bands must start at one')
    if any(type(v)is not int or v<0 for v in w):raise ValueError('Expected nonnegative volume')
    beta=1+sum(w)+len(r)*(setup+max(v for _,v in steps))
    alpha=(len(r)+1)*beta
    offers=tuple((a,b,beta)for a,b in hits)
    charge=setup+alpha+beta
    if steps==((1,0),):
        z=plan(prepare(r,offers,weights=w,setup=charge),slack)
    else:
        z=banded(r,offers,weights=w,setup=charge,bands=steps,slack=slack)
    calls,rest=divmod(z.cost,alpha)
    groups,volume=divmod(rest,beta)
    if groups!=len(z.ends):raise RuntimeError('Group encoding failed')
    return Choice(volume,calls,z.ends)


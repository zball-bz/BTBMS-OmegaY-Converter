"""在实际后裔的任意层核对一条有实后体的幂次界。"""
from __future__ import annotations
from functools import lru_cache
from collections import Counter
from random import Random
from .direct_switch import *
from .direct_switch_checks import switches,PARAM,exponents
from .direct_profile import prices,rel,info,target,value
from low.native_bt import _word,_prefix,_copy


@lru_cache(maxsize=65536)
def placed(v,g):
    return v.bp(g,check=False)[1:]


@lru_cache(maxsize=65536)
def view(v,t):
    B=v.tree.bt()
    if t<B[1:v.x]:return None
    pos=v.x
    base=B[pos:]
    g=[]
    while t[pos-1:pos-1+len(base)]==_copy(base,v.x,pos-v.x):
        start=pos+len(base)-1
        stop=next((i for i in range(start,len(t))if t[i][0][0]<pos),len(t))
        assert all(c==((pos,()),)or c[0][0]>pos for c in t[start:stop])
        raw=tuple(()if c==((pos,()),)else c for c in t[start:stop])
        u=_copy(raw,0,-start-1)
        assert bt_standard(u)
        g.append(u)
        pos=stop+1
    g=tuple(g)
    assert all(a>=b for a,b in zip(g,g[1:]))
    assert t[:pos-1]==placed(v,g)
    assert t<placed(v,g+((),))
    return g,pos-1


@lru_cache(maxsize=65536)
def rating(v,t):
    z=view(v,t)
    if not z:return None
    g,size=z
    W,F=v.tree.rows[-1]
    assert F
    q=size+1
    col=placed(v,g+((),))[size]
    if size>=len(t)or t[size]<col:return g,size,0
    assert t[size]==col
    end=next((i for i in range(q,len(t))if t[i][0][0]<q),len(t))
    u=rel(t[q:end],q)
    assert u<target(F)
    score=value(F,u)
    assert score is not None
    return g,size,score


def audit(v,gamma,N,b,score):
    W,F=v.tree.rows[-1]
    C=tuple((t,False)for t in W)
    cap=bt_step(v.bp(gamma+((),),check=False),N)[1:]
    def walk(f,anc):
        stack=list(anc)
        start=len(stack)
        for j,c in enumerate(f):
            x=len(stack)
            z=next((i for i in range(j+1,len(f))if not f[i]or f[i][0][0]<x),len(f))
            t=rel(f[j+1:z],x)
            assert t<=cap
            stat=rating(v,t)
            if stat:
                g,size,val=stat
                assert g<gamma or g==gamma and val<=N+1
            own=()
            for i,(p,own)in enumerate(prices(c,x)):
                pstat=stack[p]
                if not pstat:continue
                g0,s0,v0=pstat
                if p>=start and x-p<=s0:
                    score["fixed"]+=1
                    continue
                assert own<=C
                if own==C:
                    assert i+1==len(c) and t<target(F)
                    u=value(F,t)
                    assert u is not None and u<=v0
                    score["full"]+=1
                score["prices"]+=1
            stack.append(stat if own<=C else None)
            for p,u in c:
                if u:walk(u,stack)
            score["positions"]+=1
    walk(b,())
    score["tables"]+=1


def test(n=1600,d=2,k=24,seed=8367):
    rng=Random(seed);score=Counter()
    for v in switches(rng,n,d,4):
        if not v.strict or not v.tree.rows[-1][1]:continue
        gamma=tuple(sorted((u for _ in range(rng.randint(0,2))for u in exponents(rng.choice(PARAM))),reverse=True))
        N=rng.randint(1,3)
        b=v.bp(gamma+((),),check=False)
        if not bt_standard(b):continue
        b=bt_step(b,N);plan=[]
        for j in range(k):
            if not b:break
            try:audit(v,gamma,N,b,score)
            except Exception:
                print(v,gamma,N,plan,show_bt(b)[:1200],flush=True);raise
            p=rng.choice([0,0,1,1,2]);plan.append(p)
            b=bt_step(b,p)
            size=len(tuple(_word(b)))
            if size>600:break
            if size>190 or size>18 and rng.random()<.13:
                cut=rng.randrange(size//3,size)
                b=_prefix(b,cut);plan.append(-cut)
        score["examples"]+=1
    print(dict(score))


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))

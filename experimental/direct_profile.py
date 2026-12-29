"""实际 BT 历史上的比较阈值、满额迁移及递归统计。"""
from __future__ import annotations
from collections import Counter
from functools import lru_cache
from random import Random
from .direct_words import *
from .direct_checks import probes
from low.native_bt import _prefix,_word


def rel(f,x):
    if not f:return ()
    return tuple(tuple((p-x,rel(h,x))for p,h in c)for c in f)


def family(S):
    while S:
        yield S
        if S[-1][1]:yield from family(S[-1][1])
        S=S[:-1]


def tail(S):
    while S[-1][1]:S=S[-1][1]
    return S[-1][0]


@lru_cache(maxsize=8192)
def target(S):
    return Direct(S).bt()[1:]


@lru_cache(maxsize=65536)
def gate(S,n):
    return bt_step(((),)+target(S),n-int(len(tail(S))==1))[1:]


def value(S,t):
    if t>=target(S):return None
    if not gate(S,1)<=t:return 0
    l=1
    while l<=sum(1 for _ in _word(t))+1 and gate(S,l+1)<=t:l+=1
    return l if not gate(S,l+1)<=t else None


def exponent(h,x):
    i=0
    while i<len(h)and h[i]==((x,()),(x,())):i+=1
    return (i,len(h)>i)


def prices(c,x):
    r=()
    for p,h in c:
        v=exponent(h,x)
        while r and r[-1]<v:r=r[:-1]
        r+=(v,)
        yield p,r


def info(S,t,own):
    H,W,F=S[:-1],*S[-1]
    if not target(H)<=t<target(S):return
    v=value(S,t)
    if F:
        tag='active'
        q=tuple((d,False)for d in W)
        relevant=own<=q
    elif not W[-1]:
        tag='zero'
        q=tuple((d,False)for d in W[:-1])
        relevant=own<=q
    else:
        tag='positive'
        assert v is not None,(S,show_bt(t))
        q=tuple((d,False)for d in W[:-1]+(W[-1]-1,)*(v+1))
        relevant= W!=(1,)or all(d==(0,False)for d in own)
    if relevant:
        assert v is not None,(S,show_bt(t),own)
        return H,tag,q,v


def verify(b,S,N,res):
    allR=tuple(set(family(S)))
    init=bt_step(Direct(S).bt(),N)[1:]
    def walk(f,prior):
        stack=list(prior);start=len(stack)
        for j,c in enumerate(f):
            x=len(stack)
            stop=next((r for r in range(j+1,len(f))if not f[r]or f[r][0][0]<x),len(f))
            t=rel(f[j+1:stop],x)
            own=()
            assert t<=init,(S,show_bt(init),show_bt(t),show_bt(b),x)
            for a,(p,own)in enumerate(prices(c,x)):
                res['payments']+=1
                for R,(H,kind,cap,v) in stack[p]:
                    if start<=p and x-p<=len(target(H)):
                        res['fixed']+=1
                        continue
                    res[kind]+=1
                    if kind=='positive':
                        assert own<cap,(R,show_bt(b),x,p,cap,v,own)
                        continue
                    assert own<=cap,(kind,R,cap,show_bt(b),x,p,own)
                    if own!=cap:continue
                    res[kind+'_full']+=1
                    assert a==len(c)-1,(R,show_bt(b),x,p)
                    if kind=='active':
                        F=R[-1][1]
                        assert t<target(F),(R,show_bt(b),x,p,show_bt(t))
                        u=value(F,t)
                        assert u is not None and u<=v,(R,show_bt(b),x,p,u,v)
                    elif t>=target(H):
                        u=value(R,t)
                        assert u is not None and u<v,(R,show_bt(b),x,p,u,v)
            self=[]
            for R in allR:
                a=info(R,t,own)
                if a:self.append((R,a))
            stack.append(self)
            for _,h in c:
                if h:walk(h,stack)
            res['positions']+=1
    walk(b,())
    res['tables']+=1


def exercise(z,N,steps,rng,res):
    b=bt_step(z.bt(),N)
    plan=[N]
    for a in range(steps):
        if not b:break
        try:verify(b,z.rows,N,res)
        except Exception:
            print(z,plan,flush=True)
            raise
        n=rng.choice((0,0,0,1,1,1,2,2,3))
        plan.append(n)
        b=bt_step(b,n)
        budget=len(tuple(_word(b)))
        if budget>860:break
        if budget>150 or budget>5 and rng.random()<.14:
            cut=rng.randint(budget//3,budget-1)
            plan.append(-cut)
            b=_prefix(b,cut)


def test(count=2000,d=3,steps=24,seed=41319):
    rng=Random(seed)
    res=Counter();known=set()
    for y in probes(rng,count,d):
        if y in known:continue
        known.add(y)
        z=read(y)
        if not z.rows or any(w==(0,)or w==(0,0)and not u for w,u in z.rows):continue
        if not any(u for w,u in z.rows):continue
        exercise(z,rng.randint(1,4),steps,rng,res)
        res['cases']+=1
    print(dict(res),flush=True)


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))

"""在正首幂的真正 BT 后裔中核验闭块、幂参数前缀和局部付款。"""
from __future__ import annotations
from functools import lru_cache
from random import Random
from collections import Counter
from low.native_bt import _copy,_word,_prefix
from .direct_power import *
from .direct_power_cover import exponents
from .direct_power_checks import PARAM
from .direct_profile import rel,prices
from .direct_words import dm


@lru_cache(maxsize=65536)
def closed(t):
    return bt_standard(((),)+t)


@lru_cache(maxsize=32768)
def eta(w,t):
    prefix=[]
    i=0
    while i<len(t)and t[i]==terminal(w,0,i+1):
        z=i+1
        j=next((j for j in range(i+1,len(t))if t[j][0][0]<z),len(t))
        sub=t[i+1:j]
        assert all(c==((z,()),)or c[0][0]>z for c in sub),(w,show_bt(t),i)
        v=_copy(tuple(()if c==((z,()),)else c for c in sub),0,-z-1)
        assert bt_standard(v),(w,t,i,v)
        prefix.append(v)
        i=j
    if i:
        assert all(a>=b for a,b in zip(prefix,prefix[1:]))
        assert bpower(w,prefix,check=False)[1:]==t[:i]
    return tuple(prefix),i


@lru_cache(maxsize=65536)
def stat(w,t):
    u,count=eta(w,t)
    if w[-1]:
        i=0
        if count<len(t):
            c=t[count];z=count+1
            if c[:len(w)-1]==tuple((0,dm._L(z,a))for a in w[:-1]):
                for p,h in c[len(w)-1:]:
                    if p or h!=dm._L(z,w[-1]-1):break
                    i+=1
        return u,count,i
    top=bpower(w,u+((),),check=False)
    for l in range(1,len(t)+2):
        if bt_step(top,l)[1:]>t:return u,count,l-1
    return u,count,None


def verify(b,w,gamma,N,out):
    G=bt_step(bpower(w,gamma+((),),check=False),N)[1:]
    def walk(f,anc):
        stack=list(anc)
        offset=len(stack)
        for j,c in enumerate(f):
            x=len(stack)
            z=next((i for i in range(j+1,len(f))if not f[i]or f[i][0][0]<x),len(f))
            t=rel(f[j+1:z],x)
            if not c or len(c)==1 and not c[0][1]:
                assert closed(t),(show_bt(b),x,show_bt(t))
                out["closure"]+=1
                if offset:out["inner"]+=1
            assert t<=G
            h,m,v=stat(w,t)
            assert h<=gamma
            if h==gamma:assert v is not None and v<=N+1
            own=()
            for i,(p,own)in enumerate(prices(c,x)):
                h0,n,v0,own0=stack[p]
                if offset<=p and x-p<=n:
                    out["markers"]+=1
                    continue
                if w[-1]:
                    q=tuple((k,False)for k in w[:-1]+(w[-1]-1,)*(v0+1))
                    if w!=(1,)or all(a==(0,False)for a in own0):
                        assert own<q,(show_bt(b),w,x,p,own,q)
                else:
                    q=tuple((k,False)for k in w[:-1])
                    if own0<=q:
                        assert v0 is not None
                        assert own<=q
                        if own==q:
                            assert i+1==len(c)
                            assert h<h0 or h==h0 and v is not None and v<v0
                            out["strict"]+=1
                out["uses"]+=1
            stack.append((h,m,v,own))
            for _,r in c:
                if r:walk(r,stack)
            out["positions"]+=1
    walk(b,())
    out["tables"]+=1


def test(n=700,d=3,steps=30,seed0=580):
    r=Random(seed0);stats=Counter()
    for k in range(n):
        w=tuple(sorted([r.randrange(d+1)for _ in range(r.randint(1,4))],reverse=True))
        if not w[0]:w=(1,)
        gamma=tuple(sorted((v for _ in range(r.randint(1,4))for v in exponents(r.choice(PARAM))),reverse=True))
        N=r.randint(1,3)
        b=bt_step(bpower(w,gamma+((),)),N)
        plan=[]
        for i in range(steps):
            if not b:break
            try:verify(b,w,gamma,N,stats)
            except Exception:
                print(w,gamma,N,plan,show_bt(b)[:1500],flush=True);raise
            op=r.choice((0,1,1,1,2,2))
            plan.append(op)
            b=bt_step(b,op)
            width=len(tuple(_word(b)))
            if width>900:break
            if width>240 or width>12 and r.random()<.2:
                d0=r.randint(width//4,width-1)
                b=_prefix(b,d0)
                plan.append(-d0)
        stats["cases"]+=1
    print(dict(stats))


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))

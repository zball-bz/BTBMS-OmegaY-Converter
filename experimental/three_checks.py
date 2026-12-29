"""宽一复制时两种第三列的后体、降长和跨缝检查。"""
from __future__ import annotations
from random import Random
from collections import Counter
from functools import lru_cache
from experimental import m_open as op
from experimental.three import Three,pay,G,B,gr
from full.raw_steps import insert,Lookup
from full import weak_y as w
from low.native_bt import bt_step,_word,_prefix

def terms(D=3):
    for a in range(4,D+4):
        for b in range(2*a+1,Three(a,1).top-2*(a-3)-1):
            v=Three(a,b)
            if v.spec()[0] in ("rep","alias"):yield v

def val(d,k,p):
    return (op.named(p,d),)+(((k,()),)if k else ())

@lru_cache(None)
def row(v,g,p,n):
    tag,i,j,k=v.spec()
    d=v.d
    h=j-1
    if tag=='rep':
        return (pay(g,d,h,g+1,p)+((g,(k-1,())),)*n,)
    tail=(((p,(d,())),)if h<d else ())+((p,B),)
    return tuple(pay(t,d,h,t+1,p)+tail for t in range(g,g+n))

def physical(v,n,f,stat,stack=()):
    d=v.d
    tag,i,j,k=v.spec()
    h=j-1
    ext=(((k-1,()),)*n if tag=='rep'else ())
    start=len(stack)
    stack=list(stack)
    for q,c in enumerate(f):
        x=start+q
        end=next((t for t in range(q+1,len(f))if not f[t] or f[t][0][0]<x),len(f))
        body=f[q+1:end]
        assert body<=(G(d,x),)+row(v,x+1,x,n)
        stack.append(None)
        stat["positions"]+=1
        cost=()
        for a,(p,r) in enumerate(c):
            cost=op.add(cost,gr.key(r,x))
            bound=val(d,d,p)+(B,)
            assert cost<=bound
            stat['slots']+=1
            if stack[p] is not None:
                z,l=stack[p]
                u=val(d,h,z)+ext
                assert cost<=u,(v,n,z,p,x,c,cost,u)
                if cost==u:
                    stat[tag+"_touch"]+=1
                    if a and c[0][0]!=p:stat["switch"]+=1
                    tail=c[a+1:]
                    if tag=="rep":
                        assert not tail
                    else:
                        target=(((z,(d,())),)if h<d else ())+((z,B),)
                        assert all(r0==z for r0,_ in tail)
                        assert tail<=target
                        if tail==target:
                            assert body<row(v,x,z,l)
                            stat['drop']+=1
                            if h==d:stat['drop_d']+=1
            if cost==bound:
                assert a+1==len(c)and body<=row(v,x,p,n)
                l=0
                if tag=='alias':
                    while l<n and body>=row(v,x,p,l+1):l+=1
                    assert body<row(v,x,p,l+1)
                stack[x]=(p,l)
                stat['full']+=1
            if r[1]:physical(v,n,r[1],stat,stack)

def sweep(D=3,count=6,seed=341):
    rng=Random(seed)
    stat=Counter()
    for v in terms(D):
        tag,i,j,k=v.spec()
        stat['forms']+=1
        for n in range(int(tag=="rep"),6):
            inc=int(tag=='rep' and k==j and j>1)
            e=bt_step(v.bt(),n+inc)
            assert gr.encode(e)==((),G(v.d,0))+row(v,1,0,n)
            for _ in range(count):
                b=e
                for step in range(45):
                    if not b:break
                    physical(v,n,gr.encode(b,check=False),stat)
                    b=bt_step(b,rng.choice((0,0,1,1,2,2,3)))
                    stat['tables']+=1
                    n0=len(tuple(_word(b)))
                    if n0>850:break
                    if n0>120 or n0>6 and rng.random()<.1:
                        b=_prefix(b,rng.randint(1,n0-1))
    return dict(stat)

def price(x,e):
    return w.extend((),x,e)

def port(v,p,g):
    tag,i,j,k=v.spec()
    return price(p,j-1) if tag=="alias" else w.extend(price(p,j),g,k-1)

def transport(D=3):
    stat=Counter()
    for v in terms(D):
        tag,i,j,k=v.spec()
        d=v.d
        r=j-1
        y=w.encode(w.step(v.y(),9+d+r))
        right=tuple(range(1,len(y)))
        p=0
        def verify():
            t=y
            for a,b in enumerate(right):
                assert t[b][p]==price(p,d+1)
                for c in right[:a]:
                    assert t[b][c]==port(v,p,c)
            stat["width"]=max(stat["width"],len(y))
        verify()
        y,right,f=insert(y,right,p,price(p,d+1))
        p=f(p)
        verify()
        g=right[0]
        h=price(p,r)
        evidence=[]
        for b in right[:r]:
            h=w.extend(h,b,w.degree(h)-1)
            evidence.append((b,h))
        evidence.append((right[r],price(p,r)))
        if tag=='rep':
            for t0 in range(3):
                c=right[t0]
                h=port(v,p,c)
                evidence.append((c,h))
                for b in right[t0+1:t0+k]:
                    h=w.extend(h,b,w.degree(h)-1)
                    evidence.append((b,h))
            last=port(v,p,right[2])
            evidence.append((right[4],last))
        z=p
        y,right,f=insert(y,right,p,price(p,d+1))
        p=f(p)
        verify()
        for _ in range(2):
            t,prof=y,Lookup(y)
            for b in (p,)+right:
                assert t[b][z]==price(z,d)
                for x,h in evidence:
                    assert prof.available(x,h)
                    assert t[b][x]>=h,(v,b,x,h,t[b][x])
                    stat[tag+"_retain"]+=1
            if not _:
                y,right,f=insert(y,right,p,price(p,d+1))
                p=f(p)
                verify()
        # 再按原位 z 的 F 复制，留住非空边界模式的所有分价。
        h=price(z,d)
        probe=[]
        for b in right[:d]:
            h=w.extend(h,b,w.degree(h)-1)
            probe.append((b,h))
        u=z
        y,right,f=insert(y,right,z,price(z,d))
        z,p,g=f(z),f(p),f(g)
        verify()
        t=y
        for b in (z,p)+right:
            assert t[b][u]>=price(u,0)
            assert all(t[b][x]>=h for x,h in probe)
        s=z
        y,right,f=insert(y,right,z,price(z,d+1),g)
        z,p,g=f(z),f(p),f(g)
        verify()
        t=y
        assert u<s<z<p and t[-1][s]>=price(s,d)
        assert t[g][z]==price(z,d+1) and t[-1][z]==price(z,d)
        assert all(t[-1][x]>=h for x,h in probe)
        stat['scripts']+=1
    return dict(stat)

if __name__=="__main__":
    import sys
    print(transport())
    print(sweep(*map(int,sys.argv[1:])))

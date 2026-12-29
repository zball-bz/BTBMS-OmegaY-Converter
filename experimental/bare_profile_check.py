"""不同裸尾长度的真实支检查。"""
from random import Random
from collections import Counter
from .bare_profile import *
from low.native_bt import _word,_prefix
from low.bridge import from_BT


def instance(rng,d):
    p=tuple(sorted([rng.randint(1,d) for i in range(rng.randrange(4))],reverse=True))
    e=tuple(sorted([rng.randrange(p[-1]if p else d)for _ in range(rng.randrange(4))],reverse=True))
    h=tuple(sorted([rng.randint(1,6)for _ in range(rng.randint(1,6))],reverse=True))
    return Profile(p,e,h)


def upper(n=200,d=4,seed=949):
    rng=Random(seed)
    c=Counter();rows=set()
    for _ in range(n):
        z=instance(rng,d)
        v,b=z.y(),z.bt()
        assert wy.standard(v)and bt_standard(b)
        assert read(v)==read(b,True)==z
        rows.add((v,b))
        j=rng.choice([0,0,1,1,2])
        s=State.start(z,j)
        path=[j]
        for _ in range(45):
            if not s.y or len(s.y)>38 or len(tuple(_word(s.b)))>520:break
            n=rng.choice([0,0,0,0,1,1,2,3])
            if n>1 and len(s.y)>16:n=1
            q=s.units[-1]
            if q.h:
                c['multi'if q.h[-1]>1+len(q.fee.prefix)-len(s.P)else 'same']+=1
            elif q.D:c['mark']+=1
            elif n and s.y[-1]>1:c['ordinary']+=1
            try:
                path.append(n);s=s.step(n)
            except Exception:
                print(z,path,s,flush=True)
                raise
            c['steps']+=1
    rows=sorted(rows)
    for x,y in zip(rows,rows[1:]):
        assert x[0]<y[0]and x[1]<y[1],(x,y)
    c['anchors']=len(rows)
    print(dict(c),flush=True)


def low():
    from itertools import combinations_with_replacement
    n=0
    for a in range(3):
        for r in range(1,5):
            for h in combinations_with_replacement(range(1,6),r):
                v=Profile((),(0,)*a,h[::-1])
                assert from_BT(v.bt())==v.y()
                n+=1
    print(n)


def audit(b,z,n,c):
    P=z.P
    r=len(z.D)
    R=r+len(z.h)-1
    cap=tuple((k,False)for k in P)
    def fee(i):
        return cap+((0,False),)*(z.h[i-r]-1)
    def markcol(x,p,e):
        return marker(x,P,z.D[e],p) if e<r else ordinary(x,P,z.h[e-r],p)
    def walk(f,prior):
        stack=list(prior)
        for i,col in enumerate(f):
            x=len(stack)
            def count(x):
                m=0
                while m<R and x+1+m<len(prior)+len(f):
                    a=x+1+m-len(prior)
                    if f[a]!=markcol(x+1+m,x,m):break
                    assert a+1==len(f)or not f[a+1]or f[a+1][0][0]<x+1+m
                    m+=1
                return m
            m=count(x)
            k=0
            if m<r and i+1+m<len(f):
                z0=x+1+m
                v=f[i+m+1]
                if v[:len(P)]==ordinary(z0,P,0,x):
                    for u,h in v[len(P):]:
                        if u!=x or h!=cn.K(z0,z0)*z.D[m]:break
                        k+=1
            elif m>=r:
                z0=x
                while True:
                    t=z0+m+1
                    if t>=len(prior)+len(f)or f[t-len(prior)]!=ordinary(t,P,z.h[m-r]-1,z0)or count(t)!=m:break
                    k+=1;z0=t
            if m==R:assert k<=n,(x,m,k,n)
            live=i+1<len(f)and f[i+1]and f[i+1][0][0]==x
            w=()
            for p,h in col:
                u=0
                while u<len(h)and h[u]==((x,()),(x,())):u+=1
                a=(u,bool(h[u:]))
                while w and w[-1]<a:w=w[:-1]
                w+=(a,)
                c['slots']+=1
                m0,k0,live0=stack[p]
                if m0>=x-p>=1 and p+i>=x and col==markcol(x,p,x-p-1):continue
                if not P and m0<r and not z.D[m0]and len(col)==1 and not h:continue
                if m0<r:assert w<cap+((z.D[m0],False),)*(k0+1)
                else:assert w<=fee(m0)
            if m>=r and live:
                assert w<=fee(m)
            if w and m0>=r and w==fee(m0)and live:
                c['edge']+=1
                c['same' if m==m0 else 'less']+=1
                assert live0 and (m,k)<(m0,k0),(x,col,m,k,m0,k0)
            stack.append((m,k,live))
            for p,h in col:
                if h:walk(h,stack)
            c['positions']+=1
    walk(b,())


def lower(n=300,d=5,seed=601):
    rng=Random(seed)
    c=Counter()
    for _ in range(n):
        z=instance(rng,d)
        if not z.P and z.h[-1]<3:continue
        j=rng.randint(1,5)
        b=bt_step(z.bt(),j)
        path=[j]
        for _ in range(40):
            if not b:break
            try:audit(b,z,j,c)
            except Exception:
                print(z,path,show_bt(b)[:1300],flush=True)
                raise
            c['tables']+=1
            i=rng.choice([0,0,0,1,1,1,2,2,3])
            path.append(i);b=bt_step(b,i)
            length=len(tuple(_word(b)))
            if length>970:break
            if length>260 or length>5 and rng.random()<.18:
                i=rng.randrange(length//3,length)
                path.append(-i);b=_prefix(b,i)
    print(dict(c),flush=True)


if __name__=='__main__':
    import sys
    globals()[sys.argv[1]](*map(int,sys.argv[2:]))

"""首复制点的组合核对。用 python3 -m evidence.prefix_ridge_check。"""
from __future__ import annotations
from itertools import combinations_with_replacement
from random import Random
from collections import Counter
from experimental import cnf_upper as cnf, prefix_ridge as pr, diagonal
from experimental.chain_guard import _rel, _rows
from experimental.ridge_port import _lower, _one, _fire, _shift, _match
from experimental.strong_anchors import K
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step


def ystep(y,v,m,n):
    p=pr.Prices(y,v,m)
    for row in wy.rows(y):
        a=tuple(p.fee(h)for h,r in row)
        assert all(u<z for u,z in zip(a,a[1:]))
        assert all(not d%2 or q<=r for (_,r),w in zip(row,a)for d,q in w)
    _,_,r=wy.cut(y)
    z=wy.step(y,n)
    q=pr.Prices(z,v,m)
    if r<0:return z
    width=len(y)-1-r
    for j in range(1,n+1):
        d=j*width
        for (a,b),s in p.r.items():
            if r<=b<len(y)-1:
                assert q.r[a+d*int(a>=r),b+d]==s
        for i in range(r,len(y)-1):
            for h in p.a[i]:
                assert q.fee(wy.moved(h,r,d))==cnf._shift(p.fee(h),r,d)
    return z


def inspect(b,w,r):
    d=w[-1]-1
    for t in _rows(b):
        L=_rel(K(t.x,t.x)*d,t.x)
        A=tuple(_rel(K(t.x,t.x)*k,t.x)for k in w[:-1])
        for (p,h),s in zip(t.col,t.steps):
            z=_rel(K(t.x,t.x)*d+K(t.x,p),t.x)
            assert s<=A+(z,)+(L,)*r,(b,w,r,t.x,p,s)


def port(v,m=6):
    k=len(v)-1
    assert k>0
    y0,_=pr.pair(v)
    es=wy.encode(wy.step(y0,m))
    y=wy.step(y0,2*m+2)
    f=tuple(range(k))+tuple(k+2*i for i in range(m+2))
    y=y[:-1]+(y[-2]+2,)
    _match(es,y,f)
    u=k+m-2
    nu=wy.extend(wy.extend((),0,v[0]),k,0)
    script=[(k,u,wy.extend((),k,v[-1])),
            (u,u+1,wy.extend((),u,v[-1]))]
    x=len(y)-1
    width=x-wy.cut(y)[-1]
    y=_one(y,len(script)+1)[:x+len(script)*width+1]
    rail=[x+i*width for i in range(len(script)+1)]
    marker=k+m
    for c,j,h in script:
        _match(es,y,f)
        x=rail[-1]
        a=_lower(y,f[c],f[j],_shift(h,f))
        w=x-f[c]
        es=_fire(es,c,j,h)
        f=f[:j]+tuple(i+w for i in f[c:])
        marker+=j-c
        rail=[i+w for i in rail[:-1]]
        y=_one(a)[:rail[-1]+1]
        _match(es,y,f)
        assert all(c[:k]==es[k] for c in es[k:])
        assert all(c[i]>=nu for c in es[k+2:] for i in range(k+1,len(c)))
    x=len(y)-1
    j=len(es)-1
    a=_lower(y,f[marker],f[j],_shift(nu,f))
    es=_fire(es,marker,j,nu)[:j+1]
    f=f[:j]+(x,)
    y=_one(a)[:x+2]
    assert y[-1]>=y[-2]+2
    y=y[:-1]+(y[-2]+2,)
    _match(es,y,f)
    assert y<y0
    return len(y)


def run(D=4,width=4,trials=18,seed=151771):
    rng=Random(seed)
    count=Counter()
    for j in range(1,width+1):
        for v in combinations_with_replacement(range(1,D+1),j):
            v=v[::-1]
            y,b=pr.pair(v)
            assert wy.standard(y) and bt_standard(b)
            assert pr.to_y(b)==y and pr.to_bt(y)==b
            assert cnf.y_diagonal(v)<y<cnf.y_diagonal(v+(0,))
            assert cnf.left(v)<b<cnf.left(v+(0,))
            count["points"]+=1
            for p in range(trials):
                m=p%4+1
                z=wy.step(y,m-1)
                assert max(pr.Prices(z,v,m).r.values())==m
                for _ in range(5):
                    if len(z)<2 or len(z)>24 or max(z)>1400:break
                    if rng.random()<.48:
                        z=z[:-1]+(rng.randint(max(1,z[-1]-9),z[-1]),)
                    z=ystep(z,v,m,rng.choice([0,1,1,2]))
                    count["Y"]+=1
                r=p%4
                g=bt_step(b,r)
                assert g[1][:j]==b[1][:j] and g[1][j:]==((0,K(1,1)*(v[-1]-1)),)*r
                for _ in range(12):
                    if not g or len(repr(g))>2500:break
                    inspect(g,v,r)
                    count["BT"]+=1
                    g=bt_step(g,rng.choice([0,0,1,1,2,2,3]))
    return count


if __name__=="__main__":
    import sys
    print(run(*map(int,sys.argv[1:])),flush=True)
    print("物理列长度",[(v,port(v))for v in ((1,1),(2,1),(2,2),(3,2,1))])


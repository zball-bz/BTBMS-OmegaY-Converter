"""同号许多份、给定数后的重开，以及在最后一个高价位置搬运一次。"""
from __future__ import annotations
from collections import Counter
from random import Random
from .equal_profiles import types
from .equal_cover import one
from full import raw_steps as raw,weak_y as w
from full.third_repeat import Equal

def check(z,st,rng):
    m=z.m;n=6
    a=raw.step(w.encode(z.y()),n)
    raise_group=z.family=='raise'
    size=m+raise_group
    if raise_group:
        p=size
        group=p+1
    else:
        p=0
        group=1
    def nu(p,g):
        if z.family=='alias':return one(p,z.j-1)
        return w.extend(one(p,z.j),g,z.k-int(not raise_group))
    for remaining in range(m-1,0,-1):
        if len(a)>680:break
        if raise_group:
            end=len(a)-1
            x=nu(p,group)
            assert a[end][group]==x
            prior=raw.Lookup(a)
            low=tuple(min(v,prior.floor(i,x,True))for i,v in enumerate(a[end]))
            u=raw.cap(a,group,x,1)
            assert u[end][p]==one(p,z.d+1)
            last=end+remaining
            assert u[last][end]==nu(p,end) and u[last][p]==one(p,z.d+1)
            assert w.bad_root(u[last])==p
            width=last-p
            y=raw.step(u[:last+1],3)
            finish=p+3*width
            for j in range(3):
                a0=p+j*width
                b=end+j*width
                assert y[finish][a0]==one(a0,z.d)
                assert y[finish][b]==nu(a0,b)
                assert y[b][a0]==one(a0,z.d+1)
                for i in range(p,end):
                    assert y[finish][i+j*width]>=w.moved(low[i],p,j*width)
                    st['carried']+=1
            k=rng.randrange(2)
            p+=k*width
            group=end+k*width
            a=y[:finish+1]
            st['double']+=1
        else:
            assert w.bad_root(a[-1])==len(a)-1-remaining
            count=rng.randrange(4,11)
            origin=len(a)-1-remaining
            y=raw.step(a,count)
            assert len(y)==origin+(count+1)*remaining
            for j in range(count+1):
                t=origin+j*remaining
                assert y[t][p]==one(p,z.d+1)
                for i in range(j):
                    g=origin+i*remaining
                    assert y[t][g]==nu(p,g)
                    if z.family!='alias':assert nu(p,g)<nu(p,t)
                    st['later']+=1
                assert y[t][:origin]==a[origin]
                for k in range(1,remaining):
                    assert w.bad_root(y[t+k])==t
                    assert y[t+k][t]==w.moved(a[origin+1][origin],origin,t-origin)
                st['fresh']+=1
            assert all(y[origin+count*remaining][i]==a[origin][i]for i in range(origin))
            a=y
            st['opened']+=1
    st[z.family]+=1

def test(D=5,N=93,seed=15192):
    rng=Random(seed)
    st=Counter()
    for d in range(D+1):
        pool=list(types(d))
        for i in range(N):
            u=rng.choice(pool)
            z=Equal(u.a,u.b,rng.randint(2,5))
            try:check(z,st,rng)
            except:
                print(z,z.spec,flush=True);raise
    print(st)

if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))


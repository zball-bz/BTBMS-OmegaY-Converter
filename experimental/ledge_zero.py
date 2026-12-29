"""A_0=(1,3,8,9,2,5,13,21) 的单根同高有序价。见 ledge_zero.md。"""
from __future__ import annotations
from random import Random
from full import weak_y as wy
from .ledge import pair

BASE=wy.extend((),0,0)


def high(p):
    return wy.extend((),p,1)


def eta(p,q):
    return wy.extend(high(p),q,0)


class Prices:
    def __init__(self,y,m):
        self.m=m
        self.a=wy.encode(y)
        self.h={}
        self.mark={}
        self.level={}
        self.run={}
        for z,c in enumerate(self.a):
            for p,h in enumerate(c):
                if h!=high(p):continue
                assert max(c)==h
                self.h[z]=p
                owners=[i for i in range(p+1,z) if c[i]==h]
                if owners:
                    assert len(owners)==1 and all(not v for v in c[owners[0]+1:])
                    self.mark[z]=owners[0]
                    continue
                earlier=[i for i in range(p+1,z) if self.h.get(i)==p and c[i]>=eta(p,i)]
                self.level[z]=sum(self.live(q,z)for q in earlier)
                assert self.level[z]<=m
                self.run[z]=1+sum(self.level[q]==self.level[z]for q in earlier)
            for q in self.mark:
                if q<z:assert c[q]<eta(self.h[q],self.mark[q])

    def live(self,q,z):
        return any(self.mark.get(u)==q and (u==z or bool(self.a[z][u]))for u in range(q+1,z+1))

    def fee(self,z,h):
        if not h:return ()
        v=wy.pairs(h)
        p,j=v[0]
        K,I,O=(2,p),(1,0),(0,0)
        if not j:return (K,)
        if len(v)==1:return (K,)+(I,)*(self.m+2)
        q=v[1][0]
        if self.live(q,z):return (K,)+(I,)*(self.level[q]+1)
        return (K,)+(I,)*self.level[q]+(O,)*self.run[q]

    def check(self,y):
        for z,row in enumerate(wy.rows(y)):
            prev=()
            for h,p in row:
                v=self.fee(z,h)
                assert prev<v,(y,z,h,prev,v)
                assert v[0][1]<=p
                prev=v


def _move(price,r,span):
    return tuple((k,n+(n>=r and k==2)*span)for k,n in price)


def branch(y,n,m):
    A=Prices(y,m)
    A.check(y)
    old,seam,r=wy.cut(y)
    z=wy.step(y,n)
    B=Prices(z,m)
    B.check(z)
    if not n or r<0:return z
    x=len(y)-1
    for i,t in enumerate(seam):
        if i<r:assert B.fee(x,t)==A.fee(r,t)
        else:assert B.fee(x,t)<A.fee(x,old[x][r])
    rows=wy.rows(y)
    for l in range(1,n+1):
        s=l*(x-r)
        for i in range(r,x):
            for h,p in wy.rows(y)[i]:
                assert B.fee(i+s,wy.moved(h,r,s))==_move(A.fee(i,h),r,s)
            if i==r:continue
            for j in range(r,r+s):
                t=B.a[i+s][j]
                b=B.fee(i+s,t)
                assert b<=B.fee(r+s,B.a[r+s][j])
                assert b<=_move(A.fee(i,old[i][r]),r,s)
    return z


def test(count=300,seed=928751):
    rng=Random(seed)
    A,_=pair(0)
    n=0
    for _ in range(count):
        m=rng.randrange(1,7)
        y=wy.step(A,m-1)
        for j in range(15):
            if len(y)<2 or len(y)>28:break
            if rng.random()<.65:
                y=y[:-1]+(rng.randint(max(1,y[-1]-rng.choice((3,8,y[-1]))),y[-1]),)
            y=branch(y,rng.choice((0,1,1,2)),m)
            n+=1
            if len(y)>9 and rng.random()<.4:
                y=y[:rng.randint(7,len(y))]
    print("已检查单根同高的真实分支",n)


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))

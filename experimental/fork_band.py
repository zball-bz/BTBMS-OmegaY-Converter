"""K 及其后第二次指向老父。一般次数见 fork_band.md。"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from full import grades as gr

bare=gr.BARE


def V(d,k,x,p):
    K=d,(((x,bare),(p,bare)),)
    return ((p,K),)+(((p,(k,())),)if k else ())


def G(d,p):
    return V(d,d,p+1,p)+((p,bare),)


def F(d,k,g,p):
    return ((g,V(d,0,g+1,p)[0][1]),)+(((p,(k,())),)if k else ())


@dataclass(frozen=True)
class Fork:
    d:int
    k:int|None

    def __post_init__(self):
        if type(self.d)is not int or self.d<0:raise ValueError("档号需要非负整数")
        if self.k is not None and (type(self.k)is not int or not 0<=self.k<=self.d):
            raise ValueError("要求 0≤k≤d")

    def y(self):
        a=self.d+3
        return 1,a,2*a if self.k is None else a+2+self.k

    def form(self):
        return ((),G(self.d,0),F(self.d,self.k or 0,1,0)+((int(self.k is None),bare),))

    def bt(self):
        return gr.decode(self.form())

    def at(self,bt):return self.bt()if bt else self.y()

    def code(self,n):
        if n<0:raise ValueError("下标必须非负")
        if self.k is None:
            return ((),G(self.d,0))+tuple(F(self.d,self.d,g,0)+((0,bare),)for g in range(1,n+1))
        return ((),)+tuple(c for i in range(n)for c in
              (G(self.d,2*i),F(self.d,self.k,2*i+1,2*i)))+(G(self.d,2*n),)

    def run(self,n):return gr.decode(self.code(n))


@lru_cache(maxsize=1024)
def locate(bt,t,d):
    low=-1
    high=d+2
    while low+1<high:
        m=(low+high)//2
        z=Fork(d,m if m<=d else None)
        if z.at(bt)<=t:low=m
        else:high=m
    if low<0:return None,False
    z=Fork(d,low if low<=d else None)
    return z,z.at(bt)==t

"""一个根上的多枚高位置，向右单对费用的次数非增。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache

from experimental.fork_band import G, bare
from experimental.three import pay
from full import grades as gr, weak_y as w
from full.polynomial_y import product
from full.mass_y import act


def addr(p,b):
    return w.extend((),p,b)


def amount(values,h):
    if h==0:
        return values[-1]-values[-2]
    return act(product(len(values),h+1)[-1],(*values,0))


@dataclass(frozen=True)
class OneList:
    d:int
    hs:tuple[int,...]
    i:int|None=None

    def __post_init__(self):
        if self.i is None:
            object.__setattr__(self,'i',self.d+1)
        if any(type(x)is not int for x in (self.d,*self.hs,self.i)):
            raise ValueError('所有次数应为自然数')
        if not self.hs or self.d<0 or not (0<=self.hs[-1] and self.hs[0]<self.i<=self.d+1):
            raise ValueError('需要非空串，0≤h_m≤h_1<i≤d+1')
        if any(a<b for a,b in zip(self.hs,self.hs[1:])):
            raise ValueError('费用次数必须非增')

    @property
    def m(self):
        return len(self.hs)

    @property
    def r(self):
        return self.i-1

    def table(self):
        b=(addr(0,self.d+1),)+tuple(addr(0,h)for h in self.hs)
        return tuple(b[:j] for j in range(len(b)))+((addr(0,self.i),)+b[1:],)

    @lru_cache(maxsize=1024)
    def y(self):
        y=[1,self.d+3]
        for h in self.hs:
            y.append(y[-1]+amount(y,h))
        y[-1]-=self.d-self.r
        return tuple(y)

    def suffix(self,p,j,u):
        out=tuple((p+s,(self.hs[s-1],())) for s in range(j-1,0,-1)
                  if self.hs[s-1]>self.hs[s])
        if u>self.hs[0]:
            out+=((p,(u,())),)
        return out

    @lru_cache(maxsize=2048)
    def rows(self,p=0):
        out=[G(self.d,p)]
        for j,h in enumerate(self.hs,1):
            u=self.d if j<self.m else self.r
            e=pay(p+j,self.d,h,p+j+1,p)
            out.append(e+self.suffix(p,j,u)+((p,bare),))
        return tuple(out)

    def form(self):
        return ((),)+self.rows()

    def bt(self):
        return gr.decode(self.form())

    def at(self,bt):
        return self.bt()if bt else self.y()

    def code(self,n):
        if type(n)is not int or n<0:raise ValueError('支号应为自然数')
        cols=[()]
        for j in range(n+1):
            a=self.rows(j*(self.m+1))
            cols.extend(a[:-1])
            if j<n:cols.append(a[-1][:-1])
        return tuple(cols)

    @classmethod
    def read_form(cls,f):
        if len(f)<3 or f[0] or not f[1] or any(len(c)<2 for c in f[2:]):
            return None
        d=f[1][0][1][0]
        hs=tuple(c[1][1][0] if c[1][0]==j else 0 for j,c in enumerate(f[2:],1))
        q,(u,_)=f[-1][-2]
        r=u if q==0 else hs[0]
        try:v=cls(d,hs,r+1)
        except ValueError:return None
        return v if v.form()==f else None

    @classmethod
    def read_y(cls,t):
        if len(t)<3 or t[0]!=1 or t[1]<3:return None
        d=t[1]-3
        high=d
        hs=[]
        for r in range(2,len(t)):
            a,b=-1,high
            target=t[r]-t[r-1]
            if target<1:return None
            while b>a+1:
                c=(a+b)//2
                if amount(t[:r],c)>=target:b=c
                else:a=c
            diff=amount(t[:r],b)-target
            if diff<0 or r+1<len(t)and diff:return None
            high=b
            hs.append(b)
        try:v=cls(d,tuple(hs),d+1-diff)
        except ValueError:return None
        return v if v.y()==t else None

    @classmethod
    def read(cls,bt,t):
        return cls.read_form(gr.encode(t,check=False)) if bt else cls.read_y(t)


def convert(bt,t):
    v=OneList.read(bt,t)
    if v is None:raise ValueError('未命中非增单对族')
    return v.at(not bt)


def points(D=3,M=4):
    from itertools import combinations_with_replacement
    for d in range(D+1):
        for m in range(1,M+1):
            for hs in combinations_with_replacement(range(d,-1,-1),m):
                for i in range(hs[0]+1,d+2):
                    yield OneList(d,hs,i)


def run(D=3,M=4):
    from full.embedding import bt_standard
    from low.native_bt import bt_step
    hits=0
    ordered={}
    for v in points(D,M):
        y=v.y()
        assert y==w.decode(v.table())
        assert w.standard(y)
        b=v.bt()
        assert bt_standard(b)
        assert v==OneList.read(True,b)==OneList.read_y(y)
        assert convert(True,b)==y and convert(False,y)==b
        assert all(gr.decode(v.code(n))==bt_step(b,n)for n in range(3))
        assert y not in ordered
        ordered[y]=b
        hits+=1
    bs=[ordered[y] for y in sorted(ordered)]
    assert all(a<b for a,b in zip(bs,bs[1:]))
    x=OneList(10**20,(10**19,10**10,10,0),10**20-3)
    assert x==OneList.read_form(x.form())==OneList.read_y(x.y())
    return hits


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))

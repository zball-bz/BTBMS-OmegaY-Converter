"""留父的实际第 m>0 支，任意 d≥h≥0。"""
from __future__ import annotations
from dataclasses import dataclass

from experimental.fork_band import G, V, bare
from experimental.three import parameters, mass
from full import grades as gr, weak_y as w
from full.polynomial_y import product, solve


def pay(d,h,x,g,p):
    return tuple((g,t) for _,t in V(d,h,x,p))


def R(d,h,g,p):
    q=pay(d,h,g+1,g,p)
    if h<d:
        q+=((p,(d,())),)
    return q+((p,bare),)


@dataclass(frozen=True)
class AliasBranch:
    d:int
    h:int
    m:int

    def __post_init__(self):
        if any(type(x) is not int for x in (self.d,self.h,self.m)):
            raise ValueError('参数应为整数')
        if not (self.d>=self.h>=0 and self.m>=1):
            raise ValueError('要求 d≥h≥0 且 m≥1')

    def y(self):
        d,h,m=self.d,self.h,self.m
        if h==0:
            return tuple(1+(d+2)*t for t in range(m+2))
        if m==1:
            return 1,d+3,mass(d+3,h)+d+3
        return solve(product(m+2,h+1),(1,)+(d+2-h,)*(m+1)+(0,))[:-1]

    def pair(self,p):
        return (G(self.d,p),)+tuple(R(self.d,self.h,g,p)
                                  for g in range(p+1,p+1+self.m))

    def code(self,n):
        if type(n)is not int or n<0:
            raise ValueError('取支次数应为自然数')
        ans=[()]
        for i in range(n+1):
            f=self.pair(i*(self.m+1))
            ans.extend(f[:-1])
            if i<n:
                ans.append(f[-1][:-1])
        return tuple(ans)

    def form(self):
        return ((),)+self.pair(0)

    def bt(self):
        return gr.decode(self.form())

    def at(self,bt):
        return self.bt() if bt else self.y()

    @classmethod
    def read(cls,bt,t):
        if bt:
            return cls.read_form(gr.encode(t,check=False))
        if len(t)<3 or t[0]!=1 or t[1]<3:
            return None
        a=t[1]
        if not a<t[2]<=a+mass(a,a-2):
            return None
        i,j,k=parameters(a,t[2])
        if i!=a-2 or k!=j or j>a-3:
            return None
        v=cls(a-3,j,len(t)-2)
        return v if v.y()==t else None

    @classmethod
    def read_form(cls,f):
        if len(f)<3 or f[0] or not f[1] or len(f[2])<2:
            return None
        d=f[1][0][1][0]
        p,(h,_)=f[2][1]
        if p!=1:
            h=0
        if not 0<=h<=d:
            return None
        v=cls(d,h,len(f)-2)
        return v if v.form()==f else None


def convert(bt,t):
    a=AliasBranch.read(bt,t)
    if a is None:raise ValueError('不属于给定留父支')
    return a.at(not bt)


def test(D=4,M=5):
    from low.native_bt import bt_step
    from full.embedding import bt_standard
    cnt=0
    for d in range(D+1):
        for h in range(d+1):
            p=w.extend((),0,h)
            H=w.extend((),0,d+1)
            for m in range(1,M+1):
                z=AliasBranch(d,h,m)
                y=z.y()
                assert y==w.decode(((),)+tuple((H,)+(p,)*i for i in range(m+1)))
                assert w.standard(y)
                b=z.bt()
                assert bt_standard(b)
                assert z.read(False,y)==z==z.read(True,b)
                assert convert(True,b)==y and convert(False,y)==b
                for n in range(4):
                    assert bt_step(b,n)==gr.decode(z.code(n))
                cnt+=1
    return cnt


if __name__=='__main__':
    print(test())
    v=AliasBranch(10**20,10**19,4)
    assert v.read(False,v.y())==v==v.read_form(v.form())
    print(tuple(len(str(x)) for x in v.y()))

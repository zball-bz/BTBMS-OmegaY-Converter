"""先较高单对再给双对定价，保留前一高位置的外名。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from experimental.three import pay,G,B as bare
from full import grades as gr,weak_y as w


def one(p,b):return w.extend((),p,b)
def two(h,p,q,k):return w.extend(one(p,h+1),q,k)
def W(p,g,x,b):return (g,(b,(((x,bare),(p,bare)),)))


@dataclass(frozen=True)
class OpenFork:
    d:int
    t:int
    h:int
    k:int
    r:int

    def __post_init__(self):
        if not all(type(s)is int for s in (self.d,self.t,self.h,self.k,self.r)):
            raise ValueError('只读自然数')
        if not 0<=self.k<=self.h<self.t<=self.r<=self.d:
            raise ValueError('需 0≤k≤h<t≤r≤d')

    def table(self):
        H=one(0,self.d+1)
        v=one(0,self.t)
        return ((),(H,),(H,v),(one(0,self.r+1),v,two(self.h,0,2,self.k)))

    def y(self):return w.decode(self.table())

    @property
    def m(self):return 2

    def fee(self,p,s):
        if s==1:return pay(p+1,self.d,self.t,p+2,p)
        g=p+2
        return (pay(g,self.d,0,g+1,p)
                +(W(p+1,g,g+1,self.h),)
                +(((g,(self.h,())),)if self.h else ())
                +((g,(self.k,())),))

    @lru_cache(maxsize=10000)
    def rows(self,p=0):
        a=self.fee(p,1)
        if self.t<self.d:a+=((p,(self.d,())),)
        a+=((p,bare),)
        b=self.fee(p,2)+((p+1,(self.t,())),)
        if self.t<self.r:b+=((p,(self.r,())),)
        return G(self.d,p),a,b+((p,bare),)

    def form(self):return ((),)+self.rows()

    def bt(self):return gr.decode(self.form())

    def at(self,bt):return self.bt() if bt else self.y()

    @classmethod
    def read_form(cls,f):
        if len(f)!=4 or f[0] or not f[1] or len(f[2])<2 or len(f[3])<5:
            return None
        d=f[1][0][1][0]
        t=f[2][1][1][0]
        h=f[3][1][1][0]
        idx=2+int(h>0)
        k=f[3][idx][1][0]
        r=f[3][-2][1][0] if f[3][-2][0]==0 else t
        try:v=cls(d,t,h,k,r)
        except ValueError:return None
        return v if v.form()==f else None

    @classmethod
    def read_y(cls,y):
        if len(y)!=4 or y[0]!=1 or y[1]<4:return None
        a=w.encode(y,check=False)
        c=a[-1]
        if len(c[1])!=2 or len(c[2])!=3:return None
        try:v=cls(y[1]-3,w.degree(c[1]),c[2][0][2]-1,w.degree(c[2]),w.degree(c[0])-1)
        except ValueError:return None
        return v if v.table()==a else None

    def code(self,n):
        if type(n)is not int or n<0:raise ValueError('需要非负支号')
        out=[()]
        for k in range(n+1):
            v=self.rows(3*k)
            out+=v[:-1]
            if k<n:out.append(v[-1][:-1])
        return tuple(out)


def convert(bt,t):
    q=OpenFork.read_form(gr.encode(t,check=False)) if bt else OpenFork.read_y(t)
    if q is None:raise ValueError('未命中先单后双的四位词')
    return q.at(not bt)


def points(D):
    for d in range(1,D+1):
        for r in range(1,d+1):
            for t in range(1,r+1):
                for h in range(t):
                    for k in range(h+1):
                        yield OpenFork(d,t,h,k,r)


def test(D=5):
    from full.embedding import bt_standard
    from low.native_bt import bt_step
    xy={}
    for v in points(D):
        y=v.y()
        b=v.bt()
        assert w.standard(y)
        assert bt_standard(b),(v,y)
        assert v==v.read_y(y)==v.read_form(v.form())
        assert convert(False,y)==b and convert(True,b)==y
        assert y not in xy
        xy[y]=b
        for n in range(3):
            assert gr.decode(v.code(n))==bt_step(b,n)
    z=[xy[y]for y in sorted(xy)]
    assert all(a<b for a,b in zip(z,z[1:]))
    xl=OpenFork(10**20,10**18,10**9,10**8,10**19)
    assert xl==xl.read_form(xl.form())==xl.read_y(xl.y())
    return len(xy)


if __name__=='__main__':
    print(test())

"""纯双列与第二个外名之间，在同一内列写入一笔外名及一枚末裸。"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from full import grades as gr

from .m_scale import standard as whole

bare=gr.BARE


def K(x,p,d):
    return d,(((x,bare),(p,bare)),)


def fee(x,p,d,k):
    return ((p,K(x,p,d)),)+(((p,(k,())),) if k else ())


def D(x,p,d,k,l):
    """高度 H 的第 l+1 份，使用已去掉双列的紧凑物理号。"""
    h=(d,())
    for j in range(l,-1,-1):
        b=x+2*j
        a=p if j==0 else b-1
        h=d,(((b,bare),)+fee(b+1,a,d,k),((b+1,h),))
    return h


@dataclass(frozen=True,order=True)
class StackFee:
    d:int
    k:int

    def __post_init__(self):
        if type(self.d)is not int or type(self.k)is not int or not 0<=self.k<=self.d:
            raise ValueError("需 d≥k≥0")

    def raw(self):
        return (1,)+self.y()[4:]

    def y(self):
        x=whole(self.d)
        return x[:-1]+(x[-2]+3+self.k,)

    def bt(self):
        return gr.decode(((),((0,(self.d,(((1,bare),)+fee(2,0,self.d,self.k)+((0,bare),),))),)))

    def at(self,bt):
        return self.bt()if bt else self.y()

    def run(self,n):
        if type(n)is not int or n<0:raise ValueError("支号应非负")
        return gr.decode(((),((0,D(1,0,self.d,self.k,n-1)),)))

    @classmethod
    def read(cls,bt,t):
        if not bt:
            if len(t)!=9:raise ValueError("需要九位词")
            x=cls(t[1]-3,t[-1]-t[-2]-3)
        else:
            if len(t)!=2 or len(t[1])!=1:raise ValueError("需要一列一笔")
            d,a=gr.encode(t,check=False)[1][0][1]
            if len(a)!=1 or len(a[0])not in(3,4):raise ValueError("需要内列三或四笔")
            x=cls(d,0 if len(a[0])==3 else a[0][2][1][0])
        if x.at(bt)!=t:raise ValueError("未命中内列费用")
        return x


@lru_cache(maxsize=2048)
def locate(bt,t,d):
    i,j=-1,d+1
    while i+1<j:
        m=(i+j)//2
        if StackFee(d,m).at(bt)<=t:i=m
        else:j=m
    return i,i>=0 and StackFee(d,i).at(bt)==t

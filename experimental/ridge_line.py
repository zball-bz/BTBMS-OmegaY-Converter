"""1,a,H,c 一整行。H 是首个复制点的第三项。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from full import grades as gr,weak_y as w
from full.chain_mass import direct
from full.copied_digit import DigitRow
from .three import letter,B
from .direct_user import Visit
from .dormant_copy import K,J,Leaf


def receipt(D,x,p):
    return ((p,K(D-1,x,p)),(p,J(D-1,x)))


@lru_cache(maxsize=256)
def digits(a):
    if type(a)is not int or a<3:raise ValueError("a 至少是 3")
    return direct((a-2,),2)


@dataclass(frozen=True,order=True)
class RepeatBlocks:
    a:int
    m:int
    next_leaf:int=0

    def __post_init__(self):
        digits(self.a)
        if type(self.m)is not int or self.m<=0:raise ValueError("需要正数个整组")
        if type(self.next_leaf)is not int or not 0<=self.next_leaf<=self.a or self.next_leaf==1:
            raise ValueError("末叶接受 2 至 a，也可以省去")

    @property
    def D(self):return self.a-2
    @property
    def H(self):return digits(self.a)[2]

    def y(self):
        return (1,)+(self.a,self.H)*self.m+((self.next_leaf,) if self.next_leaf else ())
    def form(self):
        f=((),)+tuple(receipt(self.D,i,0)for i in range(1,self.m+1))
        return f+((((0,letter(self.m+1,self.next_leaf-2)),),)if self.next_leaf else ())
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()

    @classmethod
    def read(cls,bt,t):
        if not t:return None
        if bt:
            if len(t)<2 or len(t[1])!=2:return None
            f=gr.encode(t,check=False)
            a=f[1][0][1][0]+3
            m=len(f)-1
            y=0
            if len(t[-1])==1:
                (d,h)=f[-1][0][1]
                m-=1
                y=2+d+int(bool(h))
            try:z=cls(a,m,y)
            except ValueError:return None
            return z if z.form()==f else None
        if len(t)<3 or t[1]<3:return None
        m=(len(t)-1)//2
        try:z=cls(t[1],m,t[-1]if len(t)%2==0 else 0)
        except ValueError:return None
        return z if z.y()==t else None


@dataclass(frozen=True,order=True)
class RidgeLine:
    a:int
    c:int
    def __post_init__(self):
        if type(self.c)is not int or not 1<=self.c<=self.maximum:raise ValueError(f"末数须在 1 至 {self.maximum}")
    @property
    def D(self):return self.a-2
    @property
    def d(self):return self.a-3
    @property
    def H(self):return digits(self.a)[2]
    @property
    def maximum(self):return digits(self.a)[3]
    @property
    def local(self):return Visit(self.a,0,self.c)
    def y(self):return 1,self.a,self.H,self.c
    def form(self):
        if self.c>self.H+1:
            return DigitRow((self.D,),1).form(self.c)
        if self.c==self.H+1:return Leaf((self.D,),1,0).form()
        f=(),receipt(self.D,1,0)
        if self.c==1:return f+((),)
        if self.c<=self.a:return f+(((0,letter(2,self.c-2)),),)
        if self.c==self.a+1:return f+(((1,B),),)
        return f+(self.local.T(1,x=2),)
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()

    @classmethod
    def from_form(cls,f):
        if len(f)not in (3,4)or f[0]or not f[1]:return None
        d,body=f[1][0][1]
        a=d+2+int(bool(body))
        if a<3:return None
        if body:
            if len(f[1])!=2:return None
            lo,hi=0,digits(a)[2]+2
            while hi-lo>1:
                i=(lo+hi)//2
                if cls(a,i).form()<=f:lo=i
                else:hi=i
            if not lo:return None
            z=cls(a,lo)
            return z if z.form()==f else None
        c=DigitRow((a-2,),1).read_form(f)
        return cls(a,c) if c is not None else None

    @classmethod
    def read(cls,bt,t):
        if bt:return cls.from_form(gr.encode(t,check=False))
        if len(t)!=4 or t[0]!=1 or t[1]<3:return None
        try:z=cls(t[1],t[-1])
        except ValueError:return None
        return z if z.y()==t else None

    @classmethod
    def parse(cls,s):
        v=s.strip().replace("，",",").split(",")
        if len(v) not in (2,4):raise ValueError("应写 a,c 或完整的 1,a,H,c")
        a=int(v[-3] if len(v)==4 else v[0])
        c=digits(a)[-1] if v[-1].strip()=="*" else int(v[-1])
        z=cls(a,c)
        if len(v)==4 and tuple(map(int,v[:-1]))!=z.y()[:-1]:raise ValueError("给定前缀不是首复制点")
        return z


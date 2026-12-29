"""从第三位起在同一个高位置给付一串不增的词。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import cached_property
from .third_repeat import Equal,Three,B
from experimental.direct_user import Visit
from experimental.three import letter,locate_form
from . import grades as gr,weak_y as w

def token(a,b,p,g,x):
    # 中间行在局部 p,g 以外不会用到早号。
    if b==a+1:return ((g,B),)
    if b<=a:return () if b==1 else ((p,letter(x,b-2)),)
    return Visit(a,0,b).T(g,p,x)

@dataclass(frozen=True,order=True)
class Tier:
    a:int
    b:int
    @cached_property
    def spec(self):return Three(self.a,self.b).spec()
    @property
    def d(self):return self.a-3
    @property
    def i(self):return self.spec[1]
    @property
    def j(self):return self.spec[2]
    @property
    def k(self):return self.spec[3]
    @property
    def h(self):return self.j-int(self.k<self.j)
    @property
    def phase(self):
        if self.i>self.h:return '+'
        return '-' if self.k else '='
    @property
    def t(self):
        if self.phase=='+':return self.k if self.k<self.j else -1
        return self.k-1
    def price(self,p,g):
        if self.t<0:return w.extend((),p,self.h)
        return w.extend(w.extend((),p,self.j),g,self.t)
    def row(self,p,g,x):return token(self.a,self.b,p,g,x)
    def main(self,p,x):
        u=Three(self.a,self.b).form()[1]
        return gr._move((u,),lambda j:p if j==0 else x)[0]

@dataclass(frozen=True,order=True)
class Bundle:
    a:int
    items:tuple[int,...]
    leaf:int=0
    def __post_init__(self):
        if not self.items or type(self.a)is not int or self.a<3 or any(type(i)is not int for i in self.items):
            raise ValueError("第二位不小于 3，要求非空的不增尾段")
        if not self.a+1<self.items[-1]<=self.items[0]<=Three(self.a,1).top:
            raise ValueError("活动末段不合")
        if any(t<u for t,u in zip(self.items,self.items[1:])):raise ValueError("同一用户的末数必须不增")
        if type(self.leaf)is not int or not 0<=self.leaf<=self.a+1:raise ValueError("最后一位越界")

    @property
    def m(self):return len(self.items)
    @property
    def d(self):return self.a-3
    @cached_property
    def labels(self):return tuple(Tier(self.a,b)for b in self.items)
    @property
    def first(self):return self.labels[0]
    @property
    def last(self):return self.labels[-1]
    @property
    def hidden(self):return int(self.first.j==self.a-2 and self.first.phase!='=')
    def y(self):return (1,self.a)+self.items+((self.leaf,)if self.leaf else ())
    def group(self,p,g):
        return (self.first.main(p,g),)+tuple(
            v.row(p,g,g+i)for i,v in enumerate(self.labels[self.hidden:],1))
    def form(self):
        a=((),)+self.group(0,1)
        return a+(token(self.a,self.leaf,0,1,len(a)),) if self.leaf else a
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt() if bt else self.y()

    @classmethod
    def from_y(cls,y):
        if len(y)<3 or y[0]!=1:return None
        a=y[1]
        t=y[2:]
        leaf=t[-1] if t[-1]<=a+1 else 0
        try:return cls(a,t[:-1] if leaf else t,leaf)
        except ValueError:return None

    @classmethod
    def from_form(cls,f):
        if len(f)<2 or f[0] or not f[1]:return None
        d,h=f[1][0][1]
        a=d+2+int(bool(h))
        if a<3:return None
        v=locate_form(f,a)[0]
        if not v or not a+1<v.b<=v.top:return None
        l=len(v.form())
        if f[:l]!=v.form():return None
        u=v.b
        S=[u]
        leaf=0
        for i in range(l,len(f)):
            row=f[i]
            lo=0;hi=u+1
            while hi>lo+1:
                x=(lo+hi)//2
                if token(a,x,0,1,i)<=row:lo=x
                else:hi=x
            if not lo or token(a,lo,0,1,i)!=row:return None
            if lo<=a+1:
                if i!=len(f)-1:return None
                leaf=lo
            else:S.append(lo)
            u=lo
        z=cls(a,tuple(S),leaf)
        return z if z.form()==f else None

    @classmethod
    def read(cls,bt,t):
        return cls.from_form(gr.encode(t,check=False))if bt else cls.from_y(t)


@dataclass(frozen=True)
class Batch:
    """同一个空根上并列若干个完整的同形组。leaf 可为空或位于 1 到 a。"""
    a:int
    items:tuple[int,...]
    copies:int=2
    leaf:int=0

    def __post_init__(self):
        if type(self.copies)is not int or self.copies<1:raise ValueError
        if type(self.leaf)is not int or not 0<=self.leaf<=self.a:raise ValueError
        _=self.unit
    @cached_property
    def unit(self):return Bundle(self.a,self.items)
    @property
    def d(self):return self.a-3
    @property
    def after(self):return Bundle(self.a,self.items,self.a+1)
    def y(self):
        return (1,)+( (self.a,)+self.items )*self.copies+((self.leaf,)if self.leaf else ())
    def form(self):
        U=tuple(c for i in range(self.copies)for c in self.unit.group(0,1+i*(self.unit.m+1-self.unit.hidden)))
        return ((),)+U+((token(self.a,self.leaf,0,1,len(U)+1),)if self.leaf else ())
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()

    @classmethod
    def read(cls,bt,t):
        if len(t)<3:return None
        if bt:
            f=gr.encode(t,check=False)
            if f[0]or not f[1]:return None
            cut=next((i for i in range(2,len(f))if not f[i] or not f[i][0][0]),None)
            if not cut or not f[cut] or f[cut][0][1][0]!=f[1][0][1][0]:return None
            z=Bundle.from_form(f[:cut])
            if not z or z.leaf:return None
            L=cut-1
            if len(f)<cut+L:return None
            m,k=divmod(len(f)-1,L)
            if k>1:return None
            e=0
            if k==1 or L==1 and f[-1]!=z.group(0,len(f)-1)[0]:
                m-=int(not k)
                if not f[-1]:e=1
                else:
                    d,h=f[-1][0][1];e=d+2+int(bool(h))
        else:
            if len(t)<5 or t[0]!=1 or t[1]<3:return None
            i=next((j for j in range(2,len(t)) if t[j]<=t[1]),None)
            if not i or t[i]!=t[1] or i==2:return None
            z=Bundle.from_y(t[:i])
            if not z or z.leaf:return None
            m,k=divmod(len(t)-1,i-1)
            if k>1:return None
            e=t[-1]if k else 0
        if m<=1:return None
        try:v=cls(z.a,z.items,m,e)
        except ValueError:return None
        return v if (v.form()==f if bt else v.y()==t)else None


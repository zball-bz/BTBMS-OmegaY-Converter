"""弱降的正前缀及实付至其各个截口的末列。"""
from __future__ import annotations
from dataclasses import dataclass
from bisect import bisect_left
from functools import cached_property
from experimental.fork_prefix import at_bt,peel_bt
from experimental.cnf_upper import _valid
from .copied_digit import line,DigitRow
from .plateau import Plateau,Run
from . import grades as gr

def amount(v,r,g,j):
    """以第 j 个实号的零次行在位置 k+g 截断。g 为末组中的相对号。"""
    u=line(v,r)
    i=len(v)-1+g
    return u[i+1]-(line(v[j:],r)[i+1-j]-line(v[j:],r)[i-j]-1)

@dataclass(frozen=True,order=True)
class Head:
    levels:tuple
    r:int
    c:int
    def __post_init__(self):
        _valid(self.levels)
        if len(self.levels)<2 or not self.D or type(self.r)is not int or self.r<1:
            raise ValueError("需要正前缀、正末次、正复制数")
        if type(self.c)is not int or not self.top[self.p]<self.c<=self.top[-2]:
            raise ValueError("未命中带早头末行")
        if self.tip:_=self.j
    @property
    def D(self):return self.levels[-1]
    @property
    def d(self):return self.D-1
    @property
    def head(self):return self.levels[:-1]
    @property
    def p(self):return len(self.head)
    @property
    def top(self):return line(self.levels,self.r)
    @property
    def shaft(self):return line((self.D,),self.r)
    @property
    def g(self):return bisect_left(self.top,self.c)-1-self.p
    @property
    def tail(self):return self.r+1-self.g
    @property
    def local_c(self):return self.c-self.top[self.p+self.g+1]+self.shaft[self.g+1]
    @property
    def local(self):
        return Plateau(self.D,self.r,self.shaft[self.g]+1 if self.tip else self.local_c)
    @property
    def tip(self):return self.local_c<=self.shaft[self.g]+1
    @cached_property
    def j(self):
        if not self.tip:return self.p
        for j in range(0 if self.g else self.p,self.p+1):
            if self.c==amount(self.levels,self.r,self.g,j):return j
        raise ValueError("不是已核对的零次截口")
    def y(self):return self.top[:-1]+(self.c,)
    def form(self):
        u=self.local.form()
        if self.tip:
            f=at_bt(u[:-1],self.head)
            return f+at_bt(((),u[-1]),self.head[:self.j])[1:]
        return at_bt(u,self.head)
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()
    @classmethod
    def edge(cls,v,r,g,j):
        if not 0<=g<=r or not 0<=j<len(v) or g==0 and j!=len(v)-1:raise ValueError("边界越界")
        return cls(v,r,amount(v,r,g,j))
    @classmethod
    def lift(cls,P,z):
        if not 2<=z.c<=z.ceiling:raise ValueError
        v=P+(z.D,)
        return cls(v,z.r,line(v,z.r)[len(P)+z.g+1]-z.top[z.g+1]+z.c)
    @classmethod
    def from_form(cls,v,r,f):
        if len(f)!=r+2 or not f[-1]:return None
        g=f[-1][0][0]
        if g>r:return None
        try:
            if len(f[-1])<=len(v) and f[-1][-1][1]==gr.BARE:
                obj=cls.edge(v,r,g,len(f[-1])-1)
            else:
                t=Plateau.from_form(peel_bt(f,v[:-1]))
                if not t:return None
                obj=cls.lift(v[:-1],t)
            return obj if obj.form()==f else None
        except (IndexError,ValueError):return None

    @classmethod
    def read(cls,v,r,bt,t):
        if bt:return cls.from_form(v,r,gr.encode(t,check=False))
        if len(t)!=len(v)+r+2:return None
        try:
            obj=cls(v,r,t[-1])
            return obj if obj.y()==t else None
        except (ValueError,IndexError):return None

@dataclass(frozen=True)
class Spread:
    levels:tuple
    r:int
    g:int
    copies:int
    def __post_init__(self):
        _valid(self.levels)
        if len(self.levels)<2 or self.copies<2:raise ValueError
        _=self.local
    @property
    def local(self):return Run(self.levels[-1],self.r,self.g,self.copies)
    @property
    def source(self):return Head.edge(self.levels,self.r,self.g,0)
    @property
    def D(self):return self.levels[-1]
    @property
    def d(self):return self.D-1
    @property
    def head(self):return self.levels[:-1]
    def y(self):
        t=self.source.y()[:-1]
        i=self.g+len(self.head)
        return t[:i]+t[i:]*self.copies
    def form(self):return at_bt(self.local.form(),self.head)
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()
    @classmethod
    def read(cls,v,r,bt,t):
        try:
            if bt:
                if len(t)<r+2 or not t[r+1]:return None
                g=t[r+1][0][0]+1
                if not 1<=g<=r:return None
                count,left=divmod(len(t)-g,r+1-g)
            else:
                k=len(v)-1
                if len(t)<k+r+4:return None
                g=t.index(t[k+r+2])-k
                if not 1<=g<=r:return None
                count,left=divmod(len(t)-k-g,r+2-g)
            if left or not 1<=g<=r:return None
            z=cls(v,r,g,count)
            return z if z.at(bt)==t else None
        except (IndexError,ValueError,ArithmeticError):return None


"""直接次数之后再接一次同根分叉。在两处装同一张标列。见 direct_user.md。"""
from __future__ import annotations
from dataclasses import dataclass
from full import grades as gr,weak_y as w
from .three import B,total,parameters,pay,letter

def one(p,k):return w.extend((),p,k)
def two(p,j,g,k):return w.extend(one(p,j),g,k)
def seal(D,t,p,x):return ((p,(D,())),(p,letter(x,t)))
def G(D,p):return ((p,(D,())),)
@dataclass(frozen=True)
class Visit:
 a:int
 t:int
 b:int
 def __post_init__(self):
    if type(self.a)is not int or self.a<3 or type(self.t)is not int or not 0<=self.t<=self.D:
       raise ValueError("首数至少为 3，内次数应不超过减二后的值")
    if type(self.b)is not int or not self.a+1<self.b<=self.H0:
       raise ValueError("末数不在共同祖先段")
 @property
 def H0(self):return total(self.a)-self.a+1
 @property
 def D(self):return self.a-2
 @property
 def d(self):return self.D-1
 @property
 def ijk(self):return parameters(self.a,self.b)
 @property
 def h(self):
    i,j,k=self.ijk
    return j-int(k<j)
 @property
 def plus(self):return self.ijk[0]>self.h
 @property
 def rep(self):return not self.plus and self.ijk[-1]>0
 @property
 def name(self):
    if self.plus:return "second" if self.ijk[1]==self.D else "first"
    if self.rep:return 'rep'
    return "copy"
 @property
 def first(self):return self.H0+1+self.t
 def y(self):return 1,self.a,self.first,self.b
 def M(self,p,x=None):return seal(self.D,self.t,p,p+1 if x is None else x)
 def T(self,g,p=0,x=None):
    if x is None:x=g+2
    i,j,k=self.ijk
    s=self.h
    if self.plus:
        row=pay(g,self.d,s,x,p)
        if k<j:row+=((g,(k,())),)
        if i>s+1:row+=((p,(i-1,())),)
        return row+((p,B),)
    return pay(g,self.d,s if k<j else 0,x,p)+((g,letter(x,k)),)
 def form(self):return ((),self.M(0),G(self.D,0),self.M(2),self.T(2))
 def bt(self):return gr.decode(self.form())
 def at(self,bt):return self.bt() if bt else self.y()

 @classmethod
 def read(cls,bt,t):
    if len(t)!=(5 if bt else 4) or (bool(t[0])if bt else t[0]!=1):return None
    if bt:return cls.from_form(gr.encode(t,check=False))
    try:q=cls(t[1],t[2]-total(t[1])+t[1]-2,t[-1])
    except ValueError:return None
    return q if q.y()==t else None
 @classmethod
 def from_form(cls,f):
    if len(f)!=5 or f[0] or len(f[1])!=2 or len(f[2])!=1 or f[1][0]!=f[2][0]:return None
    a=f[1][0][1][0]+2
    t,h=f[1][1][1]
    t+=int(bool(h))
    if a<3 or t>a-2:return None
    l,r=a+1,total(a)-a+2
    while r>l+1:
        b=(l+r)//2
        if cls(a,t,b).form()<=f:l=b
        else:r=b
    if l==a+1:return None
    q=cls(a,t,l)
    return q if q.form()==f else None

def cases(D=4):
    for a in range(3,D+3):
        for t in range(a-1):
            for b in range(a+2,total(a)-a+2):
                yield Visit(a,t,b)

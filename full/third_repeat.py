"""固定第一、二位后，把第三位原数重复，或在第三位后接紧邻末位。"""
from __future__ import annotations
from dataclasses import dataclass
from experimental.three import Three, G, B, V,total,locate_form,letter
from experimental.repeated_tip import Repeat,After
from .plateau import relocate
from . import grades as gr,weak_y as w

@dataclass(frozen=True,order=True)
class Equal:
    a:int
    b:int
    m:int=2
    def __post_init__(self):
        if type(self.a)is not int or self.a<3:raise ValueError('第二位要求至少 3')
        if type(self.b)is not int or not self.a<self.b<=total(self.a):raise ValueError('需要第二位以后更高的合法第三位')
        if type(self.m)is not int or self.m<0:raise ValueError('使用正重复数，或用零取紧邻上确界')
    @property
    def base(self):return Three(self.a,self.b)
    @property
    def d(self):return self.a-3
    @property
    def top(self):return self.base.top
    @property
    def spec(self):return self.base.spec()
    @property
    def i(self):return self.spec[1]
    @property
    def j(self):return self.spec[2]
    @property
    def k(self):return self.spec[3]
    @property
    def h(self):return self.j-int(self.j>self.k)
    @property
    def name(self):return self.spec[0]
    @property
    def family(self):
        if self.name=='crest':return 'peak' if self.k==self.j else 'raise' if self.i==self.j else 'self'
        return self.name
    def y(self):
        return (1,self.a)+(self.b,)*self.m if self.m else (1,self.a,self.b,self.b+1)
    def row(self,x):
        u=self.base.form()[-1]
        if self.name!='crest':return relocate(u,len(self.base.form())-1,x)
        p=relocate(u,1,x)
        return tuple((0 if self.family=='raise' and i==len(p)-1 else 1,h)for i,(_,h)in enumerate(p))
    def form(self):
        orig=self.base.form()
        if self.m==1:return orig
        if self.name=='tip':return Repeat(self.d,self.m-1).form() if self.m else After(self.d).form()
        if not self.m:
            x=orig if self.name!='crest' else orig+(self.row(2),)
            return x+(((len(x)-1,B),),)
        return orig+tuple(self.row(i)for i in range(len(orig),len(orig)+self.m-1))
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt() if bt else self.y()
    @classmethod
    def from_y(cls,y):
        if len(y)<4 or y[0]!=1 or y[1]<3 or y[2]<=y[1]:return None
        m=0 if y[3]!=y[2] else len(y)-2
        try:z=cls(y[1],y[2],m)
        except ValueError:return None
        return z if z.y()==y else None
    @classmethod
    def from_form(cls,f):
        if len(f)<3 or f[0] or not f[1]:return None
        d,h=f[1][0][1]
        a=d+2+int(bool(h))
        if a<3:return None
        b=locate_form(f,a)[0]
        if not b or b.b<=a:return None
        m=1+len(f)-len(b.form())
        for k in ((0,m) if f[-1]==((len(f)-2,B),)else (m,)):
            if k==1:continue
            z=cls(a,b.b,k)
            if z.form()==f:return z
        if b.b==a+1 and len(f)>=4:
            z=cls(a,b.b,len(f)-2)
            if z.form()==f:return z
        return None
    @classmethod
    def read(cls,bt,t):
        return cls.from_form(gr.encode(t,check=False)) if bt else cls.from_y(t)


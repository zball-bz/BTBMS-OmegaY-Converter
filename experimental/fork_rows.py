"""三位词分叉的任意第二次数串，包括全部非空重复支。记号见 fork_rows.md。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from full import grades as gr, weak_y as w
from experimental import cnf_upper as cn
from experimental.three import G,B,pay,letter,Three


def one(p,k):return w.extend((),p,k)

def channel(p,j,g,k):return w.extend(one(p,j),g,k)


@dataclass(frozen=True,order=True)
class Row:
    d:int
    j:int
    inner:tuple[int,...]
    i:int

    def __post_init__(self):
        if any(type(k)is not int for k in (self.d,self.j,self.i))or not 1<=self.j<=self.d:
            raise ValueError("需要 d≥j≥1")
        if not self.h<=self.i<=self.d+1:raise ValueError("需要 j−1≤i≤d+1")
        cn._valid(self.inner)
        if not self.inner or self.inner[0]>self.h:raise ValueError("需要非空、弱降且小于 j 的次数串")

    @property
    def h(self):return self.j-1
    @property
    def m(self):return len(self.inner)
    @property
    def r(self):return self.i-1
    @property
    def plus(self):return self.i>self.h
    @property
    def alias(self):return not self.plus and not self.inner[-1]

    def table(self):
        top=one(0,self.d+1)
        e=(top,)+tuple(channel(0,self.j,l,k)for l,k in enumerate(self.inner,1))
        return tuple(e[:x] for x in range(len(e)))+((one(0,self.i),)+e[1:],)

    def y(self):return w.decode(self.table())

    def core(self,p,g,x,*,skip=False):
        return pay(g,self.d,self.h,x,p)+tuple((g,(k,()))for k in (self.inner[:-1] if skip else self.inner))

    def column(self,p):
        f=self.core(p,p+1,p+2,skip=not self.plus)
        if self.plus:
            if self.r>self.h:f+=((p,(self.r,())),)
            return f+((p,B),)
        return f+((p+1,letter(p+2,self.inner[-1])),)

    def form(self):return (),G(self.d,0),self.column(0)

    def bt(self):return gr.decode(self.form())

    def at(self,bt):return self.bt()if bt else self.y()

    def groups(self,n):
        if n<0:raise ValueError("支号需非负")
        if self.plus:
            return ((),)+tuple(c for p in range(0,2*n,2) for c in
                                (G(self.d,p),self.column(p)[:-1]))+(G(self.d,2*n),)
        if self.alias:
            return ((),G(self.d,0))+tuple(self.core(0,g,g+1,skip=True)+((0,(self.d,())),(0,B))
                                 for g in range(1,n+1))
        return ((),G(self.d,0),self.core(0,1,2,skip=True)+((1,(self.inner[-1]-1,())),)*n)

    def lowered(self,n):
        if self.plus or self.alias or type(n)is not int or n<=0:raise ValueError("需要负号正末次和正支号")
        return Row(self.d,self.j,self.inner[:-1]+(self.inner[-1]-1,)*n,self.d+1)

    @classmethod
    def rep_branch(cls,x:Three,n:int):
        name,i,j,k=x.spec()
        if name!="rep"or type(n)is not int or n<1:raise ValueError("需要重复型三位词及正支号")
        return cls(x.d,j,(k-1,)*n,x.d+1)

    @classmethod
    def recognize(cls,bt,t):
        if len(t)<3:raise ValueError("需要至少三个位置")
        if not bt:
            a=w.encode(t,check=False)
            last=a[-1]
            if len(last[-1])!=3:raise ValueError("缺少共同的两对地址")
            d=t[1]-3;j=last[-1][0][2]
            i=w.degree(last[0])
            inner=tuple(w.degree(k)for k in last[1:])
            z=cls(d,j,inner,i)
            if z.table()!=a:raise ValueError("中间费用不合")
            return z
        return cls.read_form(gr.encode(t,check=False))

    @classmethod
    def read_form(cls,f):
        if len(f)!=3:raise ValueError("需要空根及两列")
        if not f[1]or len(f[2])<2:raise ValueError("费用不够")
        d=f[1][0][1][0]
        c=list(f[2][1:])
        positive=c[-1][0]==0
        if positive:c.pop()
        r=c.pop()[1][0] if c and c[-1][0]==0 else None
        end=()
        if not positive:
            x=c.pop()[1]
            end=(x[0]+1 if x[1] else 0,)
        h=c.pop(0)[1][0]if c and c[0][1][0]else 0
        i=((r if r is not None else h)+1)if positive else h
        inner=tuple(k for _,(k,_)in c)+end
        z=cls(d,h+1,inner,i)
        if z.form()!=f:raise ValueError("第三列不是该族端点")
        return z

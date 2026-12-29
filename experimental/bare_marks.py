"""公共纯价以后的末裸同胞。"""
from __future__ import annotations
from dataclasses import dataclass
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import show_bt,bt_step
from . import dormant as dm, cnf_upper as cn


def row(x,P,e,p=0):
    return tuple((p,cn.K(x,x)*j)for j in P)+((p,dm._J(x,e)if e>=0 else ()),)


@dataclass(frozen=True)
class Bare:
    prefix:tuple
    marks:tuple=()
    copies:int=1

    def __post_init__(self):
        cn._valid(self.prefix)
        cn._valid(self.marks)
        if self.prefix and self.marks and self.prefix[-1]<=self.marks[0]:
            raise ValueError("末标超出公共头")
        if type(self.copies)is not int or self.copies<1:raise ValueError("重复次数必须为正")

    @property
    def all(self):return self.marks+(-1,)*self.copies

    def y(self):
        v=cn.y_diagonal(self.prefix+(0,))
        return v[:-1]+tuple(v[-1]+d+1 for d in self.all)

    def bt(self):return ((),)+tuple(row(i,self.prefix,d)for i,d in enumerate(self.all,1))

    def at(self,bt):return self.bt()if bt else self.y()


def read(t,bt=False):
    t=tuple(t)
    if len(t)<2:return None
    if bt:
        if t[0]or any(not c for c in t[1:]):return None
        p=tuple(len(h)for q,h in t[1][:-1])
        ds=tuple(len(c[-1][1])-1 for c in t[1:])
    else:
        if t[0]!=1:return None
        s=0
        while s+1<len(t) and t[s+1]>t[s]:s+=1
        if not s:return None
        a=wy.encode(t[:s],check=False)
        p=tuple(wy.degree(c[j]) for j,c in enumerate(a[1:]))
        ds=tuple(x-t[-1]-1 for x in t[s:])
    try:
        z=Bare(p,tuple(i for i in ds if i>=0),ds.count(-1))
        return z if z.at(bt)==t else None
    except (TypeError,ValueError,IndexError):return None


def translate(t,bt=False):
    a=read(t,bt)
    if a is None:raise ValueError("未识别为末裸同胞")
    return a.at(not bt)

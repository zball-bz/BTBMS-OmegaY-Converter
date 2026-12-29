"""完整纯高行 G(Λ,r)。区别于把最后一列截低的对角复制点。"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import accumulate

from full import grades
from . import cnf_upper as cn
from .diagonal import Point


@dataclass(frozen=True,order=True)
class Pure:
    levels:tuple[int,...]
    copies:int=1
    def __post_init__(self):
        Point(self.levels,self.copies)
        if not self.levels or not self.levels[-1] or not self.copies:raise ValueError("纯高行需要非空正次数串和正列数")

    @property
    def d(self):return self.levels[-1]-1

    @property
    def block(self):return Point(self.levels,self.copies)

    def bt(self):return cn.bt_diagonal(self.levels,self.copies+1)

    def raw(self):
        T=self.block.y()
        u=tuple(accumulate(T,initial=1))
        z=2*u[-1]-u[-2]-(self.copies+1)*self.d
        return u+(z,z+1+T[-2])

    def y(self):
        T=self.block.y()
        return T+(T[-1]+1,)+self.raw()[1:]

    def at(self,bt):return self.bt() if bt else self.y()

    def y_run(self,n,*,raw=False):
        if type(n)is not int or n<0:raise ValueError("支号需要非负整数")
        y=self.raw() if raw else self.y()
        u=y[-1]-y[-4]-1
        return y[:-4]+tuple(a+i*u for i in range(n+1)for a in y[-4:-1])

    def bt_run(self,n):
        if type(n)is not int or n<0:raise ValueError("支号需要非负整数")
        r=self.copies
        P=self.levels[:-1]
        f=((),)+tuple(fee(i,self.levels) for i in range(r-1))
        return grades.decode(f+(fee(r-1,P)+((r-1,tower(r,r-1,self.d,n,P)),),))

    @classmethod
    def read(cls,t,bt):
        from full.calibrated import locate
        p,e=locate(bt,t)
        if e:raise ValueError("输入是对角截点")
        q=cls(p.levels,p.copies)
        if q.at(bt)!=t:raise ValueError("整项不是纯高行")
        return q


def fee(p,P):
    """在去掉每层连续双列的紧凑表上输出各笔纯价。"""
    return tuple((p,(k,()))for k in P)


def tower(x,p,d,j,P):
    """紧凑宿主 x，真实外名 p，最内层用 L_d，每包一层都重放相同 P。"""
    t=(d,())
    for h in range(x+j-1,x-1,-1):
        t=(d,(((h,grades.BARE),)+fee(p,P)+((p,t),),))
    return t

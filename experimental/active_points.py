"""对角段内，具有一次最低行活动的分界。证明见 active_points.md。"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import accumulate

from . import cnf_upper as cn
from .diagonal import Point
from .v_pair import cost
from .strong_anchors import K


@dataclass(frozen=True,order=True)
class Active:
    levels:tuple[int,...]
    copies:int=0
    degree:int|None=None

    def __post_init__(self):
        Point(self.levels,self.copies)
        if not self.levels or self.levels[-1]<2:
            raise ValueError("末次至少为二")

        if self.degree is None:object.__setattr__(self,"degree",self.d)
        if type(self.degree)is not int or not 1<=self.degree<=self.d:
            raise ValueError("活动次数须在 1 至末次减一之间")

    @property
    def d(self):return self.levels[-1]-1
    @property
    def parent(self):return Point(self.levels,self.copies)
    @property
    def head(self):return self.levels[:-1]

    def raw(self):
        t=self.parent.y()
        t=(1,)+tuple(accumulate(t,initial=1))[1:]
        return t+(2*t[-1]-t[-2]-(self.copies+1)*(self.d-self.degree),)

    def y(self):
        u=self.raw()
        t=self.parent.y()
        return t+(t[-1]+1,)+u[1:]

    def bt(self):
        r=self.copies
        init=cn.bt_diagonal(self.levels,r+1)
        tail=cn._letters(r+1,self.head)+cost(self.d,self.degree,r+1,r)+((r,()),)
        return init+(tail,)

    def run(self,n):
        if type(n)is not int or n<0:raise ValueError("份数须为自然数")
        r=self.copies
        out=list(cn.bt_diagonal(self.levels,r+1))
        for x in range(r+1,r+1+n):
            u=cn._letters(x,self.head)+cost(self.d,self.degree,x,x-1)
            if r:u+=((r-1,K(x,x)*(self.d+1)),)
            out.append(u)
        return tuple(out)

    def at(self,bt):
        return self.bt() if bt else self.y()



def locate_active(bt,t,point):
    """point 已由 calibrated.locate 求得。返回正活动次数档号，尚未到第一档取零。"""
    v,r=point.levels,point.copies
    if not v or v[-1]<2:return (0,False)
    high=v[-1]-1
    top=Active(v,r,high)
    if not bt:
        x=top.y()
        prefix=x[:-1]
        if t[:len(prefix)]!=prefix or len(t)<len(x):return (high if t>x else 0,False)
        z=t[len(prefix)]
        delta=x[-1]-z
        if delta<0:return high,False
        h=high-(delta+r)//(r+1)
        return max(0,h),h>=1 and len(t)==len(x) and delta%(r+1)==0
    lo,hi=0,high+1
    while lo+1<hi:
        m=(lo+hi)//2
        if Active(v,r,m).bt()<=t:lo=m
        else:hi=m
    return lo,lo>0 and Active(v,r,lo).bt()==t


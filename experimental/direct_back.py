"""二次裸父沿路径任意回落的候选与原生第一支。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import cached_property
from .direct_interior import Interior,which as lower, strong_base
from .direct_words import Direct,read,emit,width,wy,bt_step,bt_standard,show_bt
from .direct_power import normalize


def one(i,d=0):return wy.extend((),i,d)


def base_parent(c):
    return next(i for i in range(len(c)-1,-1,-1)if c[i])


@dataclass(frozen=True)
class Back:
    core:Interior
    parent:int

    @cached_property
    def y_parent(self):
        if self.parent==0:return 1
        for p,r in self.core.path:
            if p==self.parent:
                w,f=r[-1]
                cols=[()]
                emit(cols,0,w,f)
                return len(self.core.s)-len(cols)
        raise ValueError("不是右路父号")

    @cached_property
    def label(self):
        t=self.core.s
        p=self.y_parent
        r=base_parent(wy.encode(t,check=False)[p])
        return t[self.core.q]+1+t[p]-t[r]

    def y(self,*,raw=False):
        u=self.core.s+(self.label,)
        if raw:return u
        from .strong_crown import crown
        a=strong_base(self.core.reduced)
        return crown(a+(self.label,))

    def bt(self):
        return self.core.tree.bt()+(((self.core.x,()),(self.parent,())),)

    def check(self):
        t=self.core.s
        cols=wy.encode(t,check=False)
        x=self.core.q;p=self.y_parent
        y=self.y(raw=True)
        a=wy.encode(y,check=False)
        assert a[:-1]==cols
        expected=[() for _ in t]
        expected[x]=one(0)
        for k in range(x):
            if cols[x][k]:expected[k]=one(0)
        expected[p]=one(1)
        for k in range(1,p):
            if cols[p][k]:expected[k]=one(1)
        assert a[-1]==tuple(expected)
        assert wy.bad_root(a[-1])==p
        assert bt_standard(self.bt())
        return self


def bracket(t,bt=False):
    """识别上界公式的一端。返回候选对，等号尚未建立。"""
    from .strong_crown import crown,open_crown
    t=tuple(t)
    if bt:
        if len(t)<3 or len(t[-1])!=2 or any(h for p,h in t[-1]):return None
        p=t[-1][1][0]
        if not p:return None
        x=lower(t[:-1]+(t[-1][:1]+((0,()),),),True)
        if x is None or p not in dict(x.path[:-1]):return None
        u=Back(x,p)
    else:
        try:
            y=open_crown(t)
            c=wy.encode(y,check=False)[-1]
            q=base_parent(c)
            r=wy.bad_root(c)
            if not 1<r<q or c[q]!=one(0)or c[r]!=one(1):return None
            x=lower(crown(y[:-1]+(y[q]+2,)))
            if x is None:return None
            u=next((Back(x,p)for p,_ in x.path[:-1]if Back(x,p).y_parent==r),None)
            if u is None:return None
        except (ValueError,IndexError,StopIteration):return None
    return u if (u.bt()if bt else u.y())==t else None

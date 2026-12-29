"""在弱降的正对角前缀以后读分叉。要插在每列的第一父段，而非另加前面几列。"""
from __future__ import annotations
from dataclasses import dataclass
from experimental.fork_series import Series, Block, G, B,gr,one,w,cn
from experimental.fork_rows import Row
from experimental.three import Three
from experimental.single_rows import OneList
from experimental.double_single import Fusion
from experimental.single_double import OpenFork
from experimental.mixed_fork import Mix


def at_y(t,head):
    h=tuple(one(q,d)for q,d in enumerate(head))
    k=len(h)
    return tuple(h[:i]for i in range(k))+tuple(h+tuple(w.moved(x,0,k)for x in c) for c in t)

def at_bt(f,head):
    return ((),)+tuple(tuple((c[0][0],(k,()))for k in head)+c for c in f[1:])

def peel_y(a,head):
    k=len(head)
    if len(a)<k+2:raise ValueError("词长不足")
    t=[]
    for c in a[k:]:
        r=c[k:]
        if any(h and h[0][1]<k for h in r):raise ValueError("晚格引用了早组")
        t.append(tuple(w.moved(h,k,-k)for h in r))
    return tuple(t)

def peel_bt(f,head):
    k=len(head)
    if not f or any(len(c)<=k for c in f[1:]):raise ValueError("没有读到完整的公共费用")
    return ((),)+tuple(c[k:]for c in f[1:])

@dataclass(frozen=True)
class Lift:
    head:tuple[int,...]
    core:Series|Row|OneList|Fusion|Three|OpenFork|Mix

    def __post_init__(self):
        cn._valid(self.head+(self.core.d+1,))
        if isinstance(self.core,Three)and not in_range(self.core):raise ValueError("只对分叉段的三位词使用此前缀")

    @property
    def levels(self):return self.head+(self.core.d+1,)

    def table(self):return at_y(self.core.table(),self.head)
    def form(self):return at_bt(self.core.form(),self.head)
    def y(self):return w.decode(self.table())
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt() if bt else self.y()
    def branch(self,n):return Lift(self.head,self.core.branch(n))

def in_range(v):
    return v is not None and v.a>=3 and v.a+1<v.b<=v.top-2*v.d-2

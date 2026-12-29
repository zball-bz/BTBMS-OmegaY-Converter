"""任意弱降正串的首复制点。见 prefix_ridge.md。"""

from __future__ import annotations

from full import weak_y as wy
from full.embedding import bt_standard
from . import cnf_upper as cnf, diagonal, ridge


def pair(v):
    v=tuple(v)
    cnf._valid(v)
    if not v or not v[-1]:
        raise ValueError("对角串的末次必须为正")
    p=diagonal.Point(v,1)
    return p.y(),p.bt()


def to_bt(y):
    y=tuple(y)
    v=cnf.height(y)
    out,b=pair(v)
    if out!=y:raise ValueError("不在首复制族内")
    return b


def to_y(b):
    if not bt_standard(b):raise ValueError("需要界内标准 BT")
    v=cnf.bt_height(b,check=False)
    y,out=pair(v)
    if out!=b:raise ValueError("不在首复制族内")
    return y


class Prices:
    """固定一次真支预算，定价仅用于同一后裔内实地址的比较。"""
    def __init__(self, y, v, count):
        self.v=v
        self.d=v[-1]-1
        self.m=count
        self.a=wy.encode(y)
        self.ps=tuple(map(cnf.summary,self.a))
        self.r={}
        if max(self.ps,default=())>v:raise ValueError("超过最高档")
        for q,c in enumerate(self.a):
            for p,z in enumerate(c):
                if z!=wy.extend((),p,self.d+1)or not self.last(p):
                    continue
                assert max(c)==z and all(t<z for t in c[p+1:])
                self.r[p,q]=1+sum(c[s]>=wy.extend(z,s,self.d)
                                for s in range(p+1,q) if (p,s)in self.r)
        assert max(self.r.values(),default=0)<=count

    def last(self,p):
        return cnf.first_gap(self.ps[p],self.v)==len(self.v)-1

    def fee(self,h):
        if not h:return ()
        p=h[0][1]
        if not self.last(p):return cnf.price(h,self.ps,self.v)
        return cnf.word(self.v[:-1])+ridge.price(h,self.d,self.r,self.m)


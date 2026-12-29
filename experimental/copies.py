"""正末次的对角表，保留任意个完整最高行。见 copies.md。"""

from __future__ import annotations

from . import cnf_upper as cnf, diagonal, ridge
from .chain_guard import _rel, _rows
from .strong_anchors import K
from full import weak_y as wy


def point(v,r):
    v=tuple(v)
    if not v or v[-1]<1 or type(r) is not int or r<1:
        raise ValueError("需要弱降正串和正复制份数")
    return diagonal.Point(v,r)


def pair(v,r):
    x=point(v,r)
    return x.y(),x.bt()


def guard(b,v,r,n):
    """在各层用真实栈逐槽验算全额深度和顶层的更窄阈值。"""
    point(v,r)
    d=v[-1]-1
    depths={}
    tight=0
    for x in _rows(b):
        cap=tuple(_rel(K(x.x,x.x)*k,x.x)for k in v)
        if x.final>cap:raise ArithmeticError("全额界失败")
        depths[x]=1+depths[x.stack[x.col[-1][0]]] if x.final==cap else 0
        if depths[x]>=r:raise ArithmeticError("全额链过长")
        for (p,h),u in zip(x.col,x.steps):
            if depths[x.stack[p]]<r-1:continue
            tight+=1
            top=_rel(K(x.x,x.x)*d+K(x.x,p),x.x)
            tail=_rel(K(x.x,x.x)*d,x.x)
            if u>cap[:-1]+(top,)+(tail,)*n:
                raise ArithmeticError(("末层阈值失败",v,r,n,x.x,p))
    return max(depths.values(),default=0),tight


class Prices:
    """y 在 V(Λ,r)[m−1] 及其后裔中。档内上界的第 m 为正整数。"""
    def __init__(self,y,v,r,m):
        point(v,r)
        self.v=tuple(v)
        self.d=v[-1]-1
        self.r=r
        self.m=m
        self.a=wy.encode(y)
        self.ps=tuple(map(cnf.summary,self.a))
        self.hits={}
        self.runs={}
        self.last_point={}
        self.src={}
        if max(self.ps,default=())>self.v:raise ValueError("对角次数过大")
        for q,c in enumerate(self.a):
            for p,z in enumerate(c):
                if z!=wy.extend((),p,self.d+1)or not self.last(p):continue
                assert max(c)==z
                assert q not in self.src
                self.src[q]=p
                path=(p,)+tuple(t for t in range(p+1,q)if c[t]>=z)
                assert len(path)<=r
                assert all(self.hits[p,t]==path[:j]for j,t in enumerate(path) if j)
                self.hits[p,q]=path
                if len(path)==r:
                    s=path[-1]
                    self.last_point[p,q]=s
                    self.runs[p,q]=1+sum((p,t)in self.last_point and
                            self.last_point[p,t]==s and c[t]>=wy.extend(z,t,self.d)
                            for t in range(s+1,q))
                    assert self.runs[p,q]<=m,(p,q,self.runs,v,y)
    def last(self,p):
        return cnf.first_gap(self.ps[p],self.v)==len(self.v)-1

    def fee(self,x,h):
        if not h:return ()
        p,e=h[0][1:]
        if not self.last(p):return cnf.price(h,self.ps,self.v)
        P=cnf.word(self.v[:-1])
        d=self.d
        if e<=d:return P+ridge.price(h,d,{},self.m)
        assert e==d+1
        L=((2*d,0),)
        if len(h)==2:
            if (p,x)not in self.last_point:
                assert len(self.hits[p,x])<self.r
                return P+((2*d+2,0),)
            s=self.last_point[p,x]
            return P+((2*d+1,s),)+L*(self.m+2)
        q=h[1][1]
        if (p,q)not in self.last_point:
            assert len(self.hits[p,q])<self.r
            return P+ridge.price(h[1:],d,{},self.m)
        s=self.last_point[p,q]
        v=ridge.price(h,d,self.runs,self.m)
        return P+((2*d+1,s),)+v[1:]


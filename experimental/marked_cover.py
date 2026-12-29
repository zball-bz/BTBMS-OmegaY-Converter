"""逐个点保留额度，删除该点最后的标叶时才给它新额度。"""
from __future__ import annotations
from dataclasses import dataclass
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step,reachable
from . import dormant as dm, cnf_upper as cn
from .dormant_diagonal import Tag,mark,add


@dataclass(frozen=True)
class Lane:
    prefix:tuple
    degree:int
    @property
    def bound(self):
        return self.prefix+(self.degree,)
    def price(self,h):
        p=h[0][1]
        return cn.word(self.prefix)+cn.price(h,((),)*(p+1),(self.degree,))


@dataclass(frozen=True)
class State:
    y:tuple
    b:tuple
    d:int
    lanes:tuple

    @classmethod
    def start(cls,tag,n):
        v,d,r=tag.levels,tag.d,tag.r
        z=w.step(cn.y_diagonal(v),n)
        y=mark(z,d,r,last=True)
        assert y==w.step(tag.y(),n)
        bound=v[:-1]+((v[-1]-1,)*n if v[-1] else ())
        assert cn.height(z)==bound
        b=add(cn.bt_diagonal(bound,len(z)),d,r,last=True)
        assert reachable(tag.bt(),b)
        lanes=[]
        for x in cn.profiles(z):
            if x==bound:a=Lane(bound,0)
            else:
                j=cn.first_gap(x,bound)
                a=Lane(bound[:j],bound[j])
            lanes+=[a]+[None]*r
        return cls(y,b,d,tuple(lanes)).check()

    def price(self,h):
        if not h:return ()
        p,k=h[0][1:]
        if k>self.d:return ((2*self.d+1,-1),)
        return self.lanes[p].price(h)

    def check(self):
        assert len(self.y)==len(self.b)==len(self.lanes)
        assert bt_standard(self.b)
        marks=dm.Chart.read(self.y,self.d).marks
        assert marks==frozenset(i for i,x in enumerate(self.lanes)if x is None)
        paths=tuple(dm._column(c,i,self.d)for i,c in enumerate(self.b))
        for x,c in enumerate(w.encode(self.y)):
            if x in marks:
                assert self.b[x]==((w.bad_root(c),dm._J(x,self.d)),)
            for i,h in enumerate(c):
                if not h:continue
                if i==h[0][1] and x not in marks:
                    a=self.lanes[i]
                    z=self.lanes[x]
                    assert h[0][2]<=a.degree
                    assert a.bound<=z.prefix or (a==z and h[0][2]<a.degree)
                u=self.price(h)
                s=x
                while s>i:
                    s=next((p for v,p in paths[s] if u<=v),-1)
                assert s==i,(self,x,i,h,u)
        return self

    def step(self,n,*,check=True):
        if not self.y:raise ValueError("空词没有支")
        y=w.step(self.y,n)
        a=self.lanes
        b=self.b
        if n==0 or self.y[-1]==1:t=b[:-1];a=a[:-1]
        else:
            _,seam,p=w.cut(self.y)
            if a[-1] is None:
                k=max((len(z.prefix)+1 for z in a[:p] if z is not None),default=0)
                base=bt_step(b,k+n)
                cap=base[:-1]+(base[-1][:-1]+((p,()),),)
                if check:assert reachable(base,cap)
                tail=a[p+1:-1]
                assert all(z is None for z in tail)
                a=a[:p]+tuple(q for j in range(n+1)for q in (Lane((self.d,)*(k+j),self.d),)+tail)
            else:
                cost=max(self.price(h) for h in seam[p:])
                cap=dm._ordinary(b,p,cost,self.d,check)
                a=a[:-1]+a[p:-1]*n
            t=bt_step(cap,n)
        assert t<b
        res=State(y,t,self.d,a)
        if check:res.check()
        return res


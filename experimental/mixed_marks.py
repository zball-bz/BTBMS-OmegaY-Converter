"""按从大到小排列的任意直接叶表。用于两端互译和相邻支覆盖。"""
from __future__ import annotations
from dataclasses import dataclass

from full import weak_y as wy
from low.native_bt import bt_step, reachable, show_bt
from full.embedding import bt_standard
from . import dormant as dm, cnf_upper as cn
from .marked_cover import Lane


def mark(y,marks,*,last=False):
    a=wy.encode(y)
    r=len(marks)
    b=[]
    for i,c in enumerate(a):
        p=len(b)
        f=[]
        for h in c:
            f.append(tuple((0,q*(r+1),e)for q,e in wy.pairs(h))+(wy.END,) if h else ())
            f.extend([()]*r)
        b.append(tuple(f))
        if last or i+1<len(a):
            for j,d in enumerate(marks):
                b.append(tuple(f)+(wy.extend((),p,d+1),)+((),)*j)
    return wy.decode(tuple(b))


def add(b,marks,*,last=False):
    out=[]
    for i,c in enumerate(b):
        p=len(out)
        def ren(f):
            return tuple(tuple((q*(len(marks)+1) if q<=i else q+p-i,ren(h))for q,h in u)for u in f)
        out.extend(ren((c,)))
        if last or i+1<len(b):
            for d in marks:
                out.append(((p,dm._J(len(out),d)),))
    return tuple(out)


@dataclass(frozen=True)
class Tag:
    marks:tuple[int,...]
    levels:tuple[int,...]=()

    def __post_init__(self):
        if not self.marks:raise ValueError("至少有一枚标叶")
        cn._valid(self.marks+self.levels)

    def y(self):return mark(cn.y_diagonal(self.levels),self.marks,last=not self.levels)
    def bt(self):return add(cn.left(self.levels),self.marks,last=not self.levels)
    def next(self):return Tag(self.marks,self.levels+(0,))
    def at(self,bt):return self.bt() if bt else self.y()

    def canonical(self):
        if len(self.levels)==1 and self.levels[0]:
            return Tag(self.marks+(self.levels[0]-1,))
        return self


def read(t,bt=False):
    """识别精确入口。单个正次数的普通串并入末标。"""
    t=tuple(t)
    if len(t)<2:return None
    if bt:
        if t[0]:return None
        marks=[]
        for k,c in enumerate(t[1:],1):
            if len(c)!=1 or c[0][0] or not c[0][1]:break
            d=len(c[0][1])-1
            if c[0][1]!=dm._J(k,d):break
            marks.append(d)
        if not marks or len(t)>len(marks)+2:return None
        try:
            levels=() if len(t)==len(marks)+1 else tuple(len(h)for p,h in t[-1])
            z=Tag(tuple(marks),levels).canonical()
            return z if z.bt()==t else None
        except (ValueError,TypeError):return None
    if t[0]!=1 or t[1]<3:return None
    n=1
    while n<len(t) and t[n]>=3 and (n==1 or t[n]<=t[n-1]):n+=1
    if n==len(t):
        z=Tag(tuple(x-3 for x in t[1:]))
        return z if z.y()==t else None
    r=n-1-int(t[n]>t[n-1])
    if r<=0 or (len(t)-1)%(r+1):return None
    try:
        a=wy.encode(t)
        ran=range(0,len(t)-1,r+1)
        levels=tuple(wy.degree(a[i+r+1][i])for i in ran)
        z=Tag(tuple(x-3 for x in t[1:r+1]),levels).canonical()
        return z if z.y()==t else None
    except (ValueError,TypeError):return None


def translate(t,bt=False):
    z=read(t,bt=bt)
    if z is None:raise ValueError("未识别为分档标记对角点")
    return z.at(not bt)


@dataclass(frozen=True)
class State:
    y:tuple
    b:tuple
    lanes:tuple
    limits:tuple
    top:int

    @classmethod
    def start(cls,tag,n):
        v,D=tag.levels,tag.marks
        if not v:
            return cls(tag.y(),tag.bt(),(Lane((),D[-1]),)+(None,)*len(D),
                       (D[-1],)+D,D[0]).check().step(n)
        z=wy.step(cn.y_diagonal(v),n)
        y=mark(z,D,last=True)
        assert y==wy.step(tag.y(),n)
        bound=v[:-1]+((v[-1]-1,)*n if v[-1] else ())
        b=add(cn.bt_diagonal(bound,len(z)),D,last=True)
        assert reachable(tag.bt(),b)
        lanes=[]
        for x in cn.profiles(z):
            if x==bound:k=Lane(bound,0)
            else:
                j=cn.first_gap(x,bound)
                k=Lane(bound[:j],bound[j])
            lanes+=[k]+[None]*len(D)
        return cls(y,b,tuple(lanes),((D[-1],)+D)*len(z),D[0]).check()

    def price(self,h):
        if not h:return ()
        p,k=h[0][1:]
        return self.lanes[p].price(h)

    def check(self):
        v,b,a,g=self.y,self.b,self.lanes,self.limits
        assert len(v)==len(b)==len(a)==len(g)
        assert bt_standard(b)
        paths=tuple(dm._column(c,i,self.top)for i,c in enumerate(b))
        old=wy.encode(v)
        for x,c in enumerate(old):
            mark=a[x] is None
            if mark:
                p=wy.bad_root(c)
                assert c==old[p]+(wy.extend((),p,g[x]+1),)+((),)*(x-p-1)
                assert g[x]>=g[p] and a[p] is not None
                assert all(a[j] is None and g[j]>=g[x] for j in range(p+1,x))
                assert b[x]==((p,dm._J(x,g[x])),)
            else:assert all(k<=g[x] for k in a[x].bound)
            wanted={}
            for i,h in enumerate(c):
                if not h:continue
                assert a[i]is not None
                if mark and i==p:u=((2*g[x]+1,-1),)
                else:
                    h0=h[0][1]
                    assert g[h0]<=g[x]
                    if i==h0 and not mark:
                        u=a[i];z=a[x]
                        assert h[0][2]<=u.degree
                        assert u.bound<=z.prefix or (u==z and h[0][2]<u.degree)
                    u=self.price(h)
                wanted[h]=u
                s=x
                while s>i:
                    s=next((p0 for v0,p0 in paths[s]if u<=v0),-1)
                assert s==i,(self,x,i,h,u)
            w=[wanted[h] for h in sorted(wanted)]
            assert all(l<r for l,r in zip(w,w[1:])),(x,c,w,self)
        return self

    def step(self,n):
        if not self.y:raise ValueError("空词没有支")
        y=wy.step(self.y,n)
        b,a,g=self.b,self.lanes,self.limits
        if n==0 or self.y[-1]==1:
            t=b[:-1];a=a[:-1];g=g[:-1]
        else:
            _,seam,p=wy.cut(self.y)
            if a[-1] is None:
                e=g[-1]
                k=max((len(z.prefix)+1 for z in a[:p] if z is not None),default=0)
                base=bt_step(b,k+n)
                cap=base[:-1]+(base[-1][:-1]+((p,()),),)
                assert reachable(base,cap)
                tail=a[p+1:-1]
                assert all(z is None for z in tail)
                a=a[:p]+tuple(q for j in range(n+1)for q in (Lane((e,)*(k+j),e),)+tail)
                g=g[:p]+((e,)+g[p+1:-1])*(n+1)
            else:
                cost=max(self.price(h)for h in seam[p:])
                cap=dm._ordinary(b,p,cost,self.top,True)
                a=a[:-1]+a[p:-1]*n;g=g[:-1]+g[p:-1]*n
            t=bt_step(cap,n)
        assert t<b
        return State(y,t,a,g,self.top).check()

    def take(self,n):
        return State(self.y[:n],self.b[:n],self.lanes[:n],self.limits[:n],self.top).check()

"""带公共纯价头的分档标叶和对角点。"""
from __future__ import annotations
from dataclasses import dataclass
from full import weak_y as wy
from low.native_bt import bt_step, reachable, show_bt
from full.embedding import bt_standard
from . import dormant as dm,cnf_upper as cn
from .marked_cover import Lane
from .mixed_marks import mark,Tag as Tail,read as read_tail


def join(p,tail):
    h=wy.encode(cn.y_diagonal(p))
    def row(c):return h[-1]+tuple(wy.moved(z,0,len(p)) for z in c)
    return wy.decode(h[:-1]+tuple(row(c)for c in wy.encode(tail)))


def entry(P,D,levels):
    v=Tail(D,levels).bt()
    return ((),)+tuple(tuple((0,cn.K(i,i)*e)for e in P)+c for i,c in enumerate(v[1:],1))


@dataclass(frozen=True)
class Tag:
    prefix:tuple
    marks:tuple
    levels:tuple=()

    def __post_init__(self):
        p,d=self.prefix,self.marks
        cn._valid(p)
        if not p or not d or p[-1]<d[0]+1:raise ValueError("公共头超出次数范围")
        Tail(d,self.levels)
    def y(self):return join(self.prefix,Tail(self.marks,self.levels).y())
    def bt(self):return entry(self.prefix,self.marks,self.levels)
    def at(self,bt):return self.bt()if bt else self.y()
    def canonical(self):
        z=Tail(self.marks,self.levels).canonical()
        return Tag(self.prefix,z.marks,z.levels)


def cover(p,d,g,j):
    b=[()]
    v=0
    for t in range(j+1):
        if t:
            b.append(tuple((v,cn.K(len(b),len(b))*e)for e in g))
            v=len(b)-1
        for e in d:
            x=len(b)
            b.append(tuple((v,cn.K(x,x)*k)for k in p)+((v,dm._J(x,e)),))
    return tuple(b)

@dataclass(frozen=True)
class State:
    y:tuple
    b:tuple
    P:tuple
    lanes:tuple
    limits:tuple
    f:tuple

    @classmethod
    def start(cls,tag,n):
        v,d,p=tag.levels,tag.marks,tag.prefix
        g=p+v if v else p+(d[-1]+1,)
        D=d if v else d[:-1]
        r=len(D)
        a=wy.step(cn.y_diagonal(g),n)
        y=wy.step(tag.y(),n)
        bound=g[:-1]+((g[-1]-1,)*n if g[-1] else ())
        assert cn.height(a)==bound
        b=cover(p,D,bound,len(a)-1)
        assert reachable(tag.bt(),b)
        f=tuple(i*(r+1)for i in range(len(p)))+tuple(range(len(p)*(r+1),len(b)))
        lanes=[];limits=[]
        for i,x in enumerate(cn.profiles(a)):
            if x==bound:u=Lane(bound,0)
            else:
                j=cn.first_gap(x,bound)
                u=Lane(bound[:j],bound[j])
            if i<len(p):
                lanes.append(u)
                limits.append(None)
            else:
                lanes+=[u]+[None]*r
                limits+=[d[-1]]+list(D)
        return cls(y,b,p,tuple(lanes),tuple(limits),f).check()

    def price(self,h):
        if not h:return ()
        p,k=h[0][1:]
        v=self.lanes[p].price(h)
        return tuple((j,self.f[z]if j%2 else 0)for j,z in v)

    def check(self):
        v,b,a,g,f=self.y,self.b,self.lanes,self.limits,self.f
        p0=self.P
        assert len(v)==len(f)==len(a)==len(g)
        assert not b or f[-1]+1==len(b)
        assert bt_standard(b)
        paths=tuple(dm._column(c,i,p0[0]) for i,c in enumerate(b))
        old=wy.encode(v)
        for x,c in enumerate(old):
            mark=a[x] is None
            if mark:
                p=wy.bad_root(c)
                assert c==old[p]+(wy.extend((),p,g[x]+1),)+((),)*(x-p-1)
                assert g[p] is not None and g[x]>=g[p] and a[p] is not None
                assert all(a[j]is None and g[j]>=g[x]for j in range(p+1,x))
                z=f[x]
                assert b[z]==tuple((f[p],cn.K(z,z)*e)for e in p0)+((f[p],dm._J(z,g[x])),)
            elif g[x] is not None:
                assert a[x].prefix[:len(p0)]==p0 and all(k<=g[x] for k in a[x].bound[len(p0):])
            else:assert a[x].bound==p0[:len(a[x].bound)]
            wanted={}
            for i,h in enumerate(c):
                if not h:continue
                assert a[i]is not None
                if mark and i==p:u=cn.word(p0)+((2*g[x]+1,-1),)
                else:
                    h0=h[0][1]
                    if g[h0]is not None:assert g[x] is not None and g[h0]<=g[x]
                    if i==h0 and not mark:
                        u=a[i];z=a[x]
                        assert h[0][2]<=u.degree
                        assert u.bound<=z.prefix or (u==z and h[0][2]<u.degree)
                    u=self.price(h)
                wanted[h]=u
                s=f[x]
                while s>f[i]:
                    s=next((p1 for v1,p1 in paths[s]if u<=v1),-1)
                assert s==f[i],(self,x,i,h,u)
            z=[wanted[h]for h in sorted(wanted)]
            assert all(l<r for l,r in zip(z,z[1:])),(x,c,z,self)
        return self

    def step(self,n):
        if not self.y:raise ValueError("空词没有支")
        y=wy.step(self.y,n)
        b,a,g,f=self.b,self.lanes,self.limits,self.f
        P=self.P
        if n==0 or self.y[-1]==1:
            f=f[:-1];a=a[:-1];g=g[:-1]
            t=b[:f[-1]+1]if f else ()
        else:
            _,seam,p=wy.cut(self.y)
            width=f[-1]-f[p]
            if a[-1] is None:
                e=g[-1]
                k=max((len(z.prefix)+1 for z in a[:p]if z is not None),default=0)
                base=bt_step(b,k+n+1)
                cap=base[:-1]+(base[-1][:-1]+((f[p],()),),)
                assert reachable(base,cap)
                tail=a[p+1:-1]
                assert all(z is None for z in tail)
                a=a[:p]+tuple(q for j in range(n+1)for q in (Lane(P+(e,)*(k+j),e),)+tail)
                g=g[:p]+((e,)+g[p+1:-1])*(n+1)
            else:
                cost=max(self.price(h)for h in seam[p:])
                cap=dm._ordinary(b,f[p],cost,P[0],True)
                a=a[:-1]+a[p:-1]*n;g=g[:-1]+g[p:-1]*n
            f=f[:-1]+tuple(i+j*width for j in range(1,n+1)for i in f[p:-1])
            t=bt_step(cap,n)[:f[-1]+1]
        assert t<b
        return State(y,t,P,a,g,f).check()

    def take(self,n):
        return State(self.y[:n],self.b[:self.f[n-1]+1],self.P,self.lanes[:n],self.limits[:n],self.f[:n]).check()


def read(t,bt=False):
    """识别精确入口。先剥去公共纯价，再交给末段算法。"""
    t=tuple(t)
    if len(t)<2:return None
    if bt:
        if t[0] or len(t[1])<2:return None
        k=len(t[1])-1
        p=tuple(len(h) for q,h in t[1][:k])
        sub=read_tail(((),)+tuple(c[k:]for c in t[1:]),True)
        if sub is None:return None
        try:z=Tag(p,sub.marks,sub.levels)
        except (TypeError,ValueError):return None
        return z if z.bt()==t else None
    try:a=wy.encode(t)
    except (TypeError,ValueError):return None
    hits=set()
    p=()
    for k in range(1,len(a)-1):
        h=a[k][k-1]
        if len(h)!=2 or wy.root(h)!=k-1 or not wy.degree(h):break
        p+=(wy.degree(h),)
        if any(c[:k]!=a[k] for c in a[k+1:]):continue
        if any(v and v[0][1]<k for c in a[k+1:] for v in c[k:]):continue
        raw=tuple(tuple(wy.moved(v,k,-k)for v in c[k:])for c in a[k:])
        try:
            u=read_tail(wy.decode(raw))
            if u is None:continue
            z=Tag(p,u.marks,u.levels)
            if z.y()==t:hits.add(z)
        except (ValueError,TypeError):continue
    if len(hits)>1:raise ValueError("入口不唯一")
    return next(iter(hits),None)


def translate(t,bt=False):
    z=read(t,bt)
    if z is None:raise ValueError("未识别为带公共头的标记对角点")
    return z.at(not bt)

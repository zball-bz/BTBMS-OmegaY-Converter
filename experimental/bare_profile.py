"""共同正价、分档标记和任意多段相继减短的裸尾。"""
from __future__ import annotations

from dataclasses import dataclass
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step,reachable,show_bt
from . import cnf_upper as cn,dormant as dm
from .marked_cover import Lane
from .bare_marks import row as marker


def ordinary(x,P,k,p=0):
    return tuple((p,cn.K(x,x)*j)for j in P)+((p,()),)*k


def leaf(cols,p,e):
    cols.append(cols[p]+(wy.extend((),p,e),)+((),)*(len(cols)-p-1))


def pack(cols,p,d,h,level):
    """直接在列 p 后填入保存中的一段。h 的值是沿共享链从 0 起算的绝对长度。"""
    assert p+1==len(cols)
    spine=[]
    for a in range(level,(h[0] if h else level+1)):
        x=len(cols)-1
        for grade in d:leaf(cols,x,grade+1)
        if h:
            spine.append(x)
            leaf(cols,x,0)
    for k in h[1:]:leaf(cols,spine[k-1-level],0)


@dataclass(frozen=True)
class Profile:
    P:tuple
    D:tuple
    h:tuple

    def __post_init__(self):
        if not self.h or self.h[-1]<1:raise ValueError("裸尾必须非空且正")
        cn._valid(self.h)
        cn._valid(self.P)
        cn._valid(self.D)
        if self.P and self.P[-1]==0:raise ValueError("公共头的末零应移到每一个裸尾")
        if self.P and self.D and self.P[-1]<=self.D[0]:
            raise ValueError("标叶档位过高")

    def y(self):
        a=list(wy.encode(cn.y_diagonal(self.P)))
        pack(a,len(self.P),self.D,self.h,0)
        return wy.decode(tuple(a))

    def bt(self):
        v=[()]
        for e in self.D:v.append(marker(len(v),self.P,e))
        for j in self.h:v.append(ordinary(len(v),self.P,j))
        return tuple(v)

    def at(self,bt=False):return self.bt()if bt else self.y()


def _read_bt(t):
    if t[0]or any(not c for c in t[1:]):return None
    p=()
    for q,h in t[1]:
        if not h or h!=cn.K(1,1)*len(h):break
        p+=(len(h),)
    s=len(p)
    d=()
    for c in t[1:]:
        if len(c)<=s or not c[s][1]:break
        d+=(len(c[s][1])-1,)
    return Profile(p,d,tuple(len(c)-s for c in t[1+len(d):]))


def _read_y(t):
    a=wy.encode(t)
    i=0;p=()
    while i+2<len(a)and a[i+2][i+1]:
        u=a[i+1][i]
        if wy.root(u)!=i or wy.degree(u)<1:break
        p+=(wy.degree(u),)
        i+=1
    d=()
    for j in range(i+1,len(a)):
        u=a[j][i]
        if wy.root(u)!=i or wy.degree(u)<1:break
        d+=(wy.degree(u)-1,)
    depth={i:0}
    h=[]
    for j in range(i+1,len(a)):
        x=wy.bad_root(a[j])
        if x>=i and a[j][x]==wy.extend((),x,0):
            depth[j]=depth[x]+1
            if j+1==len(a)or not a[j+1][j]:h.append(depth[j])
    return Profile(p,d,tuple(h))


def read(t,bt=False):
    t=tuple(t)
    if len(t)<2:return None
    try:
        v=(_read_bt if bt else _read_y)(t)
        return v if v and v.at(bt)==t else None
    except (ValueError,TypeError,IndexError,KeyError):return None


def translate(t,bt=False):
    v=read(t,bt)
    if v is None:raise ValueError("不是共同正价、标叶、末裸的给定形状")
    return v.at(not bt)


@dataclass(frozen=True)
class Unit:
    y:int
    b:int
    fee:Lane
    g:int|None
    D:tuple=()
    h:tuple=()

    def shifted(self,y,b):
        return Unit(self.y+y,self.b+b,self.fee,self.g,self.D,self.h)

    @property
    def bend(self):return self.b+1+len(self.D)+len(self.h)


@dataclass(frozen=True)
class State:
    y:tuple
    b:tuple
    P:tuple
    units:tuple

    @classmethod
    def start(cls,z,n):
        k=len(z.P)
        w=len(z.h)+len(z.D)
        rest=tuple(Unit(i,i*w,Lane(z.P[:i],z.P[i]),None)for i in range(k))
        u=Unit(k,0,Lane(z.P,0),0,z.D,z.h)
        return cls(z.y(),z.bt(),z.P,(u,)).open(n,k,rest)

    def open(self,n,pad=0,rest=None):
        q=self.units[-1]
        old=len(q.fee.prefix)-len(self.P)
        new=q.h[-1]-1
        extra=new-old
        assert q.h and q.g==0 and extra>=0
        y=wy.step(self.y,n)
        b=bt_step(self.b,pad+extra+n)
        out=list(self.units[:-1]if rest is None else rest)
        db=q.bend-1-q.b
        v=q.y+extra*(1+len(q.D))
        dy=len(self.y)-1-v
        assert dy>=1
        for j in range(extra+n+1):
            level=old+min(j,extra)
            x=q.y+j*(1+len(q.D)) if j<extra else v+(j-extra)*dy
            z=q.b+(pad+j)*db
            out.append(Unit(x,z,Lane(self.P+(0,)*level,0),0,q.D,q.h[:-1] if j>=extra else ()))
        return State(y,b,self.P,tuple(out)).check()

    def price(self,h):
        if not h:return ()
        idx={u.y:u for u in self.units}
        z=idx[h[0][1]].fee.price(h)
        return tuple((e,idx[p].b if e%2 else p)for e,p in z)

    def check(self):
        y,b,P,U=self.y,self.b,self.P,self.units
        assert bool(y)==bool(b)==bool(U)
        if not y:return self
        assert len(b)==U[-1].bend and bt_standard(b)
        cols=wy.encode(y)
        paths=tuple(dm._column(c,i,0)for i,c in enumerate(b))
        idx={}
        predicted=[]
        last=0
        for u in U:
            x,z,fee,g=u.y,u.b,u.fee,u.g
            assert x==len(predicted)and last<=z
            last=u.bend
            if g is None:assert fee.bound==P[:len(fee.bound)]and not u.D and not u.h
            else:
                assert fee.prefix[:len(P)]==P
                assert all(k<=g for k in fee.bound[len(P):])
                assert all(d>=g for d in u.D)
            c=cols[x]
            marks={}
            for i,h in enumerate(c):
                if not h:continue
                tgt=idx[i]
                h0=h[0][1]
                prev=idx[h0]
                if prev.g is not None:assert g is not None and prev.g<=g
                if i==h0:
                    p=prev.fee
                    assert h[0][2]<=p.degree
                    assert p.bound<=fee.prefix or p==fee and h[0][2]<p.degree
                pay=self.price(h)
                marks[h]=pay
                here=z
                while here>tgt.b:
                    here=next((p for v,p in paths[here]if pay<=v),-1)
                assert here==tgt.b,(x,i,h,pay,self)
            costs=[marks[k]for k in sorted(marks)]
            assert all(v<w for v,w in zip(costs,costs[1:]))
            if u.h:
                assert g==0 and fee.degree==0 and u.h[-1]>len(fee.prefix)-len(P)
            predicted.append(c)
            pack(predicted,x,u.D,u.h,len(fee.prefix)-len(P))
            zz=z+1
            for d in u.D:
                assert b[zz]==marker(zz,P,d,z)
                zz+=1
            for j in u.h:
                assert b[zz]==ordinary(zz,P,j,z)
                zz+=1
            idx[x]=u
        assert tuple(predicted)==cols
        return self

    def step(self,n):
        q=self.units[-1]
        if q.h:return self.open(n)
        v=wy.step(self.y,n)
        U=self.units
        if q.D:
            if n==0:
                units=U[:-1]+(Unit(q.y,q.b,q.fee,q.g,q.D[:-1]),)
                b=self.b[:-1]
            else:
                e=q.D[-1]
                k=max([len(u.fee.prefix)+1 for u in U[:-1]]+[0])
                src=bt_step(self.b,k+n+int(bool(self.P)))
                cap=src[:-1]+(src[-1][:-1]+((q.b,()),),)
                assert reachable(src,cap)
                b=bt_step(cap,n)
                width=len(q.D)
                units=U[:-1]+tuple(Unit(q.y+i*width,q.b+i*width,
                    Lane(self.P+(e,)*(k+i),e),e,q.D[:-1])for i in range(n+1))
        elif n==0 or self.y[-1]==1:
            units=U[:-1]
            b=self.b[:units[-1].bend] if units else ()
        else:
            _,seam,p=wy.cut(self.y)
            pos=next(i for i,u in enumerate(U)if u.y==p)
            z=U[pos].b
            dY=q.y-p;dB=q.b-z
            pay=max(self.price(h)for h in seam[p:])
            cap=dm._ordinary(self.b,z,pay,0,True)
            units=U[:-1]+tuple(u.shifted(j*dY,j*dB)for j in range(1,n+1)for u in U[pos:-1])
            b=bt_step(cap,n)[:units[-1].bend]
        assert b<self.b
        return State(v,b,self.P,units).check()

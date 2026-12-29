"""独立根列上的任意多个普通指数串。"""
from __future__ import annotations
from dataclasses import dataclass
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step,show_bt,reachable
from . import cnf_upper as cn,dormant as dm
from .marked_cover import Lane


def terminal(w,p,x):
    return tuple((p,cn.K(x,x)*j)for j in w[:-1])+((p,dm._J(x,w[-1]-1) if w[-1] else ()),)


def fissure(V,W):
    assert W>V
    return next(i for i,t in enumerate(W) if i==len(V)or t!=V[i])


def child(cols,p,e):
    cols.append(cols[p]+(wy.extend((),p,e),)+((),)*(len(cols)-p-1))
    return len(cols)-1


def emit(cols,x,V,S):
    if not S:return
    w=S[-1]
    i=fissure(V,w)
    t=w[i]
    U=w[:i+1]
    a=next(j for j,u in enumerate(S) if u[:i+1]==U)
    b=next((j for j in range(a,len(S)) if S[j]==U),len(S))
    emit(cols,x,V,S[:a])
    if b>a:
        q=child(cols,x,t)
        emit(cols,q,U,S[:b])
    for _ in range(b,len(S)):child(cols,x,t)


@dataclass(frozen=True)
class Flat:
    rows:tuple

    def __post_init__(self):
        if not self.rows or not self.rows[-1]or any(a<b for a,b in zip(self.rows,self.rows[1:])):
            raise ValueError("根列必须非空且逐列不增")
        for row in self.rows:cn._valid(row)
    def y(self):
        a=[()]
        emit(a,0,(),self.rows)
        return wy.decode(tuple(a))
    def bt(self):return ((),)+tuple(terminal(w,0,i)for i,w in enumerate(self.rows,1))
    def at(self,bt=False):return self.bt()if bt else self.y()


def decode_y(t):
    a=wy.encode(t)
    kids=[[]for _ in t]
    for i in range(1,len(t)):
        p=wy.bad_root(a[i])
        if p<0:raise ValueError("期望直接孩子")
        kids[p].append((wy.degree(a[i][p]),i))

    def go(x,V):
        S=()
        for e,j in kids[x]:
            i=next((i for i,b in enumerate(V)if b<e),len(V))
            U=V[:i]+(e,)
            if kids[j]:
                L=go(j,U)
                if L[:len(S)]!=S or len(L)==len(S)or any(u[:i+1]!=U or len(u)==i+1 for u in L[len(S):]):
                    raise ValueError("无共同前表")
                S=L
            else:S+=(U,)
        return S
    return Flat(go(0,()))


def read(t,bt=False):
    t=tuple(t)
    if len(t)<2:return None
    try:
        if bt:z=Flat(tuple(tuple(len(h)for q,h in c)for c in t[1:]))
        else:z=decode_y(t)
        return z if z.at(bt)==t else None
    except (ValueError,TypeError,IndexError):return None


def translate(t,bt=False):
    z=read(t,bt)
    if z is None:raise ValueError("不属于独立纯指数根列")
    return z.at(not bt)

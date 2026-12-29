"""弱 ω-Y 单分量直接树与 BT 递归字母表，见 direct_words.md。"""
from __future__ import annotations
from dataclasses import dataclass
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step,show_bt,reachable
from . import cnf_upper as cn,dormant as dm
from .flat_words import child,terminal,fissure
from .marked_cover import Lane


def valid(T,V=()):
    """记录项 (W,F) 的资格。"""
    high=()
    for i,(w,u) in enumerate(T):
        if not w or w<=V or any(type(d)is not int or d<0 for d in w):return False
        if any(a<b for a,b in zip(w,w[1:])):return False
        if i and (w,u)>T[i-1]:return False
        if not i or w!=T[i-1][0]:high=T[:i]
        if u>high or not valid(u,w):return False
    return True


def split(V,T):
    w=T[-1][0]
    i=fissure(V,w)
    a=w[:i+1]
    t=w[i]
    j=next(j for j,(v,u)in enumerate(T)if v[:i+1]==a)
    k=next((j for j in range(j,len(T))if T[j][0]==a),len(T))
    return a,j,k,t


def emit(cols,p,V,T):
    if not T:return
    a,j,k,t=split(V,T)
    emit(cols,p,V,T[:j])
    if k>j:
        x=child(cols,p,t)
        emit(cols,x,a,T[:k])
    for w,u in T[k:]:
        x=child(cols,p,t)
        emit(cols,x,a,u)


def output(b,p,T):
    for w,u in T:
        i=len(b)
        b.append(tuple((p,dm._L(i,k))for k in w) if u else terminal(w,p,i))
        output(b,i,u)


def width(T):return sum(1+width(u) for w,u in T)


def digits(V,k):
    j=next((i for i,t in enumerate(V)if t<k),len(V))
    return V[:j]+(k,)


def decode_y(y):
    cols=wy.encode(y)
    g=[[]for c in cols]
    for j,c in enumerate(cols[1:],1):
        p=wy.bad_root(c)
        if p<0 or len(c[p])!=2 or wy.root(c[p])!=p:raise ValueError
        g[p].append((wy.degree(c[p]),j))

    def go(x,V):
        T=()
        for k,y in g[x]:
            a=digits(V,k)
            u=go(y,a)
            h=tuple(r for r in T if r[0]>a)
            if u>h:
                if h!=T or u[:len(h)]!=h:raise ValueError
                T=u
            else:T+=((a,u),)
        return T
    return go(0,())


def decode_bt(b):
    g=[[]for c in b]
    for j,c in enumerate(b[1:],1):
        p=c[0][0]
        if not 0<=p<j:raise ValueError
        g[p].append((tuple(len(h)for q,h in c),j))
    def go(p):return tuple((w,go(j))for w,j in g[p])
    return go(0)


@dataclass(frozen=True)
class Direct:
    rows:tuple
    def __post_init__(self):
        if not valid(self.rows):raise ValueError("不满足直接树记录条件")
    def y(self):
        c=[()]
        emit(c,0,(),self.rows)
        return wy.decode(tuple(c))
    def bt(self):
        b=[()]
        output(b,0,self.rows)
        return tuple(b)
    def at(self,bt=False):return self.bt()if bt else self.y()


def read(t,bt=False):
    t=tuple(t)
    if not t:return None
    try:
        x=Direct(decode_bt(t)if bt else decode_y(t))
        return x if x.at(bt)==t else None
    except (ValueError,IndexError,TypeError):return None


def translate(t,bt=False):
    z=read(t,bt)
    if z is None:raise ValueError("不在直接树接口中")
    return z.at(not bt)

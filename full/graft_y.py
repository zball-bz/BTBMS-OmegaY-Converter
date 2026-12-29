"""从 4 开始的根块，下挂另一块或一个普通序数。见 graft_y.md。"""
from __future__ import annotations

from functools import lru_cache
from . import strong as st, common as cm, blocks, ordinal_y as oy, weak_y as wy
from .normal_y import normalize
from .cross import _first
from .fan import Inconsistent

BASE=st.BASE
UNIT=(1,)


@lru_cache(maxsize=16384)
def thin_standard(w):
    if w==UNIT:return True
    if w[:2]!=BASE or any(type(a) is not int or a<2 for a in w[2:]):return False
    return st._scan(w)


def _construct(v):
    if not v:return UNIT
    out=[1]
    for z in blocks.split_y(v,check=False):
        a=oy.log_omega(oy.thin(z))
        cut=cm.floor_epsilon_y(a)
        if cut:
            out.extend(st.form(cut,check=False)[1:])
            if a[:len(cut)]==cut and (len(a)==len(cut) or a[len(cut)]==1):a=a[len(cut):]
        else:out.append(2)
        if a>=z:raise Inconsistent("弱区参数未下降")
        out.extend(x+1 for x in thin_power(a)[1:])
    return tuple(out)


def _slow(v):
    if not v:return UNIT
    y=oy.exp_omega(v)
    t=BASE+(y[1]+3,)
    while True:
        x=normalize(t)
        if x==y:return t
        if x<y:raise Inconsistent("薄词上界未覆盖目标")
        if t[-1]==2:t=t[:-1]
        else:
            j=_first(lambda i,t=t:normalize(wy.step(t,i,check=False))>=y)
            t=wy.step(t,j,check=False)


@lru_cache(maxsize=32768)
def thin_power(v):
    """给标准词 v，得到 ω^ρ(v) 的相对标准薄词。"""
    t=_construct(v)
    if thin_standard(t) and oy.log_omega(t)==v:return t
    return _slow(v)

def solid(f):
    return bool(f) and f[0]>=4 and all(x>=f[0]+2 for x in f[1:])


def weak(f,v):
    if not solid(f):raise ValueError("需要没有外层弱尾的根块")
    return f+tuple(f[0]-1+j for j in thin_power(v)[1:])


def unweak(d):
    i=d.index(d[0]+1) if d[0]+1 in d else len(d)
    tail=UNIT+tuple(z+1-d[0] for z in d[i:])
    if not thin_standard(tail):raise ValueError("弱尾不是相对标准的薄词")
    return d[:i],oy.log_omega(tail)


def lower(a,d):
    return a==BASE or st.permits(a,d)


def can_weak(a,f,v):
    """a+f 相对标准。v 以普通标准 Y 词给出。"""
    if not wy.standard(v):return False
    d=weak(f,v)
    return lower(a,d) and thin_power(v)<a+d


def star(f,e):
    if not solid(f) or not e or not 4<=e[0]<=f[0] or any(t<=e[0]for t in e[1:]):
        raise ValueError("需要实块 f 与可作低孩子的根块 e")
    return f+tuple(f[0]+t-2 for t in e)


def children(f):
    """切下所有对块首只付底行、又未进入弱尾的孩子。"""
    if not solid(f):raise ValueError("需要实块 f")
    h=2*f[0]-2
    c=[]
    for j in range(1,len(f)):
        if f[j]<=h:
            c.append(j)
            h=f[j]
    c.append(len(f))
    return f[:c[0]],tuple(tuple(x-f[0]+2 for x in f[i:j])for i,j in zip(c,c[1:]))


def can_star(a,f,e):
    """a+f 相对标准。对 e 的检查只使用独立的最小支撑。"""
    d=star(f,e)
    _,kids=children(f)
    if not lower(a,d) or e>=d or kids and kids[-1]<e:return False
    c=st.least(e)
    return c is not None and c<a+d


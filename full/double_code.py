"""把 ε 数表示成降序双裸根块。Y 和 BT 用相同的支持判据。见 double_code.md。"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from low.native_bt import _copy
from . import strong as st, graft_y as gy, template_support as ts, template_graft as tg
from . import weak_y as wy
from .normal_y import _split_block,normalize
from .embedding import bt_standard
from .direct_support import support as bt_start
from .fan import Inconsistent
from experimental import fan_epsilon as fe

HEAD=tg.HEAD
BASE=((),)


def high(bt,t):
    if bt:return len(t)>1 and HEAD not in t
    return len(t)>2 and 4 not in t


def _move_bt(b,terminal=True):
    out=[]
    for i,c in enumerate(b):
        u=[]
        for j,(p,k) in enumerate(c):
            last=terminal and i+1==len(b) and j+1==len(c)
            keep=last and p==0 and not k and j==1 and not c[0][1]
            u.append((p if keep else p+1,_move_bt(k,last)))
        out.append(tuple(u))
    return tuple(out)


@lru_cache(maxsize=16384)
def lift(bt,a):
    """a 是非空高前缀。Y 一侧使用相对标准强词。"""
    if not high(bt,a):raise ValueError("需要非空高前缀")
    if bt:return (HEAD,)+_move_bt(a[1:])
    table,P=wy.packed(a,False)
    v=_split_block(table,P,1,wy.extend((),1,0),len(table)-1)
    return wy.decode(v)[2:]


def first(bt):
    return BASE if bt else st.BASE


def split(bt,t):
    if bt:
        p=t.index(HEAD) if HEAD in t else len(t)
        r=tuple(d for d in ts.blocks(t) if d[0]==HEAD)
    else:
        p=t.index(4)if 4 in t else len(t)
        r=tuple(d for d in st.pieces(t)if d[0]==4)
    return t[:p],r


def _check(bt,t):
    if bt:
        if not bt_standard(t) or t!=BASE and not fe.is_epsilon(t):
            raise ValueError("须输入 ε 数的标准 BT 或底")
    elif not st.standard(t):
        raise ValueError("需要相对标准强词")


@lru_cache(maxsize=32768)
def encode(bt,t,*,check=True):
    """单侧原生 ε 数 → 双裸块列。Y 的输入为相对标准强词。"""
    if check:_check(bt,t)
    a,r=split(bt,t)
    if a==first(bt):return r
    h=lift(bt,a)
    if r and h<r[0]:return r
    return (h,)+r


@lru_cache(maxsize=32768)
def least(bt,d):
    if not d or d[0]!=(HEAD if bt else 4):raise ValueError("块首应为双裸")
    if bt:return bt_start(d)
    a=st.least(d)
    if a is None:raise ValueError("根块在任何起点上都无法出现")
    return a


def cut(t,d):
    k=next((j for j,w in enumerate(t)if w<=d),len(t))
    return t[:k]


@lru_cache(maxsize=32768)
def support(bt,d):
    """K(d)。调用本函数也同时检查 d 的局部许可。"""
    return cut(encode(bt,least(bt,d),check=False),d)


def admissible(bt,w):
    try:
        return all((not i or w[i-1]>=d)and support(bt,d)<=w[:i]for i,d in enumerate(w))
    except (ValueError, IndexError):
        return False


def decode(bt,w,*,check=True):
    if check and not admissible(bt,w):raise ValueError("双裸块序列不合格")
    if not w:return first(bt)
    a=least(bt,w[0])
    if a!=first(bt) and lift(bt,a)==w[0]:
        w1=w[1:]
    else:w1=w
    for d in w1:
        a=ts.place(a,d)if bt else a+d
    if check:
        _check(bt,a)
        if encode(bt,a,check=False)!=w:raise Inconsistent("双裸块反解不一致")
    return a


@dataclass(frozen=True,order=True)
class Node:
    """实块的首段、剥下的低孩子、最外弱区的原生序数标签。"""
    head:tuple
    children:tuple[Node,...]=()
    exponent:tuple=()


@lru_cache(maxsize=32768)
def tree(bt,d):
    if bt:
        f=d
        v=()
        if tg.LOW in f:_,f,v=tg.peel(f)
        parts=[]
        while True:
            e=tg.last_mixed(f)
            if e is None:break
            parts.append(e)
            f=f[:-len(e)]
        parts.reverse()
    else:
        f,v=gy.unweak(d)
        f,parts=gy.children(f)
    if not f or f[0]!=(HEAD if bt else 4):raise ValueError("需要双裸开头的子树")
    return Node(f,tuple(tree(bt,x)for x in parts),v)


@lru_cache(maxsize=32768)
def pack(bt,r):
    d=r.head
    for e in r.children:
        d=(tg.star if bt else gy.star)(d,pack(bt,e))
    if r.exponent:d=(tg.weak if bt else gy.weak)(d,r.exponent)
    return d


def shape(bt,t,*,check=True):
    return tuple(tree(bt,d)for d in encode(bt,t,check=check))


def read(bt,nodes,*,check=True):
    w=tuple(pack(bt,r)for r in nodes)
    t=decode(bt,w,check=check)
    if check and shape(bt,t,check=False)!=nodes:
        raise Inconsistent("块首、孩子或弱区的回读不符")
    return t


def inp(bt,x):
    """普通标准 ε 数转本模块内部表示。"""
    if bt:
        _check(True,x)
        return x
    return st.form(x)


def out(bt,t):
    return t if bt else normalize(t)


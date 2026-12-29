"""以 J* 共同不动点为第零级的有限 Ω 幂树。见 common_tree.md。"""
from __future__ import annotations

from functools import lru_cache
from . import common as cm,blocks
from . import theta_y as ty,static_bt as sb,static_y as sy,ordinal_y as oy
from .normal_y import normalize
from .veblen_decode import _strong
from .fan import Inconsistent
from .cross import _first
from . import weak_y as wy

from experimental.fan_epsilon import exp_bt
from experimental import fan_tree as tree, tree_degree_y as tree_y
from experimental.fan_veblen import _tail

GROUP=ty.GROUP
DIAGONAL=GROUP+(6,9)


def cap_bt(a):
    """起点为 U，或已经属于本节的对角类。"""
    p=len(a)
    return sb.jump(a)+(((p,()),(0,())),((p+2,()),(p+2,())))


@lru_cache(maxsize=8192)
def floor_diagonal(b):
    c=()
    upper=cap_bt(cm.U)
    for j in range(2,len(b)+1):
        if b[:j]>=upper:
            c=b[:j]
            upper=cap_bt(c)
    return c


def frame_bt(b):
    if b==cm.U:return (),(),(),()
    p=max((i for i in range(1,len(b))if b[i][0][0]==0),default=0)
    if p<2 or not cm.is_fixed_bt(b[:p])or b[:p+2]!=sb.jump(b[:p]):return None
    g=[]
    k=()
    i=p+2
    while i<len(b) and b[i]==((p,()),(0,())):
        data=tree._block(b,i)
        if data is None:return None
        h,v,u,i=data
        k=max(k,v,u)
        while g and g[-1]<(h,v):g.pop()
        g.append((h,v))
    pair=_tail(b,i,p)
    if pair is None or pair[1]!=len(b):return None
    return b[:p],tuple(g),pair[0],k


def _floor(bt,x,g):
    fixed=cm.floor_bt if bt else cm.floor_y
    while x:
        p=fixed(x)
        if p<=tree.support(g):return None
        item=degree_bt(p)if bt else degree_y(p)
        if item is None:return p
        h,u=item
        if h==g:return u
        if h>g:return p
        x=max(u,tree.support(h))
    return None


def _index(bt,a,g,eta,k):
    w=_floor(bt,max(a,k),g)
    if w is None:return ()if eta==(cm.ONE if bt else (1,)) else eta
    return (blocks.add_bt if bt else blocks.add_y)(w,eta,check=False)


@lru_cache(maxsize=16384)
def degree_bt(b):
    """只接受标准的 E 点。返回 (正规等级, 下标)，对角余项返回 None。"""
    if not cm.is_fixed_bt(b):raise ValueError("需要 J* 共同不动点")
    if b==cm.U:return (),()
    z=frame_bt(b)
    if (z is None)!=(floor_diagonal(b)==b):
        raise Inconsistent("标记树与完整前缀的对角判据冲突")
    if z is None:return None
    a,g,t,k=z
    if max(a,t,k)>=b:raise Inconsistent("参数不严格下降")
    v=_index(True,a,g,exp_bt(t,check=False),k)
    if v>=b:raise Inconsistent("下标超出范围")
    return g,v


def compare_bt(b,g,t):
    p=cm.floor_bt(b)
    if p<=tree.support(g):return -1
    z=degree_bt(p)
    if z is None or z[0]>g:c=(p>t)-(p<t)
    elif z[0]==g:c=(z[1]>t)-(z[1]<t)
    else:c=compare_bt(max(z[1],tree.support(z[0])),g,t) or 1
    return c or int(b!=p)


@lru_cache(maxsize=8192)
def value_bt(g,t):
    if not g:return cm.theta_bt(blocks.add_bt(cm.ONE,t,check=False))
    return cm._search_bt(lambda s:compare_bt(s,g,t))


def _place(base,block,t):
    w=list(base+block)
    for v in oy.thin(t):
        if v==1:w.extend(block)
        else:w.append(v+3)
    return normalize(tuple(w))


@lru_cache(maxsize=8192)
def value_y(g,t):
    if not g:return ty.theta((1,)+t)
    support=tree.support(g)
    # 基点需要有足够的支撑。没有非零支撑时第一枚共同不动点已足够。
    base=sy.next_fixed(support,raw=True)if support else ty.INITIAL
    return _place(base,GROUP+tuple(tree._digits(g,4)[1:]),t)


@lru_cache(maxsize=4096)
def diagonal_y(t):
    return _place(ty.INITIAL,DIAGONAL,t)


def next_y(y):
    return normalize(ty.strong(y)+DIAGONAL)

def _direct(y):
    if y==cm.Y_U:return (),()
    w=_strong(oy.thin(y))
    if 4 not in w:return None
    i=len(w)-1-w[::-1].index(4)
    if w[i:i+len(GROUP)]!=GROUP:return None
    z=w[:i]+(4,)+w[i+len(GROUP):]
    data=tree_y._parse(z,i)
    if data is None:return None
    g,v,k,end=data
    if end!=len(z):return None
    a=normalize(w[:i])
    if a>=y or not sy.fixed(a):return None
    v=normalize(v)
    k=oy.log_omega(k) if k else ()
    if max(k,v)>=y:return None
    u=_index(False,a,g,v,k)
    if u>=y:return None
    if value_y(g,u)!=y:return None
    return g,u


def _inverse(f,y):
    t=y
    while True:
        z=f(t)
        if z==y:return t
        if z<y or not t:return None
        if t[-1]==1:t=t[:-1]
        else:
            j=_first(lambda i,t=t:f(wy.step(t,i,check=False))>=y)
            t=wy.step(t,j,check=False)


def _lists(n):
    """总和加项数为 n 的所有正整数词，含空词。"""
    if n==0:yield ();return
    for a in range(1,n):
        for v in _lists(n-1-a):
            yield (a,)+v


def _grades(n,y):
    if n==0:yield ();return
    for i in range(n):
        for j in range(n-i):
            for t in _lists(j):
                if t>=y or not wy.standard(t):continue
                for h in _grades(i,y):
                    for r in _grades(n-1-i-j,y):
                        if not r or (h,t)>=r[0]:yield ((h,t),)+r


def _fallback(y):
    if _inverse(diagonal_y,y) is not None:return None
    n=0
    while True:
        for g in _grades(n,y):
            u=_inverse(lambda t:value_y(g,t),y)
            if u is not None and u<y:return g,u
        n+=1


@lru_cache(maxsize=16384)
def degree_y(y):
    if not y or not sy.fixed(y):raise ValueError("需要 J* 共同不动点")
    z=_direct(y)
    if z is not None:return z
    return _fallback(y)


def _grade_inputs(g):
    for h,t in g:
        yield t
        yield from _grade_inputs(h)


@lru_cache(maxsize=65536)
def describe(bt,x):
    """返回一层分解。static 的表或 fixed 的等级里存放本侧参数。"""
    if not x:return 'zero',(),()
    pieces=(blocks.split_bt if bt else blocks.split_y)(x,check=False)
    if len(pieces)>1:return 'sum',pieces,()
    if (cm.is_fixed_bt if bt else sy.fixed)(x):
        obj=(degree_bt if bt else degree_y)(x)
        if obj is None:return 'point',(),()
        g,v=obj
        if max(v,tree.support(g))>=x:raise Inconsistent("有限幂树参数没有下降")
        return 'fixed',(v,)+tuple(_grade_inputs(g)),g
    # 可选的普通乘方分解，避免为一枚已知的 ω 幂反查整个静态表。
    from experimental.fan_epsilon import log_bt
    log=log_bt(x,check=False) if bt else oy.log_omega(oy.thin(x))
    if log<x:return 'exp',(log,),()
    table=(cm.table_bt if bt else cm.table_y)(x)
    args=tuple(dict.fromkeys(t for c in table for p,t in c))
    if any(t>=x for t in args):raise Inconsistent("静态参数没有下降")
    return 'static',args,table


def basis(bt,x):
    terms=set()
    visited=set()
    def visit(t):
        if t in visited:return
        visited.add(t)
        mode,args,extra=describe(bt,t)
        if mode=='point':terms.add(t)
        for s in args:visit(s)
    visit(x)
    return tuple(sorted(terms))


def translate(bt,x,resolve=None,*,check=True):
    """已知对角余项的对应时，递归合成主项。"""
    if check:
        if bt:cm.checked_bt(x)
        elif not wy.standard(x):raise ValueError("需要标准 Y 词")
    seen={}
    @lru_cache(maxsize=None)
    def visit(t):
        mode,args,extra=describe(bt,t)
        if mode=='zero':return ()
        if mode=='sum':
            return (blocks.pack_y if bt else blocks.pack_bt)(visit(v)for v in args)
        if mode=='exp':
            return oy.exp_omega(visit(args[0])) if bt else exp_bt(visit(args[0]),check=False)
        if mode=='point':
            if resolve is None:raise ValueError("需要另外标定对角余项")
            other=resolve(t)
            if describe(not bt,other)[0]!='point':raise Inconsistent("余项类别不符")
            seen[t]=other
            return other
        if mode=='fixed':
            g=tree.map_degree(extra,visit)
            return (value_y if bt else value_bt)(g,visit(args[0]))
        c=cm.map_table(extra,visit)
        return (sy.materialize if bt else cm.from_table_bt)(c)
    t=visit(x)
    if check:
        if bt:
            if not wy.standard(t):raise Inconsistent("输出不是标准词")
        else:cm.checked_bt(t)
        ps=tuple(seen[u]for u in sorted(seen))
        if sorted(set(ps))!=list(ps):raise Inconsistent("余项配对未严格增加")
        if basis(not bt,t)!=ps:raise Inconsistent("两侧依赖的余项不同")
        check_back,_=translate(not bt,t,{v:k for k,v in seen.items()}.__getitem__,check=False)
        if check_back!=x:raise Inconsistent("静态表或有限树逆算未恢复原输入")
    return t,seen


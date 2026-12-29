"""共同不动点之上的二参数枚举。级别为 (h, Ω 幂树)。参见 bands.md。"""
from __future__ import annotations

from functools import lru_cache
from . import common as cm,blocks
from . import common_tree as ct
from . import theta_y as ty,static_bt as sb,static_y as sy,ordinal_y as oy
from .normal_y import normalize
from .veblen_decode import _strong
from .fan import Inconsistent
from . import weak_y as wy

from experimental.fan_epsilon import exp_bt
from experimental import fan_tree as tree, tree_degree_y as tree_y
from experimental.fan_veblen import _tail

GROUP=ty.GROUP
DIAGONAL=ct.DIAGONAL+(8,)
_inverse=ct._inverse


def cap_bt(a):
    """起点为 U，或已经属于本节的对角类。"""
    p=len(a)
    return ct.cap_bt(a)+(((p+2,()),(0,())),)


@lru_cache(maxsize=8192)
def floor_diagonal(b):
    c=()
    upper=cap_bt(cm.U)
    for j in range(2,len(b)+1):
        if b[:j]>=upper:
            c=b[:j]
            upper=cap_bt(c)
    return c


def support(q):
    h,g=q
    return max(h,tree.support(g))


def map_degree(q,read):
    h,g=q
    return read(h),tree.map_degree(g,read)


def frame_bt(b):
    if b==cm.U:return (),((),()),(),()
    p=max((i for i in range(1,len(b))if b[i][0][0]==0),default=0)
    if p<2 or not cm.is_fixed_bt(b[:p])or b[:p+2]!=sb.jump(b[:p]):return None
    g=[]
    k=h=()
    i=p+2
    low=((p,()),(0,()))
    while i+1<len(b) and b[i]==low and b[i+1]==((i,()),(i,())):
        z=_tail(b,i+2,i)
        if z is None:return None
        v,i=z
        k=max(k,v)
        h=blocks.add_bt(h,exp_bt(v,check=False),check=False)
    while i<len(b) and b[i]==low:
        data=tree._block(b,i)
        if data is None:return None
        r,v,u,i=data
        k=max(k,v,u)
        while g and g[-1]<(r,v):g.pop()
        g.append((r,v))
    pair=_tail(b,i,p)
    if pair is None or pair[1]!=len(b):return None
    return b[:p],(h,tuple(g)),pair[0],k


def _floor(bt,x,g):
    fixed=cm.floor_bt if bt else cm.floor_y
    while x:
        p=fixed(x)
        if p<=support(g):return None
        item=degree_bt(p)if bt else degree_y(p)
        if item is None:return p
        h,u=item
        if h==g:return u
        if h>g:return p
        x=max(u,support(h))
    return None


def _index(bt,a,g,eta,k):
    w=_floor(bt,max(a,k),g)
    if w is None:return ()if eta==(cm.ONE if bt else (1,)) else eta
    return (blocks.add_bt if bt else blocks.add_y)(w,eta,check=False)


@lru_cache(maxsize=16384)
def degree_bt(b):
    """只接受标准的 E 点。返回 (正规等级, 下标)，对角余项返回 None。"""
    if not cm.is_fixed_bt(b):raise ValueError("需要 J* 共同不动点")
    if b==cm.U:return ((),()),()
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
    if p<=support(g):return -1
    z=degree_bt(p)
    if z is None or z[0]>g:c=(p>t)-(p<t)
    elif z[0]==g:c=(z[1]>t)-(z[1]<t)
    else:c=compare_bt(max(z[1],support(z[0])),g,t) or 1
    return c or int(b!=p)


@lru_cache(maxsize=8192)
def value_bt(q,t):
    h,g=q
    if not h:return ct.value_bt(g,t)
    return cm._search_bt(lambda s:compare_bt(s,q,t))


def _zone(h):
    out=[]
    for d in oy.thin(h):
        if d==1:out.extend((6,9))
        else:out.append(d+5)
    return tuple(out)


@lru_cache(maxsize=8192)
def value_y(q,t):
    h,g=q
    if not h:return ct.value_y(g,t)
    base=sy.next_fixed(support(q),raw=True)
    return ct._place(base,GROUP+_zone(h)+tuple(tree._digits(g,4)[1:]),t)


@lru_cache(maxsize=4096)
def diagonal_y(t):
    return ct._place(ty.INITIAL,DIAGONAL,t)


def next_y(y):
    return normalize(ty.strong(y)+DIAGONAL)


def _direct(y):
    if y==cm.Y_U:return ((),()),()
    w=_strong(oy.thin(y))
    if 4 not in w:return None
    p=len(w)-1-w[::-1].index(4)
    if w[p:p+len(GROUP)]!=GROUP:return None
    i=p+len(GROUP)
    zone=[]
    while w[i:i+2]==(6,9):
        zone.append(1)
        i+=2
        if i<len(w) and w[i]>7:return None
        while i<len(w) and w[i]>6:
            zone.append(w[i]-5)
            i+=1
    h=normalize(tuple(zone))
    z=w[:p]+(4,)+w[i:]
    data=tree_y._parse(z,p)
    if data is None:return None
    g,v,k,end=data
    if end!=len(z):return None
    a=normalize(w[:p])
    if a>=y or not sy.fixed(a):return None
    v=normalize(v)
    k=oy.log_omega(k) if k else ()
    if max(k,v,h)>=y:return None
    q=h,g
    u=_index(False,a,q,v,k)
    if u>=y:return None
    if value_y(q,u)!=y:return None
    return q,u


def _fallback(y):
    if _inverse(diagonal_y,y) is not None:return None
    n=0
    while True:
        for i in range(n+1):
            for h in ct._lists(i):
                if h>=y or not wy.standard(h):continue
                for g in ct._grades(n-i,y):
                    q=h,g
                    u=_inverse(lambda t:value_y(q,t),y)
                    if u is not None and u<y:return q,u
        n+=1


@lru_cache(maxsize=16384)
def degree_y(y):
    if not y or not sy.fixed(y):raise ValueError("需要 J* 共同不动点")
    z=_direct(y)
    if z is not None:return z
    return _fallback(y)


def _grade_inputs(q):
    h,g=q
    yield h
    yield from ct._grade_inputs(g)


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
        if max(v,support(g))>=x:raise Inconsistent("有限幂树参数没有下降")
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
            g=map_degree(extra,visit)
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


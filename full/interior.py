"""两个相邻末列 A[x]、A[x,0] 之间的直接树参数。"""
from __future__ import annotations

from functools import lru_cache
from experimental import direct_interior as di, direct_bounds as db, direct_words as dw
from experimental import fan_epsilon as eps
from experimental.strong_crown import open_crown,crown
from full import blocks,ordinal_y as oy,weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from full.closed_fees import canonical
from low.native_bt import _copy


@lru_cache(maxsize=2048)
def factors(g):
    y=di.strong_base(g.reduced)
    return y[:-g.span],y[-g.span:],g.tree.bt()


def high(bt,g):
    return g.bt() if bt else g.y()


def word(g,t):
    return high(False,g) if t is None else construct(False,g,t)


def construct(bt,g,t):
    if not t or t>=high(bt,g):raise ValueError("参数超出右侧转父点")
    if bt:
        exps=tuple(eps.log_bt(z,check=False)for z in blocks.split_bt(t,check=False))
        return g.bp(exps,check=False)
    if t<(1,2):
        return normalize(g.yp(t))
    head,span,_=factors(g)
    s=span[0]
    z=list(head)
    for c in oy.components(t):
        a=canonical(c)
        z.extend(span)
        z.extend(i+s-1 for i in a[1:])
    return crown(tuple(z))


def forest(g,t):
    _,_,h=factors(g)
    i=g.x
    width=len(h)-i
    base=h[i:]
    coeff=[]
    while i<len(t)and t[i:i+width]==_copy(base,g.x,i-g.x):
        j=i+width
        k=next((k for k in range(j,len(t))if not t[k]or t[k][0][0]<i),len(t))
        mat=_copy(tuple(()if z==((i,()),)else z for z in t[j:k]),j,-j)
        if not bt_standard(mat):raise ValueError("参数不是闭块")
        coeff.append(eps.exp_bt(mat,check=False))
        i=k
    return blocks.pack_bt(coeff)


def digits(g,t):
    head,span,_=factors(g)
    if t<construct(False,g,(1,2,1)):return (1,2)
    a=(1,)+t[len(g.y())-len(head)-len(span):]
    s=span[0]
    v=len(head)
    ans=[]
    while a[v:v+len(span)]==span:
        v+=len(span)
        k=next((k for k in range(v,len(a))if a[k]<=s),len(a))
        ans.append(1)
        ans.extend(m-s+1 for m in a[v:k])
        v=k
    return normalize(tuple(ans))


def get(g,bt,t):
    h=high(bt,g)
    if t==h:return None,True
    if not g.cut.at(bt)<=t<h:raise ValueError("输入不在转父前段")
    a=(forest if bt else digits)(g,t)
    if not a<t or not a:raise ValueError("缺少下降的幂参数")
    x=construct(bt,g,a)
    if not x<=t<construct(bt,g,a+((()if bt else 1),)):raise ValueError("未切中参数")
    return a,x==t


@lru_cache(maxsize=4096)
def locate(bt,t):
    if len(t)<3:return None
    if bt:
        j=next((i for i,z in enumerate(t[1:],1)if z and z[0][0] and not z[0][1] and (len(z)==1 or z[1:]==((0,()),))),None)
        if j is None:return None
        if len(t[j])>1:
            if j!=len(t)-1 or t[j][1:]!=((0,()),):return None
        pre=t[:j]+(t[j][:1],)
        if dw.read(pre[:-1],True)is None:return None
    else:
        if dw.read(t) is not None:return None
        pre=t
    b=db.bounds(pre,bt,check=False)
    if not b.cofinal:return None
    try:
        g=di.Interior(b.above)
        if bt and g.cut.b!=pre or t>high(bt,g):return None
        return g,*get(g,bt,t)
    except (ValueError,IndexError):return None

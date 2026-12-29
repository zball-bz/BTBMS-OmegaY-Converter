"""D 以前的全部双裸字母。参见 closed_front.md。"""
from __future__ import annotations
from functools import lru_cache
from full import template_pair_rows as rows, double_code as dc, strong as st
from full import template_self as s, template_promote_y as py
from full import template_y_weak as yy, template_graft as tg, graft_y as gy
from low import bridge
from . import pure_front as pure


def border(bt):return rows.B_THETA if bt else rows.Y_THETA
def star_border(bt):return (tg.star if bt else gy.star)(border(bt),border(bt))


def finite(d,m):
    """只允许 ε_0,..., ε_(m−1) 作普通叶。"""
    if not d or d>=(4,9,14,16)or d[0]!=4 or any(x<=4 for x in d[1:]):
        return False
    y=st.BASE+d
    if not py.internal(y):return False
    upper=(1,2)+(4,)*(m+1)
    return all(t<upper for t in yy.names(yy.thin_code(y,check=False)))


@lru_cache(maxsize=32768)
def forward(d):
    if d<pure.border(False):
        return pure.translate(d,check=False)
    y=dc.out(False,dc.decode(False,(d,),check=False))
    t=bridge.to_BT(y,check=False)
    w=dc.encode(True,t,check=False)
    if len(w)!=1:raise ArithmeticError("单字母未保持")
    return w[0]


@lru_cache(maxsize=8192)
def reverse(d,m):
    """有限名上的字典树逐位反查。"""
    if d<pure.border(True):
        return pure.translate(d,True,check=False)
    a=(4,9)
    while forward(a)<d:
        lo=4
        hi=8
        def ok(j):
            x=a+(j,)
            return finite(x,m) and forward(x)<=d
        while ok(hi):
            lo,hi=hi,hi*2
        while lo+1<hi:
            j=(lo+hi)//2
            if ok(j):lo=j
            else:hi=j
        if lo<=4:raise ArithmeticError("没有合格的下一位")
        a+=(lo,)
    if forward(a)!=d:raise ArithmeticError("未找到匹配字母")
    return a


def translate(d,bt=False,change=None,*,check=True):
    """普通 ε 叶名换算。change 从源侧标准 ε 代表到目标侧代表。"""
    if not d or d>=border(bt):raise ValueError("只取 D 严格以前")
    if check:dc.least(bt,d)
    old=s.leaves(bt,d)
    a=s.rename(bt,d,{e:s.epsilon(bt,i)for i,e in enumerate(old)})
    b=reverse(a,len(old))if bt else forward(a)
    table={s.epsilon(not bt,i):change(e)if change is not None
           else s.epsilon(not bt,s.index(bt,e)) for i,e in enumerate(old)}
    if check:
        if set(s.leaves(not bt,b))!=set(table):raise ArithmeticError("换侧后 ε 叶集改变")
        xs=tuple(table.values())
        if any(x>=y for x,y in zip(xs,xs[1:])):raise ValueError("普通叶对应不严格保序")
    z=s.rename(not bt,b,table)
    if check:dc.least(not bt,z)
    return z


def right(d,bt=False,change=None,*,check=True):
    """将 D⋆e_1⋯⋆e_k[V] 换侧，允许任意旧 ε 名。"""
    if not border(bt)<=d<star_border(bt):raise ValueError("只取 D 到 D⋆D 以前")
    if check:dc.least(bt,d)
    if change is None:change=lambda e:s.epsilon(not bt,s.index(bt,e))
    p=dc.tree(bt,d)
    z=border(not bt)
    for v in p.children:
        w=translate(dc.pack(bt,v),bt,change,check=check)
        z=(gy.star if bt else tg.star)(z,w)
    if p.exponent:z=(gy.weak if bt else tg.weak)(z,s.map_cnf(p.exponent,bt,change))
    if check:dc.least(not bt,z)
    return z

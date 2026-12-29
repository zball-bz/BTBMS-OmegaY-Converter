"""允许任意有限的普通行宽，区间至 X,4,9。分列只在非标记位置实施。"""

from __future__ import annotations

from functools import lru_cache

from low import bridge as base
from low import static_norm as st
from low.native_bt import parse_bt

from . import marked as m
from . import ordinal_y as oy
from . import weak_y as wy
from .fan import Inconsistent,cover
from .marked import B0,Y0,Block,Entry,Form


Y_TOP=Y0+(4,9)
BT_TOP=B0+parse_bt("(1,1)(6^(7))")


def family(n:int)->Form:
    """BT_TOP 第 n 支的可见位置。"""
    if type(n) is not int or n<0:raise ValueError("下标应为自然数")
    return (Entry((),True),Entry((0,0)),Entry((1,)*(n+1)))


def plain(form:Form):
    """只留可见的底行路径。独立块按首根写一个占位。"""
    def col(e):
        if isinstance(e,Block):return () if e.parent<0 else ((e.parent,()),)
        return tuple((p,()) for p in e.parents)
    return tuple(map(col,form))


def flat_step(form:Form,n:int) -> Form:
    return m.step(form,n,bounded=False)


def balance(form:Form,*,verify=False) -> Form:
    """将会在无标位置过高的直接孩子接到新增的列后面。"""
    g=plain(form)
    A=st.rows(g)
    if verify and not st.ordered(g):raise Inconsistent("可见父表不合格")
    items=list(form)
    i=0
    while i<len(items):
        cell=items[i]
        if isinstance(cell,Entry) and not cell.marked:
            h=len(st.top(A[i]))+1
            s=st.ONE*h
            l=st.end(A,i,s)
            if l>i:
                A=st.split(A,i,s,l)
                items.insert(i+1,Entry())
        i+=1
    new=[]
    for i,(cell,c) in enumerate(zip(items,st.parents(A),strict=True)):
        ps=tuple(p for p,h in c)
        if isinstance(cell,Block):
            if len(ps)>1:raise Inconsistent("独立块变成多行")
            new.append(Block(ps[0] if ps else -1,cell.term))
        else:
            if cell.marked and len(ps)>1:raise Inconsistent("旧标记的入口变成多行")
            new.append(Entry(ps,cell.marked))
            for r,p in enumerate(ps):
                e=new[p]
                if not isinstance(e,Entry) or r>max(int(e.marked),len(e.parents)):
                    raise Inconsistent(f"第 {i} 列在新父号 {p} 上仍然越界")
    return tuple(new)


def shadow(form:Form,*,check=True):
    return m.as_shadow(balance(form,verify=check),verify=check)


def locate(t,*,check=True) -> Form:
    if t>=BT_TOP:raise ValueError("需要有限宽度上端点的严格前驱")
    n,z=cover(BT_TOP,t)
    top=family(n)
    if m.as_bt(top)!=z:raise Inconsistent("特殊步首支错误")
    return m.locate(t,top=top,bounded=False,check_steps=check)


@lru_cache(maxsize=4096)
def from_BT(t,*,check=True):
    if t<=m.BT_TOP:return m.from_BT(t,check=check)
    if t==BT_TOP:return Y_TOP
    form=locate(t,check=check)
    y=oy.log_omega(shadow(form,check=check))
    if check and not(m.Y_TOP<y<Y_TOP and wy.standard(y)):
        raise Inconsistent("超出有限宽度区间")
    return y


def to_BT(y,*,check=True,fast=True):
    y=tuple(y)
    if y<=m.Y_TOP:return m.to_BT(y,check=check,fast=fast)
    if y>Y_TOP or check and not wy.standard(y):
        raise ValueError("超出有限宽度区间或不是标准词")
    if y==Y_TOP:return BT_TOP
    if fast:
        from experimental.ladder import predict
        try:
            b=predict(y)
            if m.BT_TOP<b<BT_TOP and from_BT(b)==y:return b
        except (ValueError,ArithmeticError,AssertionError,IndexError,KeyError,RecursionError):
            pass
    goal=oy.exp_omega(y)
    def read(form):
        return oy.norm.normalize(shadow(form,check=check))
    def child(form,n):
        return family(n) if form is None else flat_step(form,n)
    return m.as_bt(base._locate(None,goal,child,read))


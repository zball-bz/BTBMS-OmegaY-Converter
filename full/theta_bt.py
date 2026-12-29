"""以 Θ 的下一固定点 W 为上端的分块互译。"""

from __future__ import annotations

from functools import lru_cache

from low import bridge as low
from low.native_bt import bt_step,parse_bt,reachable

from . import marked
from . import static_bt as sb
from . import static_y as sy
from . import theta_y as ty
from . import weak_y as wy
from .fan import Inconsistent
from .normal_y import normalize

B0=sb.B0
Y0=sb.Y0
Y_TOP=Y0+sb.DELTA+(6,)
BT_TOP=sb.jump(B0)+parse_bt("(6,1)")


def lift(anchor,t):
    p=len(anchor)
    return sb.jump(anchor)+sb._mount(t,p,p+2)


def unmount(parent,body):
    q=parent+2
    def unbind(rows):
        result=[]
        for c in rows:
            if any(i<q for i,h in c):
                raise Inconsistent("附加树另有提前使用的外号")
            result.append(tuple((i-q,unbind(h)) for i,h in c))
        return tuple(result)
    t=tuple(() if c==((parent,()),) else unbind((c,))[0] for c in body)
    if sb._mount(t,parent,q)!=body:
        raise Inconsistent("无法移除第一行的挂接")
    return t


def pieces(b, *, start=B0):
    """返回依次读出的 (较早端, 材料, 本组所到前缀) 和最后一个早端。"""
    anchor=start
    while True:
        head=sb.jump(anchor)
        if b<head:
            break
        if b[:len(head)]!=head:
            raise Inconsistent("当前项缺少整组双裸及单名标记")
        p=len(anchor)
        k=len(head)
        while k<len(b) and b[k] and b[k][0][0]>=p:
            k+=1
        t=unmount(p,b[len(head):k])
        nxt=b[:k]
        yield anchor,t,nxt
        anchor=nxt
        if anchor==b:break


@lru_cache(maxsize=8192)
def table(b):
    if b<=sb.BT_TOP:return sb.table(b)
    if b>BT_TOP:raise ValueError("超出 Θ 固定点上界")
    if b==BT_TOP:return sb.tag(Y_TOP)
    q=B0
    prefix=marked.R
    for start,t,r in pieces(b):
        if t>=b:raise Inconsistent("挂接材料没有严格降低")
        prefix=ty.lift(prefix,score(t),raw=True,check=False)
        q=r
    cover=normalize(prefix)
    if b==q:return sb.tag(cover)
    if b>=sb.jump(q):raise Inconsistent("未分解的后段仍高于下一整组")
    view=sb.locate(q,b)
    return sb._wire(q,view,lambda t,_:score(t),table,cover)


@lru_cache(maxsize=8192)
def score(b):
    if b<=sb.BT_TOP:return sb.score(b)
    if b==BT_TOP:return Y_TOP
    g=table(b)
    if len(g)==2 and len(g[1])==1:
        term=g[1][0][1]
        if term and sy.fixed(term):return term
    return sy.materialize(g)


def from_BT(b,*,check=True):
    if check and (b>BT_TOP or not reachable(BT_TOP,b)):
        raise ValueError("需要 Θ 固定点闭段内的标准 BT")
    return score(b)


def to_BT(y,*,check=True,fast=True):
    y=tuple(y)
    if y<=sb.Y_TOP:return sb.to_BT(y,check=check,fast=fast)
    if y>Y_TOP or check and not wy.standard(y):
        raise ValueError("需要 Θ 固定点闭段内的标准 ω-Y")
    if y==Y_TOP:return BT_TOP
    if fast:
        from experimental.ladder import predict
        try:
            b=predict(y)
            if sb.BT_TOP<b<BT_TOP and from_BT(b)==y:return b
        except (ValueError,ArithmeticError,AssertionError,IndexError,KeyError,RecursionError):
            pass
    return low._locate(BT_TOP,y,bt_step,score)


"""普通列可以第二次回到公共根。每个独立新组先露出一个公共不动点。

内部的 -1 代表 BT 外根 0 / Y 的可见 2，不是 Y 的首个 1。
"""

from __future__ import annotations

from functools import lru_cache

from low import bridge as low
from low.native_bt import _prefix,_word,bt_step,parse_bt,reachable

from . import static_bt as sb
from . import static_y as sy
from . import theta_bt as prev
from . import weak_y as wy
from .fan import Inconsistent,cover,size
from .marked import B0,R,Block,Entry,Form,_reindex
from .normal_y import normalize
from .ordinal_y import thin

GROUP=Entry((-1,-1),True)
TOP=(GROUP,Entry((0,-1)),Entry((1,1,1)))
BT_TOP=prev.BT_TOP+parse_bt("(8,8,8)")
Y_TOP=prev.Y_TOP+(10,)


def render(form:Form):
    out=list(B0)
    pos={-1:0}
    for i,e in enumerate(form):
        j=len(out)
        if isinstance(e,Block):
            out.extend(sb._mount(e.term,pos[e.parent],j))
            continue
        pos[i]=j
        if e.marked:
            if e!=GROUP:raise Inconsistent("非新组的旧标记")
            out.extend((((0,()),(0,())),((j,(((j+1,()),(0,())),)),)))
        else:
            out.append(tuple((pos[p],())for p in e.parents))
    return tuple(out)


def as_y(form:Form,*,verify=False):
    out=list(R)
    vals={-1:(2,1)}
    pos={-1:1}
    bare={}
    for i,e in enumerate(form):
        if isinstance(e,Block):
            word=thin(score(e.term))
            out.extend(vals[e.parent][0]+x for x in word)
            continue
        pos[i]=len(out)
        bare[len(out)]=tuple(pos[p] for p in e.parents)
        c=[1]
        for k in reversed(range(len(e.parents))):
            c.append(c[-1]+vals[e.parents[k]][k])
        vals[i]=c[::-1]
        out.append(c[-1])
        if e.marked:
            if e!=GROUP or c[-1]!=4:raise Inconsistent("组头的两行不匹配")
            out.extend(sb.DELTA[1:])
    y=tuple(out)
    if verify:
        r=wy.rows(y,check=False)
        for i,ps in bare.items():
            if tuple(p for _,p in r[i])!=ps or any(wy.degree(h)>0 for h,p in r[i]):
                raise Inconsistent("公共父不能逐行恢复")
    return y

def step(form:Form,n:int):
    """在组头结束时改调孤立标记算法，别的末位均有以下分解。"""
    if not form or form[-1]==GROUP:raise ValueError("请切换至单次跳跃的静态读法")
    a=form[:-1];last=form[-1]
    if isinstance(last,Block):
        if last.term[-1]:
            return a+(Block(last.parent,bt_step(last.term,n)),)
        if len(last.term)>1:
            a+=(Block(last.parent,last.term[:-1]),)
        last=Entry((last.parent,))
    if n==0:return a
    p=last.parents[-1]
    q=last.parents[:-1]
    if p==-1:
        if len(q)!=1 or q[0]<0:raise Inconsistent("提前付回公共根")
        return a+(Block(q[0],bt_step(render(form),n-1)),)
    root=a[p]
    if not isinstance(root,Entry):raise Inconsistent("付入已封闭部分")
    if root.marked and q or len(q)>len(root.parents):
        raise Inconsistent("标记或普通列收到过高的要求")
    w=len(a)-p
    out=list(a)
    for k in range(n):
        head=tuple(i+k*w if i>=p else i for i in q)+root.parents[len(q):]
        out.append(Entry(head,root.marked))
        out.extend(_reindex(e,p,(k+1)*w)for e in a[p+1:])
    return tuple(out)


def _clip(form:Form,k:int):
    """只在整组以外截词。落到标记内时保留完整的跳跃作上界。"""
    k-=size(B0)
    out=[]
    for e in form:
        if k<=0:break
        if e==GROUP:
            k-=5
            out.append(e)
        elif isinstance(e,Block):
            d=size(e.term)
            out.append(Block(e.parent,_prefix(e.term,k)) if d>k else e)
            k-=d
        else:
            ps=e.parents[:k]
            out.append(Entry(ps) if len(ps)>1 else Block(ps[0],((),)))
            k-=len(ps)
    return tuple(out)

def locate(target:tuple,*,top=TOP,check=True):
    """返回完整组读法，或 (上次完成的组读法, 未完成组的静态记账表)。"""
    t=top
    if not B0<target<=render(t):
        raise ValueError("输入不在可选区间")
    goal=tuple(_word(target))
    while True:
        a=render(t)
        if a==target:return t,None
        if a<target:raise Inconsistent("当前上界已经低于目标")
        j=0
        for u,v in zip(_word(a),goal):
            if u!=v:break
            j+=1
        t=_clip(t,j+int(j<len(goal)))
        a=render(t)
        if a==target:return t,None
        if t[-1]==GROUP:
            q=render(t[:-1])
            if target<=q:
                t=t[:-1]
                continue
            return t[:-1],sb.locate(q,target,check=check)
        n,child=cover(a,target)
        t=step(t,n)
        if check and child!=render(t):raise Inconsistent("展开后的真实词与分块不符")


@lru_cache(maxsize=8192)
def _code(b):
    if b>BT_TOP:raise ValueError("超出普通列范围")
    prefix,s=locate(b)
    height=normalize(as_y(prefix,verify=True))
    if s is None:return sb.tag(height),height
    return sb._wire(render(prefix),s,lambda t,_:score(t),table,height),None


def table(b):
    return prev.table(b) if b<=prev.BT_TOP else _code(b)[0]


@lru_cache(maxsize=8192)
def score(b):
    if b<=prev.BT_TOP:return prev.score(b)
    g,val=_code(b)
    return val if val is not None else sy.materialize(g)


def from_BT(b,*,check=True):
    if check and (b>BT_TOP or not reachable(BT_TOP,b)):
        raise ValueError("需要普通列区间内的真实标准项")
    return score(b)


def to_BT(y,*,check=True,fast=True):
    y=tuple(y)
    if y<=prev.Y_TOP:return prev.to_BT(y,check=check,fast=fast)
    if y>Y_TOP or check and not wy.standard(y):raise ValueError("超出普通列段或非标准")
    if y==Y_TOP:return BT_TOP
    if fast:
        from experimental import ladder
        try:
            b=ladder.predict(y)
            if prev.BT_TOP<b<=BT_TOP and from_BT(b)==y:return b
        except (ValueError,ArithmeticError,AssertionError,IndexError,KeyError,RecursionError):
            pass
    return low._locate(BT_TOP,y,bt_step,score)


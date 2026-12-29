"""自任意已校准的共同不动点向上，迭代附加一组两裸及一次旧根付款。

内部 BT 都按零基父号。Clause 的第二域是已去掉宿主的闭高度本体。
右侧材料不接触封闭块内部位置。证明见 static_bt.md 与 static_y.md。
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Callable

from low import bridge as low
from low import static_norm as st
from low.native_bt import _prefix, _word, bt_step, parse_bt, reachable

from . import marked
from . import static_y as sy
from . import weak_y as wy
from .fan import Inconsistent,cover,size
from .marked import Block

B0=marked.B0
Y0=marked.Y0
DELTA=(4,9,14,16)
BT_TOP=B0+parse_bt("(1,1)(6^(7,1))(6)")
Y_TOP=Y0+DELTA+(5,)

@dataclass(frozen=True)
class Clause:
    entries:tuple=()
    mark:bool=False

Form=tuple[Clause|Block,...]

def _mount(t,p,start):
    repl=() if p<0 else ((p,()),)
    return tuple(c or repl for c in marked._shift(t,start))


def _unmark(e,anchor):
    if len(e.entries)>1 or e.entries and e.entries[0][1]:
        raise Inconsistent("原标记前的入口必须是单裸或空列")
    return Block(e.entries[0][0] if e.entries else -1,anchor)


def _wire(anchor:tuple,form:Form,letter:Callable,pack:Callable,root:tuple|None):
    """共同的父号装配。字面读法和静态读法有不同的实际长度。"""
    pos={-1:-1}
    cols=[]
    for j,e in enumerate(form):
        i=len(cols)
        if isinstance(e,Block):
            data=pack(e.term)
            # 标准静态表的幂指数本身不是 BT 内部父号。
            p=pos[e.parent]
            if root is None:
                cols.extend(_mount(data,p,i))
            else:
                repl=((p,()),) if p>=0 else ()
                cols.extend(tuple((u+i,h)for u,h in c) or repl for c in data)
        else:
            pos[j]=i
            cols.append(tuple((pos[p],letter(h,i))for p,h in e.entries))
            if e.mark:
                if root is None:cols.extend(marked._shift(anchor[1:],i))
                else:cols.append(((i,root),))
    return tuple(cols)


def as_bt(anchor:tuple,form:Form):
    return _wire(anchor,form,lambda h,i:_mount(h,i,i+1),lambda t:t,None)

def _reindex(e,p,d):
    def move(j):
        return j+d if j>=p else j
    if isinstance(e,Clause):return Clause(tuple((move(i),h)for i,h in e.entries),e.mark)
    return Block(move(e.parent),e.term)


def step(anchor:tuple,form:Form,n:int)->Form:
    if type(n) is not int or n<0:raise ValueError("下标应为自然数")
    if not form:return ()
    before=form[:-1]
    e=form[-1]
    if isinstance(e,Clause) and e.mark:e=_unmark(e,anchor)
    if isinstance(e,Block):
        if e.term[-1]:
            return before+(Block(e.parent,bt_step(e.term,n)),)
        if len(e.term)>1:
            before+=(Block(e.parent,e.term[:-1]),)
        e=Clause(((e.parent,()),) if e.parent>=0 else ())
    if not e.entries:return before
    q=e.entries[:-1];p,h=e.entries[-1]
    if h:
        if h[-1]:
            col=q+((p,bt_step(h,n)),)
        else:
            col=q+((p,h[:-1]),)*(n+int(not q))
        return before+(Clause(col),)
    if not n:return before
    old=before[p]
    if not isinstance(old,Clause):raise Inconsistent("末项指入封闭块")
    if old.mark and (len(q)>1 or any(h for _,h in q)):
        raise Inconsistent("对标记根的查询不止一裸")
    # 两边的高度都已经还原为空根，直接按真正的闭内词比较。
    i=j=0
    while i<len(old.entries) and j<len(q):
        a,b=old.entries[i][1],q[j][1]
        i+=int(a<=b)
        j+=int(a>=b)
    rem=old.entries[i:]
    width=len(before)-p
    result=list(before)
    for j in range(n):
        head=_reindex(Clause(q),p,j*width)
        result.append(Clause(head.entries+rem,old.mark))
        result.extend(_reindex(c,p,(j+1)*width)for c in before[p+1:])
    return tuple(result)

def cut(anchor,form,k):
    out=[]
    for token in form:
        if k<=0:break
        e=_unmark(token,anchor) if isinstance(token,Clause) and token.mark else token
        if isinstance(e,Block):
            width=size(e.term)
            if k<width:
                out.append(Block(e.parent,_prefix(e.term,k)))
                break
            k-=width
            out.append(token)
        elif not e.entries:
            k-=1
            out.append(e)
        else:
            slots=[]
            for p,h in e.entries:
                if not k:break
                k-=1
                d=size(h)
                slots.append((p,h if d<=k else _prefix(h,k)))
                k=max(k-d,0)
            out.append(Clause(tuple(slots)))
    return tuple(out)


def jump(t):
    """一基的 P(1,1)((|P|+1)^((|P|+2),1))。"""
    p=len(t)
    return t+(((0,()),(0,())),((p,(((p+1,()),(0,())),)),))


def family(anchor,n):
    h=bt_step(jump(anchor),n-1) if n else ()
    return (Clause((),True),Clause(((0,()),(0,()))),Clause(((1,h),)))


def locate(anchor,b,*,check=True):
    cap=jump(anchor)
    j,current=cover(cap,b)
    form=family(anchor,j)
    if as_bt(anchor,form)!=current:raise Inconsistent("最初的闭高度不符")
    target=tuple(_word(b))
    while current>b:
        k=0
        for a,t in zip(_word(current),target):
            if a!=t:break
            k+=1
        if k==len(target):
            form=cut(anchor,form,k)
            current=as_bt(anchor,form)
            break
        form=cut(anchor,form,k+1)
        c=as_bt(anchor,form)
        if c<=b:raise Inconsistent("截取上帽失败")
        j,current=cover(c,b)
        form=step(anchor,form,j)
        if check and as_bt(anchor,form)!=current:raise Inconsistent("装入后的分支不符")
    if current!=b:raise ValueError("不是这一段的标准 BT 式")
    return form

@lru_cache(maxsize=16384)
def _legacy_letter(h):
    if not h:return ()
    if h[0]!=1:raise Inconsistent("外表不应出现保留号")
    if h[2]:
        return sy.materialize(_legacy_rows(h[3]))
    # 真闭包点的静态标准表是 J*(λ)。先用原闭段的独立算法定位它。
    a=((),((0,h),))
    if a==low._bt_key(B0):return Y0
    if a==low._bt_key(low.BT_OMEGA):return low.Y_OMEGA
    if not a<low._bt_key(B0):raise Inconsistent("封闭块的支撑越过原上界")
    t=low._locate(B0,a,bt_step,low._bt_key)
    return marked._known(t)


def _legacy_rows(a):
    return tuple(tuple((p,_legacy_letter(h)) for p,h in c) for c in a)


def tag(y):
    return ((),((0,y),))


@lru_cache(maxsize=256)
def anchor_at(j):
    if j<0:raise ValueError("层号应为非负整数")
    return B0+tuple(c for r in range(j) for c in (
        ((0,()),(0,())), ((len(B0)+2*r,(((len(B0)+2*r+1,()),(0,())),)),)
    ))


def value_at(j):
    return Y0+DELTA*j


def level(b):
    if b>BT_TOP:raise ValueError("超出本次迭代的上端点")
    if b<=B0:return 0
    return 1+cover(BT_TOP,b)[0] if b<BT_TOP else -1


@lru_cache(maxsize=8192)
def table(b):
    """返回等秩的静态表，幂指数已化为真正标准的 ω-Y 词。"""
    if not b:return ()
    j=level(b)
    if j<0:return tag(Y_TOP)
    anchor=anchor_at(j)
    if b==anchor:return tag(value_at(j))
    if j==0:return _legacy_rows(low._bt_key(b))
    prev=anchor_at(j-1)
    view=locate(prev,b)
    return _wire(prev,view,lambda t,_:score(t),table,value_at(j-1))

@lru_cache(maxsize=8192)
def score(b):
    """计算真正标准词。递归只进入更短的闭高度或已经处理的较低段。"""
    if b<=B0:return marked._known(b)
    if b==BT_TOP:return Y_TOP
    j=level(b)
    if b==anchor_at(j):return value_at(j)
    return sy.materialize(table(b))


def from_BT(b,*,check=True):
    if check and (b>BT_TOP or not reachable(BT_TOP,b)):
        raise ValueError("需要迭代区间中的标准 BT 项")
    return score(b)


def to_BT(y,*,check=True,fast=True):
    y=tuple(y)
    if y<=Y0:return low.to_BT(y,check=check)
    if y>Y_TOP or check and not wy.standard(y):
        raise ValueError("超出迭代区间或不是标准词")
    if y==Y_TOP:return BT_TOP
    if fast:
        from experimental.ladder import predict
        try:
            b=predict(y)
            if B0<b<BT_TOP and from_BT(b)==y:return b
        except (ValueError,ArithmeticError,AssertionError,IndexError,KeyError,RecursionError):
            pass
    k=1
    while value_at(k)<y:k+=1
    if value_at(k)==y:return anchor_at(k)
    return low._locate(anchor_at(k),y,bt_step,score)


"""在一对已知端点之后接普通父行。闭段推进的第二种推导。

内部列号和父号从零起。Entry 记录仍能在以后引用的块首。Block 代表
不能再被外面引用的完整侧树，parent=-1 时接到虚拟的共同底根。
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from low import bridge as base
from low.native_bt import _prefix, _word,bt_step,parse_bt

from . import ordinal_y as oy
from . import weak_y as wy
from .fan import Inconsistent, cover,size

B0=base.BT_MAX
Y0=base.Y_MAX
R=(1,)+Y0[3:]
Y_TOP=Y0+(4,8)
BT_TOP=B0+parse_bt("(1,1)(6,6,6)")


@dataclass(frozen=True)
class Entry:
    parents:tuple[int,...]=()
    marked:bool=False


@dataclass(frozen=True)
class Block:
    parent:int
    term:tuple


Part=Entry|Block
Form=tuple[Part,...]
TOP=(Entry((),True),Entry((0,0)),Entry((1,1,1)))


def _shift(t:tuple,d:int) -> tuple:
    return tuple(tuple((p+d,_shift(h,d))for p,h in c)for c in t)


def as_bt(form:Form) -> tuple:
    cols=[]
    pos={}
    for i,e in enumerate(form):
        offset=len(cols)
        if isinstance(e,Entry):
            pos[i]=offset
            cols.append(tuple((pos[p],()) for p in e.parents))
            if e.marked:
                if len(e.parents)>1:raise Inconsistent("有标块首超过一行")
                cols.extend(_shift(B0[1:],offset))
        else:
            repl=() if e.parent<0 else ((pos[e.parent],()),)
            cols.extend(c or repl for c in _shift(e.term,offset))
    return tuple(cols)


def _reindex(e:Part,p,delta):
    def move(j):
        return j if j<p else j+delta
    if isinstance(e,Entry):
        return Entry(tuple(map(move,e.parents)),e.marked)
    return Block(move(e.parent),e.term)


def _close(e:Entry) -> Block:
    return Block(e.parents[0] if e.parents else -1,B0)

def step(form:Form,n:int,*,bounded=True) -> Form:
    """保持所有较早块的标号，末块按真实 BT 步下降。"""
    if type(n) is not int or n<0:raise ValueError("下标应为非负整数")
    if not form:return form
    e=form[-1]
    earlier=form[:-1]
    if isinstance(e,Entry) and e.marked:e=_close(e)
    if isinstance(e,Block):
        if e.term[-1]:
            smaller=bt_step(e.term,n)
            return earlier+((Block(e.parent,smaller),) if smaller else ())
        if len(e.term)>1:
            earlier+=(Block(e.parent,e.term[:-1]),)
        e=Entry((e.parent,) if e.parent>=0 else ())
    if not e.parents or n==0:return earlier
    q=e.parents[:-1]
    p=e.parents[-1]
    old=earlier[p]
    if not isinstance(old,Entry):
        raise Inconsistent("付款指入应当隔离的内段")
    if (bounded or old.marked) and len(q)>max(1,len(old.parents)):
        raise Inconsistent("末付款超过该父的可用行")
    if not old.parents and q and not old.marked:
        raise Inconsistent("空根未预留第二行")
    tail=old.parents[len(q):]
    width=len(earlier)-p
    out=list(earlier)
    for j in range(n):
        pre=tuple(v+j*width if v>=p else v for v in q)
        out.append(Entry(pre+tail,old.marked))
        out.extend(_reindex(b,p,(j+1)*width) for b in earlier[p+1:])
    return tuple(out)


def _cut(form:Form,k:int) -> Form:
    out=[]
    for item in form:
        if k==0:break
        e=item
        if isinstance(e,Entry) and e.marked:
            e=_close(e)
        if isinstance(e,Block):
            n=size(e.term)
            if n>k:
                out.append(Block(e.parent,_prefix(e.term,k)))
                break
        else:
            n=max(1,len(e.parents))
            if n>k:
                out.append(Entry(e.parents[:k]))
                break
        out.append(item)
        k-=n
    return tuple(out)

def locate(b:tuple,*, top:Form=TOP,check_steps=True,bounded=True) -> Form:
    """从端点沿最小覆盖支和安全前缀下降，同时携带可见位置。"""
    target=tuple(_word(b))
    form=top
    current=as_bt(form)
    while current>b:
        k=0
        for x,y in zip(_word(current),target):
            if x!=y:break
            k+=1
        if k==len(target):
            form=_cut(form,k)
            current=as_bt(form)
            break
        form=_cut(form,k+1)
        upper=as_bt(form)
        if upper<=b:
            raise Inconsistent("目标没有对应的严格上帽")
        j,sub=cover(upper,b)
        form=step(form,j,bounded=bounded)
        if check_steps and as_bt(form)!=sub:
            raise Inconsistent("分块展开与原生 BT 步不一致")
        current=sub
    if current!=b:
        raise ValueError("目标在所选端点以外")
    return form


@lru_cache(maxsize=4096)
def _known(t:tuple)->tuple:
    """可先猜一个低段原像。只有和独立的共同坐标严格相同才采纳。"""
    if t in (B0, base.BT_OMEGA):
        return Y0 if t==B0 else base.Y_OMEGA
    from experimental import reverse_closed,reverse_open
    try:
        raw=(reverse_closed if t<base.BT_OMEGA else reverse_open).compile_bt(t,check=False)
        z=oy.norm.normalize(raw)
        if z<=Y0 and wy.standard(z) and base._y_key(base.plain_y.encode(z))==base._bt_key(t):
            return z
    except (ValueError,ArithmeticError,AssertionError,IndexError,KeyError,RecursionError):
        pass
    return base.from_BT(t,check=False)


@lru_cache(maxsize=4096)
def _label(t:tuple) -> tuple:
    """把弱分量的序型 β 编成秩为 ω^β 的单根薄词。"""
    if t==B0:return R
    return oy.power((1,2),_known(t))

def as_shadow(form:Form,*,verify=False) ->tuple:
    """只构造指数为真实目标秩的 Y 词。"""
    vals=[1]
    residual={-1:(1,)}
    names={-1:0}
    ordinary={}
    for i,e in enumerate(form):
        if isinstance(e,Block):
            word=_label(e.term)
            vals.extend(t+residual[e.parent][0]-1 for t in word[1:])
            continue
        parents=e.parents or (-1,)
        names[i]=len(vals)
        ordinary[len(vals)]=tuple(names[p] for p in parents)
        pieces=[residual[p][j] for j,p in enumerate(parents)]
        acc=[1]
        for v in reversed(pieces):
            acc.append(acc[-1]+v)
        residual[i]=tuple(reversed(acc))
        vals.append(acc[-1])
        if e.marked:
            vals.extend(t+acc[-1]-2 for t in R[2:])
    result=tuple(vals)
    if verify:
        rows=wy.rows(result,check=False)
        for i,ps in ordinary.items():
            if any(wy.degree(h) for h,p in rows[i]) or tuple(p for h,p in rows[i])!=ps:
                raise Inconsistent(f"外层第 {i} 列的实父行不对应")
    return result


@lru_cache(maxsize=2048)
def from_BT(b:tuple, *, check=True) ->tuple:
    if b<=B0:
        if check and not base.is_standard_bt(b):raise ValueError("需要标准 BT 输入")
        return _known(b)
    if b>BT_TOP:raise ValueError("超出分块端点")
    form=locate(b)
    y=oy.log_omega(as_shadow(form,verify=check))
    if check and not (Y0<y<=Y_TOP and wy.standard(y)):
        raise Inconsistent("分块结果超过区间")
    return y


def to_BT(y, *, check=True, fast=True) -> tuple:
    """将 y 取 ω 幂，从上端点按幂的大小选实际 BT 支。"""
    y=tuple(y)
    if y<=Y0:return base.to_BT(y,check=check)
    if y>Y_TOP or check and not wy.standard(y):
        raise ValueError("需要分块区间内的标准 ω-Y")
    if y==Y_TOP:return BT_TOP
    if fast:
        from experimental.ladder import predict
        try:
            proposed=predict(y,check=True)
            if B0<proposed<=BT_TOP and from_BT(proposed)==y:
                return proposed
        except (ValueError,ArithmeticError,AssertionError,IndexError,KeyError,RecursionError):
            pass
    goal=oy.exp_omega(y)
    def read(form):
        return oy.norm.normalize(as_shadow(form,verify=check))
    form=base._locate(TOP,goal,step,read)
    return as_bt(form)

"""weak magma ω-Y 的原生秩运算。除 exp_omega、log_omega，用原始词输入输出。

concat 为独立和，multiply 允许任意非空单根左因子，power 的底形如
(1,2,>2,...)。每个右参数先在各分量首根作一次分列。
"""

from __future__ import annotations

from functools import lru_cache
from itertools import chain

from . import normal_y as norm
from . import weak_y as wy

Word=tuple[int,...]
LAMBDA_0=wy.extend((),0,0)


def components(y:Word):
    """各个独立分量的数值不需要重基。"""
    if any(type(j) is not int or j<=0 for j in y) or (y and y[0]!=1):
        raise ValueError("需要合法的弱 ω-Y 词")
    cuts=[i for i,v in enumerate(y) if v==1]+[len(y)]
    for a,z in zip(cuts,cuts[1:]):
        yield y[a:z]


def concat(*pieces:Word) -> Word:
    return tuple(chain.from_iterable(pieces))


def is_thin(y:Word) -> bool:
    return all(len(c)==1 or c[1]==2 for c in components(y))


@lru_cache(maxsize=4096)
def _thin_component(c:Word) -> Word:
    if len(c)==1 or c[1]==2:
        return c
    A,P=wy.packed(c,False)
    last=norm._through(A,0,LAMBDA_0)
    if last<1:
        raise ArithmeticError("缺少应有的强子树")
    T=norm._split_block(A,P,0,LAMBDA_0,last)
    result=wy.decode(T)
    if not is_thin(result):
        raise ArithmeticError("分列以后仍有强首孩子")
    return result


def thin(y:Word) -> Word:
    """保持展开秩且使每个根的所有要求至多为最低一行。"""
    return concat(*(_thin_component(t) for t in components(tuple(y))))


def multiply(a:Word, y:Word) -> Word:
    """返回秩为 ρ(a)·ρ(y) 的原始词，左项须是单根。"""
    a=tuple(a)
    if not a or len(tuple(components(a)))!=1:
        raise ValueError("左因子应恰有一个底根")
    return concat(*(a+t[1:] for t in components(thin(y))))


def _base(a:Word):
    if len(a)<2 or a[:2]!=(1,2) or any(type(n) is not int or n<=2 for n in a[2:]):
        raise ValueError("底数需要有且只有一个 2，它紧跟在首根 1 后面")


def power(a:Word, y:Word) -> Word:
    """返回秩为 ρ(a)^ρ(y) 的原始词。每个旧分量根现在读作整个底的去根部分。"""
    a=tuple(a)
    _base(a)
    out=[1]
    for t in components(thin(y)):
        out.extend(a[1:])
        out.extend(x+1 for x in t[1:])
    return tuple(out)


@lru_cache(maxsize=2048)
def exp_omega(y:Word) -> Word:
    """以 ω 为底的序数幂，返回标准词。"""
    return norm.normalize(power((1,2),y))

@lru_cache(maxsize=2048)
def log_omega(v:Word) -> Word:
    """从秩为 ω^β 的单根薄词求 β 的标准代表。"""
    if not v or not is_thin(v) or 1 in v[1:]:
        raise ValueError("需要一个单根薄词")
    return norm.normalize(_log_digits(v))


def _log_digits(v:Word) -> Word:
    # 每个 2 开始一块；首个 3 以前取作底。
    cuts=[i for i,x in enumerate(v) if x==2]+[len(v)]
    out=[]
    for i,j in zip(cuts,cuts[1:]):
        u=v[i:j]
        h=u.index(3) if 3 in u else len(u)
        out.append(1)
        if h>1:out.extend(u[:h])
        out.extend(x-1 for x in u[h:])
    return tuple(out)


def epsilon(t:Word) -> Word:
    """返回下标为 ρ(t) 的 ε 数的标准代表。"""
    return norm.normalize((1,2,4)+tuple(x+3 for x in thin(t)))



def next_epsilon(a:Word) -> Word:
    """对 (1,2,≥4,...) 型的底数，算严格较大的第一枚 ε 数。"""
    a=tuple(a)
    _base(a)
    if 3 in a[2:]:
        raise ValueError("要求第一枚 2 以下没有强度仅为 1 的直接孩子")
    return norm.normalize(a+(4,))

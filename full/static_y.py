"""任意有序静态父表 → 同秩弱 ω-Y。每个幂指数用标准 ω-Y 词表示。

表由列组成。每列由若干 (零基父号, ω-Y 词) 组成。空词表示指数 0，
故宽度为 1。输入不是 BT 的外名语法。推导见 static_y.md。
"""

from __future__ import annotations

from functools import lru_cache

from experimental.reverse_closed import _public
from low import plain_y
from low import static_norm as st

from . import ordinal_y as oy
from . import weak_y as wy
from .normal_y import normalize

Word=tuple[int,...]


@lru_cache(maxsize=8192)
def payload(e:Word) -> Word:
    """e 非零。使 1+ρ(返回值)=ρ(e)。"""
    if not e:raise ValueError("单位行不需要附着")
    if all(x==1 for x in e):
        return e[1:]
    return oy.thin(e)


def materialize(g:tuple,*,check=True,raw=False) -> Word:
    """不用先算静态标准表，直接把行宽写成受保护的私有段。"""
    if check:
        if any(not wy.standard(e)for c in g for _,e in c):
            raise ValueError("幂指数应为标准 ω-Y 词")
        if not st.ordered(g):
            raise ValueError("静态表未通过三角式、逆序上界或父槽回读")
    table,graph,levels=_public(g)
    roots=plain_y.row_roots(graph)
    vals=[]
    result=[]
    def attached(owner,base,exp):
        offset=2*base-vals[owner][0]-1
        result.extend(x+offset for x in payload(exp))

    for j,(parents,side) in enumerate(graph):
        c=[1+int(side)]
        for k in reversed(range(len(parents))):
            c.append(c[-1]+vals[parents[k]][k])
        vals.append(c[::-1])
        result.append(c[-1])
        if not parents:continue
        exp=levels[len(parents)][-1]
        if side:
            attached(parents[0],c[-1],exp)
        elif exp:
            owner=roots[j][-1]
            start=st.child(table,j,owner)
            if j+1==len(graph) or not table[j+1][start]:
                v=2+sum(vals[owner])
                result.append(v)
                attached(owner,v,exp)
    out=tuple(result)
    if check and not oy.is_thin(out):
        raise ArithmeticError("逆编译未给出薄词")
    return out if raw else normalize(out)


def J(terms:tuple[Word,...],*,raw=False) -> Word:
    """J*(∑ω^e)，输入为弱降的指数词列。"""
    if not terms: return (1,1)
    return materialize(((),tuple((0,e)for e in terms)),raw=raw)


def principal(t:Word,*,raw=False) -> Word:
    """J*(ω^(1+ρ(t)))。"""
    code=(1,2,5)+tuple(7+x for x in oy.thin(t))
    return code if raw else normalize(code)


def fixed(t:Word)->bool:
    """判断 J*(ρ(t))=ω^ρ(t)=ρ(t)。"""
    y=normalize(t)
    return bool(y) and principal(y)==y


def next_fixed(t:Word,*,raw=False)->Word:
    """严格高于 ρ(t) 的第一个 J* 和 ω 次幂共同不动点。"""
    code=principal(t,raw=True)+(4,9,14,16)
    return code if raw else normalize(code)


def iterate(t:Word,m:int)->Word:
    if type(m) is not int or m<0:raise ValueError("次数须为自然数")
    y=normalize(t)
    for j in range(m):
        y=next_fixed(y)
    return y


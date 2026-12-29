"""只需在共同不动点上给出跨系统配对。见 reduction.md。"""

from __future__ import annotations

from functools import lru_cache
from typing import NamedTuple

from full import blocks
from full import ordinal_y as oy
from full import weak_y as wy
from full.embedding import bt_standard
from full.fan import Inconsistent

from . import fan_epsilon as ep
from . import fan_medium as high
from . import medium_degree_y as hy
from .graded_trees import Outside


class Form(NamedTuple):
    op: str
    args: tuple
    grade: tuple = ()


def _valid(bt, x):
    if not (bt_standard(x) if bt else wy.standard(x)):
        raise ValueError("输入必须在所选的标准域中")


@lru_cache(maxsize=32768)
def form(bt, t):
    """只解析一层，不用任何跨系统端点。bt 为真表示 BT 原生语法。"""
    parts = (blocks.split_bt if bt else blocks.split_y)(t, check=False)
    if len(parts) != 1:
        return Form("sum", parts)
    u = ep.log_bt(t, check=False) if bt else ep.log_y(t)
    if u < t:
        return Form("omega", (u,))
    if u != t:
        raise Inconsistent("对数超过原项")
    info = high.degree_bt(t) if bt else hy._degree(t)
    if info is None:
        return Form("point", ())
    g, v = info
    if v >= t or high.support(g) >= t:
        raise Inconsistent("等级或下标没有降低")
    return Form("collapse", (v,), g)


def _coefficients(g):
    if g[0]:
        for sub in g[1:]:
            yield from _coefficients(sub)
        return
    for h, w in g[1]:
        yield w
        yield from _coefficients(h)


def basis(bt, t, *, check=True):
    """返回分解树中实际用到的不同剩余点的有序元组。"""
    t = tuple(t)
    if check:
        _valid(bt, t)
    seen = set()
    atoms = set()

    def go(x):
        if x in seen:
            return
        seen.add(x)
        op, args, g = form(bt, x)
        if op == "point":
            atoms.add(x)
        for z in args:
            go(z)
        if g:
            for z in _coefficients(g):
                go(z)

    go(t)
    return tuple(sorted(atoms))


def _apply(bt, op, args, g):
    if op == "sum":
        return (blocks.pack_bt if bt else blocks.pack_y)(args)
    if op == "omega":
        return ep.exp_bt(args[0], check=False) if bt else oy.exp_omega(args[0])
    if op == "collapse":
        return (high.value_bt if bt else high.value_y)(g, args[0])
    raise ValueError("缺少的基点不能自行替换")


def substitute(bt, t, values):
    """给定基点表后，使用目标系统自己的运算直接合成。"""

    @lru_cache(maxsize=None)
    def go(x):
        op, args, g = form(bt, x)
        if op == "point":
            if x not in values:
                raise Outside("缺少剩余点的同秩项")
            return values[x]
        return _apply(
            not bt, op, tuple(go(a) for a in args), high.map_degree(g, go) if g else ()
        )

    return go(tuple(t))


def derive(bt, t, resolve=None, *, check=True):
    """resolve 只在剩余点调用。输出为 (目标, 有序的基点对数组)。"""
    t = tuple(t)
    anchors = basis(bt, t, check=check)
    if anchors and resolve is None:
        raise Outside("需要另外给出至少一个共同不动点的标定")
    pairs = tuple((x, resolve(x)) for x in anchors)
    previous = ()
    for x, z in pairs:
        if previous >= z:
            raise Inconsistent("输入的基点配对没有严格增加")
        if check:
            _valid(not bt, z)
        if form(not bt, z).op != "point":
            raise Inconsistent("所给结果不是对应的剩余点")
        previous = z
    target = substitute(bt, t, dict(pairs))
    if check:
        _valid(not bt, target)
        if basis(not bt, target, check=False) != tuple(b for a, b in pairs):
            raise Inconsistent("两侧递归分解出现不同的剩余点")
        if substitute(not bt, target, {b: a for a, b in pairs}) != t:
            raise Inconsistent("在两边重建的项没有恢复原语法")
    return target, pairs


def verify(bt, t, partner, resolve=None):
    """不用按支号求目标。同步比对正规形及其中的剩余点。"""
    t, partner = tuple(t), tuple(partner)
    _valid(bt, t)
    _valid(not bt, partner)

    @lru_cache(maxsize=None)
    def walk(x, y):
        a, p, g = form(bt, x)
        b, q, h = form(not bt, y)
        if a != b:
            return False
        if a == "point":
            return resolve is not None and resolve(x) == y
        if len(p) != len(q) or not all(walk(i, j) for i, j in zip(p, q)):
            return False
        if not g:
            return not h

        def equal(k, l):
            if k[0] != l[0]:
                return False
            if k[0]:
                return len(k)==len(l) and all(equal(x,y)for x,y in zip(k[1:],l[1:]))
            if len(k[1]) != len(l[1]):
                return False
            return all(walk(u, v) and equal(i, j) for (i, u), (j, v) in zip(k[1], l[1]))

        return equal(g, h)

    return walk(t, partner)

"""保留两枚低地址的分支算法。仅处理直接孩子不取最低行的自返头。

采用 template_self 的字母升层。在更低的区间可选择叠加 serial_letters。
这是试算器。调用 translate 进行字面双向检查。见 branching.md。
"""

from __future__ import annotations

from functools import lru_cache

from full import grades as gr
from full import template_self as ts
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import _root
from low.native_bt import _copy

from . import branching as tree

L = w.extend((), 0, 0)


def visible(a):
    """两枚背景位置和实根以后，不得只用最低行到达底父。"""
    return all(next((h for h in reversed(c) if h), ()) > L for c in a[3:])


def stripped(h, trace=None):
    a = w.encode((1, 2) + h, check=False)
    if not visible(a):
        raise ValueError("有只经最低行相连的底边")
    f = tree.expose(a, trace)

    # 计价时两层都在。其后把 4 所在位置改为空根。
    def move(j):
        if j < 2:
            raise ValueError("费用越过了实根")
        return j - 2

    g = ((),) + gr._move(f[3:], move)
    return tree.finish(tree.tree_settle(g, trace), trace)


@lru_cache(maxsize=4096)
def intervals(h):
    """给定公用实头前缀，返回下一位仍能保持这一条件的整数区间。"""
    y = (1, 2) + h
    if len(y) < 4:
        raise ValueError("需要实际首次数")
    a, profiles = w.packed(y + (1,), False)
    c = _root(a, 3)
    if c < 2:
        raise ValueError("返回越过实根")
    width = 3 - c
    for i in range(4, len(y)):
        j = c + 1 + (i - c - 1) % width
        z = w._copy(profiles, a, a[j], c, i - j)
        if a[i] == z:
            continue
        if a[i][::-1] > z[::-1]:
            raise ValueError("前缀不符合块内返回")
        c = _root(a, i)
        if c < 2:
            raise ValueError("返回越过实根")
        width = i - c
    j = c + 1 + (len(y) - c - 1) % width
    n = w._save(profiles, w._copy(profiles, a, a[j], c, len(y) - j))
    out = []
    for i in reversed(range(len(h))):
        if h[i] >= n:
            continue
        low = max(8, h[i] + profiles[i + 2].mass(L) + 1)
        if low <= n:
            out.append((low, n))
        n = h[i]
    return tuple(out[::-1])


def from_form(f, limit=None):
    if len(f) < 2 or f[0] or not f[1]:
        return None
    d, t = f[1][0][1]
    return tree.search(
        f,
        (4, 8 + d + int(bool(t))),
        intervals,
        stripped,
        tree.atom_count(f) + 2 if limit is None else limit,
    )


def resolve(bt, h, *, limit=None):
    if ts.leaves(bt, h):
        raise ValueError("实头有尚未处理的普通叶")
    if bt:
        t = ((),) + _copy(h[1:], 1, -1)
        v = from_form(gr.encode(t, check=False), limit)
        if v is None:
            raise ValueError("未找到这一 BT 实头的公用原像")
        return v
    f = stripped(h)
    t = gr.decode(f)
    return ts.unit(True) + _copy(t[1:], 0, 1)


def translator(bt, *, shared=False, limit=None):
    def move(side, h):
        if shared:
            from . import serial_letters

            if h <= serial_letters.border(side):
                return serial_letters.get(side).resolve(side, h)
        return resolve(side, h, limit=limit)

    return ts.Translator(bt, move, check=True)


def translate(t, bt=False, *, shared=False, limit=None):
    """shared=True 允许在低段使用另一套尚未完整证明的字母试算。"""
    t = tuple(t)
    if not (bt_standard if bt else w.standard)(t):
        raise ValueError("输入非标准")
    try:
        v = translator(bt, shared=shared, limit=limit).value(t)
        if not (w.standard if bt else bt_standard)(v):
            raise ValueError("输出未通过标准性")
        if translator(not bt, shared=shared, limit=limit).value(v) != t:
            raise ValueError("公用表往返检查失败")
        return v
    except (ts.Missing, IndexError, KeyError) as e:
        raise ValueError("当前没有对齐这个实头中的全部价格") from e

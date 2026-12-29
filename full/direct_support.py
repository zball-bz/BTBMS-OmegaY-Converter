"""双裸块的起点。只计算最大的归根材料，再用一份真实原生见证核准。

定义和等价证明见 template_support.md 和 ../low/stream_bt.md。
"""

from __future__ import annotations

from itertools import islice, zip_longest

from low.native_bt import _copy, _prefix, _word
from low.stream_bt import reachable_stream

from . import template_support as ts
from .embedding import LIMIT


def _tail(f, pos, t):
    """改根后的紧凑字。在第一次退出以前只读需要比较的部分。"""
    for k, q, p in _word(islice(f, pos, None)):
        if p < t:
            yield k, q, 0
            return
        yield k, q, p - t


def _bigger(f, pos, t, best):
    for a, b in zip_longest(_tail(f, pos, t), _word(islice(best, 1, None))):
        if a != b:
            return a is not None and (b is None or a > b)
    return False


def _make(f, pos, t):
    for n, (_, _, p) in enumerate(_word(islice(f, pos, None)), 1):
        if p < t:
            u = _prefix(islice(f, pos, None), n)
            return ts.ROOT + ts._replace_last(_copy(u, 0, -t), 0)
    return ts.ROOT + _copy(f[pos:], 0, -t)


def support(d):
    """求能把根块 d 安装为最后一块的最小原生前缀，若不存在就拒绝。"""
    v = ts.ROOT + d
    if not d or not all(d) or d[0][0][0] != 0 or any(c[0][0] == 0 for c in d[1:]):
        raise ts.InvalidBlock("模板必须恰有一棵根孩子树")
    if v >= LIMIT:
        raise ts.InvalidBlock("该根块已到达总上界")
    best = ts.ROOT
    # 每个严格宿主只使用到当前槽。将当前槽的末键作为顶键，所以 keys 中不含它。
    stack = []

    def visit(f):
        nonlocal best
        base = len(stack)
        for i, c in enumerate(f):
            t = len(stack)
            if not t:
                stack.append(((), ()))
                continue
            if not c or (base and c[0][0] < base - 1):
                raise ts.InvalidBlock("层内首父错误")
            w = ()
            keys = ts._keys(c, t)
            for j, ((p, h), a) in enumerate(zip(c, keys)):
                if not 0 <= p < t:
                    raise ts.InvalidBlock("父号没有指向当前可见栈的早列")
                if h:
                    stack.append((c[: j + 1], keys[:j]))
                    visit(h)
                    stack.pop()
                w = ts._append(w, a)
            if i + 1 < len(f):
                p = c[-1][0]
                while p:
                    col, visible = stack[p]
                    k = ts._cursor(visible, w)
                    if k == len(col):
                        break
                    p = col[k][0]
                if p == 0 and _bigger(f, i + 1, t, best):
                    best = _make(f, i + 1, t)
            stack.append((c, keys))
        del stack[base:]

    visit(v)
    if best >= LIMIT:
        raise ts.InvalidBlock("必要的内部材料已达到界外")
    a = ts.floor(best, d)
    witness = ts.place(a, d)
    if witness >= LIMIT or not reachable_stream(LIMIT, witness):
        raise ts.InvalidBlock("该根块在最小候选起点上不通过原生展开检验")
    return a

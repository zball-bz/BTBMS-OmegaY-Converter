"""根返回子序自身的序号，非全域的原生秩。见 root_tower.md §11。"""

from . import root_tower as t
from .high_roots import _need


def _add(items, k, n):
    if not n:
        return
    if items and items[-1][0] == k:
        items[-1] = (k, items[-1][1] + n)
    else:
        items.append((k, n))


def _up(alpha):
    if not alpha:
        return ((0, 1),)
    if alpha[0][0]:
        return alpha
    return ((0, alpha[0][1] + 1),)


def _down(alpha):
    if alpha[0][0]:
        return alpha
    if alpha[0][1] == 1:
        return ()
    return ((0, alpha[0][1] - 1),)


def _succ(alpha):
    out = list(alpha)
    _add(out, 0, 1)
    return tuple(out)


def ordinal(h):
    out = []
    for d in h[:-1]:
        _add(out, d - 1, 1)
    if h[-1]:
        _add(out, h[-1], 1)
    elif h[0] > 1:
        _add(out, 0, 1)
    return tuple(out)


def heights(alpha):
    out = []
    while alpha:
        j, n = alpha[0]
        if not j:
            return tuple(out) + (1,) * n + (0,)
        if len(alpha) == 1:
            return tuple(out) + (j + 1,) * (n - 1) + (j,)
        out.extend((j + 1,) * n)
        alpha = _down(alpha[1:])
    return tuple(out) + (0,)


def index(s):
    out = []
    for g, n in s.gates:
        _add(out, _up(ordinal(t._prior(g))), n)
    if s.end is None:
        _add(out, _up(ordinal(s.live)), 1)
    else:
        _add(out, (), s.end + int(bool(s.gates)))
    return tuple(out)


def recover(prefix, code):
    _need(
        isinstance(code, tuple)
        and all(
            isinstance(v, tuple)
            and type(n) is int
            and n > 0
            and all(
                type(d) is int and d >= 0 and type(k) is int and k > 0 for d, k in v
            )
            and all(a[0] > b[0] for a, b in zip(v, v[1:]))
            for v, n in code
        )
        and all(a[0] > b[0] for a, b in zip(code, code[1:])),
        "须用严格降幂和正整系数",
    )
    gates = []
    live = ()
    end = 0
    for i, (v, n) in enumerate(code):
        if not v:
            end = n - int(bool(gates))
            break
        alpha = _down(v)
        if i + 1 == len(code):
            live = heights(alpha)
            end = None
            n -= 1
        if n:
            gates.append((heights(_succ(alpha)), n))
    result = t.Tower(prefix, live, tuple(gates), end)
    _need(index(result) == code, "不在给定前段的序号范围内")
    return result

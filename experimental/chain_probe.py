"""连续 ΔI 列和指定旧名的直接候选。见 chain_probe.md。"""

from full import weak_y as wy
from low.native_bt import bt_step

from .reverse_all import decode, successor
from .reverse_open import _need


def _delta(x):
    return (((x, ()), (x, ())),)


def _one(x):
    return (((x, ()),),)


def chain(k):
    """k 枚连续 ΔI 付款列和它们的候选标准原像。"""
    _need(type(k) is int and k >= 1, "链长应为正整数")
    t = ((),) + tuple(((i - 1, _delta(i) + _one(i)),) for i in range(1, k + 1))
    if k == 1:
        return t, (1, 4)
    r = k - 2
    y = (
        (1, 4, 5, 2, 6, 9)
        + tuple(5 + (j + 2) * 2 ** (j + 1) for j in range(1, r + 1))
        + (6 + (3 * r + 7) * 2**r, 6)
    )
    return t, y


def _direct(W, p, h):
    """直接向 p 支付至 h 的主列。"""
    row = []
    a = ()
    while a < h:
        a = successor(W[p], p, a)
        _need(a <= h, "指定高标不是该父的可用位置")
        row.append((a, p))
    W.append(tuple(row))


def _close(W, p):
    """末主列收一个副列和一个两行混合孩子，第二行直接向 p 付款。"""
    i = len(W) - 1
    row = W[i]
    W.append(((row[0][0], i),) + row[1:])
    a = successor(W[-1], i + 1, ())
    b = successor(W[p], p, a)
    W.append(((a, i + 1), (b, p)))
    y = decode(W)
    _need(wy.rows(y) == tuple(W), "构造的行链未通过标准性和回读检验")
    return y


def _required(k, n):
    _need(type(k) is int and k >= 2 and type(n) is int and n >= 0, "要求 k≥2，n≥0")
    return chain(k)


def pure(k, n):
    """把第 k 列 ΔI 换成 n+1 笔同父 Δ。"""
    t, s = _required(k, n)
    W = list(wy.rows(wy.step(s, n + 1)))
    x = len(W) - 1
    W[-1] = W[-1][:-1]
    h = W[-1][-1][0]
    _need(wy.degree(h) == 1, "降后应位于一次高标")
    _direct(W, x, h)
    return bt_step(t, n), _close(W, x)


def named(k, n, q):
    """把第 k 列改为 n 笔同父 Δ 再接 K_q，q 零基。"""
    t, s = _required(k, n)
    _need(type(q) is int and 0 <= q < k, "末名须是较早的列")
    end = (((k, ()), (q, ())),)
    b = t[:-1] + (((k - 1, _delta(k)),) * n + ((k - 1, end),),)
    if q == 0:
        W = list(wy.rows(wy.step(s, n) if n else s[:-1]))
        p = wy.root(W[-1][-1][0])
        _direct(W, p, wy.extend((), p, 1))
        return b, _close(W, 3)
    W = list(wy.rows(wy.step(s, n + 1)))
    x = len(W) - 1
    h = W[-1][-2][0]
    p = x - k + q
    if q == k - 1:
        W[-1] = W[-1][:-1]
    else:
        a = wy.extend(h, p, 0)
        j = next((j for j, (v, _) in enumerate(W[-1]) if v == a), None)
        _need(j is not None, "目标复合行不在末列")
        W[-1] = W[-1][: j + 1]
        _direct(W, p, h)
    return b, _close(W, p)

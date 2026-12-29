"""在单行正规森林上逐点比较高标分支。运行说明见 single_source.md。"""

from __future__ import annotations

from functools import lru_cache
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step
from . import query_price as qp
from .single_source import ONE, Strip, _height
from .strong_anchors import Q, K, I, F, embedded


def edges(T):
    a = []

    def write(t, p):
        for i, h in enumerate(t):
            if i and t[i - 1] < h:
                raise ValueError("每一层的树必须弱降排列")
            a.append(p)
            write(h, len(a))

    write(T, 0)
    if not a:
        raise ValueError("需要非空森林")
    return tuple(a)


def _from_edges(pp):
    children = [[] for _ in range(len(pp) + 1)]
    for j, p in enumerate(pp, 1):
        if not (0 <= p < j):
            raise ValueError("单行森林父号超出范围")
        children[p].append(j)

    def build(i):
        return tuple(build(j) for j in children[i])

    tree = build(0)
    if edges(tree) != tuple(pp):
        raise ValueError("父串不是正规森林的先序")
    return tree


def to_BT(w):
    """限本族。若成功，与 from_BT 在语法上互逆；等秩性见文稿的条件。"""
    w = tuple(w)
    if w[:3] != (1, 3, 8) or len(w) < 4:
        raise ValueError("输入不属于本族")
    stack, pp = [0], []
    for j, v in enumerate(w[3:], 1):
        depth, residue = divmod(v - 8, 5)
        if residue or not 1 <= depth <= len(stack):
            raise ValueError("数字不对应此处的单行深度")
        pp.append(stack[depth - 1])
        stack[depth:] = [j]
    return image(_from_edges(pp))


def from_BT(b):
    """按第一父还原森林，并重新核对每个高槽。"""
    b = tuple(b)
    if b[:3] != Q or len(b) < 4 or any(not c for c in b[3:]):
        raise ValueError("输入不属于本族")
    tree = _from_edges(tuple(c[0][0] - 2 for c in b[3:]))
    if image(tree) != b:
        raise ValueError("BT 高度与本族的候选不相符")
    return word(tree)


def word(T):
    w = [1, 3, 8]
    for p in edges(T):
        w.append(w[2 + p] + 5)
    return tuple(w)


def tariff(T):
    return T + ONE if any(T) else T


def hot(p, q, x):
    return ((p, K(x, 0)), (q, K(x, 0)), (q, ()))


def image(T, complete=False):
    pp = edges(T)
    g = list(Q)
    for j, p in enumerate(pp, 1):
        x = len(g)
        if j < len(pp) or complete:
            g.append(hot(2 + p, 1, x))
        else:
            g.append(((2 + p, K(x, 0)), (1, _height(tariff(T) + ONE, x))))
    return tuple(g)


def prune(T):
    return T[:-1] if not T[-1] else T[:-1] + (prune(T[-1]),)


def template(T, n):
    if n < 1:
        raise ValueError("需要正支")
    pp = edges(T)
    m, w = len(pp), len(pp) + 1
    g = list(Q)
    for i in range(n + 1):
        q = 1 + i * w
        t = q + 1
        for j in range(1, m + int(i < n)):
            p = t + pp[j - 1]
            x = t + j
            assert x == len(g)
            if j < m and (i < n or j < m - 1):
                g.append(hot(p, q, x))
                continue
            H = _height(tariff(T), x)
            if i == n:
                tail = _height(tariff(prune(T)) + ONE, x)
                c = ((q, H),) * n if H >= tail else ()
                g.append(((p, K(x, 0)),) + c + ((q, tail),))
                continue
            c = ((p, K(x, 0)),) + ((q, H),) * (i + 1)
            if i + 1 == n and m == 1:
                g.append(c + ((0, I(x)),))
                break
            g.append(c + ((0, K(x, 0)), (0, ())))
            g.append(F(x + 1, x, 0))
    return tuple(g)


def check_source(T, n):
    pp = edges(T)
    m, w = len(pp), len(pp) + 1
    z = wy.step(word(T), n)
    y = Strip(z)
    assert wy.standard(z) and y.n == 1 + w * (n + 1)
    for i in range(n + 1):
        q = 1 + w * i
        t = q + 1
        keys = (0,) + tuple(1 + k * w for k in range(i + 1))
        assert y.upper[t] == q and y.keys[t] == keys and y.parents[t] == (q,) * len(keys)
        for j in range(1, m + int(i < n)):
            x = t + j
            assert y.keys[x] == keys
            assert y.parents[x] == (t + pp[j - 1],) + (q,) * (i + 1)
            assert y.upper[x] == (q if j < m else 0)
    assert y.raw() == template(T, n)


def check_family(T, nmax):
    u, b = word(T), image(T)
    assert wy.standard(u) and bt_standard(b) and bt_standard(image(T, True))
    assert from_BT(b) == u and to_BT(u) == b
    assert Strip(u).raw() == b and qp.normalize(b) == b
    d = len(edges(T)) + 1
    for n in range(1, nmax + 1):
        check_source(T, n)
        R = template(T, n)
        lo = bt_step(b, n)
        off = (n - 1) * d
        embedded(lo, R, [0] + list(range(1 + off, len(lo) + off)))
        K0 = lo[:-1] + (lo[-1] + ((1, ()),),)
        hi = bt_step(b, n + 1)
        assert hi[:-1] == K0[:-1] and hi[-1][:-1] == K0[-1][:-1]
        assert hi[-1][-1][0] == 1 and hi[-1][-1][1]
        support = bt_step(K0, n)
        embedded(R, support, tuple(range(len(R))))
        mid = qp.normalize(R, verify=True)
        assert lo <= mid < hi and bt_standard(mid)


@lru_cache(maxsize=None)
def forests(m):
    if not m:
        return ((),)
    return tuple(
        (sub,) + tail
        for i in range(m)
        for sub in forests(i)
        for tail in forests(m - i - 1)
        if not tail or sub >= tail[0]
    )


def main(width=7, branches=4):
    count = 0
    for m in range(1, width + 1):
        for T in forests(m):
            check_family(T, branches)
            count += 1
    print("已核对", count, "个非空正规森林，共", count * branches, "个正支。")


if __name__ == "__main__":
    import sys
    main(*(int(s) for s in sys.argv[1:]))

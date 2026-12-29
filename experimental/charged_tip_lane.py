"""最右正次数重复，只有实际最后一批位置使用减价。"""

from experimental import cnf_upper as cn
from experimental import m_open as op
from experimental import ridge
from full import weak_y as w


def fee(A, W, m, x, h, ticket):
    """返回用真实 Y 位置表示的 K 与 L。未命中时交原程序。m<0 表示有末次私表，只对真延长减价。"""
    if not h or (m < 0 and len(h) == 2):
        return
    p, e = h[0][1:]
    if e != W[-1]:
        return
    q = x if len(h) == 2 else h[1][1]
    i = ticket(q)
    if i == 0:
        return
    c = A[q]
    if w.peak(c) != w.extend((), p, e):
        return
    m = abs(m)
    s = w.bad_root(c)
    d = e - 1
    z = ((2 * d + 1, s),)
    if len(h) == 2:
        z += ((2 * d, 0),) * (m + 2)
    else:
        z += ridge.price(h, d, {(p, q): i}, m)[1:]
    return cn.word(W[:-1]) + z


def verify(A, X, W, m, ticket, mark):
    """X 为可见普通号（含主号，不含隐藏私段）。"""
    m = abs(m)
    e = W[-1]
    for q in X:
        j = ticket(q)
        if not j:
            continue
        assert 1 <= j <= m
        a = A[q]
        H = w.peak(a)
        p = w.root(H)
        s = w.bad_root(a)
        assert H == w.extend((), p, e) and p <= s < q
        assert mark(p) == W and not ticket(s)
        for u in X:
            if p <= u <= s and a[u] == H:
                assert not ticket(u)
                assert all(A[y][u] <= H for y in X if y > u), (A, W, p, u, s, q)
            if s < u < q and a[u] >= w.extend(H, u, 0):
                i = ticket(u)
                assert 1 <= i <= j and w.bad_root(A[u]) == s, (A, p, u, s, q, W, j, i)
                if a[u] >= w.extend(H, u, e - 1):
                    assert i < j
            if u > q:
                assert A[u][q] <= w.extend(H, q, e - 1), (A, W, p, q, u)


def compact(V, f):
    return tuple((k // 2, ()) if k % 2 == 0 else op.named(f[u], k // 2) for k, u in V)

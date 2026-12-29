"""核查连续 K 的早比较址、四点组试验和两种位置的恢复。"""

from __future__ import annotations

from collections import Counter

from full import weak_y as w

from . import multik as mk
from .ledge_v_port import _lower, _run
from .m_packets import zero


def cap(y, c, h, n, via=None):
    """本组只用有界次数，显式地址避免将很大的数字误作次数。"""
    if via is None:
        via = len(y) - 1
    a, _ = w._unpack(y, False)
    assert via == len(y) - 1 or a[-1][via]
    return _run(_lower(y, c, via, h), n)


def table(y):
    return w._unpack(y, False)[0]


def trial(d, m, i, variant=0, depth=7):
    assert 1 <= i < m
    y = w.step(mk.basic(d, m, tail=()), 2, check=False)
    width = 4 * (m - 1) + 1
    c = 2 + 2 * width
    start = y[: c + 4]
    z = w.step(start, depth, check=False)
    # 从最后源的第一枚用户取得一批末主点，留至少三份额外储备。
    assert w.bad_root(table(start)[-1]) == c + 1
    bank = [c + 1 + 2 * j for j in range(1, depth + 1)]
    z = z[: bank[-1] + 1]
    p = 2
    root = 1
    packs = [
        (p + 1 + 4 * j, p + 2 + 4 * j, p + 3 + 4 * j, p + 4 + 4 * j)
        for j in range(m - 1)
    ]

    def check():
        V = table(z)
        for q, g, u, t in packs:
            assert V[q][p] == mk.Q(p, d + 1)
            assert V[g][q] == mk.Q(p, d + 1)
            assert V[u][q] == mk.price(p, q, d, 1) and V[u][g] == zero
            assert V[t][p] == mk.Q(root)
            assert V[t][g] == V[t][u] == zero
            assert V[-1][q] == mk.price(p, q, d, 0)
            assert V[-1][g] == zero
            assert not V[-1][u] and not V[-1][t]
        return V

    def act(c, via, h):
        nonlocal p, packs, z, bank
        q, g, u, t = packs[0]
        delta = len(z) - 1 - c
        z = cap(z, c, h, 1, via)
        move = lambda j: j + delta if j >= c else j
        p = move(p)
        packs = [tuple(map(move, P)) for P in packs]
        bank = list(map(move, bank[:-1]))
        z = z[: bank[-1] + 1]
        return check()

    check()
    # 两个相邻的普通定义址，随后把它们插在原 p 的左边。
    old = p
    R = packs[0][0]
    act(R, packs[0][1], mk.Q(p, d + 1))
    W = packs[0][0]
    act(W, packs[0][1], mk.Q(p, d + 1))
    T = act(p, packs[0][0], mk.Q(p, d + 1))
    assert old < R < W < p
    assert T[p][R] >= mk.price(old, R, d, d) and T[p][W] >= mk.price(old, W, d, d)
    # 按 g 作最低行恢复，只取未开末位本身的像。
    q, g, u, t = packs[i - 1]
    delta = len(z) - 1 - g
    z = cap(z, g, zero, 1)[: t + delta + 1]
    g += delta
    u += delta
    t += delta
    first = t
    last = t + t - p
    z = cap(z, p, mk.Q(root), 2)[: last + 1]
    A = table(z)
    for j in (first, last):
        assert A[j][:p] == A[p]
        assert A[j][W] >= mk.price(old, W, d, d)
        assert A[j][R] >= mk.price(old, R, d, d)
        assert A[j][u] == A[j][g] == zero
        assert A[j][p] == zero
    if variant:
        z = cap(z, u, zero, 1)[: first + last - u + 1]
        u = last
    else:
        z = z[: first + 1]
    x = len(z) - 1
    z = cap(z, u, zero, 1)[: x + 1]
    z = cap(z, q, mk.price(p, q, d, 1), 5)[: q + 5 * (x - q) + 1]
    A = table(z)
    for j in range(1, 6):
        a = q + j * (x - q)
        assert A[a][p] == mk.Q(p, d + 1)
        assert A[a][q] >= mk.price(p, q, d, 0)
        assert A[a][g] >= zero
        if j >= 2:
            assert A[a][x] >= mk.price(p, x, d, 0)
            assert A[a][g + x - q] >= zero
        for q0, g0, _, _ in packs[: i - 1]:
            assert A[a][q0] >= mk.price(p, q0, d, 0)
            assert A[a][g0] >= zero
    return len(z)


def audit(mmax=4, D=3):
    c = Counter()
    for m in range(2, mmax + 1):
        for d in range(D + 1):
            for i in range(1, m):
                for kind in (0, 1):
                    c["width"] = max(c["width"], trial(d, m, i, kind))
                    c["trials"] += 1
    return c


if __name__ == "__main__":
    print(audit())

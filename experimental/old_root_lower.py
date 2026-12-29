"""旧名在次内层重复时的晚端预约及实际账单核对。"""

from collections import Counter
from random import Random

from experimental import m_open as op
from experimental import old_root_tree as tree
from experimental.m_packets import A, cap
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _prefix, _word, bt_step


def raw(d):
    a = tree.raw(d)[:6]
    return a + (a[-1] + 4,)


def standard(d):
    a = raw(d)
    b = a[3] - a[2]
    return (1, d + 3, b, b + 1) + a[1:]


def one(i, k=0):
    return w.extend((), i, k)


def ports(d, n, s):
    y = w.step(raw(d), n, check=False)
    p, q, g, x = 1, 2, 3, 4
    ts = tuple(range(5, len(y)))
    primary = []
    ordered = []

    def verify():
        a = w.encode(y, check=False)
        h = one(p, d + 1)
        assert a[q][p] >= h and a[g][q] >= h and a[g][p] >= h
        assert a[x][q] >= (A(p, q, d, 1) if d else h) and a[x][g]
        assert ts[-1] == len(y) - 1
        for j, t in enumerate(ts):
            assert a[t][p] >= one(p)
            assert all(a[t][i] for i in (q, g, x))
            assert all(a[t][i] >= one(p) for i in ts[:j])
            for r, B in primary:
                for b in B:
                    assert r < b < p and a[b][r] >= one(r, d + 1)
                    assert a[p][b] >= A(r, b, d, d) and a[t][b] >= A(r, b, d, d)
                    if d:
                        for c in ordered:
                            assert a[c][b] >= A(r, b, d, d)
                            assert a[t][c] >= w.extend(A(r, b, d, d), c, d - 1)
                            s["extension"] += 1
            for c in ordered:
                assert a[t][c] >= one(p)
        s["stations"] += 1
        s["reserve"] += len(ts)
        s["max"] = max(s["max"], len(y))
        return a

    def move(c, h, via=None):
        nonlocal y, p, q, g, x, ts, ordered
        old = verify()
        delta = len(y) - 1 - c

        def im(i):
            return i + delta if i >= c else i

        y = cap(y, c, h, 1, via)
        p, q, g, x = map(im, (p, q, g, x))
        ts = tuple(map(im, ts[:-1]))
        ordered = list(map(im, ordered))
        y = y[: ts[-1] + 1]
        new = verify()
        for i in range(max(j for j in range(len(old)) if im(j) < len(new)) + 1):
            assert all(
                new[im(i)][im(k)] == w.moved(t, c, delta) for k, t in enumerate(old[i])
            )
            s["image"] += i

    old = verify()
    assert len(ts) == n + 1
    for j, t in enumerate(ts):
        assert y[t] == y[5] + 2 * j + j * (j + 1) // 2
    # 后段按 Q(p) 决定 W，到新缝前仍有两枚旧门的最低行。
    a = w.encode(cap(y, ts[0], one(p), 1, ts[1])[: len(y)], check=False)
    assert a[-1][g] and a[-1][x] and a[:-1] == old[:-1]
    # 一次拒绝以后，首块可以早，已在使用的普通控制可以晚。
    ordered.extend(ts[2:4])
    ts = ts[4:]
    for size in (1, 2):
        B = []
        for _ in range(size):
            B.append(q)
            move(q, one(p, d + 1), g)
        oldp = p
        move(p, one(p, d + 1), q)
        primary.append((oldp, tuple(B)))
        verify()
    # 首根限 r<p 时，晚控制的付款价、激活价严格低于 Q(p)。
    b = verify()
    a = w.encode(cap(y, p, one(p), 1)[: len(y)], check=False)
    for r, B in primary:
        for l in B:
            assert a[-1][l] >= A(r, l, d, d)
            if d:
                assert all(
                    a[-1][c] >= w.extend(A(r, l, d, d), c, d - 1) for c in ordered
                )
    assert b[:-1] == a[:-1]
    s["cases"] += 1


def bound(x, p, d):
    return d, (((x, op.bare), (p, (d, (((x + 1, op.bare), (p, op.bare)),)))),)


def prices(f, d, s, base=0):
    for j, col in enumerate(f):
        x = base + j
        U = ()
        for p, h in col:
            U = op.add(U, op.key(x, h))
            assert U <= (op.key(x, bound(x, p, d)),)
            s["slots"] += 1
            if base:
                s["inner"] += 1
            if h[1]:
                prices(h[1], d, s, x + 1)


def test(dmax=3, reps=100):
    rng = Random(142409)
    s = Counter()
    for d in range(dmax + 1):
        assert normalize(raw(d)) == standard(d) and w.standard(standard(d))
        b = gr.decode(tree.target(d))
        assert bt_standard(b)
        for N in (12, 15):
            ports(d, N, s)
        for _ in range(reps):
            a = b
            for _ in range(32):
                if not a:
                    break
                prices(gr.encode(a, check=False), d, s)
                a = bt_step(a, rng.choice((0, 1, 1, 2)))
                if len(tuple(_word(a))) > 220:
                    a = _prefix(a, rng.randint(20, 140))
    print(dict(s))


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))

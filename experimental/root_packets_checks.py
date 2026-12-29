"""物理后体的两层定位及所有非固定付款的严格界。"""

from __future__ import annotations

from collections import Counter
from random import Random

from experimental.fork_rows_cover import o
from experimental.root_packets import Packet, fee, gr
from low.native_bt import _prefix, _word, bt_step


def bound(x, T, q, b):
    d = q.d

    def col(i, open):
        return ((x, fee(d, x + i + 1, x if open else None)),)

    k = 0
    while k < len(T) and T[k] == col(k, True):
        k += 1
    assert k <= q.m
    if k < q.m:
        eta = 0
        if len(T) > k:
            assert T[k][0][0] == x and T[k] < col(k, True)
            deg, H = T[k][0][1]
            if deg == d and H and len(H[0]) > 1:
                a = H[0][1][0]
                assert a < x
                eta = a + 1
        return k, k, eta
    assert q.leaves
    i = k
    while i < len(T) and T[i] == col(i, False):
        i += 1
    assert i < q.m + q.leaves
    cnt = 0
    if len(T) > i:
        assert T[i][0][0] == x and T[i] < col(i, False), (x, T, q, b)
        for p, h in T[i]:
            if p != x or h != (d, ()):
                break
            cnt += 1
    if i == q.m + q.leaves - 1:
        assert cnt <= b + 1
    return k, i, max(cnt, 2)


def phys(f, q, b, st, path=(), prev=()):
    d = q.d
    start = len(prev)
    stack = list(prev)
    for i, c in enumerate(f):
        x = start + i
        t = next(
            (k for k in range(i + 1, len(f)) if not f[k] or f[k][0][0] < x), len(f)
        )
        T = f[i + 1 : t]
        stack.append(bound(x, T, q, b))
        st["positions"] += 1
        W = ()
        for p, h in c:
            W = o.add(W, gr.key(h, x))
            st["slots"] += 1
            assert W <= (o.named(p, d),)
            k, n, e = stack[p]
            loc = x if p >= start else path[p]
            if p < loc <= p + n:
                st["fixed"] += 1
            elif k < q.m:
                assert W < (o.named(e, d),), (x, p, k, n, e, W, loc)
                st["parent"] += 1
                st["named"] += bool(e)
            else:
                assert W < ((d, ()),) * (e + 1)
                st["ordinary"] += 1
            if h[1]:
                phys(h[1], q, b, st, path[:start] + (x,) * (i + 1), stack)


def run(d, N, seed=1681):
    st = Counter()
    rng = Random(seed)
    for _ in range(N):
        q = Packet(d, rng.randint(1, 5), rng.randrange(4))
        b = rng.randint(1, 4)
        a = bt_step(q.bt(), b)
        for _ in range(50):
            if not a:
                break
            f = gr.encode(a, check=False)
            try:
                phys(f, q, b, st)
            except Exception:
                print("FAIL", q, b, o.disp(f)[:880])
                raise
            st["tables"] += 1
            a = bt_step(a, rng.choice((0, 0, 1, 1, 2, 2, 3)))
            size = len(tuple(_word(a)))
            if size > 600:
                break
            if size > 90 or size > 3 and rng.random() < 0.04:
                a = _prefix(a, rng.randint(1, min(153, size - 1)))
    print(d, st)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))

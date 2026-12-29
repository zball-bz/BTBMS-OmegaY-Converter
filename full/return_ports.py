"""多次换父中，逐个检查保留到哪一个地址及怎样在新位置以前开普通块。"""

from __future__ import annotations

from collections import Counter
from random import Random

from experimental.middle_relay import one
from full import raw_steps as raw
from full import weak_y as w

from .return_cover import example


def ports(v, n=None):
    p0 = v.p
    s = v.stop
    d = v.d
    width = v.span + v.width
    if n is None:
        n = max(5, d + 3)
    assert n >= max(4, d + 2)
    a = raw.step(v.table(), n + 2)
    z = p0 + s + width
    q = z + v.copies - s
    p = p0 if s else z
    H = one(p, d + 1)

    def E(t):
        return one(t, d) if t == p else w.extend(H, t, d)

    seq = tuple((u, k) for u, block in v.groups for k in block)
    charges = (E(q),) + tuple(w.extend(H, q + i, k) for i, (_, k) in enumerate(seq, 1))
    R = tuple(z + t * width for t in range(1, n + 2))
    a = a[: R[-1] + 1]
    pre = tuple(one(i, e) for i, e in enumerate(v.head))
    for x in R:
        assert a[x][:p0] == pre
        for t in range(p0, p0 + s):
            assert a[x][t] == H
        for t in range(z, q + 1):
            assert a[x][t] == E(t)
        for i, J in enumerate(charges[1:]):
            assert a[x][q + 1 + i] == J
    st = Counter()
    for t in range(z, q + 1):
        h = t - z + s
        j = sum(u >= h for u, _ in seq)
        g = q + j
        assert j >= 1 and a[g][t] == H
        Q = charges[: j + 1]
        b, rights, f = raw.insert(a, R, g, Q[-1])
        c, vr, m = raw.insert(b, rights, t, H, f(g))
        look = raw.Lookup(c)
        base = raw.Lookup(a)
        st["tables"] += 1
        if j < v.width:
            st["early"] += 1
        for X in (m(t),) + vr:
            assert c[X][:p0] == pre
            for i in range(p0, p0 + s):
                assert c[X][i] >= H
            for i in range(z, q + 1):
                assert c[X][i] >= E(i)
            for i in R[:-2]:
                for L in Q[:-1]:
                    assert c[X][i] >= L and look.available(i, L)
                    st["static"] += 1
            for i, J in enumerate(Q[1:-1]):
                assert c[X][q + 1 + i] == J
            assert c[X][g] and c[X][g] < Q[-1]
            st["seams"] += 1
        for address in Q:
            degree = w.degree(address)
            for k in range(degree):
                x = R[k]
                address = w.extend(address, x, degree - 1 - k)
                assert base.available(x, address) and a[-1][x] >= address
                for Y in (m(t),) + vr:
                    assert c[Y][x] >= address and look.available(x, address)
                    st["dynamic"] += 1
        if s or t > z:
            e, _, lift = raw.insert(c, vr, m(t), H, m(f(g)))
            x = m(t)
            assert e[lift(x)][x] == E(x)
            assert e[-1][x] >= E(x)
        else:
            y = m(z)
            Q0 = m(q)
            h = one(y, d + 1)
            # 最早一组才一定在最高位有满边，末组可以在此处只付 E。
            e, L, lift = raw.insert(c, vr, Q0, h, m(f(q + 1)))
            e, L, zap = raw.insert(e, L, y, h, lift(Q0))
            assert Q0 < zap(y)
            assert e[zap(y)][Q0] == w.extend(h, Q0, d)
            assert e[-1][Q0] >= w.extend(h, Q0, d)
            st["base"] += 1
        st["front"] += 1
    return st


def trial(N=90, seed=731, D=3, width=2, nn=3):
    rng = Random(seed)
    st = Counter()
    for _ in range(N):
        v = example(rng, D, width, nn)
        try:
            st.update(ports(v))
        except Exception:
            print("FAIL", v, flush=True)
            raise
    return st


if __name__ == "__main__":
    import sys

    print(trial(*map(int, sys.argv[1:])))

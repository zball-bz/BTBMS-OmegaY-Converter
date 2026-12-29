"""对每一枚常驻点支付一次，原位保留早证据并重开该点的私段。"""

from collections import Counter
from random import Random

from experimental import same_chain_tables as st
from experimental.m_packets import cap
from experimental.same_chain_tables_checks import samples
from full import weak_y as w


def check(v, s):
    y = w.step(v.raw(), 4, check=False)
    raw = v.raw()
    A = w.encode(raw, check=False)
    Q = w.extend((), 5, 0)
    base = w.extend((), 1, v.first)
    line = [j for j, h in enumerate(A[-1]) if h == Q]
    width = len(raw) - 1 - line[-1]
    active = line[-1] + 4 * width
    y0 = y[: active + 1]
    a = w.encode(y0, check=False)
    for j, b in enumerate(line[:-1]):
        assert a[-1][b] == Q
        end = line[j + 1]
        new = cap(y0, b, Q, 1)
        T = w.encode(new[: active + end - b], check=False)
        assert T[:active] == a[:active]
        assert T[active][:b] == a[b]
        for r in line[:j]:
            assert T[active][r] == Q
        for i, h in enumerate(a[-1]):
            if h >= base:
                assert T[active][i] >= base
                s["stay"] += 1
        cols = list(T[: active + 1])
        st.dt.emit(cols, active, (0,) if j else (), v.blocks[j])
        assert tuple(cols) == T
        s["release"] += 1
    start = line[-1]
    for j in range(5):
        p = start + j * width
        Y = list(w.encode(y[: p + 1], check=False))
        assert Y[-1][1] == base and all(Y[-1][i] == Q for i in line[:-1])
        st.dt.emit(Y, p, (0,), v.tail)
        assert w.decode(tuple(Y), check=True) == y[: p + width]
        s["late"] += 1


def test(count=44, dmax=2, seed=339451):
    rng = Random(seed)
    r = Counter()
    for d in range(dmax + 1):
        for a in range(d + 1):
            for F in samples(rng, count, d, a):
                try:
                    x = st.Tables(d, a, F[:-1], F[-1])
                except ValueError:
                    continue
                r["terms"] += 1
                check(x, r)
    print(dict(r), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))

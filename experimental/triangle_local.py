"""正三角非末列的局部付款序和沿真支的内段平移。"""

from collections import Counter
from random import Random

from .positive_checks import entries, sample
from .positive_triangle import Triangle, gr, raw, w


def shifted(W, s, d):
    return tuple((t, p + (d if p >= s else 0)) for t, p in W)


def check_order(q, y, st):
    pr = []
    for i, h in enumerate(q.rates):
        prof = w._profile(pr, q.a[i], y[i])
        pr.append(prof)
        a = sorted(
            {u for u in prof.available if w.root(u) < i}
            | {u for u, m in prof.through(h)}
        )
        # h_i 以下可发出的新对与全部实地址同时检查
        before = ()
        for u in a:
            W = q.price(u)
            assert W > before, (i, u, W, before)
            assert tuple(sorted(W, reverse=True)) == W
            before = W
            st["letters"] += 1


def verify(q, n, st):
    if q.tip or (q.s == q.m and w.root(q.rates[-1]) == q.m):
        st["excluded"] += 1
        return
    t = Triangle(raw.step(q.a, n))
    s = q.s
    d = q.m + 1 - s
    for x in range(s, s + (n - 2) * d):
        z = x + d
        assert t.rates[z] == w.moved(t.rates[x], s, d)
        assert t.fees[z] == shifted(t.fees[x], s, d)
        if x in t.lead:
            J, Q, h = t.lead[x]
            assert t.lead[z] == (w.moved(J, s, d), shifted(Q, s, d), h)
            st["heads"] += 1
        if x == s:
            continue
        assert t.peak[z] == w.moved(t.peak[x], s, d)
        if w.degree(t.peak[x]):
            assert t.threshold[z] == w.moved(t.threshold[x], s, d)
        assert t.ceilings[z] == shifted(t.ceilings[x], s, d)
        assert gr._move((t.slot(x),), lambda a: a + d if a >= s else a)[0] == t.slot(z)
        st["columns"] += 1
    st["branches"] += 1


def audit(words, n=4):
    st = Counter()
    for y in words:
        try:
            q = Triangle.from_y(y, check=False)
            check_order(q, y, st)
            verify(q, n, st)
        except Exception:
            print("FAIL", y, st, flush=True)
            raise
        st["count"] += 1
    return dict(st)


def enum(a=3, length=5, limit=0, n=4):
    return audit(entries((1, a), length, limit), n)


def stress(a=6, length=12, count=500, seed=672, n=4):
    r = Random(seed)
    ys = dict.fromkeys(
        y
        for _ in range(count)
        for y in sample(r, r.randint(3, a), length, r.randrange(4))
    )
    return audit(ys, n)


if __name__ == "__main__":
    import sys

    mode, *args = sys.argv[1:]
    print({"enum": enum, "stress": stress}[mode](*map(int, args)))

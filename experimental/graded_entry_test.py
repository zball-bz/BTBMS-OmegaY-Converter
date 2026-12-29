"""受一次最大返回或投影触及的旧末高，全部真正续问在改动位置以前。"""

from collections import Counter
from full import weak_y as w
from . import graded_letters as g
from .graded_first_chain import candidate, cases, Scope
from .graded_first_local import active, audit, good, clip, sign, stop, width, divide
from .graded_origin import Trace
from .graded_old_limit import last_period


def sources(t, q, z, c):
    a = t.A
    H = a.orig[q]
    i = q
    while i in a.mark:
        assert i < z and a.orig[i] >= H and a.mark[i] < q
        on = a.link.get(i)
        if not on:
            break
        f, full, p, _ = on
        assert f == i + 1 and full
        _, m = a.rr[f][p]
        if m == i:
            if f not in a.owner or f in a.plus:
                break
            price = g.price(t.a.y, a, f, tuple(range(2, f)))
            if sign(price, q) >= 0:
                c["capped"] += 1
                break
            assert f < z and a.stop[f] <= z
            if f not in a.link:
                break
            v, r1, s1, _ = a.link[f]
            assert not r1 and s1 and a.rr[v][s1][1] < q
            c["private"] += 1
        else:
            v = f
            c["direct"] += 1
        yield v
        i = v


def check(t, q, z, c, rise):
    A = t.A
    b = A[z][q]
    f = q + 1
    assert b >= g.P and A[z + 1][z] >= g.P and A[z][:q] == A[q]
    assert max(A[z][q:]) < A.orig[q]
    S = stop(t, q)
    assert S is None or g.fee_less(width(divide(t.T[z], q)[0]), S)
    inside = f < z and bool(A[z][f])
    route = tuple(sources(t, q, z, c))
    if route:
        c["continued"] += 1
        c["maxlen"] = max(c["maxlen"], len(route))
        assert all(r < z for r in route)
        if inside:
            c["inside"] += 1
            assert A[route[0]][q] > b
        assert all(A[r][q] == A[route[0]][q] for r in route)
    if rise:
        y = t.a.y[:z] + (t.a.y[z] + 1,)
        assert good(y, q)
    else:
        u = last_period(t, q, z)
        y = t.a.y[: u + 1]
        if u == z:
            y += (y[z] + t.a.pr[z].mass(g.L) + 1,)
    n = Trace(y[2:])
    assert t.T[q] == n.T[q]
    for i in route:
        if i not in t.A.mark:
            continue
        r = clip(g.amount(t.a.y, t.A, i, tuple(range(2, i))), q)
        s = clip(g.amount(y, n.A, i, tuple(range(2, i))), q)
        assert r == s
    c["target"] += 1


def inner(args, via_high):
    """让 z 位于首树内。via_high 只用在 t=c−1，还要有 C>b。"""
    d, e, k, n, c, t, r, late = args
    y, q, z = candidate(d, e, k, 1, c, t, r, late)
    A, P = w._unpack(y[:z] + (1,), False)
    A = list(A[:-1])
    K = w.extend((), 4, c)
    b = w.extend(K, q, t) if t >= 0 else K
    if via_high:
        assert t == c - 1
        C = w.extend(K, z - 1, 0)
        tail = tuple(min(P[j].floor(C), A[-1][j]) for j in range(q + 1, z - 1)) + (C,)
    else:
        tail = tuple(g.L if x else () for x in A[-1][q + 1 :]) + (g.L,)

    def add(col):
        m = w._save(P, col, True)
        A.append(col)
        P.append(w._profile(P, col, m))

    add(A[q] + (b,) + tail)
    step = z - q
    for p in range(q + 1, q + 1 + n * step):
        add(w._copy(P, A, A[p], q, step))
    y = w.decode(tuple(A), check=False)
    return y[:-1] + (y[-1] + 1,), q + (n - 1) * step, q + n * step


def trial(a, c, tag):
    y, q, z = a
    x = len(y) - 1
    ok = y[:-1] + (y[-1] - 1,)
    assert good(ok, 2)
    assert min(v for v in active(y, x)[1] if v[2] < y[-1])[3:] == (q, z)
    t = Trace(y[2:])
    if tag == 2:
        assert max(t.A[z][q:]) > t.A[z][q]
    b = g.yread(y[2:])
    Scope().apply(b)
    assert g.ywrite(b) == y[2:]
    audit(y[2:], q, z, x, Counter())
    check(t, q, z, c, True)
    check(Trace(ok[2:]), q, z, c, False)
    c["pairs"] += 1
    c["above"] += int(tag == 2)


def tests(d=4, k=3, n=2):
    c = Counter()
    for item in cases(d, k, n):
        for tag in range(3 if item[5] >= 0 else 2):
            try:
                a = candidate(*item) if not tag else inner(item, tag == 2)
                trial(a, c, tag)
            except Exception:
                print("failed", item, tag, flush=True)
                raise
    return c


if __name__ == "__main__":
    import sys

    print(tests(*map(int, sys.argv[1:])))

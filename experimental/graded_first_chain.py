"""一段有多个虚拟结余的首败试件。全部比较留在 Y 自身，不取 BT 像。"""

from collections import Counter
from full import weak_y as w
from . import graded_letters as g
from .graded_first_local import active, audit, good, Scope
from .graded_origin import Trace


def candidate(d, e, k, n, c, t, r=-1, late=False):
    """d≥2，0< c<d，-1≤t<c。r=-1 指直接转交，r≥0 是给真私段用的副列数。"""
    if not (d >= 2 and 0 < c < d and -1 <= t < c and k >= 1 and n >= 1 and r >= -1):
        raise ValueError("不合法的次数、间隙或长度")
    if r < 0 and not 0 <= e < d or r >= 0 and not 0 < e < d:
        raise ValueError("不合法的末次")
    if late and not (r > 0 and e + 1 < d):
        raise ValueError("带早根名要另留前一档")
    y = (1, 2, 4, 9 + d, 8, 16 + d)
    q = 5
    H = w.extend((), 4, d)
    L = w.extend((), 4, c)
    A, P = w._unpack(y + (1,), False)
    A = list(A[:-1])
    assert A[-1][-1] == H

    def add(col):
        nonlocal y
        m = w._save(P, col, True)
        y += (m,)
        P.append(w._profile(P, col, m))
        A.append(col)

    def private(i, h, tail):
        # 只取到当前高父的这条行，不让更早的 H 在此刻同时出账。
        add(tuple(min(x, P[u].floor(h)) for u, x in enumerate(A[i])) + (h,) + tail)

    for j in range(k):
        i = len(A) - 1
        if r < 0:
            add(A[-1] + (w.extend(H, i, e),))
            continue
        private(i, w.extend(H, i, e + (late and not j)), ())
        for _ in range(r):
            private(i, w.extend(H, i, 1), (g.L,) + ((),) * (len(A) - i - 2))
            if late and j:
                below = tuple(g.L if x else () for x in A[-1][q + 1 :]) + (g.L,)
                private(q, g.B, below)
        add(A[i] + (w.extend(H, i, 0), g.L) + ((),) * (len(A) - i - 2))
    slot = w.extend(L, q, t) if t >= 0 else L
    add(A[q] + (slot,) + ((),) * (len(A) - q - 1))
    width = len(A) - 1 - q
    for p in range(q + 1, q + 1 + n * width):
        add(w._copy(P, A, A[p], q, width))
    return y[:-1] + (y[-1] + 1,), q + (n - 1) * width, q + n * width


def check(args):
    y, q, z = candidate(*args)
    X = len(y) - 1
    h = y[2:]
    A, p = active(y, X)
    assert good(y[:-1], 2)
    bad = sorted(v for v in p if v[2] < y[-1])
    assert bad[0][3:] == (q, z)
    assert z - q == X - z
    assert sum(v[0] == z - q for v in bad) >= args[3]
    body = g.yread(h)
    Scope().apply(body)
    assert g.ywrite(body) == h
    t = Trace(h)
    R = g.amount(y, t.A, q, tuple(range(2, q)))
    c = Counter()
    c["several"] = int(args[3] > 1)
    c["debt"] = len(R)
    c["length"] = len(h)
    c["shared"] = int(len(bad) > 1)
    audit(h, q, z, X, c)
    assert c["projection"] == args[2] + 1
    return c


def cases(d, k, n):
    for h in range(2, d + 1):
        for j in range(1, k + 1):
            for m in range(1, n + 1):
                for t in (-1, h - 2):
                    for r in (-1, 0, 1):
                        yield (h, h - 1, j, m, h - 1, t, r, False)
                    if h > 2:
                        yield (h, h - 2, j, m, h - 1, t, 1, True)


def tests(d=4, k=4, n=3):
    c = Counter()
    for item in cases(d, k, n):
        try:
            r = check(item)
        except Exception:
            print("failed", item, flush=True)
            raise
        for key in ("debt", "length"):
            c[key] = max(c[key], r.pop(key))
        c.update(r)
    return c


if __name__ == "__main__":
    import sys

    print(tests(*map(int, sys.argv[1:])))

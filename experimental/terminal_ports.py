"""最后一列任意退出时，严格较低的旧见证和同一次打开的全部实号。"""

from __future__ import annotations

from collections import Counter

from full import raw_steps as rs
from full import weak_y as w

from .terminal_path import Ribbon, price
from .terminal_path_checks import gates


def moveall(seq, h, d):
    return tuple(w.moved(a, h, d) for a in seq)


def guard(base, goal, key, st):
    for i, h in enumerate(base):
        assert h <= goal[i], (key, i, h, goal[i])
        st["held"] += 1
    st[key] += 1


def release(u, n, t, stock, st):
    s = u.root
    m = u.m
    run = rs.step(u.table(), n + 2)
    span = m + 1 - s
    mu = u.old.s + u.last[-1:]
    r = Ribbon(mu)
    q = r.q
    ell = mu[:s] + (u.pred,) + u.last[s + 1 :]
    F = r.fees
    R = F[:s] + tuple(price(r, h) for h in ell[s:])
    assert R[m] == F[m] and R[s] < F[s] and max(R[s:]) < F[s]
    assert all(R[j] <= F[j] for j in range(m))
    for i in range(s, m + 1):
        for k in range(n):
            row = i + k * span
            fee = w.moved(ell[i], s, k * span)
            assert all(a[row] == fee for a in run[s + (k + 1) * span :]), (i, k, ell)
            st["charge"] += 1
    end = m + 1 + n * span
    base = stock * (end + 1)
    a = (
        rs.cap(run[: end + 2], 0, mu[0], stock + 1, via=1)[: base + end + 1]
        if stock
        else run[: end + 1]
    )
    assert len(a) == base + end + 1
    floor = rs.Lookup(a)
    mu = moveall(mu, 0, base)
    ell = moveall(ell, 0, base)
    low = w.extend((), (stock - 1) * (end + 1), 0) if stock else ()
    for i in range(m + 1):
        assert a[-1][base + i] == ell[i]
    for hh in range(s, m + 1):
        h = base + hh
        amount = ell[hh]
        assert amount > low
        early = tuple(min(floor.floor(j, amount, True), g) for j, g in enumerate(a[-1]))
        delta = len(a) - 1 - h
        if hh < m:
            b = rs.cap(a, h, amount, 1)
            guard(early, b[h + delta], "move", st)
            mu1 = moveall(mu, h, delta)
            mm = base + m + delta
            qq = base + q + (delta if hh <= q else 0)
            assert b[-1][mm] == mu1[m]
            guard(early, b[mm], "moved_m", st)
        else:
            b, mu1, mm, qq = a, mu, base + m, base + q
            delta = 0

        def shifted(i, delta=delta, hh=hh):
            return base + i + (delta if hh <= i else 0)

        L = len(b) - 1
        f = rs.cap(b, mm, mu1[-1], 1)[: L + 1]
        assert f[L][:mm] == b[mm] and f[L][mm] >= low
        assert w.bad_root(f[L]) == qq, (q, qq, f[L])
        guard(early, f[L], "seam", st)
        for i in range(m):
            assert f[L][shifted(i)] == mu1[i], (
                i,
                mm,
                shifted(i),
                mu1[i],
                f[L][shifted(i)],
            )
        span1 = L - qq
        g = rs.step(f, t)[: qq + t * span1 + 1]
        guard(early, g[-1], "open", st)
        main = rs.Lookup(f).floor(qq, mu1[q], True)
        for j in range(t):
            top = qq + j * span1
            assert g[-1][top] == w.moved(main, qq, j * span1)
            for i in range(m):
                x = shifted(i) + (j * span1 if i >= q else 0)
                amt = w.moved(mu1[i], qq, j * span1)
                if i != q:
                    assert g[-1][x] == amt, (i, x, top, amt, g[-1][x])
                for k in range(i + 1, m + 1):
                    z = shifted(k) + (j * span1 if k >= q else 0)
                    assert g[z][x] == amt, (i, k, x, z, amt, g[z][x])
                    st["groups"] += 1
            assert g[-1][mm + j * span1] >= low
        st["start"] += 1
    st["terms"] += 1


def run(D=1, N=3, n=2, t=2, stock=2):
    st = Counter()
    for u in gates(D, N):
        if u.settings()[1] != "exit" or not u.old.levels[0]:
            continue
        try:
            release(u, n, t, stock, st)
        except Exception:
            print("FAIL", u.y(), u.label(), u.root, st, flush=True)
            raise
    return dict(st)


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

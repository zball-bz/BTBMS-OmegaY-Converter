"""逐层同时包含提前换父、旧位付款和延迟补根的回归族。"""

from __future__ import annotations

from collections import Counter

from full import double_code as dc
from full import template_self as sf
from full import weak_y as w

from . import graded_letters as g
from . import graded_record_write as order
from . import graded_seam_audit as numeric


def columns(depth, d=3, e=2, jump=1, price=1):
    if not (depth >= 1 and d > e > jump >= 1 and 1 <= price <= e + 1):
        raise ValueError("次数或层数越界")
    a = g.WriteTable(((), (g.L,), (g.L, g.B)))

    def put(*records):
        c = [()] * len(a)
        for q, h in records:
            g.grant(a, c, q, h)
        a.append(tuple(c))

    for i in range(depth):
        p = len(a) - 1
        n = p + 1
        H = w.extend((), p, d)
        V = w.extend((), p, e + 1)
        U = w.extend((), p, e)
        low = w.extend(V, n, 0)
        put((p, H))
        put((n, V))
        put((n + 1, U))
        put((n + 2, g.L), (n + 1, w.extend(U, n + 1, jump)), (n, low))
        put((n, g.high_event(low, price)))
        if i + 1 < depth:
            put((n + 4, g.L), (n, g.high_event(low, 1)))
            put((n + 5, g.L), (p, w.extend((), p, 0)))
    return tuple(a)


def source(depth, d=3, e=2, jump=1, price=1):
    return w.decode(columns(depth, d, e, jump, price))[2:]


def transition(h, st):
    Z = g.yread(h)
    y, frame = numeric.frames(Z)
    assert y == (1, 2) + h
    assert order.record_write(Z) == tuple(
        order.ry.records(c) for c in w.encode(y, check=False)
    )
    a = g.prepare(y)
    f = Counter()
    numeric.place(frame, (0, 1), f)
    numeric.check(frame, y, a, f)
    for v, z in f.items():
        if v == "depth":
            st[v] = max(st[v], z)
        else:
            st[v] += z
    observed = {}

    def locate(t):
        for j in range(t.start, len(t.a)):
            observed[t.loc[j]] = t, j
        for child in t.children.values():
            locate(child)

    locate(frame)
    for i, (u, offset) in a.transfer.items():
        z, j = observed[i]
        assert j not in z.a.signal
        t, k = observed[u]
        if k not in t.a.signal:
            continue
        assert t is z and t.loc[k] == z.loc[j] + 1
        l = t.a.axes[k][-1]
        assert l == z.a.axes[j][-1]
        assert w.degree(l) == 0 and w.degree(a.rr[u][offset][0]) > 0
        assert min(w.degree(f) for f, q in a.rr[u][offset + 1 :]) == 0
        assert z.a[j][z.a.primary[j][0]] != t.a[k][z.a.primary[j][0]]
        st["transferred_last"] += 1
    st["tested"] += 1
    return f


def examples(k=6):
    st = Counter()
    for j in range(1, k + 1):
        h = source(j)
        assert sf.stable(False, h) and dc.tree(False, h).head == h
        dc.least(False, h)
        z = transition(h, st)
        assert z["depth"] == z["added"] == j and z["continues"] == j - 1
        assert len(g.prepare((1, 2) + h).transfer) == j
        if j <= 4:
            b = g.translate(h)
            assert g.translate(b, True) == h
            st["both"] += 1
    return st


def audit(top=5, depth=3):
    st = Counter()
    for d in range(3, top + 1):
        for e in range(2, d):
            for jump in range(1, e):
                for price in range(1, e + 2):
                    for m in range(1, depth + 1):
                        t = source(m, d, e, jump, price)
                        v = t[5]
                        for tail in [
                            (),
                            (8,),
                            (v - 1,),
                            (v,),
                            (v, v),
                            (v, v + 1),
                            (v + 1,),
                        ]:
                            h = t + tail
                            if not sf.stable(False, h):
                                continue
                            try:
                                dc.least(False, h)
                            except ValueError:
                                st["outside"] += 1
                                continue
                            if dc.tree(False, h).head != h:
                                continue
                            try:
                                stats = transition(h, st)
                                assert len(g.prepare((1, 2) + h).transfer) >= m
                                if stats["equal"] and stats["reuse"]:
                                    st["live_tie"] += 1
                            except Exception:
                                print("bad", m, d, e, jump, price, tail, h, flush=True)
                                raise
    return st


if __name__ == "__main__":
    import sys

    cmd, *args = sys.argv[1:]
    print({"examples": examples, "audit": audit}[cmd](*map(int, args)))

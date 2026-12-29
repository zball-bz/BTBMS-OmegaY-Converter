"""中间表核验，不依赖旧的水平正规化器。"""

from collections import Counter
from random import Random
from low.native_bt import _copy, show_bt
from . import cold_letters_caps as a, pulse_caps as pc, eta138_caps as ec


from full.embedding import bt_standard
from low.native_bt import _word, _prefix, bt_step
from .cold_letters import B_TOP
from .elevated import bare


def fee(x, z, q):
    return ((q, (bare(z, x),)),)


def I(u, z):
    return ((u, (bare(z),)),)


def zeros(u, n):
    return ((u, ()),) * n


def build(r, count):
    for _ in range(count):
        t = ((), a.D(0, 0, 1))
        for j in range(r.randrange(4)):
            t += (a.D(1, 0, len(t)),)
        yield t
        x = 0
        q = 1
        for i in range(r.randrange(5, 18)):
            z = len(t)
            trial = []
            for p in (q, z - 1, r.randrange(x + 1, z)):
                k = r.randrange(1, 7)
                u = r.randrange(x, p + 1)
                term = fee(x, z, p)
                trial.extend(
                    (
                        term + zeros(p, k) + I(x, z),
                        term + zeros(p, k) + I(x, z),
                        term + zeros(p, k),
                        term + zeros(p, k) + zeros(x, r.randrange(1, 7)),
                        term + I(p, z),
                        bare(p) + a.D(x, x, z),
                        bare(p) + a.D(x, x, z),
                        bare(p, u) + a.D(x, x, z),
                        term,
                        bare(p) + fee(x, z, u) + I(x, z),
                        bare(p) + fee(x, z, u) + bare(x),
                        bare(p) + fee(x, z, u),
                        bare(p, p, u, x),
                        bare(p, u) + fee(x, z, x) + bare(x),
                        bare(p) + fee(x, z, x),
                        bare(p, u, x),
                        bare(p) * r.randrange(1, 9),
                        fee(p, z, p) + I(p, z),
                    )
                )
            r.shuffle(trial)
            for col in trial[:9]:
                if t + (col,) < B_TOP and bt_standard(t + (col,)):
                    t += (col,)
                    if col == a.D(col[0][0], col[0][0], z):
                        x = col[0][0]
                    if col != a.D(q, x, z):
                        q = z
                    yield t
                    break
        for j in range(2):
            if len(t) < 3:
                break
            t = bt_step(t, r.randrange(1, 4))
            if len(tuple(_word(t))) > 76:
                t = _prefix(t, r.randrange(20, 69))
            if t >= ((), a.D(0, 0, 1)):
                yield t


def audit(t, step):
    c = Counter()
    anc = []
    marks = []
    for i, col in enumerate(t):
        row = [()] * i
        for (p, h), v in zip(col, pc.weights(col, i)):
            row[p] = max(row[p], v)
            for j, d in enumerate(anc[p]):
                row[j] = max(row[j], min(v, d))
        tag = ec.receipt(col, i)
        I = a.infinite(col, i)
        if I:
            x, e = I
            b = 0
            while i + b + 1 < len(t) and t[i + b + 1] == a.D(i, x, i + b + 1):
                b += 1
            tag = (x, e, None, b)
            if b and i + b + 1 < len(t):
                assert t[i + b + 1][0][0] <= i, ("leaf", i, b)
        if tag and (row[0] <= pc.BASE or row[tag[0]] != pc.grade(col, i)):
            tag = None
        if tag and tag[1] < step:
            x, e, n = tag[:3]
            if n is None:
                c["open"] += 1
            elif n > 1:
                assert t[i + 1] == ec.crown(i, x, pc.grade(col, i)[: e + 2], n)
        row = tuple(row)
        anc.append(row)
        marks.append(tag)
        if i == 0 or row[0] <= pc.BASE:
            continue
        for q in range(1, i):
            p = marks[q]
            if p and p[1] < step:
                x, e, n = p[:3]
                if n is not None:
                    assert row[q] <= pc.grade(t[q], q)[: e + 2], ("above", i, q, p)
                elif row[q] > a.boundary(q, x, e):
                    assert tag is None and col == a.D(q, x, i), ("full", i, q, p)
                    c["preserve"] += 1
            if row[:q] != anc[q] or row[q] < pc.SINGLE * 2:
                continue
            if p and p[1] < step and p != tag:
                if p[2] is None and tag and tag[2] is None:
                    assert p[0] == tag[0] and p[1] <= tag[1] and p[3] >= tag[3], (
                        "count",
                        q,
                        i,
                        p,
                        tag,
                    )
                    c["compare-leaves"] += 1
                c["reduced"] += 1
                continue
            j = pc._high(t, i + 1, i, pc.SINGLE, 0)
            r = pc._high(t, q + 1, q, pc.SINGLE, 0)
            left = t[i + 1 : j]
            right = _copy(t[q + 1 : r], q, i - q)
            if not left < right:
                raise ArithmeticError(("return", q, i, p, tag, left, right))
            c["full"] += 1
    return c


def trial(n=1000, seed=138947):
    c = Counter()
    for v in build(Random(seed), n):
        t = v
        try:
            for j in range(ec.limit(v)):
                c.update(audit(t, j))
                t = ((),) + a.wave(t[1:], (pc.BASE,), j, False)
            c.update(audit(t, ec.limit(v)))
            for j in reversed(range(ec.limit(t))):
                t = ((),) + a.wave(t[1:], (pc.BASE,), j, True)
            assert t == v, ("reverse", v, t)
        except Exception:
            print("fail", show_bt(v), j, show_bt(t), flush=True)
            raise
        c["traces"] += 1
    return c


if __name__ == "__main__":
    import sys

    print(trial(*map(int, sys.argv[1:])))

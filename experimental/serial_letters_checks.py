"""共享高行的双向换算，检查首差、费用的内层支撑和实际分支。"""

from collections import Counter
from random import Random
from time import perf_counter
from low.native_bt import bt_step, _word, _prefix, show_bt, parse_bt
from full.embedding import bt_standard
from full import (
    weak_y as w,
    template_self as ts,
    double_code as dc,
    template_y_weak as yy,
)
from full.weak_y import step
from full.template_natural_checks import anchors
from . import (
    terminal_type as tt,
    serial_letters as a,
    serial_letters_caps as cap,
    multi_jump as ws,
    positive_triangle as tri,
)
from .elevated import bare


def zeros(p, n):
    return bare(p) * n


def charge(r, x, z, d):
    if d and r.randrange(2) == 0:
        return (bare(z),) * r.randint(1, 3)
    if d and r.randrange(2) == 0:
        return (bare(z, x),) * r.randint(1, 3)
    if not d:
        return (bare(z, x),) if r.randrange(3) else ()
    keys = sorted(
        (charge(r, x, z + 1, d - 1) for _ in range(r.randint(1, 3))), reverse=True
    )
    return (((z, ()),) + tuple((x, h) for h in keys),) + (
        (bare(z),) * r.randrange(2) if r.randrange(4) == 0 else ()
    )


def rows(n, seed):
    r = Random(seed)
    for _ in range(n):
        j = r.randint(2, 4)
        t = ((), ((0, cap.K(1, 1)),) * r.randint(1, 4))
        for i in range(2, j + 3):
            for _ in range(14):
                p, x = i - 1, 0
                if i > 1:
                    p = r.choice((1, i - 1, r.randrange(i)))
                    x = r.choice((0, p, r.randrange(p + 1)))
                ch = sorted(
                    (
                        charge(
                            r, x, i, (r.randint(1, 3) if i == 1 else r.randint(0, 2))
                        )
                        for _ in range(r.randint(1, 2))
                    ),
                    reverse=True,
                )
                if r.randrange(6) == 0:
                    ch = [cap.K(i, i)] * r.randint(1, 4) + ch
                c = tuple((p, h) for h in ch)
                if i > 1:
                    typ = r.randrange(10)
                    if typ < 3:
                        c += (
                            (x, cap.K(i, i) if r.randrange(2) else charge(r, x, i, 1)),
                        )
                    elif typ < 6:
                        c = bare(i - 1) + c
                    elif typ == 6:
                        c = zeros(p, r.randint(1, 6))
                b = t + (c,)
                if b < a.B_TOP and bt_standard(b):
                    t = b
                    yield t
                    break
            else:
                break
        if len(t) < 2:
            continue
        for _ in range(r.randint(1, 3)):
            m = len(tuple(_word(t)))
            if m < 5:
                break
            t = bt_step(_prefix(t, r.randint(3, m)), r.randint(1, 3))
            m = len(tuple(_word(t)))
            if m > 80:
                t = _prefix(t, 65)
            if len(t) >= 2:
                yield t


def payments(n=1800, seed=948, upto=70):
    c = Counter()
    start = perf_counter()
    seen = {}
    for b in rows(n, seed):
        if b in seen:
            continue
        try:
            if () in b[1:]:
                continue
            z = cap.inflate(b)
            assert cap.deflate(z) == b
            sz = len(tuple(_word(z)))
            c["maxcap"] = max(c["maxcap"], sz)
            c["cap"] += 1
            if sz > upto:
                continue
            if c["cap"] % 200 == 0:
                print(c, perf_counter() - start, flush=True)
            if upto > 0:
                y = a.invert(b)
                c["maxlen"] = max(c["maxlen"], len(y))
                c["rt"] += 1
                seen[b] = y
                if len(y) <= 60:
                    v = ws.predict(y)
                    if v != b:
                        raise ValueError(("diff", y, show_bt(v)))
                    c["agree"] += 1
        except Exception as ex:
            print("FAIL", show_bt(b), str(ex)[:400], flush=True)
            raise
    assert [seen[t] for t in sorted(seen)] == sorted(set(seen.values()))
    print(c, perf_counter() - start)


def headers(n=25000, seed=1701, labels=False):
    r = Random(seed)
    seen = {}
    counts = Counter()
    rng = Random(seed + 1)
    if labels:
        tbl = anchors()
        for u in [(1, 3, 8), (1, 3, 8, 9), a.Y_TOP]:
            tbl[u] = a.predict(u)
        ys = sorted(tbl)
        inv = {t: y for y, t in tbl.items()}
    roots = [
        (4, 9, 22, 35, 40),
        (4, 9, 22, 35, 39),
        (4, 9, 22, 35, 38),
        (4, 9, 22, 35, 36),
        (4, 9, 22, 35),
        (4, 9, 22, 34),
        (4, 9, 22, 33),
    ]
    roots += [(4, 9, 22, j) for j in range(35, 56)]
    roots += [
        (4, 9, 22, 55, 86, 155),
        (4, 9, 22, 53, 122, 191),
        (4, 9, 22, 55, 131, 307),
    ]
    roots += [(4, 9, 23), (4, 9, 24), (4, 9, 23, 61, 156), (4, 9, 24, 67, 178)]
    roots += [(4, 9, 23, j) for j in range(48, 65)]
    roots += [(4, 9, 24, j) for j in range(51, 77)]
    roots = [g for g in roots if ts.py.internal((1, 2) + g)]
    for k in range(n):
        d = r.choice(roots)
        for _ in range(r.randint(2, 16)):
            t = r.choice(d[1:])
            v = r.choice(
                (
                    d[-1] + 1,
                    t + r.randint(0, 5),
                    t,
                    t + 2,
                    t + 3,
                    t + 4,
                    r.randint(8, d[-1] * 2 + 1),
                    d[-1] - 1,
                    2 * d[-1] - t,
                    2 * d[-1] - t - 1,
                    2 * d[-1] + 1,
                )
            )
            if v < 8:
                continue
            z = d + (v,)
            if z >= a.Y or not ts.py.internal((1, 2) + z):
                continue
            d = z
        h = ts.rename(
            False,
            d,
            {e: ts.epsilon(False, i) for i, e in enumerate(ts.leaves(False, d))},
        )
        if h in seen:
            continue
        counts["all"] += 1
        if counts["all"] % 1000 == 0:
            print(counts, flush=True)
        try:
            b = a.translate(h)
            assert a.translate(b, True) == h
            seen[h] = b
            if ts.stable(False, h):
                counts["self"] += 1
            if labels:
                z = tt.letter(False, h)
                if z not in (None, "*"):
                    z = ts.epsilon(True, ts.index(False, z))
                assert tt.letter(True, b) == z
                for side, l in [(True, b), (False, h)]:
                    for f in ts.walk(dc.tree(side, l)):
                        assert tt.letter(side, f) == tt.via_lift(side, f)
                        counts["terminal"] += 1
                q = yy.code((1, 2) + h, check=False)
                names = sorted(set(yy.names(q)))
                if names and len(names) <= len(ys):
                    codes = dict(zip(names, sorted(rng.sample(ys, len(names)))))
                    d2 = yy.build(q, codes)[2:]
                    b2 = a.translate(d2, False, tbl.__getitem__)
                    assert a.translate(b2, True, inv.__getitem__) == d2
                    good = dc.admissible(False, (d2,))
                    assert dc.admissible(True, (b2,)) == good
                    counts["ok" if good else "rejected"] += 1
            if len(h) < 15 and counts["all"] % 4 == 0:
                y = ts.crown(dc.decode(False, (h,)))
                e = ws.predict(y)
                if e != dc.decode(True, (b,)):
                    raise ArithmeticError(
                        "disagree", y, show_bt(e), show_bt(dc.decode(True, (b,)))
                    )
                counts["agree"] += 1
        except Exception as ex:
            print("FAIL", h, str(ex)[:260], flush=True)
            raise
    assert [seen[t] for t in sorted(seen)] == sorted(set(seen.values()))
    print("done", counts)


def samples(rng, n):
    for _ in range(n):
        y = step(a.Y_TOP, rng.randint(1, 6))
        for j in range(rng.randint(2, 10)):
            if len(y) < 3:
                break
            y = step(y, rng.randint(1, 3))
            if len(y) > 35 or rng.randrange(5) == 0:
                y = y[: rng.randint(3, min(30, len(y)))] if len(y) >= 3 else y
            yield False, y
        b = bt_step(a.B_TOP, rng.randint(1, 6))
        for j in range(rng.randint(2, 9)):
            if len(b) < 2:
                break
            b = bt_step(b, rng.randint(1, 3))
            if len(tuple(_word(b))) > 65:
                b = _prefix(b, rng.randint(16, 61))
            yield True, b


def native(n=1200, seed=875):
    seen = {}
    c = Counter()
    for bt, v in samples(Random(seed), n):
        v0 = tuple(v)
        try:
            t = a.get(bt).value(v0)
            assert a.get(not bt).value(t) == v0
        except:
            print("FAIL", bt, show_bt(v0) if bt else v0, flush=True)
            raise
        y, b = (t, v0) if bt else (v0, t)
        if y not in seen:
            assert bt_standard(b)
            seen[y] = b
            c["bt" if bt else "y"] += 1
    assert [seen[y] for y in sorted(seen)] == sorted(set(seen.values()))
    return c


def examples():
    assert a.predict(a.Y_TOP) == a.B_TOP
    assert a.invert(a.B_TOP) == a.Y_TOP
    cases = [
        "(0)(1^(2,1^(3,1),1^(3)(3)(3),1^(3)),1^(2,1)(2,1)(2,1))",
        "(0)(1^(2,1^(3,1^(4,1)),1^(3,1^(4,1))))",
        "(0)(1^(2,1),1^(2,1),1^(2,1),1^(2,1),1^(2,1),1^(2)(3)(3),1^(2)(3)(3),1^(2)(2),1)(2^(3,1),2^(3))(3^(4,3),3^(4,3),3^(4,3),3^(4,3))(4^(5,4),4^(5,4),4^(5,4),4^(5,4))",
        "(0)(1^(2,1),1^(2),1^(2),1^(2),1^(2))(2^(3,2),2,2,2,2,2,2)(3^(4,2),3^(4),3)(4,3^(5,1),3)(5,2^(6,2))",
        "(0)(1^(2,1^(3)(3),1^(3)(3),1^(3))(2),1^(2))",
        "(0)(1^(2,1^(3,1)),1^(2,1^(3)))",
        "(0)(1^(2,1^(3,1),1,1),1^(2,1))(2^(3,2^(4)(4))(3),2^(3,2))",
        "(0)(1^(2,1^(3)(3)(3),1^(3)(3)(3),1^(3)),1^(2,1,1))",
        "(0)(1^(2,1^(3,1),1^(3,1)),1^(2))(2,2,2,2)(3,3)(4^(5,4^(6,4),4),4^(5)(5)(5))",
    ]
    for x in cases:
        b = parse_bt(x)
        y = a.invert(b)
        assert a.predict(y) == b == ws.predict(y)
    for g in [
        (4, 9, 22, 53, 122, 191, 205),
        (4, 9, 22, 55, 86, 155, 224, 238),
        (4, 9, 22, 35, 41, 34, 62, 90, 103),
    ]:
        if ts.py.internal((1, 2) + g):
            y = ts.crown(dc.decode(False, (g,)))
            b = a.predict(y)
            assert a.invert(b) == y and ws.predict(y) == b
    for y in [
        (1, 3, 9, 24, 57),
        (1, 3, 10, 28, 67),
        (1, 3, 10, 28, 68),
        (1, 3, 10, 37, 150, 651, 2947, 13616, 63260, 292954, 1346103),
    ]:
        b = a.predict(y)
        assert a.invert(b) == y and tri.Triangle.from_y(y).bt() == ws.predict(y) == b
    for y in [
        (1, 3, 9, 25, 36, 24, 26),
        (1, 3, 10, 29, 42, 28, 30),
        (1, 3, 10, 29, 55, 87, 126, 28, 72, 177, 389, 764, 1369),
    ]:
        b = a.predict(y)
        assert a.invert(b) == y and ws.predict(y) == b
    for j in range(2, 10):
        y = w.step(a.Y_TOP, j)
        b = ((), ((0, cap.K(1, 1)),) * (j - 1) + ((0, cap.I(1)),))
        assert a.predict(y) == b and a.invert(b) == y
        assert bt_step(a.B_TOP, j - 2) < b < bt_step(a.B_TOP, j - 1)
        for n in range(1, 4):
            z = w.step(y, n)
            assert a.predict(z) == bt_step(b, n) and a.invert(bt_step(b, n)) == z
    return True


def exhaustive(last=24, depth=2, checkall=False):
    from .a138_exhaust import terms

    base = (4, 9, last)
    count = Counter()
    prev = None
    for j, y in enumerate(terms(base, depth)):
        count["all"] += 1
        if j and j % 10000 == 0:
            print("stage", j, count, flush=True)
        if not ts.stable(False, y):
            continue
        count["stable"] += 1
        v = ts.rename(
            False,
            y,
            {t: ts.epsilon(False, i) for i, t in enumerate(ts.leaves(False, y))},
        )
        try:
            b = a.translate(v)
            assert a.translate(b, True) == v
            count["rt"] += 1
            if not ts.leaves(False, y):
                if prev and prev[1] >= b:
                    raise ValueError(("order", prev, (y, b)))
                prev = (y, b)
                count["order"] += 1
            if checkall or j % 79 == 0:
                Y = ts.crown(dc.decode(False, (v,)))
                if Y > a.Y_TOP:
                    raise ValueError("above", Y)
                other = ws.predict(Y)
                if other != dc.decode(True, (b,)):
                    raise ArithmeticError(
                        ("disagree", Y, show_bt(other), show_bt(dc.decode(True, (b,))))
                    )
                count["aligned"] += 1
        except:
            print("FAIL", y, v, flush=True)
            raise
    print(count, flush=True)


def positive(first=9, depth=2):
    """逐项与独立的正三角输出比较，在未降帽的字母上作双向检查。"""

    def terms(y, n):
        if not n:
            return
        for j in range(y[-1] + 1, tri.maximum(y) + 1):
            yield y + (j,)
            yield from terms(y + (j,), n - 1)

    counts = Counter()
    for y in terms((1, 3, first), depth):
        x = tri.Triangle.from_y(y)
        expected = cap.inflate(x.bt())
        h = dc.encode(False, ts.open_crown(y, check=False), check=False)[0]
        g = a.yread(h)
        b = a._decode(a.bwrite(tuple(a.get(False).tree(t, 0) for t in g)))
        assert b == expected and cap.deflate(b) == x.bt(), y
        assert a.ywrite(g) == h, y
        counts["align"] += 1
    return counts


def support(n=5000, seed=1781):
    headers(n, seed, True)


if __name__ == "__main__":
    import sys

    p = sys.argv[1:] or ["examples"]
    op = dict(
        examples=examples,
        support=support,
        positive=positive,
        exhaustive=exhaustive,
        native=native,
        headers=headers,
        payments=payments,
    )[p[0]]
    out = op(*map(int, p[1:]))
    if out is not None:
        print(out)

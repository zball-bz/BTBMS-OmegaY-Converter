"""不同来源的 BT 手工高度、借价与嵌套材料，统一在开放算法上核验。"""

from .branch import *
from . import branch_direct as direct
from low.native_bt import _word, _prefix, show_bt, bt_step
from full.embedding import bt_standard
from random import Random
from collections import Counter
from sys import argv


def row(x, n):
    return ((x, ()),) * n


def _K(x):
    return K(x, x + 1)


def prices(n=1500, seed=231):
    rng = Random(seed)
    top = ((), _K(0), row(0, 3), _K(2), row(2, 3))
    for i in range(n):
        out = []
        for q in range(rng.randrange(1, 4)):
            h = []
            for r in range(rng.randrange(1, 3)):
                x = 6 + len(h)
                c = bare(5) + rng.choice((bare(2, 2), bare(2, 0), bare(0, 0), bare(2), bare(0)))
                h.append(c)
                if rng.randrange(4):
                    fees = [
                        (bare(x + 1),) * rng.randrange(1, 4),
                        (bare(x + 1, 0),),
                        (bare(x + 1, 2),),
                        (bare(x + 1, 0, 0),),
                    ]
                    z = tuple(
                        (x, w)
                        for w in sorted(rng.choices(fees, k=rng.randrange(1, 4)), reverse=True)
                    )
                    h.append(rng.choice((row(x, rng.randrange(4, 8)), _K(x), z, z)))
                    if rng.randrange(2):
                        h.append(row(x + 1, rng.randrange(1, 8)))
            out.append(tuple(h))
        if rng.randrange(2):
            out.extend([out[0]] * rng.randrange(1, 3))
        if rng.randrange(3):
            out.append((bare(5),) * rng.randrange(4))
        t = top + (tuple((4, w) for w in sorted(out, reverse=True)),)
        if not bt_standard(t):
            continue
        for _ in range(4):
            yield t
            if len(t) < 6:
                break
            if rng.randrange(3):
                k = len(t)
                v = t + (
                    rng.choice(
                        (
                            row(k - 1, rng.randrange(1, 8)),
                            bare(k - 1, 4, 0),
                            bare(k - 1, 4, 2),
                            bare(k - 1, 4, 4),
                            bare(k - 1, k - 1, 0),
                        )
                    ),
                )
                if bt_standard(v):
                    t = v
                    continue
            t = bt_step(t, rng.randrange(1, 3))
            if len(tuple(_word(t))) > 92:
                t = _prefix(t, rng.randrange(20, 83))


def loans(n=1300, seed=356):
    rng = Random(seed)
    for _ in range(n):
        k = rng.randrange(3, 6)
        t = ((), _K(0), row(0, k), _K(2), row(2, k))
        sizes = [None] + [(i, 0) for i in range(1, 4)] + [(i, j) for i in (0, 2) for j in (1, 2)]

        def gen(x, i):
            if not i:
                return ()
            a, b = i
            if not b:
                return (bare(x),) * a
            return (bare(x) + row(a, b),)

        u, v = sorted(rng.sample(sizes, 2), key=lambda s: gen(5, s))
        if not u:
            u = v
        f = gen(5, v)
        a = t + (((4, f),), bare(5, 5, 0))
        path = [5, 4]
        if rng.randrange(3) == 0:
            a += (bare(6, 6, 0),)
            path = [6, 5, 4]
        x = len(a)
        h = bare(x) + row(4, rng.randrange(k)) + ((4, gen(x + 1, u)),)
        e = rng.choice(
            ((), (bare(x, 5),), (bare(x, 5, 0),), (bare(x, 5, 0), row(x + 1, rng.randrange(2, 6))))
        )
        z = bare(x) + row(4, rng.randrange(k))
        if rng.randrange(4):
            f2 = e + (h,)
        else:
            f2 = (h,) + (z,)
        owner = x - 1
        hcols = [f2] * rng.randrange(1, 3)
        if rng.randrange(2):
            hcols.append((bare(x, 4),))
        w = tuple((owner, q) for q in hcols)
        b = a + (w,)
        if not bt_standard(b):
            continue
        for _ in range(3):
            yield b
            p = rng.randrange(2, len(b))
            extra = rng.choice(
                (
                    bare(p),
                    bare(p, p, 0),
                    bare(p, p, p),
                    bare(p, 4),
                    bare(p, 4, 4),
                    bare(4),
                    bare(4, 4),
                )
            )
            c = b + (extra,)
            if bt_standard(c):
                b = c
            else:
                b = bt_step(b, rng.randrange(1, 3))
            if len(tuple(_word(b))) > 91:
                b = _prefix(b, rng.randrange(26, 84))


def nested(n, seed=40):
    rng = Random(seed)
    for _ in range(n):
        k = rng.randrange(3, 8)
        t = ((), _K(0), row(0, k))
        marks = [0, 2]
        for _ in range(rng.randrange(1, 6)):
            s = marks[-1]
            r = len(t)
            if rng.randrange(3):
                t += (_K(s),)
                r += 1
                z = row(s, rng.randrange(2, k + 1))
            else:
                j = rng.randrange(3, k + 2)
                z = row(s, j)
            if rng.randrange(3) == 0:
                z = z[:-1] + bare(rng.choice(marks))
            t += (z,)
            marks.append(r)
        s = marks[-1]
        r = len(t)
        if not bt_standard(t):
            continue
        for _ in range(4):
            q = rng.randrange(1, len(marks))
            hs = []
            for _ in range(1 + rng.randrange(3)):
                h = []
                j = rng.randrange(q)
                per = sorted(rng.choices(range(q), k=rng.randrange(1, 5)), reverse=True)
                for z in per:
                    m = marks[z]
                    t0 = len(h) + r + 1
                    h.append(bare(r) + row(m, rng.randrange(1, k)))
                    for _ in range(rng.randrange(2)):
                        if rng.randrange(7) == 0:
                            h.append(_K(t0))
                        else:
                            h.append(row(t0, rng.randrange(1, k + 3)))
                            if rng.randrange(3):
                                h.append(((len(h) + r, (bare(r + len(h) + 1),)),))
                if rng.randrange(3):
                    h.extend([bare(r)] * rng.randrange(1, 5))
                hs.append(tuple(h))
            u = t + (tuple((s, v) for v in sorted(hs, reverse=True)),)
            if not bt_standard(u):
                continue
            for i in range(6):
                if len(u) <= 2:
                    break
                yield u
                if not i and rng.randrange(2):
                    z = bare(len(u) - 1, s, *(rng.choice(((0,), (s,), ()))))
                    if bt_standard(u + (z,)):
                        u += (z,)
                u = bt_step(u, rng.randrange(1, 4))
                if len(tuple(_word(u))) > 90:
                    u = _prefix(u, rng.randrange(25, 69))


def roots(n=1200, seed=318):
    rng = Random(seed)
    for _ in range(n):
        m = rng.randrange(1, 5)
        t = ((),) + keys(0, m)
        owner = 0
        actors = []
        for _ in range(rng.randrange(2, 7)):
            x = len(t)
            h = [(bare(x),) * i for i in range(1, 4)] + [
                (bare(x), bare(x + 1)),
                (bare(x), bare(x + 1, x + 1)),
            ]
            for r in actors:
                h.extend([(bare(x, r),), (bare(x, r, 0),), (bare(x, r, r),)])
            h.extend([()] * 2)
            if rng.randrange(5):
                c = tuple(
                    (owner, v) for v in sorted(rng.choices(h, k=rng.randrange(1, 4)), reverse=True)
                )
            else:
                c = row(owner, rng.randrange(3, 7))
            if not owner and not c[0][1] and len(c) < 3:
                continue
            t0 = t + (c,)
            if not bt_standard(t0):
                continue
            t = t0
            yield t
            actors.append(owner)
            owner = x
            k = rng.randrange(0, m + 1)
            while k and not bt_standard(t + keys(x, k)):
                k -= 1
            t += keys(x, k)
            if k:
                yield t
        for _ in range(rng.randrange(1, 6)):
            if len(t) < m + 2:
                break
            t = bt_step(t, 1 + rng.randrange(2))
            if len(tuple(_word(t))) > 88:
                t = _prefix(t, rng.randrange(26, 81))
            if len(t) < m + 2:
                break
            yield t


def trial(generator):
    ks = {}
    c = Counter()
    for b in generator:
        if not ep.fe.is_epsilon(b):
            continue
        for u in dc.encode(True, b):
            if not op.FB <= u <= B1:
                continue
            h = s.rename(True, u, {e: s.epsilon(True, j) for j, e in enumerate(s.leaves(True, u))})
            if h in ks:
                continue
            try:
                g = translate(h, True)
                assert translate(g) == h
            except:
                print("FAIL", show_bt(b), flush=True)
                raise
            ks[h] = g
            c["n"] += 1
            c["self"] += s.stable(True, dc.tree(True, h).head)
            c["eps"] += bool(s.leaves(True, h))
    assert [ks[t] for t in sorted(ks)] == sorted(set(ks.values()))
    return c


choices = {
    "prices": lambda: prices(1600, 947),
    "loans": lambda: loans(5500, 493),
    "nested": lambda: nested(900, 743),
    "roots": lambda: roots(450, 459),
    "branches": lambda: direct.variants(550, 673),
}

if __name__ == "__main__":
    for key in argv[1:] or choices:
        print(key, trial(choices[key]()), flush=True)

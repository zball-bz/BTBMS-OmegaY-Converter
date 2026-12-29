"""多档闭材料兼用两种弱区。"""

from __future__ import annotations

from collections import Counter
from random import Random

from convert import pair
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _prefix, _word, bt_step

from . import root_forest as rf
from .fork_rows_cover import o
from .root_packets import Packet, fee


def create(d, total, seed=973):
    rng = Random(seed)
    vs = (
        (),
        (1,),
        (1, 1),
        (1, 2),
        (1, 2, 2),
        (1, 2, 4),
        (1, 3),
        Packet(d).y(),
        Packet(d, 1, 2).y(),
    )
    labels = {z: pair("y", z)[1] for z in vs}
    for _ in range(total):
        e = tuple(sorted(rng.choices(vs, k=rng.randint(0, 3)), reverse=True))
        pieces = vs if e else vs[:7]
        raw = []
        for _ in range(rng.randint(1, 3)):
            a = rng.choice(pieces)
            for _ in range(rng.randint(1, 3)):
                raw.append((a, rng.choice(vs)))
        s = rf.Shapes(d, e, tuple(sorted(raw, reverse=True)))
        yield s, s.convert(labels.__getitem__)


def check(d, N, seed=973):
    st = Counter()
    seen = {}
    for y, b in create(d, N, seed):
        v = b.bt()
        z = y.y()
        if not bt_standard(v):
            st["outside"] += 1
            continue
        assert w.standard(z)
        if st["pairs"] % 7 == 0:
            assert normalize(y.raw(), shortcuts=False) == z
        assert rf.Shapes.read(True, d, v) == b
        a = rf.Shapes.read(False, d, z)
        if a is None:
            st["unclear"] += 1
        else:
            assert a == y
        assert z == pair("bt", v, roundtrip=True)[0]
        assert v == pair("y", z, roundtrip=True)[1]
        st["pairs"] += 1
        st["large"] += bool(y.earlier)
        seen[v] = z
    assert sorted(seen.values()) == [seen[u] for u in sorted(seen)]
    assert len(seen) == len(set(seen.values()))
    print(d, len(seen), st)


def groups(q):
    out = []
    if q.earlier:
        out.append((None, tuple(gr.encode(t, check=False) for t in q.earlier)))
    for r, t in q.rows:
        if not out or r != out[-1][0]:
            out.append((r, ()))
        out[-1] = (r, out[-1][1] + (gr.encode(t, check=False),))
    return out


def amount(d, x, p, v):
    if v is None:
        return fee(d, x, p)
    b = gr.encode(v, check=False)
    if not any(b):
        b = ((),) + b
    tail = tuple(c or ((x, gr.BARE),) for c in gr._move(b, lambda h: h + x + 1))
    return d, tail


def border(x, T, d, prices, b, st):
    i = 0
    last = d
    for label in prices:
        d, v, W = (last, *label) if len(label) == 2 else label
        e = []
        while i < len(T):
            y = x + 1 + i
            if T[i] != ((x, amount(d, y, x, v)),):
                break
            j = next((k for k in range(i + 1, len(T)) if T[k][0][0] < y), len(T))
            h = T[i + 1 : j]
            assert not h or h[0] == ((y, gr.BARE),)
            a = gr._move(
                tuple(() if c == ((y, gr.BARE),) else c for c in h), lambda p: p - y - 1
            )
            assert not e or e[-1] >= a
            assert bt_standard(gr.decode(a))
            e.append(a)
            st["roots"] += 1
            st["long"] += bool(h)
            i = j
        assert tuple(e) <= W
        if tuple(e) < W:
            break
    else:
        return i, ((last, ()),) * (max(b + 1, 2) + 1)
    if i == len(T):
        return i, ((d, ()),) * 3
    y = x + i + 1
    assert T[i][0][0] == x and T[i][0][1] < amount(d, y, x, v)
    h = T[i][0][1]
    deg, H = h
    if v is None:
        u = H[0][1][0] + 1 if deg == d and H and len(H[0]) > 1 else 0
        return i, (o.named(u, d),)

    if h < (d, ()):
        return i, ((d, ()),) * 3
    n = 0
    for p, u in T[i]:
        if p != x or u != h:
            break
        n += 1
    st["material"] += bool(H)
    return i, (gr.key(h, y),) * (max(n, 2) + 1)


def scan(f, d, prices, b, st, anc=(), path=()):
    start = len(anc)
    stack = list(anc)
    for i, c in enumerate(f):
        x = start + i
        t = next(
            (j for j in range(i + 1, len(f)) if not f[j] or f[j][0][0] < x), len(f)
        )
        stack.append(border(x, f[i + 1 : t], d, prices, b, st))
        W = ()
        for p, h in c:
            W = o.add(W, gr.key(h, x))
            n, cap = stack[p]
            pos = x if p >= start else path[p]
            if p < pos <= p + n:
                st["fixed"] += 1
            else:
                assert W < cap, (x, p, W, cap, n, c)
                st["paid"] += 1
            if h[1]:
                scan(h[1], d, prices, b, st, stack, path[:start] + (x,) * (i + 1))


def cover(d, N, seed=883):
    st = Counter()
    rng = Random(seed)
    for _, p in create(d, N, seed):
        if not bt_standard(p.bt()):
            continue
        q = rf.Shapes(d, p.earlier, p.rows + (((), ()),))
        t = q.bt()
        if not bt_standard(t):
            continue
        b = rng.randrange(1, 7)
        a = bt_step(t, b)
        pr = groups(p)
        for _ in range(50):
            if not a:
                break
            try:
                scan(gr.encode(a, check=False), d, pr, b, st)
            except Exception:
                print("FAIL", p, b, flush=True)
                raise
            st["tables"] += 1
            a = bt_step(a, rng.choice((0, 0, 1, 1, 1, 2, 2)))
            size = len(tuple(_word(a)))
            if size > 650:
                break
            if size > 130 or size > 9 and rng.randrange(8) == 0:
                a = _prefix(a, rng.randrange(1, size))
    print(d, st)


if __name__ == "__main__":
    import sys

    d, N = map(int, sys.argv[1:])
    check(d, N)
    cover(d, N)

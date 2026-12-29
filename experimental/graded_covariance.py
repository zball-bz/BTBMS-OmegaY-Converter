"""核对一个真实键下，子表重写是否给早栈收费表一个共同的严格换名。"""

from collections import Counter

from low.native_bt import _word, show_bt

from . import graded_letters_caps as c
from . import graded_named as clocks
from . import pulse_caps as p
from .graded_preledger import cases
from .graded_schedule import depth, stronger


def canon(h):
    """只依赖次数，或为一笔最小本名价。"""
    d, X = c.split(h)
    return not X or (len(X) == 1 and len(X[0]) == 2 and not X[0][1][1])


def prices(t):
    letters = {()}
    maximum = slots = 0
    for path, col in clocks.columns(t[1:]):
        slots = max(slots, len(col))
        z = path[-1]
        for _, h in col:
            v = clocks.encode(p.price(h, z), path[:-1])
            letters.add(v)
            d, b = c.split(v)
            maximum = max(maximum, d + bool(b))
    letters.update(c.L(i) for i in range(maximum + 1))
    return letters, slots, maximum, depth(t)


def verify(x, y, H, st):
    old, new = prices(x), prices(y)
    stronger(old, new, H, False, st)
    stronger(new, old, H, True, st)
    assert H in set(clocks.keys(y[1:]))
    st["rounds"] += 1


def change(table, h):
    return h if canon(h) else table[h]


def rowcheck(r, v, table):
    if r is None:
        assert v is None
        return
    seq = lambda a: tuple(change(table, h) for h in a)
    assert r.open == v.open and r.nominal == v.nominal and r.turn == v.turn
    assert seq(r.grade) == v.grade
    assert tuple((h, seq(a)) for h, a in r.slots) == v.slots, ("slots", r, v)
    assert (
        tuple(
            c.Atom(
                m.x,
                seq(m.P),
                tuple((q, change(table, a)) for q, a in m.R),
                change(table, m.gamma),
                m.address,
            )
            for m in r.marks
        )
        == v.marks
    ), ("marks", r, v)


def wave(t, S, H, chains, table, st):
    """独立在升向先读原列并重算新的内价，只在新的早栈上实际开口。"""
    if not t:
        return t
    old, new = S
    base = len(old)
    seen = dict(table)
    out = []
    for col in t:
        z = len(old)
        r = c.read(col, z, old)
        path = clocks.next_chain(col, chains, r is not None)
        chains += (path,)
        host = c.ROOT if r else None
        nxt = []
        for u, h in col:
            v = wave(h, (old + (host,), new + (host,)), H, chains, seen, st) if h else h
            nxt.append((u, v))
        nxt = tuple(nxt)
        if path is not None:
            for (u, a), (v, b) in zip(col, nxt):
                aa = p.price(a, z)
                bb = p.price(b, z)
                assert not canon(aa) or aa == bb
                if aa in seen:
                    assert bb == seen[aa], ("not simultaneous", aa, bb, seen[aa])
                    if bb != aa:
                        st["same_changed"] += 1
                else:
                    for w, j in seen.items():
                        assert (aa < w) == (bb < j) and (aa > w) == (bb > j), (
                            "order",
                            aa,
                            bb,
                            w,
                            j,
                        )
                    seen[aa] = bb
                if aa != bb:
                    st["price"] += 1
                    a0 = clocks.encode(aa, path[:-1])
                    b0 = clocks.encode(bb, path[:-1])
                    for h0 in set(H):
                        assert a0 != h0 and b0 != h0, ("visible", a0, b0)
                        if (a0 < h0) != (b0 < h0):
                            st["other_cross"] += 1
                st["slots"] += 1
        v = c.read(nxt, z, new)
        rowcheck(r, v, seen)
        if v != r:
            st["records"] += 1
        out.append(nxt)
        old += (r,)
        new += (v,)
    f = tuple(out)
    for i in reversed(range(len(f))):
        q = base + i
        path = chains[q]
        if not path:
            continue
        k = clocks.local(H, path[:-1])
        if k is not None:
            f = c.action(f, i, q, k, new[q], new, False)
    return f


def inspect(t, st):
    b = c.outer(t, False)
    b = ((),) + c.top(b[1:], (c.ROOT,), False)
    pairs = []

    def check(x, H, y):
        verify(x, y, H, st)
        a = (c.ROOT,)
        v = ((),) + wave(x[1:], (a, a), H, clocks.ROOT, {}, st)
        h = clocks.local(H, ())
        if h is not None:
            v = c.action(v, 0, 0, h, c.ROOT, a, False)
        if v != y:
            raise ArithmeticError("independent reconstruction")
        pairs.append((x, H, y))

    u = c.orders(b, False, branches=True, trace=check)

    def reverse(x, H, y):
        assert pairs.pop() == (y, H, x)

    assert c.orders(u, True, branches=True, trace=reverse) == b and not pairs
    st["terms"] += 1


def audit(d=1, n=80, seed=38, mode=0, limit=90):
    st = Counter()
    for t in cases(d, n, seed, mode):
        if not all(t[1:]) or len(tuple(_word(t))) > limit:
            continue
        try:
            inspect(t, st)
        except Exception:
            print("FAIL", show_bt(t), flush=True)
            raise
    return st


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))

"""只改记录次数的双向二格换算及新增行分组复核。"""

from __future__ import annotations

import sys
from collections import Counter

from full import grade_order_y as ry
from full import grades as gr
from full import weak_y as w

from . import grade_gap as gap
from . import grade_gap_records as rec
from . import graded_gate as gate
from . import graded_letters as g
from .graded_support import canonical
from .high_slice_checks import cases


def to_y(code):
    """BT 侧只保留相邻级差 1 或 2。"""
    table, cuts = gap.pack(gap.b_levels(code), lambda _: 2)
    reduced = gap.move_bt(code, table.__getitem__)
    y = g.invert(gr.decode(reduced))
    if not cuts:
        return y
    moved = gap.expand(tuple((c.after, c.size) for c in cuts))
    return ry.rename(y, moved)


def to_code(y):
    """记录侧只保留相邻差 1 或 2。"""
    levels = set(ry.slots(ry.encode(y))) | {0, 1}
    table, cuts = gap.pack(levels, lambda _: 2)
    rep = ry.rename(y, table) if cuts else y
    b = gr.encode(g.predict(rep), check=False)
    if not cuts:
        return b
    moved = gap.expand(tuple((c.after - 1, c.size) for c in cuts))
    return gap.move_bt(b, moved)


def letter_move(h, r):
    return ry.rename((1, 2) + h, r, check=False)[2:]


class Transfer:
    """把物理分组保留下来的旧收费移到重标以后的 Y 局部名表。"""

    def __init__(self, r):
        self.r = r

    def forest(self, f):
        return tuple(g.Tree(self.tip(t.tip), self.packet(t.low)) for t in f)

    def packet(self, p):
        v = ry.rename(p.v, self.r, check=False)
        return g.Packet(self.forest(p.kids), v)

    def fee(self, f):
        d, v = g.split(f)
        return g.up(self.r(d + (v != g.EMPTY)) - (v != g.EMPTY), self.packet(v))

    def tip(self, t):
        if t.k % 2:
            r, h = t.core
            return g.Tip(t.k, (tuple((p, self.fee(f)) for p, f in r), self.forest(h)))
        words = tuple(x for x in t.core if type(x) is int)
        mapped = iter(ry.rename(words, self.r, check=False))
        c = []
        previous = {}
        for x in t.core:
            if type(x) is int:
                previous[x] = next(mapped)
                c.append(previous[x])
            else:
                c.append(g.yy.Weak(previous[x.owner], self.packet(x.name)))
        return g.Tip(t.k, tuple(c))


def raw(a, z):
    A = a.a
    path = tuple(range(2, z))
    f = tuple(
        (p, g.EMPTY if mark is None else g.price(a.y, A, mark, path))
        for p, mark in A.levels[z]
    )
    return f + (g.amount(a.y, A, z, path) if z in A.mark else ())


def signature(f):
    return tuple((p, rec.level(h), int(g.split(h)[1] != g.EMPTY)) for p, h in f)


def align(old, new, k, c, st):
    top = g.up(k + c - 1)
    through = [None] * (len(new) + 1)
    for j in reversed(range(len(new))):
        p, h = new[j]
        if h == top:
            through[j] = j + 1
        elif j + 1 < len(new) and p == new[j + 1][0] and rec.level(h) <= k + c - 1:
            through[j] = through[j + 1]
    states = {0: 0}
    for item in old:
        future = {}
        for j, n in states.items():
            if j >= len(new) or new[j] != item:
                continue
            future[j + 1] = n
            if item[1] == g.up(k - 1) and through[j] is not None:
                future[through[j]] = n + 1
        states = future
    assert len(new) in states, ("raw", k, c, signature(old), signature(new))
    st["insertions"] += states[len(new)]
    st["added"] += len(new) - len(old)


def alignment(h, k, c, st):
    r = lambda t: t + c * (t >= k)
    z = letter_move(h, r)
    a = gate.Audit(h)
    b = gate.Audit(z)
    change = Transfer(r)
    L = a.a
    assert L.omit == b.a.omit and L.plus == b.a.plus
    assert L.owner == b.a.owner and a.excluded == b.excluded
    for i in range(3, len(L)):
        if i not in L.levels:
            continue
        renamed = tuple((p, change.fee(f)) for p, f in raw(a, i))
        output = raw(b, i)
        try:
            align(renamed, output, k, c, st)
        except Exception:
            print("raw location", i, h, z, k, c, flush=True)
            raise
        callers = dict(a.R[i])
        current = {}
        for H, p in b.R[i]:
            before = ()
            hit = False
            for u, d in w.pairs(H):
                if k <= d < k + c:
                    anchor = w.extend(before, u, k - 1)
                    assert callers[anchor] == p, (
                        "different payer",
                        h,
                        z,
                        i,
                        p,
                        k,
                        c,
                        H,
                    )
                    if p > u:
                        st["inherited"] += 1
                    if i in L.omit:
                        st["omit"] += 1
                    if i in a.excluded:
                        st["private"] += 1
                    hit = True
                    break
                before = w.extend(before, u, d - c * (d >= k + c))
            if not hit:
                current[before] = p
        assert callers == current
    assert change.forest(g.yread(h)) == g.yread(z)
    st["aligned"] += 1


def charged(nodes):
    for t in nodes:
        if t.tip.k % 2:
            r, h = t.tip.core
            for _, f in r:
                yield rec.level(f)
                yield from charged(g.split(f)[1].kids)
            yield from charged(h)
        else:
            for w0 in g.yy.names(t.tip.core):
                yield from charged(w0.kids)
        yield from charged(t.low.kids)


def sample(d=11, n=1000, seed=731, c=1):
    st = Counter()
    for h in gate.samples(d, n, seed):
        h = canonical(False, h)
        surface = set(charged(g.yread(h)))
        R = rec.letter(h).visible
        st["sample"] += 1
        for k in R:
            if k < 2 or k - 1 in surface:
                continue
            if k == 2:
                st["first"] += 1
            if k - 1 in R:
                st["adjacent"] += 1
            try:
                alignment(h, k, c, st)
            except Exception:
                print("bad", h, k, c, sorted(surface), flush=True)
                raise
    return st


def test(d=7, width=8, n=300, seed=438, c=1):
    st = Counter()
    for y in cases(d, width, n, seed, False):
        R = set(ry.slots(ry.encode(y)))
        b = gr.encode(g.predict(y), check=False)
        S = set(gap.active(b))
        assert to_y(b) == y and to_code(y) == b, (y, gap.format_bt(b))
        st["checked"] += 1
        for k in R:
            if k < 2 or k - 1 in S:
                continue
            r = lambda t, gate=k: t + c * (t >= gate)
            Y = ry.rename(y, r)
            assert w.standard(Y)
            B = gap.move_bt(b, r)
            assert gr.encode(g.predict(Y), check=False) == B, (
                y,
                Y,
                k,
                c,
                gap.format_bt(b),
            )
            assert to_y(B) == Y and to_code(Y) == B
            st["raised"] += 1
            if k == 2:
                st["first"] += 1
            if k - 1 in R:
                st["adjacent"] += 1
    return st


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    print({"sample": sample, "test": test}[mode](*map(int, args)))

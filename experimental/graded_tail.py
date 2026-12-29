"""直接追末低片、末件和 ε 叶。允许首段的最终位置本身不自返。"""

from collections import Counter

from full import double_code as dc
from full import template_promote_y as py
from full import template_self as ts
from full import template_y_weak_epsilon as ep
from low.native_bt import _word, show_bt

from . import graded_gate
from . import graded_letters as g
from . import graded_letters_caps as caps
from . import graded_letters_checks as src
from .graded_support import canonical


def ordinary(v, bt):
    u = ep.cnf(v, ts.side(bt))
    while u and not isinstance(u, ep.Atom):
        u = u[-1]
    return ts.index(bt, u.name) if u else None


def terminal(code):
    c = code[-1]
    if isinstance(c, g.tw.Weak) or not c[-1][1]:
        return c
    return terminal(c[-1][1])


def double(t, bt):
    if bt:
        v = terminal(t.core)
        if isinstance(v, g.tw.Weak):
            return packed(v.name, bt)
        early = len(v) == 2 and not v[0][1] and v[1] == (0, ())
    else:
        v = t.core[-1]
        if isinstance(v, g.yy.Weak):
            return packed(v.name, bt)
        owner = next(i for i in reversed(t.core[:-1]) if isinstance(i, int) and i < v)
        early = v == owner + 2
    return "*" if t.k == 0 and early else None


def ends(x, bt):
    if x.low != g.EMPTY:
        return packed(x.low, bt)
    if x.tip.k == float("inf"):
        return None
    if x.tip.k % 2:
        r, hi = x.tip.core
        if hi:
            return ends(hi[-1], bt)
        return packed(r[-1][1], bt)
    return double(x.tip, bt)


def packed(w, bt):
    if w.v:
        return ordinary(w.v, bt)
    return ends(w.kids[-1], bt) if w.kids else None


def actual(h, bt):
    u = ts.raw(bt, h)
    if bt:
        z = terminal(u)
        if isinstance(z, g.tw.Weak):
            return ordinary(z.name, bt)
    elif isinstance(u[-1], g.yy.Weak):
        return ordinary(u[-1].name, bt)
    return "*" if ts.last_bare(bt, h) else None


def check(h, bt, st, complete=False):
    h = canonical(bt, h)
    sig = actual(h, bt)
    if sig == "*":
        st["star"] += 1
    elif sig is not None:
        st["leaf"] += 1
    else:
        st["plain"] += 1
    if bt:
        b = g._decode(h)
        v = caps.inflate(b)
        z = g.bread(g._encode(v))
        assert g._decode(g.bwrite(z)) == v
        assert sig == actual(g._encode(v), True), ("shift", h, v)
    else:
        y = (1, 2) + h
        A, P = g.wy.packed(y + (1,), False)
        for i in range(3, len(y)):
            u = max(j for j in range(i) if A[i][j])
            delta = y[i] - y[u]
            change = sum(P[j].mass(t) - P[j].mass(g.L) for j, t in enumerate(A[i]) if t)
            assert delta == 1 + change
            st["digits"] += 1
        z = g.yread(h)
        assert g.ywrite(z) == h, ("recover", h, z)
    key = ends(z[-1], bt)
    if sig != key:
        raise ArithmeticError(("terminal", bt, sig, key, h, z[-1]))
    if complete:
        m = len(ts.leaves(bt, h))
        f = g.get(bt)
        w = tuple(f.tree(t, m) for t in z)
        if ends(w[-1], not bt) != sig:
            raise ArithmeticError(("packed transport", h, sig, w[-1]))
        dest = g.build(not bt, w)
        if not bt:
            u = g._decode(dest)
            dest = g._encode(caps.deflate(u))
        if actual(dest, not bt) != sig:
            raise ArithmeticError(("target", sig, h, dest))
        st["both"] += 1


def audit(mode="fixed", first=10, count=2, seed=631, full=0, size=88):
    st = Counter()
    if mode == "bt":
        for t in src.corpus(first, count, seed):
            if (
                not all(t[1:])
                or any(c == ((0, ()),) or c == ((0, ()), (0, ())) for c in t)
                or len(tuple(_word(t))) > size
            ):
                continue
            h = g._encode(t)
            try:
                dc.least(True, h)
                check(h, True, st, full)
            except Exception:
                print("FAIL", show_bt(t), flush=True)
                raise
        return st

    def random():
        for z in graded_gate.samples(first, count, seed):
            yield z
            yield z + (z[-1] + 3,)
            for i in z[:-1]:
                if i + 3 >= 8:
                    yield z + (i + 3,)

    for h in src.candidates((4, first), count) if mode == "fixed" else random():
        if not py.level_word((1, 2) + h):
            continue
        try:
            dc.least(False, h)
        except ValueError:
            continue
        try:
            check(h, False, st, full)
        except Exception:
            print("FAIL", h, flush=True)
            raise
    return st


if __name__ == "__main__":
    import sys

    print(audit(sys.argv[1], *map(int, sys.argv[2:])))

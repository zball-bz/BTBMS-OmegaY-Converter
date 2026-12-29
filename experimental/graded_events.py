"""正次行表，逐父取回、私人子树的作用域及普通 ε 叶的重标。"""

from __future__ import annotations

from collections import Counter
from itertools import groupby
from random import Random

from full import double_code as dc
from full import template_self as ts
from full import template_weak as tw
from full import template_y_weak as yy
from full import template_y_weak_epsilon as ep
from full import weak_y as w

from . import graded_letters as g
from . import graded_letters_checks as src


def relabel(bt, forest, mapping=None):
    """对已读出的全部次行树，在出现的每个普通尾上同时重标。"""
    names = set()

    def packet(p):
        if p == g.EMPTY:
            return p
        old = ep.cnf(p.v, ts.side(bt))
        names.update(ep.leaves(old))
        v = ep.restore_cnf(old, ts.side(bt), mapping) if mapping else p.v
        return g.Packet(tuple(tree(a) for a in p.kids), v)

    def tip(t):
        if t == g.DELTA.kids[0].tip:
            return t
        if t.k % 2:
            rows, body = t.core
            return g.Tip(
                t.k,
                (tuple((p, packet(v)) for p, v in rows), tuple(tree(x) for x in body)),
            )
        op = tw if bt else yy
        data = op.relabel(t.core, {v: packet(v) for v in op.names(t.core)})
        return g.Tip(t.k, data)

    def tree(t):
        return g.Tree(tip(t.tip), packet(t.low))

    out = tuple(map(tree, forest))
    return tuple(sorted(names)), out


def audit_rows(y, a, st):
    tab = g.WriteTable(a[:1])
    for i in range(1, len(a)):
        row = [()] * i
        prev = ()
        prev_parent = i
        tab.flush()
        for p, group in groupby(a.rr[i], key=lambda x: x[1]):
            hs = tuple(h for h, _ in group)
            assert p < prev_parent
            assert hs[-1] == a[i][p]
            assert hs == tuple(h for h, k in tab.profs[p].through(a[i][p]) if prev < h)
            g.grant(tab, row, p, hs[-1])
            prev_parent = p
            prev = hs[-1]
            st["groups"] += 1
            st["events"] += len(hs)
            st["high"] += sum(w.degree(h) > 0 for h in hs)
        assert tuple(row) == a[i]
        tab.append(tuple(row))
        st["rows"] += 1


def audit_private(y, a, st):
    for i, m in a.owner.items():
        if i in a.plus:
            st["plus"] += 1
            continue
        st["private"] += 1
        h = a.low[i]
        assert w.root(h) == m
        assert all(a[t][i] <= g.L for t in range(i + 1, a.end[i]))
        for u, z in a.raw[i]:
            assert a[u][i] == g.L
            assert a[u][m] == g.high_event(h, 1)
            assert all(a[t][m] <= g.B for t in range(u + 1, z))
            if z > u + 1 and a[u + 1][m] == g.B:
                assert len(a.raw[i]) == 1 and z == u + 2 and a[u + 1][2] == g.B
                st["iso"] += 1
            if z < a.end[i]:
                assert z not in a.owner
            st["private_children"] += 1
            st["private_inside"] += z - u - 1
        path = (2,) + tuple(j for j in range(3, i) if a[j][2] >= g.P and a[i][j] >= g.B)
        assert path[-1] == m
        H = g.price(y, a, i, path)
        d, body = g.split(H)
        assert d == a.ownD[i] - 1
        assert g.packets(False, body, g.highest(len(path))) <= 0
        if i in a.omit:
            st["unwritten"] += 1
    for i, m in a.mark.items():
        if i in a.omit:
            continue
        path = (2,) + tuple(j for j in range(3, i) if a[j][2] >= g.P and a[i][j] >= g.B)
        assert m in path
        qty = g.amount(y, a, i, path)
        bound = m
        for p, f in qty:
            assert p <= bound and p in path
            if i in a.owner and i not in a.plus:
                assert p < m
            bound = p
            st["residual"] += 1


def audit_head(h, st, rename=True):
    y = (1, 2) + h
    a = g.prepare(y)
    audit_rows(y, a, st)
    audit_private(y, a, st)
    f = g.yread(h)
    names = ts.leaves(False, h)
    shift = {x: ts.epsilon(False, 1 + 2 * i) for i, x in enumerate(names)}
    old, moved = relabel(False, f, shift)
    assert old == names
    assert g.ywrite(f) == h
    if rename and names:
        u = ts.rename(False, h, shift)
        assert g.yread(u) == moved
        assert g.ywrite(moved) == u
        st["renamed"] += 1
        st["leaves"] += len(names)
    st["inputs"] += 1


def heads(words, rename=1):
    st = Counter()
    seen = set()
    for h in words:
        if h in seen or not ts.stable(False, h):
            continue
        try:
            dc.least(False, h)
        except ValueError:
            continue
        try:
            audit_head(h, st, rename)
        except Exception:
            print("FAIL", h, st, flush=True)
            raise
        seen.add(h)
    return dict(st)


def enum(first=10, depth=2, rename=1):
    return heads(src.candidates((4, first), depth), rename)


def sample(first=12, depth=8, count=300, seed=952, limit=800):
    rng = Random(seed)

    def cases():
        for _ in range(count):
            h = (4, rng.randint(9, first))
            for _ in range(depth - 2):
                bound = min(limit, src.maximum(h) or 2 * h[-1] + 1)
                if bound < 8:
                    break
                old = rng.choice(h[1:])
                z = [
                    h[-1] + 1,
                    old,
                    old + 1,
                    old + 2,
                    bound,
                    rng.randint(8, bound),
                    rng.randint(8, bound),
                ]
                h += (rng.choice([k for k in z if k <= bound]),)
                yield h

    return heads(cases())


if __name__ == "__main__":
    import sys

    opt, *args = sys.argv[1:]
    print({"sample": sample, "enum": enum}[opt](*map(int, args)))

"""多处老名回填与任意早期项入口的复核。"""

from collections import Counter
from itertools import combinations_with_replacement

from full import calibrated, strong
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, parse_bt

from . import root_ancestry as an
from . import root_levels as lv
from . import root_release as rel


def _choices(depth, parent, width, copies):
    for l in range(1, width + 1):
        for amounts in combinations_with_replacement(range(1, depth + 1), l):
            P = tuple(reversed(amounts))
            for p in range(1, parent + 1):
                for k in range(1, copies + 1):
                    for vals in combinations_with_replacement(range(p + 1), k):
                        if vals.count(0) > 1:
                            continue
                        yield an.Ancestry(an.Source(P, p, tuple(reversed(vals))))


def audit(
    degree=2, parent=2, width=2, copies=2, *, steps=2, turns=2, max_length=72, each=1
):
    counts = Counter()
    cases = {}

    def add(g, t, y, body=None, word=None):
        _need = bt_standard(t) and strong.standard(y)
        assert _need and an.read_bt(t) == (g, body) and an.read_raw(y) == (g, word)
        if each and not len(cases) % each:
            z = rel._normalized(y)
            assert an.to_bt(z) == t and an.to_y(t) == z and calibrated.compatible(z, t)
            counts["verified"] += 1
        assert t not in cases
        cases[t] = y

    def walk(g):
        t, y = g.bt(), g.raw()
        if len(y) > max_length:
            counts["long"] += 1
            return
        add(g, t, y)
        counts["nodes"] += 1
        q = g.path[-1][1] if g.path else g.base.current
        if not q:
            for body in (lv.I, lv.I * 2, parse_bt("(0)(1)")):
                word = rel.to_y(body)
                add(g, g.bt(body), g.raw(word), body, word)
                counts["inside"] += 1
            return
        if len(g.path) >= turns:
            return
        for n in range(int(bool(g.path)), steps):
            a, z = g.branch(n)
            assert wy.step(y, n, check=False) == z
            assert bt_step(t, n) < a < bt_step(t, n + 1)
            counts["branches"] += 1
            for e in range(q):
                walk(g.lower(n, e))

    for g in _choices(degree, parent, width, copies):
        walk(g)
    out = [cases[k] for k in sorted(cases)]
    assert all(a < b for a, b in zip(out, out[1:]))
    counts["all"] = len(cases)
    return counts


def deep():
    x = an.Ancestry(an.Source((2, 1), 4, (4, 4)))
    for n, e in ((0, 3), (1, 2), (1, 1), (1, 0)):
        b, y = x.branch(n)
        assert wy.step(x.raw(), n, check=False) == y
        assert bt_step(x.bt(), n) < b < bt_step(x.bt(), n + 1)
        x = x.lower(n, e)
    q = x.bt()
    y = x.y()
    assert an.to_y(q) == y and an.to_bt(y) == q
    return len(y)


if __name__ == "__main__":
    print(deep())
    print(audit())

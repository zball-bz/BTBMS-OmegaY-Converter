"""升两行族的原数表、位移、语法、逆参数与整段次序。"""

from __future__ import annotations

from collections import Counter

from full import template_self as ts
from full.embedding import bt_standard
from low.native_bt import show_bt

from . import flat_shift as f
from . import graded_letters as g
from . import graded_static as ph
from . import high_slice as h
from . import naked_reverse as r
from .high_slice_checks import limit


def extend(y, k, cap):
    yield y
    if not k:
        return
    for t in range(2, min(cap, limit(y)) + 1):
        yield from extend(y + (t,), k - 1, cap)


def audit(first, cap=27, maxlen=6, lo=2, hi=None, full=0):
    """固定第二位。按第三位的整数区间分批，只有从 2 开始的批含两位词。"""
    prev = ()
    st = Counter()
    target = g.get(False)

    def test(y):
        nonlocal prev
        try:
            u = h.compact(h.read(y, check=False, stats=st))
            b = f.apply(u, True)
            assert f.apply(b) == u
            assert r.short(u, lifted=True) == y
            assert b > prev, ("order", y, b, prev)
            t = f.expand(b)
            assert bt_standard(t)
            if full or len(y) < maxlen:
                q = ts.witness(False, y)
                z = g.yread(q)
                v = g._decode(g.bwrite(tuple(target.tree(a, 0) for a in z)))
                assert v == f.expand(u)
                assert ph.upper(t) == v and ph.inflate(t) == v
                assert t == g._decode(target.head(q))
                assert r.cofinal_source(t, check=False) == y
                st["full"] += 1
            if len(y) <= 4:
                z = h.up_word(y)
                assert g.invert(t) == z and g.predict(z) == t
                st["crown"] += 1
            prev = b
            st["terms"] += 1
        except Exception:
            print("FAIL", y, show_bt(f.expand(prev)), flush=True)
            raise

    a = (1, first)
    if lo == 2:
        test(a)
    for i in range(lo, min(hi or cap, cap, limit(a)) + 1):
        for y in extend(a + (i,), maxlen - 3, cap):
            test(y)
        print("done", i, st["terms"], flush=True)
    print("LAST", prev)
    return st


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))

"""从任意满足中间表前四项的候选出发。把根界的真假和局部读回分别检验。"""

from __future__ import annotations

from collections import Counter

from full import double_code as dc
from full import template_self as s
from full import template_weak as tw
from full.embedding import bt_standard
from low.native_bt import parse_bt, show_bt

from . import graded_letters as g
from . import graded_scope as scope
from . import graded_static as ph
from . import graded_support as sup
from . import physical_image as img
from . import physical_low_image as low_image
from . import physical_reverse_checks as rev
from .domain_checks import extend


def accepted(t, extra, st):
    st["visited"] += 1
    try:
        tuple(rev.cells(t))
    except (IndexError, ValueError):
        return
    st["shape"] += 1
    try:
        rev.scan(t, Counter())
    except (IndexError, ValueError):
        pass
    else:
        st["local"] += 1
        yield t
    if extra:
        for v in extend(t):
            yield from accepted(v, extra - 1, st)


def admitted(bt, h):
    try:
        dc.least(bt, h)
    except ValueError:
        return False
    return True


def inner(bt, Z, m):
    found = []
    for tip in sup.doubles(bt, Z):
        f, calls = sup.check_tip(bt, tip, m)
        found.append(f)
    return max(found, default=())


def check(t, r, h, st, relabel=False):
    m = len(s.leaves(True, h))
    assert ph.upper(t, True) == r
    b = img.supports(r)
    assert b == bt_standard(r)
    a = ((),) + ph.low(t[1:])
    low_image.check_low(a, st)
    Z = g.bread(g._encode(a))
    assert a == g._decode(g.bwrite(Z))
    assert ph.low(a[1:], True) == t[1:]
    f = inner(True, Z, m)
    assert b == (f < h), ("fresh BT", h, f, b)
    if f:
        st["dual"] += 1
    W = tuple(g.get(True).tree(v, m) for v in Z)
    scope.Scope(Counter()).apply(W)
    y = g.ywrite(W)
    assert g.yread(y) == W
    assert tuple(g.get(False).tree(v, m) for v in W) == Z
    d = inner(False, W, m)
    assert b == (d < y), ("joint", b, h, f, y, d)
    assert b == s.stable(False, y) == admitted(False, y), ("fresh Y", b, y, d)
    if b:
        assert g.get(True).head(h) == y and g.get(False).head(y) == h
        st["true"] += 1
    else:
        st["negative"] += 1
    if m:
        st["named"] += 1
        if relabel:
            rb = {s.epsilon(True, i): s.epsilon(True, 2 * i + 1) for i in range(m)}
            ry = {s.epsilon(False, i): s.epsilon(False, 2 * i + 1) for i in range(m)}
            h1 = s.rename(True, h, rb)
            r1 = g._decode(h1)
            W1 = g.bread(g._encode(ph.inflate(r1)))
            y1 = g.ywrite(tuple(g.get(True).tree(v, 2 * m) for v in W1))
            assert y1 == s.rename(False, y, ry)
            assert img.supports(r1) == b
            st["shifted"] += 1
    st["tested"] += 1
    return y


def enter(t, st, out, relabel):
    v = ph.upper(t, True)
    assert ph.upper(v) == t
    if len(v) < 2 or any(c in (g.bare(0), g.bare(0, 0)) for c in v[1:]):
        return
    h0 = g._encode(v)
    if s.last_bare(True, h0):
        return
    assert s.stable(True, h0)
    for name in tw.names(s.raw(True, h0)):
        assert bt_standard(name)
    h = sup.canonical(True, h0)
    r = g._decode(h)
    u = ph.upper(r)
    assert g._encode(u) == sup.canonical(True, g._encode(t))
    st["raw kind"] += 1
    if h in out:
        return
    out[h] = check(u, r, h, st, relabel)


def audit(extra=6, base="(0)", relabel=0):
    st = Counter()
    out = {}
    for t in accepted(parse_bt(base), extra, st):
        try:
            enter(t, st, out, relabel)
        except Exception:
            print("FAIL", show_bt(t), flush=True)
            raise
    prev = ()
    for h, y in sorted(out.items()):
        if not prev < y:
            raise ValueError(("order", h, y, prev))
        prev = y
    return st


if __name__ == "__main__":
    import sys

    print(
        audit(
            int(sys.argv[1]),
            sys.argv[2] if len(sys.argv) > 2 else "(0)",
            int(sys.argv[3]) if len(sys.argv) > 3 else 0,
        )
    )

"""以实表复核最高纯界、直接返回上界、投影首段和每个逆移的可用判据。"""

from collections import Counter

from full import template_self as ts
from low.native_bt import _copy, _key, _word, show_bt

from . import graded_gate, graded_support
from . import graded_letters as main
from . import graded_letters_caps as g
from . import graded_named as names
from . import graded_preledger as pl
from . import graded_static as ph
from . import pulse_caps as p


def first(t, i, q, st):
    """只查已经做完最高档的状态。"""
    r = ph.line(t[i], q)
    if r.mark:
        x, b, R = r.mark
        if R:
            assert i + 1 < len(t) and g.target(b, x, R, q, q + 1, True) <= t[
                i + 1
            ] <= g.target(b, x, R, q, q + 1)
        if i + 1 < len(t) and t[i + 1][0][0] == q:
            assert p._force(t[i + 1], q, q + 1) <= b
        st["marks"] += 1
    else:
        s = g.pure_top(t, i, q, r)
        if s:
            assert t[i + 1] == p.term(q, q + 1, s), ("highest", q, s)
            st["pure"] += 1
            if i + 2 < len(t) and t[i + 2][0][0] == q + 1:
                C = p._force(t[i + 2], q + 1, q + 2)
                assert C[0] <= s[0], ("pure limit", q, C, s)
                if C > s:
                    st["pure_body"] += 1


def check(t, i, q, s, chains, stage, st, ready=False):
    if s <= p.BASE or not all(g.earlier(h, q) for h in s):
        return
    j = p._high(t, i + 1, q, s, q - i)
    if j >= len(t) or t[j][0][0] != q:
        return
    r = t[j]
    y = q + j - i
    if s != p._force(r, q, y):
        return
    A = t[i + 1 : j]
    info = ph.line(t[i], q)
    if not info.mark and s == g.pure_top(t, i, q, info):
        assert not A
        return
    R = ph.port(t[i], q, s)
    if R is None:
        return
    W = g.target(s, q, R, q, y)
    assert r <= W
    if r != W:
        return
    V = t[j + 1 : p._high(t, j + 1, y, s, q - i)]
    st[stage] += 1
    if V:
        st[stage + "_body"] += 1
    moved = _copy(V, y, q + 1 - y)
    temp, hit = ph._first(moved, q)
    u = ph.close(temp, chains[: q + 1])
    P = ph.cover(A, q, s, chains[: q + 1])
    if not ready:
        assert _key(V, y) <= _key(A, q), ("raw return", q, y, s)
        assert u <= A, ("projection", q, y, s)
        if P != A and V:
            st["both"] += 1
        if hit:
            st["old"] += 1
    else:
        assert P == A
        Z = ph.cover(u, q, s, chains[: q + 1])
        assert Z <= A, ("incompatible", q, y, s)
        if u > A:
            ins = ph.intro(u, q, s, R, y, chains[: q + 1])
            Y = t[j : ph._end(t, j + 1, y)]
            assert ins <= Y, ("lift", q, y, s)


def scan(f, st, a=(), stage="top", ready=False):
    for i, C in enumerate(f):
        q = len(a)
        a = ph.append(a, C) if q else names.ROOT
        if a[q]:
            first(f, i, q, st)
            j = i + 1
            while j < len(f) and f[j][0][0] == q:
                y = q + j - i
                s = p._force(f[j], q, y)
                check(f, i, q, s, a, stage, st, ready)
                j = ph._end(f, j + 1, y)
        for _, h in C:
            if h:
                scan(h, st, a, stage, ready)


def inspect(t, st):
    a = ph.wave(t, None, False)
    scan(a, st)
    op = ph.act

    def guard(t, i, q, s, chains, back):
        check(t, i, q, s, chains, "undo" if back else "at", st, back)
        return op(t, i, q, s, chains, back)

    ph.act = guard
    try:
        v = ph.post(a)
        scan(v, st, stage="post", ready=True)
        w = ph.post(v, True)
        assert w == a
        assert ph.wave(w, None, True) == t
    finally:
        ph.act = op


def audit(d=1, n=100, seed=410, mode=0, limit=85):
    st = Counter()
    for t in pl.cases(d, n, seed, mode):
        if not all(t[1:]) or len(tuple(_word(t))) > limit:
            continue
        try:
            inspect(t, st)
        except Exception:
            print("failed", show_bt(t), flush=True)
            raise
        st["terms"] += 1
    return st


def from_words(firstdigit, n, seed):
    st = Counter()
    for item in graded_gate.samples(firstdigit, n, seed):
        try:
            h = graded_support.canonical(False, item)
            tree = main.yread(h)
            m = len(ts.leaves(False, h))
            z = main._decode(
                main.bwrite(tuple(main.get(False).tree(a, m) for a in tree))
            )
            v = ((),) + ph.low(z[1:], True)
            scan(v, st, stage="post", ready=True)
            w = ph.post(v, True)
            scan(w, st)
            t = ph.wave(w, None, True)
            assert ph.inflate(t) == z
        except Exception:
            print("failed", item, flush=True)
            raise
        st["terms"] += 1
    return st


if __name__ == "__main__":
    import sys

    fn = from_words if sys.argv[1] == "y" else audit
    print(fn(*map(int, sys.argv[2:])))

"""枚举每件价的首双宿主列以外至多 n 笔的单根表。上端重标用于覆盖所有自然次数。"""

from __future__ import annotations
from collections import Counter

from low.native_bt import show_bt
from full.embedding import bt_standard
from full import grades as gr, grade_order as go
from experimental import graded_static as g

if __package__:
    from .physical_reverse_checks import cells, scan
    from .physical_image import supports, place
else:
    from physical_reverse_checks import cells, scan
    from physical_image import supports, place


def add(f, D, base=0, nested=False):
    """向压缩词中加一枚实付款，同时指定这枚付款首部的双宿主列数。"""
    z = base + len(f)
    for a in range(max(0, base - 1), z):
        for d in range(1 + D):
            if nested and not f and d:
                continue
            yield f + (((a, (d, ())),),)
    if not f or not f[-1]:
        return
    c = f[-1]
    a, (d, h) = c[-1]
    for p in range(a + 1):
        if nested and p == base - 1:
            continue
        for k in range(1 + D):
            yield f[:-1] + (c + ((p, (k, ())),),)
    if nested and a == base - 1 or not h and d == D:
        return
    for v in add(h, D, z, True):
        yield f[:-1] + (c[:-1] + ((a, (d, v)),),)


def candidates(f, n, D, st, canonical):
    if not n:
        return
    for v in add(f, D):
        st["seen"] += 1
        gap = 0
        if canonical:
            S = {(m + 1) // 2 for m in go.marks(v)} | {0}
            gap = max(S) + 1 - len(S)
            if gap > n - 1:
                continue
        try:
            t = gr.decode(v)
            tuple(cells(t))
        except (ValueError, IndexError):
            continue
        if not gap:
            yield t
        if n > 1:
            yield from candidates(v, n - 1, D, st, canonical)


def audit(n=4, pairs=0, strict=1):
    D = 2 * n if pairs else n
    st = Counter()
    prev_B = prev_U = None
    for t in candidates(((),), n, D, st, not pairs):
        st["terms"] += 1
        try:
            if bt_standard(t):
                st["std"] += 1
                u = g.upper(t)
                if strict:
                    scan(u, Counter(), "start")
                assert g.upper(u, True) == t
                if prev_B:
                    assert prev_B < u
                prev_B = u
            try:
                scan(t, Counter(), "start")
            except (ValueError, IndexError):
                continue
            st["rel"] += 1
            v = g.upper(t, True)
            assert g.upper(v) == t
            assert supports(v) == bt_standard(v)
            if not supports(v):
                if strict:
                    assert bt_standard(place(v))
                st["relative_only"] += 1
            if prev_U:
                assert prev_U < v
            prev_U = v
        except Exception:
            print("failed", n, D, st, show_bt(t), flush=True)
            raise
    return dict(st)


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))

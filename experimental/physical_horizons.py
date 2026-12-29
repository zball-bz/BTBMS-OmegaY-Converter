"""在每一实际出现进入及根内各次复原以后，核对不同实时间的旧底体上界。"""

from __future__ import annotations

from bisect import bisect_right
from collections import Counter

from experimental import graded_letters_caps as c
from experimental import graded_static as g
from experimental import pulse_caps as p
from experimental.move_caps import _end
from low.native_bt import _key, show_bt

if __package__:
    from .physical_reverse_checks import Node, Outside, b_test, returns
else:
    from physical_reverse_checks import Node, Outside, b_test, returns


class History:
    def __init__(self, v):
        self.v = v
        self.key = [()]
        self.body = [v.body]

    def add(self, s, A):
        assert s > self.key[-1]
        self.key.append(s)
        self.body.append(A)

    def before(self, Q):
        return self.body[bisect_right(self.key, Q) - 1]


def node(t, i, paths):
    z = len(paths) - 1
    V = t[i]
    B = t[i + 1 : _end(t, i + 1, z)]
    l = g.line(V, z)
    active = bool(paths[z])
    return Node(
        z,
        V,
        tuple(p.weights(V, z)),
        B,
        l.mark if active else None,
        c.pure_top(t, i, z, l) if active and l.open else None,
        paths,
    )


def visit(t, st, stack=(), hist=(), paths=(), trace=False, strict=False):
    i = 0
    while i < len(t):
        r = t[i]
        paths = g.append(paths, r) if paths else g.names.ROOT
        v = node(t, i, paths)
        b_test(v, stack, st)
        matches = []
        for x, Q, j, late, needed in returns(v, stack):
            if not x.x and Q <= p.BASE:
                continue
            if not needed and not strict:
                continue
            if x.mark and x.mark[1] == Q or x.pure == Q:
                continue
            matches.append((x, Q, j, late, needed))

        def test(s, B):
            for x, Q, j, late, needed in matches:
                U = hist[x.x].before(max(s, Q))
                if _key(B, v.x) > _key(U, x.x):
                    print(
                        "failed-clock",
                        x.x,
                        v.x,
                        j,
                        late,
                        needed,
                        show_bt((x.c, v.c)),
                        show_bt(B),
                        show_bt(U),
                        hist[x.x].key,
                        "price",
                        s,
                        Q,
                        flush=True,
                    )
                    raise Outside("clock")
                st["time"] += 1
                if U != hist[x.x].body[-1]:
                    st["prior"] += 1
                if s:
                    st["steps"] += 1
                if late:
                    st["late"] += 1
                if not needed:
                    st["extra"] += 1

        test((), v.body)
        hx = History(v)

        def step(old, i, q, s, new, a, back):
            H = new[i + 1 : _end(new, i + 1, q)]
            hx.add(s, H)
            st["moves"] += 1
            test(s, H)

        t = g.local_pass(t, i, paths, True, step)
        hist += (hx,)
        stack += (v,)
        if any(h for _, h in r):
            u = tuple(
                (a, visit(h, st, stack, hist, paths, trace, strict)) if h else (a, h)
                for a, h in r
            )
            if u != r:
                t = t[:i] + (u,) + t[i + 1 :]
        i += 1
    return t


def audit(d=2, n=160, seed=865, mode=0, strict=False):
    from experimental.graded_preledger import cases
    from full.embedding import bt_standard

    st = Counter()
    for b in cases(d, n, seed, mode):
        if not b or not all(b[1:]) or not bt_standard(b):
            continue
        try:
            t = g.upper(b)
            W = visit(t, st, strict=bool(strict))
            assert W == g.post(t, True)
            assert g.wave(W, None, True) == b
            st["words"] += 1
        except Exception:
            print("input", show_bt(b), flush=True)
            print("top", show_bt(t), flush=True)
            raise
    return dict(st)


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))

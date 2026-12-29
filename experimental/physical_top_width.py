"""在最高档的真实调用位置核对每个旧目标的字数界，包括随后消失的出现。"""

from __future__ import annotations

from collections import Counter

from experimental import graded_preledger
from experimental import graded_static as g
from experimental import pulse_caps as p
from low.native_bt import _key, _word, show_bt

if __package__:
    from .physical_reverse_checks import cells, returns
else:
    from physical_reverse_checks import cells, returns


class Outcome:
    def __init__(self, v):
        def apply(t):
            return g.layer(t, v.path, None, True) if t else t

        self.row = tuple((u, apply(h)) for u, h in v.c)
        self.start = apply(v.body)
        self.done = (
            g.top_step((self.row,) + self.start, 0, v.x, True)[1:]
            if v.path[v.x]
            else self.start
        )
        self.first = _key(self.start, v.x)
        self.last = _key(self.done, v.x)


def size(t):
    return sum(1 for _ in _word(t))


def visit(t, st):
    # 同一个物理号在不同内层可重复，用本次实栈记录的对象区别。
    obs = {}
    for z, stack in cells(t):
        a = obs[id(z)] = Outcome(z)
        for x, Q, j, late, needed in returns(z, stack):
            b = obs[id(x)]
            if Q > p.BASE:
                newQ = tuple(p.weights(a.row, z.x))[j]
                k = next(
                    (
                        k
                        for k, C in enumerate(b.done)
                        if C[0][0] == x.x and p._force(C, x.x, x.x + k + 1) < newQ
                    ),
                    len(b.done),
                )
                left = size(a.done)
                right = size(b.done[:k])
                assert left <= right, ("width", x.x, z.x, j, left, right)
                st["width"] += 1
                if left and left == right:
                    st["equal_width"] += 1
            if not needed or (not x.x and Q <= p.BASE):
                continue
            if x.pure == Q or (x.mark and x.mark[1] == Q):
                continue
            assert a.first <= b.first, ("before", x.x, z.x, j)
            assert a.last <= b.last, ("after", x.x, z.x, j)
            st["order"] += 1
            if z.mark and z.mark[1] <= Q:
                kind = "equal" if z.mark[1] == Q else "lower"
                if not late:
                    kind += "_early"
                st[kind] += 1
                if a.done > a.start:
                    st[kind + "_moved"] += 1
    st["words"] += 1


def audit(d=3, n=370, seed=610, mode=0):
    from full.embedding import bt_standard

    st = Counter()
    for b in graded_preledger.cases(d, n, seed, mode):
        if not b or not all(b[1:]) or not bt_standard(b):
            continue
        try:
            visit(g.wave(b, None, False), st)
        except Exception:
            print("failed BT", show_bt(b), flush=True)
            raise
    return dict(st)


def from_words(firstdigit=10, n=605, seed=5351):
    from experimental import graded_gate, graded_support
    from experimental import graded_letters as l
    from full import template_self as ts

    if __package__:
        from .physical_horizons import visit as clocks
        from .physical_reverse_checks import reverse
    else:
        from physical_horizons import visit as clocks
        from physical_reverse_checks import reverse
    st = Counter()
    time = Counter()
    status = Counter()
    for item in graded_gate.samples(firstdigit, n, seed):
        try:
            h = graded_support.canonical(False, item)
            count = len(ts.leaves(False, h))
            trees = tuple(l.get(False).tree(a, count) for a in l.yread(h))
            out = l._decode(l.bwrite(trees))
            v = ((),) + g.low(out[1:], True)
            top = clocks(v, time)
            visit(top, st)
            b = reverse(v, status)
            assert g.wave(top, None, True) == b
            assert g.inflate(b) == out
        except Exception:
            print("failed Y", item, flush=True)
            raise
    return dict(st), dict(time), dict(status)


if __name__ == "__main__":
    import sys

    entry = from_words if sys.argv[1] == "y" else audit
    print(entry(*map(int, sys.argv[2:])))

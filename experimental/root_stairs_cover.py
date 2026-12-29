"""不同次数、旧名和闭材料的末裸真步覆盖检查。"""

from __future__ import annotations

from collections import Counter
from random import Random

from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import _word, bt_step

from . import root_material_cover as mc
from .graded_packets import Var
from .mixed_roots import Chart, Row, thin
from .root_stairs import Stairs
from .strong_anchors import K


class Thin(Var):
    def bare(self):
        return ((),)

    def cost(self, j, h):
        if not h or h == self.minimum(j):
            return super().cost(j, h)
        w = super().cost(j, h)
        if w and w[0] == ():
            return w + ((),)
        return w


def start(head, r, n, check=False):
    x = len(head) + 1
    grades = [0]
    part = [(0, None)]
    names = {}
    a = (1, 2)
    b = [()]
    for j in range(2, r):
        m = 2**j
        a += (m,)
        for i, c in enumerate(head, 1):
            d = c.d
            if j == 2:
                grades.append(-1 - d)
                part.append((i, None))
            a += (2 * m + 1 + d,)
            if c.named:
                if j == 2:
                    b.append(((0, K(i, i) * d + K(i, 0)),))
                    part.extend([(None, None)] * 2)
                    grades.extend((d, d))
                a += (3 * m + 2 + d, 7 * m // 2 + 3 + d)
            else:
                z = thin(c.material)
                q = mc.fee(z)
                names[q] = z
                h = mc.height(d, i, q)
                if j == 2:
                    b.append(((0, h),))
                if z:
                    a += (3 * m + 2 + d,)
                    if j == 2:
                        part.append((i, h))
                        grades.append(d)
    b.append(((0, ()),) * r)
    b = tuple(b)
    assert bt_standard(b)
    a = w.step(a + (2**r,), n, check=False)
    t = bt_step(b, n + r - 1)
    loc = [(0,), (x,)]
    for k in range(2, n + r):
        for j, h in part:
            if j is None:
                loc.append(None)
            elif h is None:
                loc.append((k * x + j,))
            else:
                loc.append(mc.closed_slot((k * x + j,), 0, h))
    u = mc.View(Thin((0, 0) + tuple(grades) * (n + r - 2), a, t, loc), names)
    if check:
        assert u.raw() == w.step(Stairs(Chart(head), r).raw(), n, check=False)
    return u


def run(d, N, seed=8143):
    rng = Random(seed)
    vals = (None, None, (), (1,), (1, 1), (1, 2), (1, 2, 1), (1, 2, 3))
    st = Counter()
    for i in range(N):
        r = rng.randint(3, 6)
        root = Row(d, None)
        if rng.randrange(2):
            root = Row(d, rng.choice(vals))
        rows = [root] + [
            Row(rng.randint(0, d), rng.choice(vals)) for _ in range(rng.randint(1, 4))
        ]
        rows = tuple(sorted(rows, key=Row.key, reverse=True))
        n = rng.randrange(3)
        trace = []
        try:
            v = start(rows, r, n, i % 36 == 0)
            v.c.inspect(st)
            for _ in range(52):
                z = v.c
                if not z.Y:
                    break
                size = len(tuple(_word(z.B)))
                if size > 890:
                    break
                k = (
                    rng.choice((0, 0, 0, 0, 1, 1, 2))
                    if size < 235 and len(z.Y) < 55
                    else 0
                )
                trace.append(k)
                st["promote"] += z.promote().d != z.d
                v = v.step(k, st, check=not st["steps"] % 149 and size < 100)
                v.c.inspect(st)
        except Exception:
            print("FAIL", d, r, rows, n, trace, flush=True)
            raise
    print(d, st)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))

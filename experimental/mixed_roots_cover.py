"""独立次数、旧名和闭材料的混合真实下降。"""

from __future__ import annotations

from collections import Counter
from random import Random

from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import _word, bt_step, reachable

from . import root_material_cover as mc
from .graded_packets import Var
from .mixed_roots import Chart, Row
from .root_material import thin
from .root_packets import triplet
from .strong_anchors import K


def start(head, r, n, check=False):
    # 暂不允许横向弱尾。检查时逐点存入已换算的闭材料。
    v = Chart(tuple(head) + (Row(r, ()),))
    a = (1, 2, 4)
    b = [()]
    grades = [r]
    part = [(0, None)]
    names = {}
    for c in head:
        i = c.d
        x = len(b)
        grades.append(-1 - i)
        part.append((x, None))
        if c.named:
            b.append(((0, K(x, x) * i + K(x, 0)),))
            part.extend([(None, None)] * 2)
            grades.extend((i, i))
            a += triplet(i)
        else:
            z = thin(c.material)
            q = mc.fee(z)
            names[q] = z
            h = mc.height(i, x, q)
            b.append(((0, h),))
            a += (i + 9,)
            if z:
                a += (i + 14,)
                part.append((x, h))
                grades.append(i)
    x = len(b)
    b.append(((0, K(x, x) * r + (((x, ()),),)),))
    b = tuple(b)
    assert bt_standard(b)
    a = w.step(a + (r + 9,), n, check=False)
    z = bt_step(b, 2 * (n + 3))
    t = bt_step(z[:-1] + (z[-1][:-1] + ((0, ()),),), n + 2)
    if check:
        assert reachable(z, t)
    loc = [(0,), (x,)]
    for k in range(2, n + 3):
        for j, h in part:
            if j is None:
                loc.append(None)
            elif h is None:
                loc.append((k * x + j,))
            else:
                loc.append(mc.closed_slot((k * x + j,), 0, h))
    u = mc.View(Var((0, r) + tuple(grades) * (n + 1), a, t, loc), names)
    assert u.raw() == w.step(v.raw(), n, check=False)
    return u


def run(d, N, seed=8143):
    rng = Random(seed)
    vals = (None, None, (), (1,), (1, 1), (1, 2), (1, 2, 1), (1, 2, 3))
    st = Counter()
    for i in range(N):
        r = rng.randrange(d + 1)
        root = Row(d, None)
        if rng.randrange(2):
            root = Row(d, rng.choice(vals))
        rows = [root] + [
            Row(rng.randint(r, d), rng.choice(vals)) for _ in range(rng.randint(1, 4))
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

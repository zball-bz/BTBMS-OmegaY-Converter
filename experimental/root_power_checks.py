"""核对独立同根 K 的指数与闭材料，包括非标准的动作。"""

from __future__ import annotations

from collections import Counter
from random import Random

from convert import pair
from full import calibrated as ca
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step

from . import root_powers as p
from .root_packets import Packet


def trial(d, k, seed=8657, apply=False):
    rng = Random(seed)
    pool = [
        (),
        (1,),
        (1, 1),
        (1, 1, 1),
        (1, 2),
        (1, 2, 1),
        (1, 2, 2),
        (1, 2, 4),
        (1, 3),
    ]
    pool += [Packet(d, n, j).y() for n in (1, 2, 4) for j in (0, 1, 2)]
    top = p.limit(False, d)
    table = {t: pair("y", t)[1] for t in pool if t < top}
    st = Counter()
    joint = {}

    def add(y, b):
        assert not ca.compare(y, b), (y, b)
        if apply:
            assert pair("y", y, roundtrip=True)[1] == b
            assert pair("bt", b, roundtrip=True)[0] == y
        if b in joint:
            assert joint[b] == y
        joint[b] = y

    a = (1, 2, 4) + p.triplet(d)
    y = a + (d + 11,)
    assert normalize(y) == top
    sup = p.limit(True, d)
    assert bt_standard(sup)
    add(top, sup)
    for j in range(5):
        x = w.step(y, j, check=False)
        b = bt_step(sup, j)
        assert w.step(y, j + 1, check=False) == a + tuple(v + d + 8 for v in x[1:])
        assert bt_step(sup, j + 1) == p.power(d, (b,))
        st["outer"] += 1
    for l in range(k):
        w0 = tuple(
            sorted(rng.choices(tuple(table), k=rng.randrange(1, 5)), reverse=True)
        )
        v0 = tuple(map(table.get, w0))
        r = p.exponents(False, w0)
        end = rng.choice((None, None, (), (1,), (1, 1), (1, 2), (1, 3), 2, 3))
        z = table[end] if isinstance(end, tuple) else end
        y1 = p.build(False, d, w0, end)
        b1 = p.build(True, d, v0, z)
        assert p.read(False, d, y1) == (w0, end), (d, w0, end, y1)
        assert p.read(True, d, b1) == (v0, z)

        add(y1, b1)
        st["numbers"] += 1
        proxy = (1, 2, 4) + p.mark(d, r)
        q = p.raw(d, r + (1,))
        t = p.power(d, v0 + ((),))
        for i in range(3):
            yi = w.step(q, i, check=False)
            bi = bt_step(t, i)
            assert w.step(q, i + 1, check=False) == proxy + (d + 9,) + tuple(
                x + d + 13 for x in yi
            )
            assert bt_step(t, i + 1) == p.add_closed(d, p.power(d, v0), bi)
            if r[-1] != 1:
                a1 = w.step(proxy, i, check=False)
                assert a1 == (1, 2, 4) + p.mark(d, w.step(r, i, check=False))
            st["copies"] += 1
    assert list(sorted(joint.values())) == [joint[b] for b in sorted(joint)]
    assert len(set(joint.values())) == len(joint)
    st["pairs"] = len(joint)
    print(d, st)


if __name__ == "__main__":
    import sys

    trial(*map(int, sys.argv[1:]))

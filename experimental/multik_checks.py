"""多笔外名的冠、重放和单侧卸载。"""

from __future__ import annotations

from collections import Counter
from random import Random

from full import weak_y as y
from full.normal_y import normalize
from low.native_bt import bt_step

from . import multik as m


def checks(maxd=2, n=80):
    counter = Counter()
    rng = Random(32)
    for d in range(maxd + 1):
        for k in range(2, 6):
            m.check(d, k, 4)
            assert m.anchor(False, d, k) == normalize(
                m.basic(d, k, seal=True), shortcuts=False
            )
            z = m.infinity(d)
            assert normalize(z) == m.point(d, 2) + z[2:]
            counter["root"] += 1
        for bt in (False, True):
            step = bt_step if bt else y.step
            unit = () if bt else 1
            for k in range(2, 6):
                base = m.anchor(bt, d, k)
                next0 = m.anchor(bt, d, k + 1)
                atlas = [
                    (),
                    (unit,),
                    (unit, unit),
                    base,
                    step(next0, 0),
                    step(next0, 1),
                ]
                for i in range(n):
                    t = tuple(
                        sorted(rng.choices(atlas, k=rng.randint(0, 3)), reverse=True)
                    )
                    ds = (
                        None
                        if i % 3 == 0
                        else tuple(
                            sorted(
                                rng.choices(range(d + 1), k=rng.randint(0, 3)),
                                reverse=True,
                            )
                        )
                    )
                    w = m.build(bt, d, k, t, ds)
                    assert base <= w < next0
                    assert m.read(bt, d, w) == (k, t, ds)
                    assert m.branch_index(bt, d, w) == k
                    counter["bt" if bt else "y"] += 1
                    if ds and ds[-1]:
                        v = m.before(bt, d, k, t, ds)
                        assert m.read_before(bt, d, v) == (k, t, ds)
                        if not bt:
                            seq = ds[:-1] + (ds[-1] - 1,) * 2
                            u = m.build(bt, d, k, t, seq)
                            assert step(v, 2) == u
                        counter["negative"] += 1
    return counter


if __name__ == "__main__":
    print(checks())

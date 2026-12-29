"""对照同一低段的直接换算，检查 Γ 以上的形式树等级。"""

from __future__ import annotations

import random

from low import bridge

from . import fan_epsilon as ep
from . import fan_high as hi
from . import fan_medium as fm
from . import fan_tree as ft


def run():
    g0 = bridge.to_BT((1, 2, 4, 6, 8))
    h = (((), g0),)
    g = (((((), ()),), ()),)
    p = ft.value_bt(h, ())
    assert ft.compare_bt(p, g, ()) == 1
    assert ft.value_bt(g, ()) == g0
    assert hi.value_bt(hi.jump(hi.ZERO, hi.ONE), ()) == bridge.to_BT((1, 2, 4, 7))
    r = random.Random(15199)
    pool = [fm.ZERO, fm.ONE, fm.power(fm.ONE, ()), fm.jump(fm.ZERO, fm.ONE, fm.ONE)]
    for _ in range(110):
        a, b = r.sample(pool, 2)
        t = r.choice(
            [
                fm.power(a, r.choice(((), ep.ROOT))),
                fm.jump(fm.ZERO, fm.add(fm.ONE, a), b if b != fm.ZERO else fm.ONE),
                fm.add(a, b),
            ]
        )
        if len(str(t)) > 180 or t in pool:
            continue
        pool.append(t)
    for t in pool:
        y = fm.value_y(fm.map_degree(t, bridge.from_BT), ())
        b = bridge.to_BT(y)
        assert fm.degree_bt(b) == (t, ())
        assert fm.value_bt(t, ()) == b
    print(len(pool), "个正规等级在低段算法与两个方向上相符")


if __name__ == "__main__":
    run()

"""独立真支到包的首次覆盖。其余动作沿用 packet_cover。"""

from __future__ import annotations

from full import weak_y as w
from low.native_bt import bt_step, reachable

from .packet_cover import Chart, K
from .root_packets import Packet


def start(v: Packet, n: int, check=False):
    if v.limit or not v.leaves:
        raise ValueError("须有一枚直接普通叶")
    if n < 0:
        raise ValueError("支号要求自然数")
    d = v.d
    y0 = w.step(v.raw(), n, check=False)
    width = 2 * (n + 3)
    s = bt_step(v.bt(), width)
    x = v.m + v.leaves
    L = K(x, x) * d
    f = s[:-1] + (((0, L),) * width + ((0, ()),),)
    assert f == s if not d else f < s
    if check:
        assert reachable(s, f)
    H = bt_step(f, n + 2)
    loc = [(0,), (x,)]
    for i in range(2, n + 3):
        g = x * i
        loc.append((g,))
        for j in range(v.m):
            loc.extend([(g + j + 1,), None, None])
        loc.extend([(g + v.m + k + 1,) for k in range(v.leaves - 1)])
    assert len(H) == (n + 3) * x
    assert loc[-1] is None or loc[-1] == (len(H) - 1,)
    z = Chart(d, y0, H, loc)
    z.check()
    if check:
        assert reachable(s, H)
    return z

"""用已知的旧闭段独立核对相对算法，另验高对角分支。"""

from __future__ import annotations

from random import Random

from full import normal_y as ny
from full import weak_y as wy
from low import bridge, plain_y
from low.native_bt import bt_step, show_bt

from .chain_chi import ChiConverter, Point, RelativeChi


def test(n=40):
    rng = Random(4142)
    q = RelativeChi(
        Point((1,), bridge.Y_OMEGA, bridge.BT_OMEGA), bridge.to_BT, bridge.from_BT
    )
    seen = set()
    for side in (0, 1):
        for _ in range(n):
            t = q.X if not side else q.Z
            for k in range(8):
                if len(repr(t)) > 280:
                    break
                if not side and t <= q.A or side and t <= q.R:
                    break
                if t not in seen:
                    if side:
                        y = ny.normalize(t)
                        b = bridge.to_BT(y)
                    else:
                        b = t
                        y = bridge.from_BT(b)
                    assert q.reverse(y) == b and q.to(b) == y
                    seen.add(t)
                j = rng.randrange(3)
                t = wy.step(t, j, check=False) if side else bt_step(t, j)
    print("与旧闭段交叉", len(seen), "项")
    s = ChiConverter()
    pairs = set()
    for seq in ((1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)):
        q = s.zone(seq)
        print(plain_y.show_y(q.end), "↔", show_bt(q.X))
        assert s.from_BT(q.X) == q.end and s.to_BT(q.end) == q.X
        pairs.add((q.X, q.end))
        for j in range(5):
            b = bt_step(q.X, j)
            y = ny.normalize(wy.step(q.Z, j, check=False))
            assert q.to(b) == y and q.reverse(y) == b
            pairs.add((b, y))
            if j and j <= 2:
                for m in range(3):
                    u = bt_step(b, m)
                    v = q.to(u)
                    assert q.reverse(v) == u
                    pairs.add((u, v))
    assert sorted((y, b) for b, y in pairs) == [(y, b) for b, y in sorted(pairs)]
    print("高段双向", len(pairs), "对")


if __name__ == "__main__":
    test()

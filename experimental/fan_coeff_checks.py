"""对照多笔旧分列和按直接子树选分点的新解释，另测跨层别名。"""

from itertools import combinations_with_replacement, product

from full import common as cm
from full import normal_y as ny
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step

from . import fan_coeff as c
from . import fan_prices as old
from . import fan_prices_checks as old_checks


def overlap():
    pts = set()
    for m in range(3):
        pts.update(old_checks.trees(bt_step(old.cap(cm.U), m + 1), 2))
    diff = 0
    for b in sorted(pts):
        _, g, t = old.surface(b)
        before = old.materialize(cm.Y_U, g, t, old.convert)
        _, g, t = c.surface(b)
        after = c.materialize(cm.Y_U, g, t, c.convert)
        if before != after:
            assert ny.normalize(before) == ny.normalize(after)
            diff += 1
    print("对照", len(pts), "原始词有差异但归约一致", diff)
    assert (len(pts), diff) == (3685, 128)


def children(b):
    t = len(b)
    key = (((t, ()), (0, ())),)
    for n in (1, 2):
        for slots in combinations_with_replacement(range(len(cm.U), t), n):
            for weights in product(((), key, key + key, key + (((t, ()),),)), repeat=n):
                if any(
                    slots[i] == slots[i + 1] and weights[i] > weights[i + 1]
                    for i in range(n - 1)
                ):
                    continue
                yield b + (tuple(reversed(tuple(zip(slots, weights)))),)


def trees(b, n=2):
    yield b
    if n:
        for z in children(b):
            if bt_standard(z):
                yield from trees(z, n - 1)


def test():
    overlap()
    pts = set()
    for m in (1, 2):
        pts.update(trees(bt_step(c.cap(cm.U, 15), m)))
    prev = ()
    for b in sorted(pts):
        y = c.convert(b)
        assert prev < y and wy.standard(y)
        prev = y
    print("双回填单元等价及保序", len(pts))
    assert len(pts) == 3342


if __name__ == "__main__":
    test()

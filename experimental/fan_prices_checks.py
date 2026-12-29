"""同列多笔回填价的有序表检查。"""

from itertools import combinations_with_replacement, product

from full import common as cm
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step

from .fan_prices import cap, convert, reverse


def children(b, limit=3):
    t = len(b)
    key = (((t, ()), (0, ())),)
    for n in range(1, limit + 1):
        for slots in combinations_with_replacement(range(len(cm.U), t), n):
            for weights in product(((), key), repeat=n):
                if any(
                    slots[i] == slots[i + 1] and weights[i] > weights[i + 1]
                    for i in range(n - 1)
                ):
                    continue
                yield b + (tuple(reversed(tuple(zip(slots, weights)))),)


def trees(b, n=2):
    yield b
    if n:
        for c in children(b):
            if bt_standard(c):
                yield from trees(c, n - 1)


def test():
    pts = set()
    for m in range(3):
        t = bt_step(cap(cm.U), m + 1)
        pts.update(trees(t, 2))
    prev = ()
    cnt = 0
    for k, b in enumerate(sorted(pts)):
        assert cm.is_fixed_bt(b)
        y = convert(b)
        assert y > prev and wy.standard(y)
        prev = y
        if k % 909 == 0:
            assert reverse(y) == b
            cnt += 1
    print("标准表", len(pts), "反查", cnt)
    assert len(pts) == 3685


if __name__ == "__main__":
    test()

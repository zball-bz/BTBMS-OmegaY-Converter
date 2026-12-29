"""三列、每列至多三笔的有限 BT 标准性与保序检查。"""

from itertools import combinations_with_replacement

from full import common as cm
from full import weak_y as wy
from full.embedding import bt_standard

from .fan_broad import OMEGA, convert, public, reverse, surface


def children(b, limit=3):
    t = len(b)
    for n in range(1, limit + 1):
        for slots in combinations_with_replacement([0] + list(range(len(cm.U), t)), n):
            if slots[-1] == 0:
                continue
            pars = tuple((i, ()) for i in reversed(slots))
            yield b + (pars,)
            if slots[0] > 0 and (n == 1 or slots[1] > slots[0]):
                yield b + (pars[:-1] + ((slots[0], (((t, ()), (0, ())),)),),)


def trees(b, n=3):
    yield b
    if n:
        for c in children(b):
            if bt_standard(c):
                yield from trees(c, n - 1)


def test():
    pts = set(trees(cm.next_bt(cm.U)))
    j = k = 0
    prev = ()
    for i, b in enumerate(sorted(pts)):
        assert cm.is_fixed_bt(b)
        _a, g, h = surface(b)
        tt = public(g, h)
        if any(c.count(OMEGA) > 1 for c in tt[0]):
            j += 1
        y = convert(b)
        assert wy.standard(y) and prev < y
        prev = y
        if i % 499 == 0:
            assert reverse(y) == b
            k += 1
    print("标准表", len(pts), "其中有套叠", j, "反查", k)
    assert (len(pts), j) == (4185, 901)


if __name__ == "__main__":
    test()

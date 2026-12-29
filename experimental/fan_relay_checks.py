"""枚举同一所属点的短穿越森林，并核验真实标准性、保序及部分反查。"""

from full import common as cm
from full import weak_y as wy
from full.embedding import bt_standard

from .fan_relay import convert, reverse


def forest(rows):
    a = cm.U
    p = len(a)
    x = p + 1
    out = a + (((0, ()), (0, ())),)
    for i, j in enumerate(rows, x):
        f = (p, (((i, ()), (0, ())),))
        out += ((f,) if j == p else ((j, ()), f),)
    return out


def trees(base=None, limit=8):
    p = len(cm.U)
    if base is None:
        base = (p,)
    yield base
    if len(base) < limit:
        j = p + len(base)
        while True:
            yield from trees(base + (j,), limit)
            if j == p:
                break
            j = base[j - p - 1]


def test():
    visited = ordered = both = 0
    prev = ()
    for rows in sorted(trees()):
        b = forest(rows)
        visited += 1
        if not bt_standard(b):
            continue
        y = convert(b)
        assert wy.standard(y)
        if prev:
            assert prev[0] < y and prev[1] < b, (prev, (y, b))
        prev = (y, b)
        ordered += 1
        if ordered % 10 == 4:
            assert reverse(y) == b
            both += 1
    print("底森林", visited, "通过标准性与保序", ordered, "通过反查", both)
    assert (visited, ordered, both) == (2055, 485, 49)


if __name__ == "__main__":
    test()

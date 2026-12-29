"""从实际支和微型手算族核对直接写法。"""

from random import Random

from full import common as cm
from full import weak_y as wy

from .fan_names import B_END, Y_END, bt_step, checked, probe, wiki


def test():
    wiki()
    for i in range(1, 10):
        c = bt_step(B_END, i + 1)
        y = wy.step(Y_END, i)
        assert checked(c) == y and probe(y) == c
    rng = Random(108)
    pts = set()
    for _ in range(170):
        y = Y_END
        for _ in range(rng.randrange(1, 8)):
            n = rng.choices(range(4), (4, 5, 3, 1))[0]
            if not y:
                break
            y = wy.step(y, n, check=False)
            if not y or len(y) > 34:
                break
            if y > cm.Y_U and len(y) <= 24:
                pts.add(y)
    for y in sorted(pts):
        b = probe(y)
        assert checked(b) == y
    print("反查及交叉核对", len(pts))


if __name__ == "__main__":
    test()

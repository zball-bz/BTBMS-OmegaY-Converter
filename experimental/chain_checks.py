"""对角升段的原生取支、双向换算和低段交叉验证。"""

from __future__ import annotations

import itertools
from random import Random

from full import weak_y as wy
from low import bridge
from low.native_bt import bt_step

from .chain_lift import (
    Converter,
    Point,
    _seed,
    gamma_b,
    gamma_y,
    plant_b,
    plant_y,
    upper_y,
)
from .chain_tree import TreeConverter, tree_top_b, tree_top_y


def order(pairs):
    a = sorted(pairs)
    assert all(u < v and b < c for (u, b), (v, c) in itertools.pairwise(a))


def exercise(n=40):
    base = Point.at((1,))
    tree = TreeConverter(arithmetic=False)
    gamma = Converter()
    rng = Random(777)
    pairs = set()
    checks = 0
    for c, ytop, btop in (
        (tree, tree_top_y(base.y), tree_top_b(base.b)),
        (gamma, gamma_y(base.y), gamma_b(base.b)),
    ):
        for _ in range(n):
            b = btop
            y = ytop
            for _ in range(12):
                if b < base.b or y < base.y or len(repr(b)) > 1000 or len(y) > 45:
                    break
                guess_y = c.from_BT(b)
                guess_b = c.to_BT(y)
                assert guess_y == bridge.from_BT(b)
                assert guess_b == bridge.to_BT(y)
                assert c.to_BT(guess_y) == b
                assert c.from_BT(guess_b) == y
                checks += 2
                pairs.add((y, guess_b))
                pairs.add((guess_y, b))
                b = bt_step(b, rng.randrange(3))
                y = wy.step(y, rng.randrange(3))
    order(pairs)
    print("低段交叉", checks, "次，不同点对", len(pairs))
    high = set()
    for levels in [(1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)]:
        p = Point.at(levels)
        raw = _seed(p.y)
        btop = tree_top_b(p.b)
        ytop = tree_top_y(p.y)
        assert tree.from_BT(btop) == ytop and tree.to_BT(ytop) == btop
        high.add((ytop, btop))
        for i in range(9):
            b = bt_step(btop, i)
            y = tree.from_BT(b)
            assert tree.to_BT(y) == b
            high.add((y, b))
            v = raw + tuple(4 + 2 * j for j in range(i + 1))
            assert wy.step(raw + (4, 7), i, check=False) == v
            if i:
                A = bt_step(btop, i - 1)
                for k in range(3):
                    w = bt_step(b, k)
                    h = tree.from_BT(w)
                    assert tree.to_BT(h) == w
                    high.add((h, w))
                    assert A <= w
        for ds in [
            (),
            ((),),
            ((), ()),
            ((1,),),
            ((1, 2), ()),
            (p.y,),
            (upper_y(p.y, 1),),
        ]:
            for beta in [(), (1,), (1, 1), (1, 2), (1, 2, 4), p.y, upper_y(p.y, 1)]:
                b = plant_b(p.b, [gamma.to_BT(v) for v in ds], gamma.to_BT(beta))
                y = plant_y(p.y, ds, beta)
                assert gamma.from_BT(b) == tree.from_BT(b) == y
                assert gamma.to_BT(y) == b
                high.add((y, b))
    order(high)
    print("高段不同点对", len(high), "组")


if __name__ == "__main__":
    exercise()

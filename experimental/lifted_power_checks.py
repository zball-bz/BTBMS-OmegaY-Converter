"""给高位末叶随机实例化实参。检查语法、严格次序及真支公式。"""

from collections import Counter
from random import Random

from experimental import lifted_checks as lcheck
from experimental import lifted_power as lp
from experimental import second_diagonal as sd
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.bridge import from_BT, to_BT
from low.native_bt import bt_step

VALUES = [
    (),
    (1,),
    (1, 1),
    (1, 2),
    (1, 2, 1),
    (1, 2, 2),
    (1, 2, 3),
    (1, 2, 4),
    (1, 3),
    (1, 3, 2),
    (1, 3, 4),
]


def labels(rows, rng, zero):
    out = []
    for i, (W, F) in enumerate(rows):
        last = zero and i + 1 == len(rows)
        v = () if F or last else rng.choice(VALUES)
        out.append((W, labels(F, rng, last), v))
    return tuple(out)


def steps(obj, b, s, depth):
    raw = obj.raw()
    last = raw[-2]
    y0 = raw[:-1]
    a, b0 = y0, bt_step(b, 0)
    for n in range(1, depth + 1):
        y = w.step(raw, n, check=False)
        b1 = bt_step(b, n)
        assert y == y0[:-1] + tuple(i + last - 1 for i in a)
        assert lp.lastrow(lp.Package.read(True, b1).rows)[2] == b0
        s["branches"] += 1
        a, b0 = y, b1


def test(count=240, dmax=2, seed=9733):
    rng = Random(seed)
    s = Counter()
    for d in range(dmax + 1):
        for a in range(d + 1):
            seen = {}
            for z in lcheck.inputs(rng, count, d, a):
                for k in range(3):
                    rows = labels(z.rows, rng, k == 2)
                    if not lp.legal(rows):
                        continue
                    obj = lp.Package(d, a, rows, k == 2)
                    y = obj.at(False, False)
                    b = obj.map(to_BT).at(True, False)
                    if not w.standard(y) or not bt_standard(b):
                        continue
                    assert (
                        lp.translate(y, False, to_BT) == b
                        and lp.translate(b, True, from_BT) == y
                    )
                    s["checked"] += 1
                    if obj.cross:
                        steps(obj, b, s, 2)
                        s["cross"] += 1
                    if s["checked"] % 18 == 0:
                        assert normalize(obj.raw()) == y
                    if y in seen:
                        assert seen[y] == b
                    seen[y] = b
            out = [seen[y] for y in sorted(seen)]
            assert out == sorted(set(out))
    for p in sd.cases(dmax, 3):
        y, b = lp.cross(p)
        assert lp.translate(y) == b and lp.translate(b, True) == y
        s["single"] += 1
    print(dict(s))


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))

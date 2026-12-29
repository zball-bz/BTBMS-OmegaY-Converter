"""复核末裸展开块的原生等式，不调用任何正向定价器。"""

from collections import Counter
from random import Random

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step

from . import j_branches, j_checks, j_forest, j_prices, shift_y


def _cores(k):
    for d in j_checks._generate(k):
        if d:
            b = j_forest._tree(d)
            if bt_standard(b):
                yield b


def _branches(counts):
    options = [(0, ()), (1, ()), (0, (((),),)), (0, (((), ((0, ()),)),))]
    for b in _cores(6):
        for n, inside in options:
            for r in (2, 3, 4) if not n and not inside else (1, 2):
                t, _ = j_prices.closed_list(b, n, inside, r)
                for m in (1, 2):
                    v, y = j_branches.branch(t, m)
                    assert bt_step(t, m) == v and bt_standard(v)
                    assert wy.standard(y)
                    assert j_branches.recover(v) == (t, m)
                    counts["responses"] += 1


def _inner(counts):
    rng = Random(16614)
    for i in range(400):
        z = (
            (1,) + tuple(rng.randint(1, 9) for _ in range(rng.randint(0, 5)))
            if i % 6
            else ()
        )
        w = shift_y.prepare(z)
        assert normalize(w) == normalize(z)
        prefix = (1, 2) + tuple(rng.randint(3, 12) for _ in range(rng.randint(0, 4)))
        b = rng.randint(3, 12)
        assert shift_y.weak_entry(prefix, b)
        v = shift_y.shift(prefix, b, w)
        D, c = shift_y.following(prefix, b)
        assert shift_y.weak_entry(v + D, c)
        for n in range(4):
            assert shift_y.concatenate(prefix, b, [w] * (n + 1)) == wy.step(
                v + (b,), n, check=False
            )
            counts["lifted_repeats"] += 1
            if w and w[-1] > 1:
                short = wy.step(w, n, check=False)
                assert shift_y.shift(prefix, b, short) == wy.step(v, n, check=False)
                counts["lifted_steps"] += 1


def audit():
    counts = Counter()
    _branches(counts)
    _inner(counts)
    return dict(counts)


if __name__ == "__main__":
    print(audit())

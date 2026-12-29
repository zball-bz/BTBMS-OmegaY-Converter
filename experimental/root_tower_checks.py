"""固定共同前段的多重根返回。用两侧原生展开逐步复算。"""

from collections import Counter
from itertools import product
from random import Random

from full import strong
from full import weak_y as wy
from full.embedding import LIMIT, bt_standard
from low.native_bt import _word, bt_step

from . import root_levels as lv
from . import root_tower as tower
from . import tower_order


def walk(d, prefix, max_size=85, num=80, *, repeat=3, each=8):
    rng = Random(1291 + d)
    pairs = {}
    inverse = {}
    counts = Counter()
    source = tower.start(prefix, d)
    for _ in range(num):
        s = source
        for _ in range(60):
            n = rng.randrange(repeat)
            nxt = s.step(n)
            b, y = nxt.bt(), nxt.raw()
            assert b == bt_step(s.bt(), n)
            assert s.bracket(n)[1] == y
            if len(y) > max_size:
                counts["long"] += 1
                break
            if b in pairs:
                assert pairs[b] == (y, nxt)
            else:
                assert y not in inverse
                assert tower.from_raw(prefix, y) == tower.from_bt(prefix, b) == nxt
                assert (all(q == 1 for q in y) or strong.standard(y)) and bt_standard(b)
                if each and not len(pairs) % each:
                    assert (
                        tower.to_y(prefix, b) == nxt.y()
                        and tower.to_bt(prefix, nxt.y()) == b
                    )
                    counts["cross"] += 1
                pairs[b] = (y, nxt)
                inverse[y] = nxt
            counts["steps"] += 1
            s = nxt
            if s.end is not None:
                counts["end"] += 1
                break
    ordered = [v[0] for k, v in sorted(pairs.items())]
    assert all(x < y for x, y in zip(ordered, ordered[1:]))
    codes = [tower_order.index(v[1]) for k, v in sorted(pairs.items())]
    assert all(x < y for x, y in zip(codes, codes[1:]))
    counts["pairs"] = len(pairs)
    return counts


def short_series():
    counts = Counter()
    for prefix in ((1,), (2,), (2, 1), ((1, lv.I), 1)):
        for h in range(1, 5):
            for choices in product((1, 2), repeat=h + 1):
                s = tower.Tower(prefix, (1,) * h + (0,))
                for n in choices:
                    nxt = s.step(n)
                    assert nxt.bt() == bt_step(s.bt(), n)
                    assert s.bracket(n)[1] == nxt.raw()
                    s = nxt
                    counts["steps"] += 1
                assert s.end is not None
                counts["paths"] += 1
    return counts


def longer():
    path = (2, 1, 2, 1, 1, 2, 1, 2, 2, 1, 1)
    s = tower.verify((2,), 2, path)
    assert s.end == 1 and len(s.gates) == 6
    assert tower.from_bt((2,), s.bt()) == tower.from_y((2,), s.y()) == s
    assert wy.standard(s.y()) and bt_standard(s.bt())
    return len(s.y()), s.gates


def audit():
    groups = (
        (1, (1,), 85, 80),
        (2, (2,), 62, 90),
        (1, ((2, lv.I), 1), 70, 50),
        (1, (3, 2, 1), 60, 45),
        (3, (3,), 55, 35),
    )
    return tuple(walk(*g) for g in groups)


def principal():
    groups = ((1, (), 100, 100), (2, (), 90, 100), (3, (), 85, 90), (4, (), 75, 55))
    for d, _, _, _ in groups:
        assert tower.principal(d - 1).bt() == bt_step(LIMIT, d - 1)
    return tuple(walk(*g) for g in groups)


def first_column():
    path = (2, 1, 2, 1, 1, 2, 1, 2, 2, 1, 1)
    s = tower.verify((), 2, path)
    assert s.end == 1 and len(s.gates) == 6
    assert s == tower.from_bt((), s.bt()) == tower.from_y((), s.y())
    assert tower.principal(1).path(path) == s
    assert bt_standard(s.bt()) and wy.standard(s.y())
    return len(s.y())


def fixed_choices():
    checks = 0
    for c, max_d in enumerate((5, 4, 3, 2, 2)):
        for d in range(max_d + 1):
            steps, b, y = tower.run_lengths(d, c)
            s = tower.uniform((), d, c)
            assert s == tower.start((), d).path([c] * steps)
            assert len(tuple(_word(s.bt()))) == b
            assert len(s.raw()) == y
            if d:
                assert tower.uniform((d,), d, c) == tower.start((d,), d).path(
                    [c] * steps
                )
            checks += 1
    return checks


if __name__ == "__main__":
    print(longer())
    print(walk(1, (1,)))
    print(short_series())
    print(first_column())
    print(principal())
    print(fixed_choices())

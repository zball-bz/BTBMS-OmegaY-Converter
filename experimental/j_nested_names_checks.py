"""带价旧名和重复桥的独立测试。"""

from math import inf

from full.embedding import bt_standard

from . import j_nested_ladder as ladder
from . import j_nested_names as nested
from . import j_open_trees as trees
from . import j_open_trees_checks as oc
from .j_exterior import _path


def heads(size=3, degree=2, bound=True):
    for t in oc.examples(size, degree, bound=bound):
        if len(t) < 2:
            continue
        x = len(t) - 1
        _, q, b = trees.key(x, t[-1][0][1])
        if 0 <= q < inf and not b:
            yield t


def examples(size=3):
    for t in heads(size):
        x = len(t) - 1
        d, q, _ = trees.key(x, t[-1][0][1])
        w = x + d
        choices = [
            trees.height(w, 1, -1, b) for b in [((),), ((), ()), ((), ((0, ()),))]
        ]
        choices.extend(trees.height(w, 1, r) for r in _path(t) if r <= q)
        choices.extend((trees.height(w, 1, inf), trees.height(w, 2, -1)))
        for h in choices:
            g = nested.set_price(t, h)
            if bt_standard(g):
                yield g


def audit(size=3):
    prior = ()
    count = 0
    for g in sorted(examples(size)):
        y = nested.invert(g)
        assert prior < y and nested.predict(y) == g
        prior = y
        count += 1
    return count


def paths(size=3, degree=2, bound=True, steps=4):
    total = direct = 0
    for t in heads(size, degree, bound):
        x = len(t) - 1
        d, _, _ = trees.key(x, t[-1][0][1])
        upper = nested.set_price(t, trees.height(x + d, 1, -1))
        if not bt_standard(upper):
            continue
        item = ladder.certify(t)
        total += 1
        direct += int(item.active == item.final)
        for n in range(1, steps + 1):
            g, lo, y, h = item.compare(n)
            assert lo < y <= h
            if item.active == item.final:
                assert y == h
    return total, direct, total * steps


if __name__ == "__main__":
    print(audit())
    print(paths())

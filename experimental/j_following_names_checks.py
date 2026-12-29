"""首个有价名后接若干裸名，或另一个有价名。"""

from itertools import combinations_with_replacement
from math import inf

from full.embedding import bt_standard

from . import j_following_names as follow
from . import j_nested_names as nested
from . import j_nested_names_checks as nc
from . import j_open_trees as trees
from .j_exterior import _path


def _prices(x, path):
    yield trees.height(x, 1, -1)
    for s in path:
        yield trees.height(x, 1, s)
    yield trees.height(x, 1, inf)


def examples(size=3, length=2):
    for t in nc.heads(size):
        x = len(t) - 1
        d, q, _ = trees.key(x, t[-1][0][1])
        path = [r for r in _path(t) if r <= q]
        extra = trees.height(x + d, 1, -1, ((), ()))
        for h in list(_prices(x + d, path)) + [extra]:
            z = nested.set_price(t, h)
            if not bt_standard(z):
                continue
            for k in range(1, length + 1):
                for rest in combinations_with_replacement(path, k):
                    v = z
                    for r in reversed(rest):
                        v = follow.append(v, r)
                    if bt_standard(v):
                        yield v
            if h == extra:
                continue
            for r in path:
                for g in _prices(x + d, [s for s in path if s <= r]):
                    v = follow.append(z, r, g)
                    if bt_standard(v):
                        yield v


def audit(size=3, length=2):
    previous = ()
    count = 0
    for t in sorted(examples(size, length)):
        y = follow.invert(t)
        assert y > previous and follow.predict(y) == t
        previous = y
        count += 1
    return count


if __name__ == "__main__":
    print(audit())

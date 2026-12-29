"""在同一旧名上可继续写同层槽或递归进入其附高。"""

from functools import lru_cache
from math import inf

from full.embedding import bt_standard

from . import j_branching_names as names
from . import j_nested_names_checks as first
from . import j_open_trees as trees
from .j_exterior import _path


@lru_cache(maxsize=512)
def _headers(path, n):
    if n == 0:
        return ((),)
    values = []
    for i, q in enumerate(path):
        prefix = path[: i + 1]
        for j in range(n):
            costs = _headers(prefix, j) if j else (None, -1, inf)
            for h in costs:
                for rest in _headers(prefix, n - 1 - j):
                    values.append(((q, h),) + rest)
    return tuple(values)


def examples(size=3, count=3):
    for head in first.heads(size):
        x = len(head) - 1
        p, h = head[-1][0]
        _, q, _ = trees.key(x, h)
        path = tuple(s for s in _path(head) if s <= q)
        for n in range(1, count + 1):
            for f in _headers(path, n):
                if q != f[0][0]:
                    continue
                t = head[:-1] + (((p, names.emit(x, f)),),)
                if bt_standard(t):
                    yield t


def audit(size=3, count=3):
    prior = ()
    total = 0
    for t in sorted(examples(size, count)):
        y = names.invert(t)
        assert y > prior and names.predict(y) == t
        prior = y
        total += 1
    return total


if __name__ == "__main__":
    print(audit())

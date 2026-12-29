"""以本层第一枚旧名为界，在所有内层复用该界。"""

from functools import lru_cache
from math import inf

from full.embedding import bt_standard
from low.native_bt import _copy

from . import j_branching_names as base
from . import j_crossing_names as mod
from . import j_nested_names_checks as first
from . import j_open_trees as trees
from . import j_returned_names as returned
from . import j_returned_names_checks as source
from .j_exterior import _path


@lru_cache(maxsize=512)
def _headers(path, n, cap=()):
    if n == 0:
        return ((),)
    out = []
    for i, q in enumerate(path):
        tail = path[: i + 1]
        layer = cap or tail
        for k in range(n):
            costs = _headers(layer, k) if k else (None, -1, inf)
            for cost in costs:
                for rest in _headers(tail, n - k - 1, layer):
                    out.append(((q, cost),) + rest)
    return tuple(out)


def examples(size, count, only_new=False, *, degree=2, bound=True):
    for head in first.heads(size, degree, bound):
        x = len(head) - 1
        p, h = head[-1][0]
        grade, q, _ = trees.key(x, h)
        pre = h[:-1]
        path = tuple(r for r in _path(head) if r <= q)
        if only_new and len(path) < 2:
            continue
        for n in range(1, count + 1):
            for entries in _headers(path, n):
                if q != entries[0][0]:
                    continue
                body = mod.emit(x + grade - 1, entries)
                h = pre + (((x, ()),) + body[0][1:],)
                if only_new:
                    try:
                        base._parse(x + grade - 1, body, path)
                    except ValueError:
                        pass
                    else:
                        continue
                t = head[:-1] + (((p, h),),)
                if bt_standard(t):
                    yield t


def caps(t):
    """检查每次向下进入高度时，它严格小于原来恢复到同一位置的整列。"""

    def visit(x, c):
        u = x + 1
        for i, (_, g) in enumerate(c[1:], 1):
            if not g or g == (((u, ()),) * 2,):
                continue
            limit = (((u, ()),) + tuple((q, _copy(h, u, 1)) for q, h in c[1 : i + 1]),)
            if not g < limit:
                return False
            if not visit(u, g[0]):
                return False
        return True

    height = t[-1][0][1]
    return visit(len(t) + len(height) - 2, height[-1])


def audit(size=2, count=4, only_new=False, reverse=True, *, degree=2, bound=True):
    prior = ()
    total = 0
    for t in sorted(examples(size, count, only_new, degree=degree, bound=bound)):
        assert caps(t)
        y = mod.invert(t)
        assert prior < y
        if reverse:
            assert mod.predict(y) == t
        prior = y
        total += 1
    return total


def bridge(size=2, count=3, steps=(1, 2), reverse=False):
    total = 0
    for t in source.inputs(size, count):
        proof = returned.certify(t)
        for n in steps:
            g, _, y, _ = proof.compare(n)
            assert mod.invert(g) == y
            if reverse:
                assert mod.predict(y) == g
        total += 1
    return total


if __name__ == "__main__":
    print(audit())
    print(bridge())

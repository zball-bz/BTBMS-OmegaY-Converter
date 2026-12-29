"""固定入口的全支公式。有限试算核对端点、截尾和两套写法。"""

from collections import Counter

from full.embedding import bt_standard

from . import j_many_ladder as many
from . import j_many_names as charges
from . import j_many_names_checks as fees
from . import j_nested_names_checks as single
from . import j_open_trees as trees
from . import j_root_ladder as root


def repeated(size=2, length=4, steps=2):
    counts = Counter()
    for t in fees.examples(size, length):
        _, f = charges._read(t)
        if len(f) < 2 or f[-1][1] != -1 or all(k is None for _, k in f[:-1]):
            continue
        witness = many.certify(t)
        counts["tables"] += 1
        if witness.active == witness.final:
            counts["literal"] += 1
        if witness.anchor == len(witness.raw) - 2:
            counts["high"] += 1
        if len(witness.marker) == 3:
            counts["extended"] += 1
        for j in range(1, steps + 1):
            g, lo, y, hi = witness.compare(j)
            assert bt_standard(g) and lo < y <= hi
            if witness.active == witness.final:
                assert y == hi
            counts["steps"] += 1
    return dict(counts)


def oldest(size=3, degree=2, bound=True, steps=2):
    counts = Counter()
    for t in single.heads(size, degree, bound):
        if trees.key(len(t) - 1, t[-1][0][1])[1] != 0:
            continue
        counts["tried"] += 1
        try:
            witness = root.certify(t)
        except ValueError:
            continue
        counts["tables"] += 1
        for j in range(1, steps + 1):
            g, lo, y, hi = witness.compare(j)
            assert bt_standard(g) and lo < y <= hi
            counts["steps"] += 1
    return dict(counts)


if __name__ == "__main__":
    print(repeated())
    print(oldest(steps=3))


def recursive(size=2, count=4, steps=2):
    from . import j_branching_names as branch
    from . import j_branching_names_checks as cases
    from . import j_stack_ladder as embedded
    from .j_exterior import _path

    counts = Counter()
    for t in cases.examples(size, count):
        x = len(t) - 1
        v = branch._parse(x, t[-1][0][1], _path(t))
        if len(v) == 1 and v[0][1] == -1:
            continue
        while isinstance(v, tuple):
            v = v[-1][1]
        if v != -1:
            continue
        counts["tried"] += 1
        witness = embedded.certify(t)
        if witness.active == witness.final:
            counts["literal"] += 1
        counts["max_offset"] = max(counts["max_offset"], witness.offset)
        for j in range(1, steps + 1):
            g, lo, y, hi = witness.compare(j)
            assert bt_standard(g) and lo < y <= hi
            counts["steps"] += 1
    return dict(counts)

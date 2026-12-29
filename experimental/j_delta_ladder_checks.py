"""双宿主的套层公式及逐段下降路径检查。"""

from collections import Counter
from math import inf

from . import j_delta_ladder as ladder
from . import j_open_trees as trees
from . import j_open_trees_checks as samples


def audit(size=3, degree=2, bound=True, indices=(0, 1, 3)):
    counts = Counter()
    for t in samples.examples(size, degree, bound=bound):
        if len(t) < 2:
            continue
        d, q, b = trees.key(len(t) - 1, t[-1][0][1])
        if b or not d or q != inf:
            continue
        proof = ladder.certify(t)
        counts[d] += 1
        for n in indices:
            _, lo, y, hi = proof.compare(n)
            assert lo < y < hi
    return dict(sorted(counts.items()))


if __name__ == "__main__":
    print(audit())


def inside(size=3, count=3, indices=(0, 1, 3)):
    from . import j_branching_names as branching
    from . import j_branching_names_checks as cases
    from .j_exterior import _path

    c = Counter()
    for t in cases.examples(size, count):
        x = len(t) - 1
        node = branching._parse(x, t[-1][0][1], _path(t))
        depth = 0
        while isinstance(node, tuple) and len(node) == 1:
            node = node[0][1]
            depth += 1
        if node != inf:
            continue
        witness = ladder.certify(t)
        for n in indices:
            witness.compare(n)
        c[depth] += 1
    return dict(sorted(c.items()))

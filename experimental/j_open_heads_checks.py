"""多旧名头、各笔独立闭段的有限枚举。"""

from itertools import combinations_with_replacement
from math import inf

from full.embedding import bt_standard

from . import j_open_heads as heads
from . import j_open_trees as trees
from . import j_open_trees_checks as oc
from .j_exterior import _path
from .j_open_lists_checks import header_check

UNIT = ((),)
SMALL = ((), UNIT, UNIT * 2, ((), ((0, ()),)))


def examples(
    size=3, degree=2, bound=True, earlier=True, names=3, slots=2, bodies=((), UNIT)
):
    for head in oc.examples(size, degree, bound=bound):
        if len(head) < 2:
            continue
        x = len(head) - 1
        p, h = head[x][0]
        d, q, b = trees.key(x, h)
        if not 0 <= q < inf or b:
            continue
        if not earlier and any(
            trees.key(i, c[0][1])[2] for i, c in enumerate(head[1:-1], 1)
        ):
            continue
        path = [j for j in _path(head) if j <= q]
        for n in range(1, names):
            for rr in combinations_with_replacement(path, n):
                fields = (q,) + rr[::-1]
                for m in range(1, slots + 1):
                    for ts in combinations_with_replacement(bodies, m):
                        column = tuple(
                            (p, heads.height(x, d, fields, t)) for t in ts[::-1]
                        )
                        v = head[:-1] + (column,)
                        if bt_standard(v):
                            yield v


def audit(*args, **kwargs):
    prior = ()
    checked = set()
    count = 0
    for t in sorted(examples(*args, **kwargs)):
        y = heads.invert(t)
        assert prior < y
        assert heads.predict(y) == t
        prior = y
        head, fields, _ = heads._parse(t)
        if (head, fields) not in checked:
            _, p, delta = heads._stage(head, fields)
            header_check(p, delta)
            checked.add((head, fields))
        count += 1
    return count, len(checked)


if __name__ == "__main__":
    print(audit())

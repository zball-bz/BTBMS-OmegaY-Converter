"""多父末列的有限输入及原生标准性检查。"""

from itertools import combinations, combinations_with_replacement, product

from full import weak_y as wy
from full.embedding import bt_standard

from .chain_probe import _delta
from .j_branch_checks import _cores
from .j_exterior import _charge_name, _path
from .j_forest import _charge
from .j_public import inverse


def examples(b):
    path = _path(b)[::-1]
    x = len(b) - 1
    I = (((x, ()),),)
    L = I + (((x + 1, ()),),)
    D = _delta(x)
    J = _charge(x, 0)[0][1]
    p = path[0]
    for q in path[1:]:
        for start in [((),), (I,), (L,), (D,), (D, I)]:
            for n in (0, 1):
                for last in ((), I, D, J, *(_charge_name(x, r) for r in path)):
                    col = tuple((p, h) for h in start) + ((q, D),) * n + ((q, last),)
                    yield b[:-1] + (col,)
    for a, q in combinations(path[1:], 2):
        for terms in product([((),), ((), ()), (D,), (D, ()), (I,)], repeat=3):
            col = tuple((r, h) for r, c in zip((p, a, q), terms) for h in c)
            yield b[:-1] + (col,)


def named_examples(b):
    path = _path(b)
    x = len(b) - 1
    p = path[-1]
    D = _delta(x)
    I = (((x, ()),),)
    for q in path[:-1]:
        for first in ((), I, D):
            for m in (0, 1):
                for k in (1, 2, 3):
                    for names in combinations_with_replacement(path, k):
                        for last in ((), (I,)):
                            for r in range(4):
                                keys = (
                                    (D,) * m
                                    + tuple(_charge_name(x, s) for s in reversed(names))
                                    + last
                                    + ((),) * r
                                )
                                yield b[:-1] + (
                                    ((p, first),) + tuple((q, h) for h in keys),
                                )


def audit():
    counts = {2: 0, 3: 0}
    for b in _cores(4):
        for t in examples(b):
            if not bt_standard(t):
                continue
            y = inverse(t)
            assert wy.standard(y)
            counts[len({q for q, h in t[-1]})] += 1
    extra = 0
    for d in ((1, 2), (1, 2, 3), (1, 2, 2)):
        from .j_forest import _tree

        for t in named_examples(_tree(d)):
            if bt_standard(t):
                assert wy.standard(inverse(t))
                extra += 1
    counts["named"] = extra
    return counts


if __name__ == "__main__":
    print(audit())

"""复核混合次数降档的原生关系。不使用上层正向猜想。"""

from collections import Counter
from itertools import product

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step

from . import graded_trees as graded
from . import j_mixed_rows as m
from .j_trees import price


def _paths(k, stack=(0,), parents=()):
    if parents:
        yield parents
    if len(parents) < k:
        for i, p in enumerate(stack):
            yield from _paths(k, stack[: i + 1] + (len(parents) + 1,), parents + (p,))


def _tree(parents, ds):
    return ((),) + tuple(
        ((p, price(h, i)),) for i, (p, h) in enumerate(zip(parents, ds), 1)
    )


def audit(size=5, grade=4):
    cnt = Counter()
    for parents in _paths(size):
        for ds in product(range(1, grade + 1), repeat=len(parents)):
            d = ds[-1]
            if d < 2 or any(p and ds[p - 1] < m for p, m in zip(parents, ds)):
                continue
            b = _tree(parents, ds)
            try:
                graded.shape(b)
            except graded.Outside:
                continue
            if d == min(ds):
                raw = graded.raw(b)
                for e in range(1, d):
                    c = _tree(parents, ds[:-1] + (e,))
                    assert m.lower_raw(
                        raw, root_parent=not parents[-1], target=e
                    ) == graded.raw(c)
                    cnt["changed_grade"] += 1
            for n in range(3):
                t, z = m.pair(b, n)
                assert bt_standard(t) and wy.standard(z)
                if n:
                    assert bt_step(b, n - 1) < t < bt_step(b, n)
                cnt["pairs"] += 1
    return dict(cnt)


if __name__ == "__main__":
    print(audit())

"""核查横排各槽费用可以独立选择次数的旧名头。"""

from collections import Counter
from math import inf

from full.embedding import bt_standard

from . import j_multiple_prices as multiple
from . import j_nested_names_checks as nt
from . import j_open_trees as trees
from . import j_price_tail as pt
from .j_exterior import _path


def examples(size=2, degree=2, count=3):
    for h in nt.heads(size, degree, False):
        x = len(h) - 1
        p, e = h[-1][0]
        m, q, _ = trees.key(x, e)
        path = tuple(r for r in _path(h) if r <= q)
        prices = [()] + [
            trees.height(x + m, d, i) for d in range(1, degree + 1) for i in (-1, inf)
        ]

        def visit(row):
            if len(row) == count + 1:
                return
            for r in path if len(row) > 1 else (q,):
                for price in prices:
                    if row[-1] < (r, price):
                        continue
                    extra = row + ((r, price),)
                    t = h[:-1] + (((p, e[:-1] + (extra,)),),)
                    if bt_standard(t):
                        yield t
                        yield from visit(extra)

        yield from visit(((x, ()),))


def audit(size=2, degree=2, count=3, reverse=True, steps=(1, 2)):
    c = Counter()
    prior = ()
    for t in sorted(examples(size, degree, count)):
        y = multiple.invert(t)
        assert y > prior
        if reverse:
            assert multiple.predict(y) == t
        c["all"] += 1
        prior = y
        k = multiple._structure(t)[1][-1][1]
        if not steps or not k or k[0] < 2 or k[1] != -1:
            continue
        try:
            e = pt.certify(t)
        except ValueError:
            c["outside"] += 1
            continue
        for n in steps:
            e.compare(n)
        c[e.offset] += 1
        if e.final < e.payer:
            c["clipped"] += 1
    return dict(c)


if __name__ == "__main__":
    print(audit())

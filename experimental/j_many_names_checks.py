"""多笔各自带一次价格的有限枚举。"""

from itertools import combinations_with_replacement, product
from math import inf

from full.embedding import bt_standard

from . import j_many_names as many
from . import j_nested_names_checks as prior
from . import j_open_trees as trees
from .j_exterior import _path


def examples(size=3, length=3):
    for head in prior.heads(size):
        x = len(head) - 1
        p, h = head[-1][0]
        _, q, _ = trees.key(x, h)
        path = [i for i in _path(head) if i <= q]
        for m in range(length):
            for rr in combinations_with_replacement(path, m):
                names = (q,) + rr[::-1]
                choices = []
                for i in names:
                    visible = [v for v in path if v <= i]
                    choices.append(
                        [()]
                        + [trees.height(x + 1, 1, s) for s in [-1] + visible + [inf]]
                    )
                for fees in product(*choices):
                    c = ((x, ()),) + tuple(zip(names, fees))
                    t = head[:-1] + (((p, (c,)),),)
                    if bt_standard(t):
                        yield t


def audit(size=3, length=3):
    prior = ()
    count = 0
    for t in sorted(examples(size, length)):
        y = many.invert(t)
        assert y > prior and many.predict(y) == t
        prior = y
        count += 1
    return count


if __name__ == "__main__":
    print(audit())

"""枚举末端沿名递归的真实词。含所有合法的水平方向和向下嵌套。"""

from math import inf

from full.embedding import bt_standard

from . import j_nested_names_checks as one
from . import j_open_trees as trees
from . import j_recursive_names as nested
from .j_exterior import _path


def examples(size=3, max_names=3, ordinary=False, bodies=((), ((),))):
    for head in one.heads(size):
        x = len(head) - 1
        p, h = head[-1][0]
        _, q, _ = trees.key(x, h)
        path = [r for r in _path(head) if r <= q]

        def visit(i, fields, left, inner):
            if ordinary or inner:
                for b in bodies:
                    yield nested.price(i, 1, fields, body=b)
            if left:
                for s in path:
                    if s <= fields[-1]:
                        yield from visit(i, fields + (s,), left - 1, inner)
            values = [
                trees.height(i + 1, 1, -1),
                trees.height(i + 1, 1, inf),
                trees.height(i + 1, 2, -1),
            ]
            values.extend(trees.height(i + 1, 1, -1, ((),) + b) for b in bodies if b)
            for value in values:
                yield nested.price(i, 1, fields, value)
            if left:
                for s in path:
                    if s <= fields[-1]:
                        for value in visit(i + 1, (s,), left - 1, True):
                            yield nested.price(i, 1, fields, value)

        for value in visit(x, (q,), max_names - 1, False):
            term = head[:-1] + (((p, value),),)
            if bt_standard(term):
                yield term


def audit(*args, **kwargs):
    prior = ()
    count = 0
    for t in sorted(examples(*args, **kwargs)):
        y = nested.invert(t)
        assert prior < y and nested.predict(y) == t
        prior = y
        count += 1
    return count


if __name__ == "__main__":
    print(audit())

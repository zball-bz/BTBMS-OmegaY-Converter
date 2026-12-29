"""任意分叉树的有限字母表检查，含可见的闭附高及各层早名。"""

from full.embedding import bt_standard

from . import j_layered_trees as trees

SMALL = (((), ()), ((), (), ()), ((), ((0, ()),)))


def examples(size=3, degree=2, body=True):
    pool = (
        tuple((d, t) for d in range(1, degree + 1) for t in reversed(SMALL))
        if body
        else ()
    )

    def visit(t, m, used):
        if not m:
            return
        x = len(t)
        for z in trees._choices(t, pool, degree):
            d, s = trees._key(x, z[-1][0][1])
            if body and d == 2 and not isinstance(s, tuple) and s != -1:
                continue
            if not bt_standard(z):
                continue
            has = used or isinstance(s, tuple)
            if has or not body:
                yield z
            yield from visit(z, m - 1, has)

    yield from visit(((),), size, False)


def audit(size=3, degree=2, body=True):
    terms = {}
    for t in examples(size, degree, body):
        y = trees.invert(t)
        assert trees.predict(y) == t
        terms[t] = y
    prior = ()
    for t in sorted(terms):
        assert prior < terms[t]
        prior = terms[t]
    return len(terms)


if __name__ == "__main__":
    print(audit(), audit(degree=3, body=False))

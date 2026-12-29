"""同一笔出现旧名与独立闭段时的有限枚举，不调用其它收费器。"""

from full.embedding import bt_standard

from . import j_open_trees as trees

UNIT = ((),)
SMALL = (UNIT * 2, UNIT * 3, ((), ((0, ()),)))


def examples(size=3, degree=2, body=False, bound=True):
    pool = []
    for d in range(1, degree + 1):
        pool.append((d, True, UNIT))
        if body:
            pool.extend((d, named, inner) for named in (False, True) for inner in SMALL)
    pool.sort(reverse=True)

    def visit(t, n):
        if n:
            for z in trees._choices(t, pool, degree):
                if bound and trees.key(len(t), z[-1][0][1]) > (2, -1, ()):
                    continue
                if bt_standard(z):
                    yield from visit(z, n - 1)
        yield t

    yield from visit(((),), size)


def audit(size=3, degree=2, body=False, bound=True):
    count = opened = 0
    prior = None
    for t in examples(size, degree, body, bound):
        y = trees.invert(t)
        assert trees.predict(y) == t
        assert prior is None or y < prior
        prior = y
        count += 1
        for x, c in enumerate(t[1:], 1):
            _, q, z = trees.key(x, c[0][1])
            if q >= 0 and z:
                opened += 1
                break
    return count, opened


if __name__ == "__main__":
    print(audit())
    print(audit(body=True))

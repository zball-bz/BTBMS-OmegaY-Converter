"""旧号递归上界的多层回放，含整套落入内部用户后的再次出根。"""

from collections import Counter

from experimental.old_root_cover import examples, make, sample
from experimental.old_root_tree import branch, verify


def nested():
    v = make(0, 2, 0, examples(3))
    path = (
        0,
        1,
        0,
        0,
        1,
        0,
        0,
        1,
        2,
        0,
        0,
        2,
        2,
        0,
        0,
        0,
        2,
        0,
        0,
        0,
        0,
        0,
        0,
        1,
        0,
        1,
        0,
        1,
    )
    for n in path:
        v, _ = v.move(n)
    while len(v.y) > 33:
        v, _ = v.move(0)
    assert v.S.path[-1] == (21, 25) and v.head(v.S, 32) == 27
    u, k = v.move(2, check=True)
    assert k == "material"
    return k, len(u.real())


def replay(maxd=2, maxn=3):
    stats = Counter()
    for d in range(maxd + 1):
        for j in range(d + 1):
            for i in range(maxn + 1):
                v = branch(d, i, j)
                # 逐层去掉里面的一件，触发外面的下一次出根。
                for z in range(i + 1):
                    for n in (0, 0, 0, 0, 0, 0, 0):
                        old = v
                        v, k = v.move(n)
                        verify(old, v, n, False)
                        stats[k] += 1
                assert v.real() == (1,)
                v, _ = v.move(0)
                assert not v.real() and not v.B
                v = branch(d, i, j)
                for n in (1, 1, 0, 0, 1, 0, 2, 0):
                    old = v
                    v, k = v.move(n)
                    verify(old, v, n, False)
                    stats[k] += 1
    return stats


def stress(size=20):
    x = Counter()
    for d in range(3):
        for j in range(d + 1):
            for i in [0, 1, 3, -1, -2, -3, -4]:
                x.update(sample(d, size, 2, 4014 + 10 * i + j, j, i))
    return sum(x.values()), x


if __name__ == "__main__":
    import sys

    print(nested())
    print(replay())
    if len(sys.argv) > 1:
        print(stress(int(sys.argv[1])))

"""以真实 BT 步和两侧原生标准性检查有限内项的释放。"""

from collections import Counter
from random import Random

from . import root_release as rel


def walk(d, num=100, size=78, *, inverse=True):
    rng = Random(430 + d)
    counts = Counter()
    cases = {}
    for _ in range(num):
        s = rel.start(d)
        for _ in range(200):
            if s.status == "terminal":
                break
            n = rng.randrange(4) if s.status == "repeat" else rng.randrange(3)
            if s.status == "interval":
                n += 1
            t = s.between(n) if s.status == "interval" else s.step(n)
            b, z = t.pair()
            if len(z) > size:
                counts["long"] += 1
                break
            assert s.check(n, native=b not in cases) == t
            if b in cases:
                assert cases[b] == z
            else:
                if inverse:
                    assert rel.to_y(b) == t.y() and rel.to_bt(t.y()) == b
                cases[b] = z
            counts[s.status] += 1
            s = t
    ys = [cases[t] for t in sorted(cases)]
    assert all(a < b for a, b in zip(ys, ys[1:]))
    counts["pairs"] = len(cases)
    return counts


def samples():
    result = []
    for path in ((1, 1, 1, 2, 2, 2), (2, 1, 2, 1, 0, 1, 2), (1, 0, 2, 2, 2, 2)):
        x = rel.start(0)
        for n in path:
            if x.status == "interval":
                x = x.check(max(1, n))
            elif x.status == "terminal":
                break
            else:
                x = x.check(n)
        b = x.bt()
        y = x.y()
        assert rel.to_y(b) == y and rel.to_bt(y) == b
        result.append((len(y), x.status))
    return result


def deep():
    x = rel.start(2)
    path = (
        1,
        0,
        1,
        2,
        2,
        1,
        2,
        0,
        0,
        2,
        0,
        1,
        2,
        0,
        0,
        1,
        1,
        0,
        1,
        2,
        2,
        0,
        2,
        2,
        2,
        1,
    )
    for m in path:
        x = x.check(m)
    assert x.status == "interval"
    t = x.check(2)
    assert len(t.y()) == 57 and rel.to_bt(t.y()) == t.bt() and rel.to_y(t.bt()) == t.y()
    return len(path), len(t.y())


if __name__ == "__main__":
    print(samples())
    print(walk(0))
    print(walk(1, 20))
    print(deep())

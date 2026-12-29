"""定长标准词的严格记录代表。有限集 C(n,r)，以及保留 0、1 与相邻关系的各个分支。"""

from __future__ import annotations

from itertools import combinations, product
from math import comb

from full import grade_order_y as yr
from full import weak_y as w

from .high_slice_checks import limit


def extend(prefix, n):
    if len(prefix) == n:
        yield yr.encode(prefix)
        return
    v = limit(prefix)
    if len(prefix) + 1 == n:
        old, p = w.packed(prefix + (1,), False)
        head = tuple(map(yr.records, old[:-1]))
        for t in range(1, v + 1):
            yield head + (yr.records(w._read(p, t)),)
    else:
        for t in range(1, v + 1):
            yield from extend(prefix + (t,), n)


def basic(n, r):
    """字典序列出恰用 r 个次数的全体压紧记录。模拟的次数恰为 0,...,r−1。"""
    if n < 0 or r < 0:
        raise ValueError
    if not r:
        yield ((),) * n
        return
    if n < 2 or r > comb(n + 1, 3):
        return
    for rec in extend((1, r + 1), n):
        if len(yr.slots(rec)) == r:
            yield rec


def labels(r):
    """把 r 个有序的真实次数放入保留 0、1 及相邻模式的表。"""
    for t in range(min(2, r) + 1):
        for fixed in combinations((0, 1), t):
            for edges in product((1, 2), repeat=r - t):
                vals = list(fixed)
                d = 1
                for h in edges:
                    d += h
                    vals.append(d)
                yield tuple(vals)


def count(n):
    if not 0 <= n <= 4:
        raise ValueError("逐字枚举示范针对长度 0 到 4")
    sizes = []
    count = 0
    for r in range(comb(n + 1, 3) + 1):
        m = sum(1 for _ in basic(n, r))
        sizes.append(m)
        count += m * sum(1 for _ in labels(r))
    return dict(length=n, by_rank=sizes, types=sum(sizes), marked=count)


def points(n):
    for r in range(comb(n + 1, 3) + 1):
        for x in basic(n, r):
            for lab in labels(r):
                yield yr.move(x, lab.__getitem__)


def count_by_limits(n, s):
    """不取记录，直接数第二数至多 s+2 的原生整数词。n≥3。"""

    def final(y):
        if len(y) == n - 1:
            return limit(y)
        return sum(final(y + (j,)) for j in range(1, limit(y) + 1))

    if n < 3:
        raise ValueError
    return sum(final((1, j)) for j in range(1, s + 3))


def numbers(n=4):
    a = count(n)
    if n >= 3:
        c = a["by_rank"]
        for i in range(-1, len(c) + 2):
            assert sum(m * comb(i + 1, k) for k, m in enumerate(c)) == count_by_limits(
                n, i
            )
    return a


if __name__ == "__main__":
    import sys

    for n in range(1 + int(sys.argv[1] if sys.argv[1:] else 3)):
        print(numbers(n), flush=True)

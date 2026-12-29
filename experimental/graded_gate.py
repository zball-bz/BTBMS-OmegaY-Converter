"""逐列上界和最大返回前缀。见 graded_gate.md、graded_letters_returns.md。

比较时保留所有真实位置，早号由同一张有序表解释。程序不会运行 BT 转换器、
升帽或降帽。Audit 只是一种从具体 Y 样本获得已登记低位费用的方式。
"""

from collections import Counter
from random import Random
from full import weak_y as w, template_self as ts
from . import graded_letters as g


def compare(x, y):
    """同一已知过去上，两份带实父的付款列作字典比较。"""
    return g.old._lex(
        x, y, lambda a, b: g.old._cmp(a[0], b[0]) or g.packets(False, a[1], b[1])
    )


def settle(items):
    """只在同父物理组内归约。"""
    out = []
    for q, h in items:
        while out and out[-1][0] == q and g.packets(False, out[-1][1], h) < 0:
            out.pop()
        out.append((q, h))
    return tuple(out)


def events(profiles, c):
    """在已经固定的有序前缀上读一枚试列，不查返回。"""
    k = len(c)
    p = w._profile(profiles[:k], c, w._save(profiles[:k], c))
    out = []
    for h in p.available:
        if w.root(h) >= k:
            continue
        q = next(
            x for x in reversed(range(k)) if c[x] >= h and profiles[x].floor(h) == h
        )
        out.append((h, q))
    return tuple(out)


def gate_charge(row, rate):
    """U 的普通低价由 rate(h,bottom) 提供，底父自己的自由低位总取裸。"""
    if not row:
        return ()
    bottom = row[0][1]

    def one(h):
        if w.degree(h):
            return g.up(w.degree(h))
        return g.EMPTY if w.root(h) == bottom else rate(h, bottom)

    return settle((q, one(h)) for h, q in row)


def group(h, i):
    old = tuple(v for v in h[:-1] if v[1] < i)
    return w.extend(old + (w.END,) if old else (), i, 0)


def extras(row, i):
    out = {}
    for h, _ in row:
        if w.root(h) < i:
            continue
        out.setdefault(group(h, i), []).append(h)
    return out


def transported(old, anchor, i, z, rate):
    """从已读的源列、落地点的旧实事件以及像端低费直接给出预报的 U。"""
    if not old:
        return ()
    k = z - i
    shift = lambda x: x + k if x >= i else x
    b = shift(old[0][1])
    new = extras(anchor, i)

    def one(h):
        if w.degree(h):
            return g.up(w.degree(h))
        return g.EMPTY if w.root(h) == b else rate(h, b)

    def walk():
        for h, q in old:
            for v in new.get(h, ()):
                yield shift(q), one(v)
            yield shift(q), one(w.moved(h, i, k))

    return settle(walk())


def largest(table, z):
    return next((i for i in reversed(range(2, z)) if table[z][:i] == table[i]), None)


def scope_check(A, pr, R, i, z, X):
    """检查到预报 X 的根号和实行分组。调用者保证此门到 X 前仍相等。"""
    b = A[z][i]
    a = pr[i].take(pr[i].mass(b) + 1)[0]
    assert b <= max(A[z][i:]) < a
    diff = z - i
    x = X - diff
    expected = w._copy(pr, A, A[x], i, diff)
    current = events(pr, expected)
    old = tuple((w.moved(h, i, diff), q + diff if q >= i else q) for h, q in R[x])
    unchanged = tuple(
        (h, q) for h, q in current if not any(i <= v < z for v, d in w.pairs(h))
    )
    assert old == unchanged
    seen = set(current)
    for h, q in current:
        if not any(i <= v < z for v, d in w.pairs(h)):
            continue
        assert (w.moved(group(h, i), i, diff), q) in seen
        base = tuple(z0 for z0 in h[:-1] if z0[1] < z) + (w.END,)
        assert (base, q) in seen
    return expected, current, len(current) - len(old)


class Audit:
    """给定相对头（不含 1,2），定位实际公开列，分别核查 U 和复制等式。"""

    def __init__(self, h):
        self.h = h
        self.y = (1, 2) + h
        self.a = A = g.prepare(self.y)
        self.pr = w.packed(self.y, False)[1]
        self.R = A.rr
        self.names = tuple(range(2, len(A)))
        self.excluded = {k for i in A.owner for k, j in A.raw[i] if k < A.stop[i]}

    def public(self, i):
        return i in self.a.levels and i not in self.excluded

    def rate(self, h, bottom):
        owner = self.a.cover[bottom].get(h)
        return g.EMPTY if owner is None else g.price(self.y, self.a, owner, self.names)

    def actual(self, j):
        A = self.a
        path = tuple(range(2, j))
        assigned = [
            (p, g.EMPTY if mark is None else g.price(self.y, A, mark, path))
            for p, mark in A.levels[j]
        ]
        if j in A.mark:
            assigned += g.amount(self.y, A, j, path)
        return settle(assigned)

    def quote(self, j, n):
        if not n:
            return ()
        return gate_charge(events(self.pr, w._read(self.pr[:j], n)), self.rate)

    def check(self, bounds=True, copies=True):
        c = Counter()
        A, pr, R = self.a, self.pr, self.R
        if bounds:
            for j in range(3, len(A)):
                if not self.public(j):
                    continue
                C = self.actual(j)
                U = gate_charge(R[j], self.rate)
                lo = self.quote(j, self.y[j] - 1)
                assert compare(lo, C) < 0 and compare(C, U) <= 0, (self.h, j)
                c["cell"] += 1
        if copies:
            for z in range(3, len(A) - 1):
                i = largest(A, z)
                if i is None:
                    continue
                if z > i + 1 and A[z][i] < g.B:
                    continue
                for X in range(z + 1, len(A)):
                    expected, row, ext = scope_check(A, pr, R, i, z, X)
                    paid = gate_charge(row, self.rate)
                    via = transported(R[X - z + i], R[z], i, z, self.rate)
                    assert via == paid, (self.h, i, z, X)
                    if bounds and self.public(X):
                        C = self.actual(X)
                        assert (compare(C, paid) <= 0) == (
                            A[X][::-1] <= expected[::-1]
                        ), (self.h, i, z, X)
                        c["gate"] += 1
                    c["copy"] += 1
                    c["extra"] += ext
                    if expected != A[X]:
                        break
        return c


def maximal(h):
    a = w.encode((1, 2) + h, check=False)
    b, p = w.packed((1, 2) + h + (1,), False)
    n = len(a)
    return min(
        (
            w._save(p, w._copy(p, a, a[n - m + i], i, m - i))
            for m in range(3, n)
            for i in range(2, m)
            if a[m][:i] == a[i]
            and all(
                a[t] == w._copy(p, a, a[t - m + i], i, m - i) for t in range(m + 1, n)
            )
        ),
        default=None,
    )


def samples(first, n, seed):
    rng = Random(seed)
    for _ in range(n):
        h = (4, first)
        for j in range(rng.randrange(3, 10)):
            m = maximal(h)
            if m is None or m < 8:
                break
            r = rng.choice(h[1:])
            k = rng.choice(
                (
                    m,
                    m - 1,
                    m - 2,
                    m - 3,
                    m // 2,
                    r + 1,
                    r + 2,
                    r,
                    2 * r,
                    rng.randint(8, m),
                )
            )
            if 8 <= k <= m:
                h += (k,)
        if ts.stable(False, h):
            yield h


def test(first=10, n=500, seed=392):
    c = Counter()
    for h in samples(first, n, seed):
        a = Audit(h)
        c += a.check()
        c["rows"] += 1
    return c


if __name__ == "__main__":
    import sys

    print(test(*map(int, sys.argv[1:])))

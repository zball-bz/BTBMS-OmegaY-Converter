"""分支比较抽象条件的独立反例，非真实 Y / BT 的反例。见 fan_limits.md。"""

from collections.abc import Callable
from dataclasses import dataclass
from itertools import product


def first(w, x):
    n = 0
    while n < len(w) and w[n] == x:
        n += 1
    return n


def head(e, m=0):
    return (4,) * e + (3,) * m


def split(w):
    e = first(w, 4)
    m = first(w[e:], 3)
    return e, m, w[e + m :]


def peel(w, b):
    j = 0
    while w[2 * j : 2 * j + 2] == (2, b):
        j += 1
    return j, w[2 * j :]


@dataclass(frozen=True)
class Tree:
    special: Callable[[int, int], bool]

    def accepts(self, w):
        e, m, a = split(w)
        if self.special(e, m + 1):
            _, r = peel(a, 3)
            return not any(x != 1 for x in r[first(r, 2) :])
        _, r = peel(a, 1)
        return r == (2,) or all(x == 1 for x in r)

    def step(self, w, n):
        if not w or w[-1] == 1:
            return w[:-1]
        e, m, r = split(w)
        if w[-1] == 2:
            return w[:-1] + (1,) * n
        if w[-1] == 3:
            if r:
                return w[:-1] + (2,) * n
            return w[:-1] + (2, 3 if self.special(e, m) else 1) * n
        return w[:-1] + (3,) * n

    def to_plain(self, w):
        e, m, r = split(w)
        d = next((x for x in range(1, m + 2) if self.special(e, x)), None)
        if d is None:
            return head(2 * e, m) + r
        if d <= m:
            return head(2 * e + 1, m - d) + r
        j, a = peel(r, 3)
        h = first(a, 2)
        return head(2 * e, m + j) + (2, 1) * h + a[h:]

    def from_plain(self, w):
        e, m, r = split(w)
        if not self.special(e, m + 1):
            return w
        j, a = peel(r, 1)
        return head(e, m) + (2, 3) * j + a


def example():
    plain = Tree(lambda _e, _d: False)
    times = {0: 1, 1: 6, 3: 14, 4: 2}
    t = Tree(lambda e, d: times.get(e) == d)
    for x, f, y in ((t, t.to_plain, plain), (plain, t.from_plain, t)):
        carry = None
        words = []
        for k in range(9):
            words.extend(w for w in product((1, 2, 3, 4), repeat=k) if x.accepts(w))
        for w in sorted(words):
            v = f(w)
            assert y.accepts(v) and len(v) <= 2 * len(w)
            assert carry is None or carry < v
            carry = v
            assert x.accepts(w[:-1]) and x.accepts(w + (1,))
            if not w or w[-1] == 1:
                continue
            assert all(x.accepts(w[:-1] + (j,)) for j in range(1, w[-1] + 1))
            a = x.step(w, 0)
            assert a == w[:-1]
            for n in range(1, 8):
                b = x.step(w, n)
                assert x.accepts(b) and a < b < w
                assert b[: len(a)] == a and b[len(a)] == w[-1] - 1
                a = b
        print(len(words), "个词通过前缀、顺序和复写检查")
    for e, d in times.items():
        y = head(e + 1)
        j = next(j for j in range(d + 1) if t.step(y, j) >= head(e, d))
        assert j == d
        print("e =", e, "达到前缀的最小支号是", j)


if __name__ == "__main__":
    example()

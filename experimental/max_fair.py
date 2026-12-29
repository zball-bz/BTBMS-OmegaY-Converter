"""有限 MAX 反射、十五列界和原生序数插入。详见 max_fair.md。

本文件独立测试三个接口，尚未实现由有限证明生成下降历史标号的过程。
"""
from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass
from itertools import count

from full import weak_y as wy
from full.normal_y import normalize
from full.ordinal_y import exp_omega
from .cnf_upper import y_diagonal


def seed_for(h, bands=4):
    """给定有限键长、带数，返回两点初始的 Y 标记词。"""
    if type(h) is not int or type(bands) is not int or h < 1 or bands < 2:
        raise ValueError("键长至少 1，带数至少 2")
    return y_diagonal((h,) * (bands + 1) + (0,) * 9)


def bound(n):
    """返回 V_n 的完整实际数列。高层所需内存可很大。"""
    if type(n) is not int or n < 0:
        raise ValueError("层数必须是非负整数")
    return seed_for(n + 3)


def _delta(H, x):
    for j in reversed(range(len(H))):
        if H[j] > (H[j - 1] if j else 0):
            return H[:j] + (H[j] - 1,) + (x,) * (len(H) - j - 1)
    return ()


def _queue(R):
    for d in count(1):
        for x in range(d + 1):
            for y in range(d + 1):
                if x != y:
                    for i in reversed(range(R)):
                        yield i, x, y


class MaxFair:
    """点和键对外用诞生号。表中条目及内部 fire 使用位置号。"""
    def __init__(self, h, R=4):
        if not (h >= 1 and R >= 2):
            raise ValueError("键长至少 1，带数至少 2")
        self.h, self.R = h, R
        self.names, self.pos = [0, 1], [0, 1]
        self.M = {(i, x, y): (x,) * h for i in range(R)
                  for y in range(2) for x in range(y + 1)}
        self.queue = _queue(R)
        self.steps = 0

    def _ensure(self, last):
        while len(self.names) <= last:
            self.advance()

    def advance(self):
        i, a, b = next(self.queue)
        if max(a, b) >= len(self.names) or not self.M.get((i, self.pos[a], self.pos[b])):
            i, a, b = 0, 0, 1
        c, u = self.pos[a], self.pos[b]
        H = self.M[i, c, u]
        extra = u - c
        prev = self.names
        N = len(prev)
        self.names = prev[:c] + list(range(N, N + extra)) + prev[c:]
        self.pos = [0] * len(self.names)
        for j, v in enumerate(self.names):
            self.pos[v] = j
        def shift(t):
            return tuple(z if z < c else z + extra for z in t)
        def price(j, x, y):
            if y < u:
                return self.M[j, x, y]
            if x < c:
                return shift(self.M[j, x, y - extra])
            if x >= u:
                return shift(self.M[j, x - extra, y - extra])
            if j > i:
                return ()
            leg = self.M[j, x, u]
            if j == i:
                leg = min(leg, _delta(H, x))
            clip = tuple(min(v, x) for v in shift(self.M[j, c, y - extra]))
            return min(leg, clip)
        self.M = {(j, x, y): price(j, x, y) for j in range(self.R)
                  for y in range(len(self.names)) for x in range(y + 1)}
        self.steps += 1
        return i, a, b, prev[:u], self.names[:u]

    def lt(self, x, y):
        self._ensure(max(x, y))
        return self.pos[x] < self.pos[y]

    def edge(self, i, key, x, y):
        self._ensure(max(x, y, *key))
        t = tuple(self.pos[v] for v in key)
        return (len(t) == self.h and 0 <= i < self.R and self.pos[x] < self.pos[y]
                and all(a <= b for a, b in zip(t, t[1:])) and t[-1] <= self.pos[x]
                and t <= self.M[i, self.pos[x], self.pos[y]])

    def reflect(self, points, i, key, x, y):
        if x not in points or not all(self.lt(a, y) for a in points) or not self.edge(i, key, x, y):
            raise ValueError("控制位置、前缀或控制边不合法")
        while True:
            j, a, b, old, new = self.advance()
            if (j, a, b) == (i, x, y):
                g = dict(zip(old, new))
                return {v: g[v] for v in points}


@dataclass
class Entry:
    point: object
    trail: tuple
    label: tuple
    image: tuple
    lower: tuple


class OrdinalRecorder:
    """给定任意确实下降的历史函数，用 Y 的原生加法和幂插入一个有顶层。"""
    def __init__(self, top, first, successor, label, lower=()):
        self.first, self.successor, self.label = first, successor, label
        key = tuple(label((top,)))
        image = normalize(tuple(lower) + exp_omega(key))
        self.entries = [Entry(top, (top,), key, image, tuple(lower))]

    def add(self, point):
        if not self.first <= point <= self.entries[-1].point:
            raise ValueError("层外输入")
        i = bisect_left(self.entries, point, key=lambda e: e.point)
        right = self.entries[i]
        if point == right.point:
            return right.image
        trail = right.trail + (point,)
        key = tuple(self.label(trail))
        if not wy.standard(key) or key >= right.label:
            raise ValueError("历史标号不标准或没有下降")
        image = normalize(right.lower + exp_omega(key))
        if not right.lower < image < right.image:
            raise ArithmeticError("插入界失效")
        self.entries.insert(i, Entry(point, trail, key, image, right.lower))
        right.lower = image
        return image

    def reserve(self, z):
        z = tuple(z)
        if not wy.standard(z):
            raise ValueError("仅可查询标准词")
        i = bisect_left(self.entries, z, key=lambda e: e.image)
        if i == len(self.entries):
            raise ValueError("层外查询")
        right = self.entries[i]
        if right.image == z:
            return right.point
        right.lower = max(right.lower, z)
        return self.first if not i else self.successor(self.entries[i - 1].point)


def check():
    from itertools import combinations, combinations_with_replacement
    import random
    rng = random.Random(322)
    for n in range(3):
        v = bound(n)
        assert wy.standard(v) and len(v) == 15
        assert exp_omega(v) == v
        print(f"V_{n} 的首五项为 {v[:5]}，末项为 {v[-1]}。", flush=True)
    for h in (1, 2, 3, 4):
        t = MaxFair(h)
        for _ in range(12):
            M = t.M
            names = t.names
            N = len(names)
            j, c, u, pre, post = t.advance()
            cc, uu = names.index(c), names.index(u)
            assert cc < uu
            old = [t.pos[k] for k in names]
            H = M[j, cc, uu]
            for (l, a, b), v in M.items():
                assert t.M[l, old[a], old[b]] == tuple(old[k] for k in v)
                if b < uu:
                    assert t.M[l, a, b] == v
                if b == uu and a < b:
                    for q in combinations_with_replacement(range(a + 1), h):
                        if q <= v and (l, q) < (j, H):
                            assert q <= t.M[l, a, old[cc]]
            assert t.names[-1] == 1 and len(t.names) > N
            for l in range(t.R):
                for a, b, z in combinations(range(len(t.names)), 3):
                    for q in combinations_with_replacement(range(a + 1), h):
                        if q <= t.M[l, b, z]:
                            assert (q <= t.M[l, a, b]) == (q <= t.M[l, a, z])
        g = t.reflect([0], 3, (0,) * h, 0, 1)
        assert t.lt(g[0], 0) and t.edge(2, (g[0],) * h, g[0], 0)
    for _ in range(14):
        rec = OrdinalRecorder(19, 0, lambda x: x + 1, lambda h: (1,) * h[-1])
        seq = list(range(19))
        rng.shuffle(seq)
        answers = []
        for point in seq:
            z = rec.add(point)
            for trial in (z, z[:-1], wy.step(z, 1)):
                answers.append((trial, rec.reserve(trial)))
        for trial, ans in answers:
            assert ans == next(e.point for e in rec.entries if e.image >= trial)
        assert all(a.image < b.image for a, b in zip(rec.entries, rec.entries[1:]))
    print("四种键长的 MAX 支付和反射、14 个插入日程及 798 次覆盖查询通过。")


if __name__ == "__main__":
    check()

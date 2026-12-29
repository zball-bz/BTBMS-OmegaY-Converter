"""弱 ω-Y 的可用地址不逐行枚举。按付款关系恒定的地址段作三角矩阵乘积。

适用于形如 (1,n,u)[m] 的高次数宽支。与 weak_y 用相同的地址和列表示。
算法推导与核验说明见 mass_y.md。
"""

from __future__ import annotations

from bisect import bisect_left
from functools import lru_cache

from . import weak_y as wy


def each(b):
    while b:
        u = b & -b
        yield u.bit_length() - 1
        b -= u


@lru_cache(maxsize=128)
def identity(n):
    return tuple(tuple(int(i == j) for j in range(n)) for i in range(n))


@lru_cache(maxsize=32768)
def event(edges, r):
    """一处的出现列位图与质量变换。最后一坐标专为当前列累计。"""
    n = len(edges)
    rows = list(identity(n + 1))
    active = 1 << r
    for j in range(r + 1, n):
        used = edges[j] & active
        if used:
            active |= 1 << j
            v = list(rows[j])
            for p in each(used):
                for k in range(r, p + 1):
                    v[k] -= rows[p][k]
            rows[j] = tuple(v)
    if active & (1 << (n - 1)):
        rows[-1] = rows[-2][:-1] + (1,)
    return active, tuple(rows)


def join(before, after):
    n = len(before)
    ident = identity(n)
    if after is ident:
        return before
    if before is ident:
        return after
    out = list(before)
    for i, line in enumerate(after):
        if line is ident[i]:
            continue
        row = list(before[i])
        for j in range(i):
            z = line[j]
            if z:
                for k in range(j + 1):
                    row[k] += z * before[j][k]
        out[i] = tuple(row)
    return tuple(out)


def act(row, v):
    return sum(a * b for a, b in zip(row, v) if a)


@lru_cache(maxsize=16384)
def uniform(edges, r, d):
    """首个新根为 r、末次为 d 的完整地址段，包含所有真延伸。"""
    mask, b = event(edges, r)
    if d == 0 or mask == 1 << r:
        return b
    t = identity(len(b))
    for j in each(mask ^ (1 << r)):
        t = join(t, band(edges, j, d))
    return join(t, b)


@lru_cache(maxsize=16384)
def band(edges, r, d):
    if not d:
        raise ValueError("空段")
    if d == 1:
        return uniform(edges, r, 0)
    return join(band(edges, r, d - 1), uniform(edges, r, d - 1))


class Profile:
    """只求需要的端点、向下取整和累计质量。"""

    def __init__(self, A, nums):
        self.index = i = len(A) - 1
        self.value = nums[i]
        self.values = tuple(nums) + (0,)
        by = {}
        for j, c in enumerate(A):
            for k, h in enumerate(c):
                if h:
                    by.setdefault(h, []).append((j, k))
        self.keys = sorted(by)
        self.maxD = max((h[0][2] for h in self.keys), default=-1)
        self.graphs = [()] * (len(self.keys) + 1)
        g = [0] * (i + 1)
        self.graphs[-1] = tuple(g)
        for j in range(len(self.keys) - 1, -1, -1):
            for u, t in by[self.keys[j]]:
                g[u] |= 1 << t
            self.graphs[j] = tuple(g)
        self.takes = {}
        self.masses = {(): 0}
        self.floors = {}
        self.full = None

    def _compute(self, target=None, limit=None, strict=False):
        i = self.index
        v = self.values
        last = ()

        def walk(h, r, d):
            nonlocal v, last
            if limit and h[:-1] > limit:
                return True
            index = bisect_left(self.keys, h)
            g = self.graphs[index]
            has, base = event(g, r)
            at = has & (1 << i)
            # 区间内没有比较边界，且本次查询无需停在区间内部。
            if (
                not limit or h < limit or h == limit and not strict
            ) and index == bisect_left(self.keys, h[:-1]):
                t = uniform(g, r, d)
                s = act(t[-1], v)
                if not target or s < target:
                    if not at and s != v[-1]:
                        raise ArithmeticError("不可见的区间误收了质量")
                    v = tuple(act(row, v) for row in t)
                    if at:
                        last = h
                    return h == limit
            # 否则只遍历本前缀的实际子段。父地址排在它的全部延伸以后。
            for q in each(has ^ (1 << r)):
                for j in range(d):
                    if walk(wy.extend(h, q, j), q, j):
                        return True
            if limit and (h > limit or strict and h == limit):
                return True
            v = tuple(act(row, v) for row in base)
            if at:
                last = h
                if target and v[-1] >= target:
                    return True
            return h == limit

        for r in range(i):
            for d in range(self.maxD + 1):
                if walk(wy.extend((), r, d), r, d):
                    return last, v[-1]
        if v[i] != 1:
            raise ArithmeticError("最高行扣除后余值不为 1")
        self.full = last, v[-1]
        if target and target > v[-1]:
            return wy.extend((), i, target - v[-1] - 1), target
        return last, v[-1]

    def _all(self):
        if self.full is None:
            self._compute()
        return self.full

    def take(self, amount):
        if amount in self.takes:
            return self.takes[amount]
        v = self._compute(target=amount)
        self.takes[amount] = v
        self.masses[v[0]] = v[1]
        return v

    def mass(self, h):
        if h in self.masses:
            return self.masses[h]
        if h[0][1] == self.index:
            if len(h) != 2:
                raise ValueError("自由位置含有多余的后缀")
            val = self._all()[1] + wy.degree(h) + 1
        else:
            v, val = self._compute(limit=h)
            if v != h:
                raise ValueError("当前列不含这个地址")
        self.masses[h] = val
        return val

    def floor(self, h, *, strict=False):
        if not h or h[0][1] > self.index:
            return h
        if h[0][1] == self.index:
            d = h[0][2] - int(strict or len(h) > 2)
            return wy.extend((), self.index, d) if d >= 0 else self._all()[0]
        k = h, strict
        if k in self.floors:
            return self.floors[k]
        v, val = self._compute(limit=h, strict=strict)
        self.floors[k] = v
        self.masses[v] = val
        return v


def unpack(y, *, check=False):
    y = tuple(y)
    if any(type(t) is not int or t <= 0 for t in y) or (y and y[0] != 1):
        raise ValueError("非空词须以 1 起首且各位均为正整数")
    profiles = []
    a, width = 0, 1
    table = []
    for j, v in enumerate(y):
        c = wy._read(profiles, v)
        if check and j:
            renew = j == 1
            if j > 1:
                old = a + 1 + (j - a - 1) % width
                bound = wy._copy(profiles, table, table[old], a, j - old)
                if c[::-1] > bound[::-1]:
                    raise ValueError("超过原生返回上界")
                renew = c != bound
            if renew and j + 1 < len(y):
                a = wy.bad_root(wy._read(profiles, v + 1))
                width = j - a
        table.append(c)
        if j + 1 < len(y):
            profiles.append(Profile(table, y[: j + 1]))
    return tuple(table), profiles


def standard(y):
    try:
        unpack(y, check=True)
    except ValueError:
        return False
    return True


@lru_cache(maxsize=1536)
def _step(y, n, check):
    table, P = unpack(y, check=check)
    if not n or not y or y[-1] == 1:
        return y[:-1]
    seam, a = wy._seam(table, P)
    x = len(y) - 1
    width = x - a
    out = list(table[:-1])
    nums = list(y[:-1])
    for i in range(x, x + n * width):
        if i == x:
            c = seam
        else:
            f = a + 1 + (i - a - 1) % width
            c = wy._copy(P, out, out[f], a, i - f)
        v = wy._save(P, c)
        nums.append(v)
        out.append(c)
        if i + 1 < x + n * width:
            P.append(Profile(out, nums))
    return tuple(nums)


def step(y, n, *, check=True):
    """用原生坏根、接缝与整块搬移，参数 n 为完整份数。"""
    if type(n) is not int or n < 0:
        raise ValueError("下标须为非负整数")
    return _step(tuple(y), n, check)

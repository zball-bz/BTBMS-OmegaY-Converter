"""单对上界表的整段读数。次数可以很大。证明和适用条件见 root_matrix.md。"""

from functools import lru_cache
from itertools import accumulate
from math import comb


def _right(v, matrix):
    out = [0] * len(v)
    for i, x in enumerate(v):
        if x:
            for j, a in enumerate(matrix(i)):
                out[j] += x * a
    return tuple(out)


@lru_cache(maxsize=65536)
def level(k, d):
    """同一档 (r,d) 下有 k 个收款位置时的逆差分矩阵末行。"""
    if d == 0:
        return (1,) * (k + 1)
    v = (0,) * k + (1,)
    for i in range(1, k):
        v = v[:i] + _right(v[i:], lambda t: product(t, d))
    return tuple(accumulate(reversed(v)))[::-1]


@lru_cache(maxsize=65536)
def product(k, n):
    """P_k(n) 是层号 0,…,n−1 的矩阵依次相乘，列向量最先作用的是 n−1。"""
    if not n or not k:
        return (0,) * k + (1,)
    degree = k * (k + 1) // 2
    if n <= min(degree, 128):
        return _right(product(k, n - 1), lambda t: level(t, n - 1))
    if n <= degree:
        v = (0,) * k + (1,)
        for h in range(n):
            v = _right(v, lambda t: level(t, h))
        return v
    terms = [0] * (k + 1)
    for i in range(degree + 1):
        c = (-1 if (degree - i) % 2 else 1) * comb(n, i) * comb(n - i - 1, degree - i)
        for j, v in enumerate(product(k, i)):
            terms[j] += c * v
    return tuple(terms)


@lru_cache(maxsize=65536)
def run(k, lo, stop):
    """逆读连续的 stop−1,…,lo 档所需末行。"""
    if lo + 1 == stop:
        return level(k, lo)
    v = list(product(k, stop))
    if lo:
        for i, c in enumerate(product(k, lo)[:-1]):
            if c:
                w = run(i, lo, stop)
                for j, q in enumerate(w):
                    v[j] -= c * q
    return tuple(v)


def decode(rows, *, explicit_zero=False):
    """每列给底父和额外要求 (实父,首根,次数)。其余全由底父链补最低行。"""
    n = len(rows)
    if not n:
        return ()
    limits = {}
    active = {}
    for j, (_, edges) in enumerate(rows):
        for p, a, d in edges:
            if not int(not explicit_zero) <= a <= p < j or d < 0:
                raise ValueError("正行的标号不合法")
            limits.setdefault(a, set()).add(d)
            if p == a:
                active.setdefault(a, []).append((j, d))
    x = [1] * n
    for a in sorted(limits, reverse=True):
        low = sorted(limits[a])
        for i in range(len(low) - 1, -1, -1):
            d = low[i]
            floor = low[i - 1] + 1 if i else 0
            for j, cap in reversed(active[a]):
                if cap < d:
                    continue
                seq = [p for p, r, h in rows[j][1] if p > a and (r, h) >= (a, d)]
                z = run(len(seq) + 1, floor, d + 1)
                x[j] += z[0] + sum(q * x[p] for q, p in zip(z[1:], seq))
    for j, (p, _) in enumerate(rows):
        if x[j] <= 0:
            raise ValueError("最低行单项质量不是正数")
        if p >= 0 and not explicit_zero:
            x[j] += x[p]
    return tuple(x)

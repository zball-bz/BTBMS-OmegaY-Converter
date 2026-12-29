"""无提取 weak magma ω-Y。用多尺度祖先表作整数读写和原生复制。

依据 Phyrion1343/1Y-OmegaY-Normalization-Lean 的 addresses、copy、returns。
只展开每个已使用的有限地址段。大指数的表有可能非常大。
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from itertools import accumulate

# 实对 (p,d) 存作 (0,p,d)，结束标记放在任一实对之后。
# 因而非空地址的真延伸更小，另有空元组作为底。
END = (1, 0, 0)
BOTTOM = ()
Address = tuple[tuple[int, int, int], ...]
Column = tuple[Address, ...]
Table = tuple[Column, ...]


def extend(h: Address, p: int, d: int) -> Address:
    if d < 0 or p < 0 or (h and (h[-2][1] >= p or h[-2][2] <= d)):
        raise ValueError("不合法的地址延伸")
    return h[:-1] + ((0, p, d), END)


def root(h):
    return h[-2][1] if h else -1


def degree(h):
    return h[-2][2] if h else -1


def pairs(h):
    return tuple((p, d) for _, p, d in h[:-1])


def moved(h, a, delta):
    if not delta or root(h) < a:
        return h
    return tuple((0, p + delta if p >= a else p, d) for _, p, d in h[:-1]) + (END,)


def peak(c):
    return max(c, default=BOTTOM)


def bad_root(c):
    h = peak(c)
    return len(c) - 1 - c[::-1].index(h) if h else -1


@dataclass(frozen=True)
class Profile:
    """本列所有实地址、它们之前的自由地址及累计质量。末尾无界段另算。"""

    index: int
    value: int
    available: Column
    sums: tuple[int, ...]

    def through(self, h):
        """枚举 L_i 中截至 h 的每一笔质量，供以后各列读入。"""
        i = self.index
        k = bisect_right(self.available, h)
        for j in range(k):
            yield self.available[j], self.sums[j] - (self.sums[j - 1] if j else 0)
        if h and h[0][1] == i:
            for d in range(degree(h) + 1):
                yield extend(BOTTOM, i, d), 1

    def mass(self, h):
        if not h:
            return 0
        if h[0][1] == self.index:
            if len(h) != 2:
                raise ValueError("列顶自由地址有多余的后缀")
            return (self.sums[-1] if self.sums else 0) + degree(h) + 1
        k = bisect_left(self.available, h)
        if k >= len(self.available) or self.available[k] != h:
            raise ValueError("该地址不能在指定列使用")
        return self.sums[k]

    def take(self, amount):
        k = bisect_left(self.sums, amount)
        if k < len(self.sums):
            return self.available[k], self.sums[k]
        d = amount - (self.sums[-1] if self.sums else 0) - 1
        return extend(BOTTOM, self.index, d), amount

    def floor(self, h, *, strict=False):
        """当 h 高于整个 L_i 时仅作 min 的右操作数。"""
        if not h or h[0][1] > self.index:
            return h
        if h[0][1] == self.index:
            d = h[0][2] - int(strict or len(h) > 2)
            if d >= 0:
                return extend(BOTTOM, self.index, d)
        k = (bisect_left if strict else bisect_right)(self.available, h)
        return self.available[k - 1] if k else BOTTOM


class _Compress(Exception):
    """某列所用的实际地址过多，改用按次数分段的矩阵读数。"""


def _profile(profiles, c, value, *, adaptive=False):
    i = len(c)
    losses = {}
    for j, h in enumerate(c):
        if h:
            if adaptive and h[0][1]==j and degree(h)>48:
                raise _Compress
            for b, mass in profiles[j].through(h):
                losses[b] = losses.get(b, 0) + mass
    if adaptive and sum(1+degree(k)for k in losses)>4096+24*i:
        raise _Compress
    pre = value
    keys, weights = [], []
    for h in sorted(losses):
        for d in range(degree(h)):
            keys.append(extend(h, i, d))
            weights.append(pre)
        pre -= losses[h]
        keys.append(h)
        weights.append(pre)
    if pre != 1:
        raise ValueError("差分列顶值不为 1")
    return Profile(i, value, tuple(keys), tuple(accumulate(weights)))


def _read(profiles, value):
    c = [BOTTOM] * len(profiles)
    for j in range(len(c) - 1, -1, -1):
        p = profiles[j]
        if value > p.value:
            c[j], used = p.take(value - p.value)
            value -= used
    if value != 1:
        raise ValueError("ω-Y 列无法还原")
    return tuple(c)


def _save(profiles, c, check=False):
    if len(profiles) != len(c):
        raise ValueError("祖先表列号不连续")
    v = 1 + sum(profiles[i].mass(h) for i, h in enumerate(c) if h)
    if check and c != _read(profiles, v):
        raise ValueError("非有序表")
    return v


def _copy(profiles, table, old, a, delta):
    z = a + delta
    b = moved(old[a], a, delta)
    middle = tuple(min(table[z][j], profiles[j].floor(b)) for j in range(a, z))
    return old[:a] + middle + tuple(moved(h, a, delta) for h in old[a:])


def _unpack(y, check, *, adaptive=False):
    if any(type(v) is not int or v <= 0 for v in y) or (y and y[0] != 1):
        raise ValueError("非空 ω-Y 应以 1 开始，所有项均为正整数")
    profiles, table = [], []
    gate = None
    for i, v in enumerate(y):
        c = _read(profiles, v)
        if check and i >= 1:
            renew = i == 1
            if not renew:
                a, w = gate
                f = a + 1 + (i - a - 1) % w
                bound = _copy(profiles, table, table[f], a, i - f)
                if c[::-1] > bound[::-1]:
                    raise ValueError(f"第 {i + 1} 项超过标准词的返回上界")
                renew = c != bound
            if renew and i + 1 < len(y):
                a = bad_root(_read(profiles, v + 1))
                gate = (a, i - a)
        table.append(c)
        if i + 1 < len(y):
            profiles.append(_profile(profiles, c, v, adaptive=adaptive))
    return tuple(table), profiles


def large(y):
    """完整列操作用压缩的次数段。逐行算法仍须显式请求 rows。"""
    return len(y)>=3 and any(type(n) is int and n>4096 for n in y)


def packed(y,check=False):
    y=tuple(y)
    try:
        return _unpack(y,check,adaptive=True)
    except _Compress:
        from . import polynomial_y as poly
        return poly.unpack(y,check=check)


def encode(y, *, check=True) -> Table:
    return packed(tuple(y), check)[0]


def decode(table, *, check=True):
    try:
        return _plain_decode(table,check=check)
    except _Compress:
        from . import polynomial_y as poly
        return poly.decode(table,check=check)


def _plain_decode(table, *, check=True):
    profiles, result = [], []
    for j, c in enumerate(table):
        v = _save(profiles, c, check)
        result.append(v)
        if j + 1 < len(table):
            profiles.append(_profile(profiles, c, v, adaptive=True))
    return tuple(result)


def standard(y):
    try:
        encode(y)
    except ValueError:
        return False
    return True


def cut(y, *, check=True):
    """原表、降低后的接缝、坏根号。零末列的坏根号为 -1。"""
    table, profiles = packed(tuple(y), check)
    return table, *_seam(table, profiles)


def _seam(table, profiles):
    if not table or not peak(table[-1]):
        return (), -1
    c = table[-1]
    a = bad_root(c)
    pred = profiles[a].floor(c[a], strict=True)
    return table[a] + (pred,) + c[a + 1 :], a


def step(y, n, *, check=True):
    if type(n) is not int or n < 0:
        raise ValueError("参数须为非负整数")
    y = tuple(y)
    try:
        return _explicit_step(y,n,check)
    except _Compress:
        from . import polynomial_y as poly
        return poly.step(y,n,check=check)


def _explicit_step(y,n,check):
    table, profiles = _unpack(y, check, adaptive=True)
    seam, a = _seam(table, profiles)
    if n == 0 or a < 0:
        return y[:-1]
    x = len(y) - 1
    width = x - a
    out, vals = list(table[:-1]), list(y[:-1])
    for i in range(x, x + n * width):
        if i == x:
            c = seam
        else:
            f = a + 1 + (i - a - 1) % width
            c = _copy(profiles, out, out[f], a, i - f)
        v = _save(profiles, c)
        out.append(c)
        vals.append(v)
        if i + 1 < x + n * width:
            profiles.append(_profile(profiles, c, v, adaptive=True))
    return tuple(vals)


def rows(y, *, check=True):
    """读出每一列的实事件 (地址, 最近父)。推导中使用的普通行就是末指数零的事件。"""
    table, profiles = _unpack(tuple(y), check)
    if table:
        profiles.append(_profile(profiles, table[-1], y[-1]))
    result = []
    for i, p in enumerate(profiles):
        col = []
        for h in p.available:
            if root(h) < i:
                j = next(
                    j
                    for j in range(i - 1, -1, -1)
                    if table[i][j] >= h and profiles[j].floor(h) == h
                )
                col.append((h, j))
        result.append(tuple(col))
    return tuple(result)

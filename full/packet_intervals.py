"""独立 K 及到下一次转父为止的两个下标。见 packet_intervals.md。"""

from __future__ import annotations

from functools import lru_cache

from experimental import fan_epsilon as eps
from experimental import root_powers as rp
from experimental.root_packets import Packet, crown, triplet
from full import blocks
from full import ordinal_y as oy
from full import weak_y as w
from full.closed_fees import canonical
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step


def index(bt, W):
    if bt:
        return blocks.pack_bt(tuple(eps.exp_bt(b, check=False) for b in W))
    return blocks.pack_y(tuple(oy.exp_omega(t) for t in W))


def roots(bt, t):
    if bt:
        return tuple(
            eps.log_bt(b, check=False) for b in blocks.split_bt(t, check=False)
        )
    return tuple(oy.log_omega(canonical(z)) for z in oy.components(t))


def build(bt, d, t, last=None):
    return rp.build(bt, d, roots(bt, t), last, check=False)


def unit(bt):
    return ((),) if bt else (1,)


def heads_bt(d, b):
    i = 1
    R = []
    while i < len(b) and b[i] == ((0, rp.K(i, i) * d + rp.K(i, 0)),):
        j = next(
            (j for j in range(i + 1, len(b)) if not b[j] or b[j][0][0] < i), len(b)
        )
        t = rp.inside(i, b[i + 1 : j])
        if not bt_standard(t):
            raise ValueError("根后弱尾不是独立材料")
        R.append(t)
        i = j
    return index(True, R)


def heads_y(d, y):
    pre = crown(d) + (4,)
    if y[: len(pre)] != pre:
        return (1,)
    i = len(pre)
    f = d + 9
    out = []
    while y[i : i + 3] == triplet(d):
        i += 3
        j = next((a for a in range(i, len(y)) if y[a] <= f), len(y))
        out.extend((1,) + tuple(n - f + 1 for n in y[i:j]))
        i = j
    if y[i : i + 3] == (f, d + 14, d + 16):
        out.append(1)
    return normalize(tuple(out)) if out else (1,)


def _seek(bt, t, make):
    """从严格大于自身的正规函数反读。只在直接扫描失败时使用。"""
    z = t
    step = bt_step if bt else w.step
    one = unit(bt)
    while z:
        if z[-1:] == one:
            z = z[:-1]
            if make(z) <= t:
                return z
            continue
        j = 1
        while make(step(z, j)) <= t:
            j *= 2
        z = step(z, j)
    raise ArithmeticError("起点以前没有相邻区间")


@lru_cache(maxsize=512)
def floor(bt, d, t, *, search=True):
    if not Packet(d).at(bt) <= t < rp.limit(bt, d):
        raise ValueError("不在独立外名到换父的区间")

    def make(z):
        return build(bt, d, z)

    try:
        a = (heads_bt if bt else heads_y)(d, t)
        if a and a < t and make(a) <= t < make(a + unit(bt)):
            return a, make(a) == t
    except (ValueError, ArithmeticError, IndexError):
        pass
    if not search:
        raise ValueError("K 组直接反读未命中")
    a = _seek(bt, t, make)
    if not a < t or not make(a) <= t < make(a + unit(bt)):
        raise ArithmeticError("幂序未夹住输入")
    return a, make(a) == t


def value(bt, d, e, t):
    """读取完整外名列以后的闭材料。"""
    u = build(bt, d, e, ())
    if t < u:
        return None
    if bt:
        i = len(build(True, d, e))
        h = t[i][0][1][d:]
        v = rp._copy(
            tuple(() if c == ((i, ()),) else c for c in h), i + d + 1, -(i + d + 1)
        )
        return v if any(v) else v[:-1]
    a = t[len(u) :]
    i = next((k for k, x in enumerate(a) if x < d + 14), len(a))
    return normalize(tuple(x - d - 13 for x in a[:i]))


@lru_cache(maxsize=512)
def material(bt, d, e, t, *, search=True):
    high = build(bt, d, e + unit(bt))
    if not build(bt, d, e) <= t < high:
        raise ValueError("非本片的输入")

    def make(z):
        return build(bt, d, e, z)

    if t < make(()):
        return None
    try:
        a = value(bt, d, e, t)
        if (
            a is not None
            and a < t
            and (bt_standard if bt else w.standard)(a)
            and make(a) <= t < make(a + unit(bt))
        ):
            return a, make(a) == t
    except (ValueError, ArithmeticError, IndexError):
        pass
    if not search:
        raise ValueError("闭材料直接反读未命中")
    a = _seek(bt, t, make)
    if not a < t or not make(a) <= t < make(a + unit(bt)):
        raise ArithmeticError("材料未夹住输入")
    return a, make(a) == t


def locate(bt, d, t, *, search=True):
    if not (bt_standard if bt else w.standard)(t):
        raise ValueError("须给出一件标准项")
    e, hit = floor(bt, d, t, search=search)
    return e, hit, None if hit else material(bt, d, e, t, search=search)


def boundary(bt, d, t):
    if t < Packet(d).at(bt):
        return -1
    if t < rp.limit(bt, d):
        return 0
    return 1


def compare(d, y, b, recur):
    a = boundary(False, d, y)
    c = boundary(True, d, b)
    if a != c:
        return 1 if a > c else -1
    if a:
        return None
    try:
        u, e = floor(False, d, y, search=False)
        v, f = floor(True, d, b, search=False)
        z = recur(u, v)
        if z != 0:
            return z
        if e or f:
            return int(f) - int(e)
        s = material(False, d, u, y, search=False)
        t = material(True, d, v, b, search=False)
        if s is None or t is None:
            if bool(s) != bool(t):
                return 1 if s else -1
            return None
        z = recur(s[0], t[0])
        if z != 0:
            return z
        if s[1] or t[1]:
            return int(t[1]) - int(s[1])
    except ValueError:
        return None
    return None

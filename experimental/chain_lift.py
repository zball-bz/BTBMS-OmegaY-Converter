"""在任意正首对角后进行直至下一 Γ 点的双向延伸。见 chain_lift.md。

原理不假设更早各处已有算法。需要更小参数而不在已支持范围时明确抛出 Outside。
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from full import normal_y as ny
from full import ordinal_y as oy
from full import weak_y as wy
from full.embedding import bt_standard
from low import bridge, plain_y
from low.native_bt import show_bt

from . import cnf_upper as cnf


class Outside(ValueError):
    """某个下标的真值落在尚未提供换算的区间。"""


def move(b, offset):
    return tuple(tuple((p + offset, move(h, offset)) for p, h in c) for c in b)


def root_mark(a):
    return ((a, ()), (0, ()))


def _seed(base):
    out = oy.thin(base)
    if out[:2] != (1, 2) or any(x < 4 for x in out[2:]):
        raise ValueError("需要一个 1,2 后全部不小于 4 的原始基点")
    return out


def upper_b(base, j):
    """j=1 为下一 ε，j=2 为下一 φ₂，j=None 为下一 φ_ω。"""
    z = len(base)
    h = base + (root_mark(0),)
    if j is None:
        return h + (root_mark(z), ((z + 1, ()),))
    if type(j) is not int or j < 1:
        raise ValueError("等级应为正整数或 None")
    return h + (root_mark(z),) * (j - 1)


def lift_b(base, j, exponent):
    if not j:
        if j != 0:
            raise ValueError("要求非负有限等级")
        h = base
        anchor = 0
    else:
        h = upper_b(base, j)
        anchor = len(base)
    return h + tuple(c or ((anchor, ()),) for c in move(exponent, len(h)))


@lru_cache(maxsize=4096)
def upper_y(base, j):
    if j is None:
        return ny.normalize(_seed(base) + (4, 6, 7))
    if type(j) is not int or j < 1:
        raise ValueError("等级应为正整数或 None")
    return ny.normalize(_seed(base) + (4,) + (6,) * (j - 1))


@lru_cache(maxsize=4096)
def orbit_y(base, j, t):
    if j <= 0:
        raise ValueError("等级应为正")
    block = (4,) + (6,) * (j - 1)
    raw = list(_seed(base))
    for x in oy.thin(t):
        if x == 1:
            raw.extend(block)
        else:
            raw.append(x + 3)
    return ny.normalize(tuple(raw))


@lru_cache(maxsize=4096)
def lift_y(base, j, v):
    if j == 0:
        return oy.exp_omega(ny.normalize(base + v))
    return ny.normalize(
        _seed(base) + (4,) + (6,) * (j - 1) + tuple(x + 4 for x in oy.thin(v))
    )


def _first(z, target, F):
    """最小覆盖，F 仅要求在极限连续。"""
    while True:
        w = F(z)
        if w == target:
            return z, w
        if w < target:
            raise ArithmeticError("所给上界不够")
        if not z:
            return z, w
        child = z[:-1]
        w0 = F(child)
        if w0 >= target:
            # 每个真前缀都是真实小项。
            low, high = -1, len(child)
            while high - low > 1:
                k = (low + high) // 2
                if F(z[:k]) >= target:
                    high = k
                else:
                    low = k
            z = z[:high]
            continue
        if z[-1] == 1:
            return z, w
        low, high = 0, 1
        while F(wy.step(z, high, check=False)) < target:
            low, high = high, 2 * high
        while high - low > 1:
            k = (low + high) // 2
            if F(wy.step(z, k, check=False)) < target:
                low = k
            else:
                high = k
        z = wy.step(z, high, check=False)


def floor_y(base, j, y):
    """得到相对迭代下标以及该处的最大不超过 y 的值。"""
    if y < base:
        raise ValueError("待查项低于基点")
    if y < upper_y(base, j):
        return (), base
    F = lambda t: orbit_y(base, j, t)
    z, w = _first(y, y, F)
    if w == y:
        return z, w
    if not z or z[-1] != 1:
        raise ArithmeticError("连续性检验失败")
    return z[:-1], F(z[:-1])


def _first_block(t):
    return next((j for j in range(1, len(t)) if not t[j]), len(t))


def gamma_b(base):
    z = len(base)
    return base + (root_mark(0), root_mark(z), root_mark(z + 1))


@lru_cache(maxsize=4096)
def gamma_y(base):
    return ny.normalize(_seed(base) + (4, 6, 8))


def _plant(z, offset, v):
    return tuple(c or ((z, ()),) for c in move(v, offset))


def plant_b(base, levels, v):
    """按顺序插入参数等级的各 CNF 指数，最后插入迭代长度的这一枚指数。"""
    z = len(base)
    out = base + (root_mark(0),)
    for t in levels:
        a = len(out)
        out += (root_mark(z),) + _plant(a, a + 1, t)
    return out + _plant(z, len(out), v)


def plant_y(base, levels, v):
    return ny.normalize(_raw_plant(base, levels, v))


def _raw_plant(base, levels, v):
    out = _seed(base) + (4,)
    for t in levels:
        out += (6,) + tuple(x + 6 for x in oy.thin(t))
    return out + tuple(x + 4 for x in oy.thin(v))


@lru_cache(maxsize=8192)
def _shift_y(base, delta, index):
    return ny.normalize(_raw_orbit(base, delta, index))


def _raw_orbit(base, delta, index):
    block = (4,) + tuple(x + 5 for x in oy.thin(delta))
    out = list(_seed(base))
    for x in oy.thin(index):
        if x == 1:
            out.extend(block)
        else:
            out.append(x + 3)
    return tuple(out)


def _floor(F, y):
    z, w = _first(y, y, F)
    if w == y:
        return z, w
    if not z or z[-1] != 1:
        raise ArithmeticError("连续性检验失败")
    return z[:-1], F(z[:-1])


def _unplant(t, z, u):
    """取出 φ_z(V)。"""
    v = []
    while u + len(v) < len(t):
        c = t[u + len(v)]
        if not c or c[0][0] < z:
            break
        if c == ((z, ()),):
            v.append(())
        elif c[0][0] < u:
            raise Outside("附加段出现非根的早父")
        else:
            v.append(move((c,), -u)[0])
    return tuple(v), u + len(v)


def read_block(t, a):
    if t[a] == ((0, ()),):
        v, b = _unplant(t, 0, a)
        if b != len(t):
            raise Outside("普通幂后缀未完全读取")
        return None, v, b
    if t[a] != root_mark(0):
        raise Outside("无法读取第 " + str(a + 1) + " 列")
    i = a + 1
    levels = []
    while i < len(t) and t[i] == root_mark(a):
        v, i = _unplant(t, i, i + 1)
        levels.append(v)
    v, b = _unplant(t, a, i)
    return tuple(levels), v, b


def sum_b(*args):
    result = ()
    for x in args:
        result += move(x, len(result))
    return result


def ordinary_y_to_b(y):
    if y >= (1, 3):
        raise Outside("不在普通行段内")
    return bridge.to_BT(y, check=False)


def ordinary_b_to_y(b):
    return bridge.from_BT(b, check=False)


@dataclass(frozen=True)
class Point:
    levels: tuple
    y: tuple
    b: tuple

    @staticmethod
    def at(levels):
        levels = tuple(levels)
        if not levels or not levels[0]:
            raise ValueError("这里要求首指数为正")
        return Point(levels, cnf.y_diagonal(levels), cnf.left(levels))


class Converter:
    """可选更低段函数在当前算法以外被调用。必须为真正互逆的等秩读法。"""

    def __init__(self, lower_y=None, lower_b=None):
        self.lower_y = lower_y
        self.lower_b = lower_b
        self._to = lru_cache(maxsize=8192)(self._to)
        self._from = lru_cache(maxsize=8192)(self._from)

    def to_BT(self, y, *, check=True):
        y = tuple(y)
        if check and not wy.standard(y):
            raise ValueError("要求标准 Y 词")
        b = self._to(y)
        if check and not bt_standard(b):
            raise ValueError("结果不是标准 BT")
        return b

    def from_BT(self, b, *, check=True):
        b = tuple(b)
        if check and not bt_standard(b):
            raise ValueError("要求标准 BT")
        y = self._from(b)
        if check and not wy.standard(y):
            raise ValueError("结果不是标准 Y 词")
        return y

    def _to(self, y):
        if y < (1, 3):
            return ordinary_y_to_b(y)
        if 1 in y[1:]:
            return sum_b(*(self._to(v) for v in oy.components(y)))
        p = Point.at(cnf.height(y))
        if p.y == y:
            return p.b
        if y >= gamma_y(p.y):
            if y == gamma_y(p.y):
                return gamma_b(p.b)
            if self.lower_y:
                return self.lower_y(y)
            raise Outside("需要更高的参数 " + plain_y.show_y(y))
        base = p.y
        raw = _seed(base)
        b = p.b
        last = None

        def exponents(w):
            vals = []
            for part in oy.components(w):
                beta = oy.log_omega(oy.thin(part))
                if not beta < y:
                    raise ArithmeticError("分解没有得到真小参数")
                vals.append(self._to(beta))
            return vals

        while base < y and upper_y(raw, 1) <= y:
            delta, _ = _floor(lambda d, u=raw: _shift_y(u, d, (1,)), y)
            if last is not None and not delta < last:
                raise ArithmeticError("等级没有下降")
            last = delta
            levels = exponents(delta)
            index, hit = _floor(lambda t, u=raw, k=delta: _shift_y(u, k, t), y)
            if not index or not base < hit:
                raise ArithmeticError("未找到严格推进的迭代")
            for v in exponents(index):
                b = plant_b(b, levels, v)
            raw = _raw_orbit(raw, delta, index)
            base = hit
        if base == y:
            return b
        pieces = []
        for c in oy.components(y):
            if c < base:
                pieces.append(self._to(c))
                continue
            gamma = oy.log_omega(oy.thin(c))
            first = next(oy.components(gamma), None)
            if not first or first < base:
                raise ArithmeticError("指数未到当前基点")
            beta = gamma[len(first) :] if first == base else gamma
            if not beta < y:
                raise ArithmeticError("普通幂没有真小参数")
            pieces.append(lift_b(b, 0, self._to(beta)))
        return sum_b(*pieces)

    def _from(self, t):
        if t < cnf.left((1,)):
            return ordinary_b_to_y(t)
        first = _first_block(t)
        if first < len(t):
            return self._from(t[:first]) + self._from(move(t[first:], -first))
        p = Point.at(cnf.bt_height(t, check=False))
        if t == p.b:
            return p.y
        if t >= gamma_b(p.b):
            if t == gamma_b(p.b):
                return gamma_y(p.y)
            if self.lower_b:
                return self.lower_b(t)
            raise Outside("需要更高的参数 " + show_bt(t))
        a = len(p.b)
        raw = _seed(p.y)
        while a < len(t):
            levels, v, b = read_block(t, a)
            if b <= a:
                raise Outside("普通幂后缀未完全读取")
            if levels is None:
                return lift_y(ny.normalize(raw), 0, self._from(v))
            raw = _raw_plant(raw, [self._from(u) for u in levels], self._from(v))
            a = b
        return ny.normalize(raw)

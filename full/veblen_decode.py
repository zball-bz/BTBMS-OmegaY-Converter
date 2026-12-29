"""弱 ω-Y 单根标准词的最大 Veblen 等级和下标。见 veblen_decode.md。"""

from __future__ import annotations

from functools import lru_cache

from . import blocks
from . import ordinal_y as oy
from . import veblen_y as vy
from . import weak_y as wy
from .normal_y import normalize


def _strong(u):
    """在已知为 ε 数的薄词中去掉被吸收的基与乘积。"""
    while True:
        i = len(u) - 1 - u[::-1].index(2)
        u = (1,) + u[i:]
        if 3 not in u:
            if len(u) < 3:
                raise ArithmeticError("ε 数不应只剩一个底")
            return u
        j = u.index(3)
        u = (1,) + tuple(k - 1 for k in u[j:])


def split(u):
    """末个 4 和其后首个 5 切出 A,t,v。None 表示命中对角情形。"""
    if 4 not in u:
        return None
    i = len(u) - 1 - u[::-1].index(4)
    j = u.index(5, i) if 5 in u[i:] else len(u)
    t = tuple(k - 5 for k in u[i + 1 : j])
    if t and (t[0] != 1 or not oy.is_thin(t)):
        return None
    return u[:i], t, (1,) + tuple(k - 3 for k in u[j:])


def _floor(a, g):
    """φ_g 在 a 以下（含 a）的最大下标，不存在则返回 None。"""
    while a:
        x = blocks.split_y(a, check=False)[0]
        h, v = _decode(x)
        if h == g:
            return v
        if h > g:
            return x
        a = v
    return None


@lru_cache(maxsize=8192)
def _decode(y):
    u = oy.thin(y)
    exponent = oy.log_omega(u)
    if exponent != y:
        if exponent > y:
            raise ArithmeticError("ω 对数方向错误")
        return (), exponent
    while True:
        raw = _strong(u)
        seg = split(raw)
        if seg is None:
            return y, ()
        prefix, t, v = seg
        g = normalize((1,) + t)
        eta = normalize(v)
        a = normalize(prefix)
        if g > y or eta > y or a >= y:
            raise ArithmeticError("Veblen 参数未下降")
        if g == y:
            return y, ()
        if eta == y:
            if len(v) >= len(raw):
                raise ArithmeticError("重切未缩短")
            u = v
            continue
        z = _floor(a, g)
        if z is None:
            return g, () if eta == (1,) else eta
        return g, blocks.add_y(z, eta, check=False)


def decode_y(y, *, check=True):
    """返回 (等级,下标)。Γ 点的返回值为 (自身,空词)。"""
    y = tuple(y)
    if not y or y[0] != 1 or 1 in y[1:] or check and not wy.standard(y):
        raise ValueError("需要单根标准 Y 词")
    g, k = _decode(y)
    if check and (k >= y or g > y or vy.phi(g, k) != y):
        raise ArithmeticError("Veblen 回写检验失败")
    return g, k

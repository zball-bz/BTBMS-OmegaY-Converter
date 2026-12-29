"""把标准项拆到 Veblen 对角不动点。推导与当前核验范围见 fan_veblen.md。"""

from __future__ import annotations

from functools import lru_cache

from full import blocks, cross, fan
from full import embedding as emb
from full import veblen_y as vy
from full import weak_y as wy
from low.native_bt import _copy, bt_step

from . import fan_epsilon as ep


def _tail(b, i, p):
    t = []
    while i < len(b) and b[i] and b[i][0][0] >= p:
        if b[i] == ((p, ()),):
            t.append(())
        elif b[i][0][0] < i - len(t) or not t:
            return None
        else:
            t.append(b[i])
        i += 1
    return _copy(tuple(t), 0, -(i - len(t))), i


def frame(b):
    p = max(i for i in range(1, len(b)) if b[i][0][0] == 0)
    if b[p] != ep.STRONG[0]:
        return None
    root = ((p, ()), (0, ()))
    i = p + 1
    inner = []
    while i < len(b) and b[i] == root:
        pair = _tail(b, i + 1, i)
        if pair is None:
            return None
        w, i = pair
        inner.append(w)
    pair = _tail(b, i, p)
    if pair is None or pair[1] != len(b):
        return None
    return b[:p], tuple(inner), pair[0]


def _floor(b, g):
    while b:
        p = blocks.split_bt(b, check=False)[0]
        h, u = decode_bt(p)
        if h == g:
            return u
        if h > g:
            return p
        b = u
    return None


@lru_cache(maxsize=32768)
def decode_bt(b):
    if not b or b[0] or () in b[1:]:
        raise ValueError("需要单根 BT")
    if not ep.is_epsilon(b):
        return (), ep.log_bt(b, check=False)
    f = frame(b)
    if f is None:
        return b, ()
    a, inner, v = f
    gamma = blocks.add_bt(
        ep.ROOT, *(ep.exp_bt(w, check=False) for w in inner), check=False
    )
    index = _floor(a, gamma)
    if index is None:
        return gamma, ep.exp_bt(v, check=False) if v else ()
    return gamma, blocks.add_bt(index, ep.exp_bt(v, check=False), check=False)


def order(x, y):
    return (x > y) - (x < y)


def _compare_phi(b, g, t):
    if not b:
        return -1
    p = blocks.split_bt(b, check=False)[0]
    h, u = decode_bt(p)
    if h == g:
        c = order(u, t)
    elif h > g:
        c = order(p, t)
    else:
        c = _compare_phi(u, g, t)
    return c if c else int(b != p)


@lru_cache(maxsize=8192)
def phi_bt(g, t):
    if not g:
        return ep.exp_bt(t, check=False)
    top = emb.LIMIT
    while True:
        j = cross._first(lambda i, top=top: _compare_phi(bt_step(top, i), g, t) >= 0)
        top = bt_step(top, j)
        if _compare_phi(top, g, t) == 0:
            return top


@lru_cache(maxsize=8192)
def phi_y(g, t):
    return vy.phi(g, t)


def inverse_y(g, y):
    z=phi_y(g,())
    if z>=y:return () if z==y else None
    t = y
    while True:
        z = phi_y(g, t)
        if z == y:
            return t
        if not t or z < y:
            return None
        if t[-1] == 1:
            t = t[:-1]
        else:
            t = wy.step(
                t,
                cross._first(lambda n, t=t: phi_y(g, wy.step(t, n, check=False)) >= y),
                check=False,
            )


@lru_cache(maxsize=16384)
def decode_y(y):
    if not y or 1 in y[1:]:
        raise ValueError("需要单根 Y")
    z = ep.log_y(y)
    if z != y:
        return (), z
    g = y
    while True:
        t = inverse_y(g, y)
        if t is not None:
            return g, t
        if not g:
            raise ArithmeticError("零级仍不能取对数")
        if g[-1] == 1:
            g = g[:-1]
        else:
            g = wy.step(
                g,
                cross._first(lambda n, g=g: phi_y(wy.step(g, n, check=False), y) > y),
                check=False,
            )


class Compare(cross.Compare):
    def _less(self, side, s, t):
        if self.budget is not None and self.calls >= self.budget:
            raise fan.BudgetExceeded("已到比较预算")
        self.calls += 1
        if not t:
            return False
        if not s:
            return True
        if self.known is not None:
            r = self.known(t, s) if side else self.known(s, t)
            if r is not None:
                return r > 0 if side else r < 0
        split = (blocks.split_y, blocks.split_bt)
        a = split[side](s, check=False)
        b = split[1 - side](t, check=False)
        if len(a) > 1 or len(b) > 1:
            for x, y in zip(a, b, strict=False):
                if self.less(side, x, y):
                    return True
                if self.less(1 - side, y, x):
                    return False
            return len(a) < len(b)
        decode = (decode_y, decode_bt)
        h, x = decode[side](s)
        g, y = decode[1 - side](t)
        if h != s or g != t:
            if self.less(side, h, g):
                return self.less(side, x, t)
            if self.less(1 - side, g, h):
                return self.less(side, s, y)
            return self.less(side, x, y)
        u = cross.step(side, s, self.indices[side](s))
        if not self.less(side, u, t):
            return False
        j = cross._first(
            lambda i: not self.less(1 - side, cross.step(1 - side, t, i), u)
        )
        return not self.less(1 - side, cross.step(1 - side, t, j + 1), s)

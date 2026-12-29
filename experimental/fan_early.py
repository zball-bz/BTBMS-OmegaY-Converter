"""同一个最早外名的有限深递归反编译，见 fan_early.md。"""

from __future__ import annotations

from functools import lru_cache

from full import common as cm
from full import normal_y as ny
from full import ordinal_y as oy
from full import static_y as sy
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, show_bt

from . import fan_coeff as c
from . import fan_repeat as f


def rename(g, func):
    return tuple(tuple((func(p), rename(h, func)) for p, h in col) for col in g)


def price(h, i, b):
    if not h:
        return ()
    if h[0] == ((i, ()), (0, ())):

        def shift(q):
            if q == 0:
                return -2
            if q < i:
                raise ArithmeticError(("高度越出公共根", i, q))
            return q - i - 1

        return (1, rename(h, shift))
    v = c.cc.unhost(h, i)
    if not bt_standard(v) or c.base._plant(i, i + 1, v) != h:
        raise ArithmeticError(("闭价拆解错误", i, h))
    return (0, v)


def surface(b):
    return c.surface(b, price)


@lru_cache(maxsize=16384)
def parts(rel):
    h = rename(rel, lambda j: 0 if j == -2 else j + 2)
    j = 0
    out = []
    while j < len(h) and h[j] == ((1, ()), (0, ())):
        root = j + 2
        k = j + 1
        while k < len(h) and h[k] and h[k][0][0] >= root:
            k += 1

        def shift(z, root=root):
            if z == 0:
                return 0
            if z < root:
                raise ArithmeticError(("强树遗漏宿主引用", root, z))
            return z - root + 1

        g = ((), ((0, ()), (0, ()))) + rename(h[j + 1 : k], shift)
        _a, cols, roles = c.surface(g, price, inner=True)
        out.append((cols, roles))
        j = k
    pair = c.base._tail(c.cc.move(h, -2), j, -1)
    if pair is None or pair[1] != len(h):
        raise ArithmeticError(("强树之间的普通尾未封闭", h, j))
    v = pair[0]
    if not bt_standard(v) or h[j:] != c.base._plant(1, j + 2, v):
        raise ArithmeticError(("普通尾没有标准解挂", h, j))
    return tuple(out), v


def payload(w, h, read):
    tag, t = h
    if not tag:
        return tuple(w - 1 + x for x in sy.payload(read(t)))
    groups, v = parts(t)
    out = []
    for cols, roles in groups:
        out.extend(c.materialize(None, cols, roles, read, payload, root_value=w))
    if v:
        out.extend(w - 1 + x for x in oy.thin(read(v)))
    return tuple(out)


def raw(b, rec):
    a, g, t = surface(b)

    def read(z):
        if z >= b:
            raise ArithmeticError(("参数不严格下降", z, b))
        return rec(z)

    return c.materialize(read(a), g, t, read, payload)


class Early(f.Shape):
    def cap(self, b):
        p = len(b)
        return b + (((0, ()), (0, ())), ((p, (((p + 1, ()), (p, ())),)),))

    def marker(self):
        return (4, 9, 14, 17)

    def read(self, b, rec):
        return ny.normalize(raw(b, rec))


conf = Early()


def cap(b):
    return conf.cap(b)


def fixed_cap(b):
    return f.fixed_cap(b, conf)


def convert(b, resolve=None):
    return f.convert(b, resolve, count=conf)


def reverse(y, resolve=None):
    return f.reverse(y, resolve, count=conf)


def test():
    a = cm.U
    v = cm.Y_U
    for j in range(4):
        b = cap(a)
        w = f.next_raw(v, conf)
        z = ny.normalize(w)
        assert bt_standard(b) and f.is_edge(b, conf)
        assert convert(b) == z and reverse(z) == b
        if not j:
            print(show_bt(b), z)
        for n in range(7 if not j else 3):
            t = bt_step(b, n)
            y = convert(t)
            m = ny.normalize(wy.step(w, n, check=False))
            assert y < m < convert(bt_step(b, n + 1)) and reverse(y) == t
            if not j:
                assert f.bridge.from_BT(t, check=False) == y
        a, v = b, z
    a = cm.U
    for j in range(3):
        b = fixed_cap(a)
        assert bt_standard(b) and f.index_bt(b, conf) == b
        if not j:
            w = f.next_raw(cm.Y_U, conf) + (6,)
            for n in range(3):
                t = bt_step(b, n)
                r = ny.normalize(wy.step(w, n, check=False))
                assert convert(t) == r and reverse(r) == t
        a = b


if __name__ == "__main__":
    test()

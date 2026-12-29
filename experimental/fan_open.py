"""在最早的根上使用可见的 X，见 fan_open.md。"""

from __future__ import annotations

from dataclasses import dataclass

from full import common as cm
from full import normal_y as ny
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, show_bt

from . import chain_charged as cc
from . import chain_open as op
from . import fan_repeat as f
from .chain_lift import _plant
from .fan_common import start
from .fan_veblen import _tail


def literal(b, d=13):
    p = len(b)
    x = p + 1
    c = (
        ((x, ()),) + ((p, ()),) * (d - 11)
        if d > 11
        else ((x, ()), (0, ()))
        if d == 11
        else ((x, ()),)
    )
    return cm.next_bt(b) + (c,)


def surface(b, *, relay=False):
    p = start(b)
    a = b[:p]
    if not cm.is_fixed_bt(a) or b[: p + 2] != cm.next_bt(a):
        raise ArithmeticError("未发现真实入口")
    i = p
    pos = {0: 0}
    cols = [()]
    roles = [cc.ROOT]
    while i < len(b):
        c = b[i]
        if not c:
            raise ArithmeticError("额外的根")
        q = c[0][0]
        if q not in pos:
            raise ArithmeticError(("不可见首父", i, q))
        pos = {t: j for t, j in pos.items() if t <= q}
        if len(c) == 1 and not c[0][1]:
            pair = _tail(b, i, q)
            if not q or pair is None:
                raise ArithmeticError("弱挂接失败")
            v, end = pair
            if not v or v >= b or not bt_standard(v):
                raise ArithmeticError("非真降的弱挂接")
            cols.append(((pos[q], ()),))
            roles.append(v)
            del pos[q]
            i = end
            continue
        if any(
            j not in pos or (roles[pos[j]] == op.TOKEN and (k or h))
            for k, (j, h) in enumerate(c)
        ):
            raise ArithmeticError(("高行穿过回填列", i))
        pos[i] = len(cols)
        if c == ((q, (((i, ()), (0, ())),)),):
            cols.append(((pos[q], op.OMEGA_EXP),))
            roles.append(op.TOKEN)
        elif (
            relay
            and len(c) == 2
            and not c[0][1]
            and c[1][1] == (((i, ()), (0, ())),)
            and roles[pos[q]] == op.TOKEN
        ):
            cols.append(((pos[q], ()), (pos[c[1][0]], op.OMEGA_EXP)))
            roles.append(op.TOKEN)
        else:
            new = []
            for z, h in c:
                v = cc.unhost(h, i)
                if h and (v >= b or _plant(i, i + 1, v) != h or not bt_standard(v)):
                    raise ArithmeticError(("非闭普通槽", i, z))
                new.append((pos[z], v))
            cols.append(tuple(new))
            roles.append(cc.PLAIN)
        i += 1
    return a, tuple(cols), tuple(roles)


def raw(b, read, allow_crossing=False):
    a, g, t = surface(b)
    return op.materialize(read(a), g, t, read, allow_crossing)


@dataclass(frozen=True)
class Entry(f.Shape):
    level: int = 13

    def __post_init__(self):
        if type(self.level) is not int or not 10 <= self.level <= 14:
            raise ValueError("入口取 10 到 14，14 表示跨越回填列的高价")

    def cap(self, b):
        if self.level < 14:
            return literal(b, self.level)
        p = len(b)
        z = p + 2
        return cm.next_bt(b) + (((p + 1, ()), (p, (((z, ()), (0, ())),))),)

    def marker(self):
        return ty.GROUP + ((self.level,) if self.level < 14 else (13, 9, 14, 16))

    def read(self, b, rec):
        return ny.normalize(raw(b, rec, self.level == 14))


def cap(b, d=13):
    return Entry(d).cap(b)


def fixed_cap(b, d=13):
    return f.fixed_cap(b, Entry(d))


def is_edge(b, d=13):
    return f.is_edge(b, Entry(d))


def index_bt(b, d=13):
    return f.index_bt(b, Entry(d))


def value_bt(t, d=13):
    return f.value_bt(t, Entry(d))


def value_y(t, d=13):
    return f.value_y(t, Entry(d))


def index_y(y, d=13):
    t = f.floor_index_y(y, Entry(d))
    if f.value_y(t, Entry(d)) != y:
        raise ValueError("不是该类标记点")
    return t


def convert(b, resolve=None, d=13):
    return f.convert(b, resolve, count=Entry(d))


def reverse(y, resolve=None, d=13):
    return f.reverse(y, resolve, count=Entry(d))


def test():
    for d in range(10, 15):
        a = cm.U
        y = cm.Y_U
        for j in range(3):
            b = cap(a, d)
            w = f.next_raw(y, Entry(d))
            z = ny.normalize(w)
            assert bt_standard(b) and wy.standard(z)
            assert is_edge(b, d) and f.floor_bt(b, Entry(d)) == b
            assert convert(b, d=d) == z and reverse(z, d=d) == b
            if j == 0:
                print(d, show_bt(b), z)
                for n in range(4):
                    t = bt_step(b, n)
                    v = convert(t, d=d)
                    r = ny.normalize(wy.step(w, n, check=False))
                    if d == 14:
                        assert v < r < convert(bt_step(b, n + 1), d=d)
                    else:
                        assert v == r
                    assert reverse(v, d=d) == t
            a, y = b, z
        c = fixed_cap(cm.U, d)
        assert bt_standard(c) and index_bt(c, d) == c
        for n in range(3):
            t = bt_step(c, n)
            v = ny.normalize(
                wy.step(f.next_raw(cm.Y_U, Entry(d)) + (6,), n, check=False)
            )
            assert convert(t, d=d) == v and reverse(v, d=d) == t


if __name__ == "__main__":
    test()

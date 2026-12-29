"""同一正老名的并列收费、真实回填和任意早期闭段。见 root_public.md。"""

from dataclasses import dataclass
from functools import lru_cache

from full import double_code as dc
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import _copy, bt_step

from . import root_levels as lv
from . import root_reentry as re
from . import root_release as rel
from . import root_stack as rs
from .high_roots import _need


def _open(x, d, p):
    return rs._delta(x, d - 1) + (((x, ()), (p, ())),)


def _all(row, x, p):
    return tuple((p, rs._delta(x, d)) for d in row)


def _lower(row, x, p):
    return _all(row[:-1], x, p) + ((p, _open(x, row[-1], p)),)


@lru_cache(maxsize=512)
def _carrier(P, p):
    return re.pair((P + (0,),), p - 1, check=False)


def _body(t, n):
    for _ in range(n):
        t = t[-1][-1][1]
    return t


@dataclass(frozen=True, order=True)
class Public:
    degrees: tuple
    parent: int
    copies: int = 1

    def __post_init__(self):
        _need(
            self.degrees
            and all(type(d) is int and d > 0 for d in self.degrees)
            and all(x >= y for x, y in zip(self.degrees, self.degrees[1:])),
            "须用非空弱降正次数",
        )
        _need(
            type(self.parent) is int
            and self.parent >= 1
            and type(self.copies) is int
            and self.copies >= 1,
            "要有正父位置和正份数",
        )

    def carrier(self):
        return _carrier(self.degrees, self.parent)

    def bt(self):
        b, _ = self.carrier()
        p = self.parent
        return b + tuple(
            _lower(self.degrees, p + i, p) for i in range(1, self.copies + 1)
        )

    def raw(self):
        _, v = self.carrier()
        h = dc.lift(False, v)
        return v + h + h[-3:] * self.copies

    def y(self):
        return rel._normalized(self.raw())

    def _stop(self, n):
        _need(type(n) is int and n >= 0, "须给非负的展开份数")
        d = self.degrees[-1]
        p = self.parent
        x = p + self.copies + n * (d + self.copies)
        t = bt_step(self.bt(), n)
        row = _body(t, n)[-1]
        return t, row, x, d, p

    def gate(self, n):
        return self.insert_bt(n, None), self.insert_raw(n, None)

    def insert_bt(self, n, forest):
        """None 表示新入口本身，非空森林表示在入口中装入。"""
        t, row, x, d, p = self._stop(n)
        head = row[:-1] + ((row[-1][0], _open(x, d, p - 1)),)
        if forest is None:
            H = _open(x, d, 0)
        else:
            _need(forest and forest < self.insert_bt(n, None), "森林必须在当前入口之前")
            H = lv._height(x, (d - 1, forest))
        new = head + ((row[-1][0], H),)
        return _copy(t, 0, 0, n, (new,))

    def anchor(self, n):
        _need(type(n) is int and n >= 0, "须给非负的展开份数")
        z = self.raw()
        width = 3 * (self.copies + 1)
        body = z[-width - 1 : -1]
        shift = z[-1] - 1 - body[0]
        return z[: -width - 1] + tuple(
            a + i * shift for i in range(n + 1) for a in body
        )

    def insert_raw(self, n, word):
        """word 为标准 Y 或 None。返回相对强词。"""
        z = self.anchor(n)
        b = z[-1]
        if word is None:
            return z + (b + 2,)
        _need(word and word < rel._normalized(z + (b + 2,)), "内词必须在新入口之前")
        return z[:-1] + tuple(b + i - 1 for i in lv.inside(word))

    def branch(self, n):
        """返回夹在相邻 BT 支间的中间项以及实际的第 n 条相对 Y 支。"""
        return self.insert_bt(n, lv.I * 2), self.anchor(n)


def read_bt(t):
    _need(len(t) >= 3 and not t[0] and t[1], "需正老名")
    row = tuple(len(h) for p, h in t[1])
    p = 0
    while p + 1 < len(t) and t[p + 1] == _all(row, p + 1, p):
        p += 1
    base = Public(row, p, len(t) - p - 1)
    if base.bt() == t:
        return base, None, None
    k = base.copies
    d = row[-1]
    n = 0
    f = t
    while len(f[-1]) == len(row):
        a = f[-1][-1][1]
        _need(len(a) == d + k and a[d - 1] and len(a[d - 1]) > 1, "不能恢复下一组旧根")
        f = a
        n += 1
    _need(len(f[-1]) == len(row) + 1, "末笔数不对")
    h = f[-1][-1][1]
    x = p + k + n * (d + k)
    if h == _open(x, d, 0):
        v = None
    else:
        body = tuple(() if c == ((x, ()),) else c for c in h[d - 1 :])
        v = _copy(body, 0, -x - d)
    _need(base.insert_bt(n, v) == t, "BT 复写失败")
    return base, n, v


def read_raw(y):
    y = tuple(y)
    _need(y[:2] == (1, 2) and 4 in y, "需要两段相对词")
    cut = y.index(4)
    v = y[:cut]
    r = []
    for j in range(2, len(v)):
        d = v[j] - lv._direct(v[:j], j - 1, 0)
        if d < 0:
            break
        r.append(d)
    p = len(v) - len(r) - 4
    _need(p >= 1 and _carrier(tuple(r), p)[1] == v, "不是完整行的重复")
    h = dc.lift(False, v)
    t = h[-3:]
    q = cut + len(h) - 3
    k = 0
    while y[q : q + 3] == t:
        k += 1
        q += 3
    if q == len(y):
        b = Public(tuple(r), p, k - 1)
        _need(b.raw() == y, "上端不符")
        return b, None, None
    b = Public(tuple(r), p, k)
    gap = t[2] - 1 - h[-4]
    n = 0
    while True:
        f, m, w = (c + n * gap for c in t)
        _need(y[q : q + 1] == (f,), "缺少当前直付")
        q += 1
        if y[q : q + 2] != (m, w - 1):
            break
        q += 3 * (k + 1) - 1
        n += 1
    if y[q:] == (m, m + 2):
        z = None
    else:
        z = lv._body_value(y[q:], m)
    _need(b.insert_raw(n, z) == y, "Y 复写失败")
    return b, n, z


def _translate(t, bt):
    if bt:
        b, n, v = read_bt(t)
        z = None if v is None else rel.to_y(v, check=False)
        return rel._normalized(b.raw() if n is None else b.insert_raw(n, z))
    b, n, z = read_raw(rel._open(t))
    v = None if z is None else rel.to_bt(z, check=False)
    return b.bt() if n is None else b.insert_bt(n, v)


def to_y(t, *, check=True):
    if check:
        _need(bt_standard(t), "需要真标准 BT 表")
    y = _translate(t, True)
    if check:
        _need(wy.standard(y) and _translate(y, False) == t, "双向复写失败")
    return y


def to_bt(y, *, check=True):
    y = tuple(y)
    if check:
        _need(wy.standard(y), "需要标准 Y 词")
    t = _translate(y, False)
    if check:
        _need(bt_standard(t) and _translate(t, True) == y, "双向复写失败")
    return t

"""X 后附任意多个三裸和它们的并。参数 count=None 表示有限次数的上确界。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from full import blocks
from full import common as cm
from full import normal_y as ny
from full import ordinal_y as oy
from full import static_y as sy
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low import bridge
from low import static_norm as st
from low.native_bt import bt_step, show_bt

from . import chain_charged as cc
from . import fan_common as fc
from . import fan_epsilon as ep
from .chain_lift import _plant
from .fan_common import _tag, start
from .fan_veblen import _tail


class Shape:
    """允许另一种已经核对过的上端沿用本模块的下标与反查。"""

    def cap(self, b):
        raise NotImplementedError

    def marker(self):
        raise NotImplementedError

    def read(self, b, rec):
        raise NotImplementedError


@dataclass(frozen=True)
class Width:
    rows: int | None = None

    def __post_init__(self):
        if self.rows is not None and (type(self.rows) is not int or self.rows < 3):
            raise ValueError("需要至少三行")


def cap(b, count=None):
    if isinstance(count, Shape):
        return count.cap(b)
    if isinstance(count, Width):
        p = len(b)
        c = (
            ((p, ()),) * count.rows
            if count.rows is not None
            else ((p, (((p + 2, ()),),)),)
        )
        return cm.next_bt(b) + (c,)
    if count is not None and (type(count) is not int or count < 1):
        raise ValueError("给正整数或 None")
    p = len(b)
    t = ((p, ()),) * 3
    suffix = (t, ((p + 2, ()),)) if count is None else (t,) * count
    return cm.next_bt(b) + suffix


def marker(count):
    if isinstance(count, Shape):
        return count.marker()
    if isinstance(count, Width):
        if count.rows is None:
            return ty.GROUP + (9,)
        out = [4]
        for j in range(2, count.rows):
            x = 2**j
            out.extend((2 * x + 1, 3 * x + 2, 3 * x + 4, 2 * x))
        return tuple(out)
    return ty.GROUP + ((8, 9) if count is None else (8,) * count)


def next_raw(y, count=None):
    return ty.strong(y) + marker(count)


def fixed_cap(b, count=None):
    return cap(b, count) + (((len(b), ()), (0, ())),)


def is_edge(b, count=None):
    if b == cm.U:
        return True
    if not cm.is_fixed_bt(b):
        return False
    p = start(b)
    if b[p] != ep.STRONG[0]:
        return True
    return b >= cap(b[:p], count)


@lru_cache(maxsize=16384)
def floor_bt(b, count=None):
    lower = ()
    upper = cm.U
    for j in range(2, len(b) + 1):
        if b[:j] >= upper:
            lower = b[:j]
            upper = cap(lower, count)
    return lower


@lru_cache(maxsize=8192)
def index_bt(b, count=None):
    if not b:
        return ()
    if not is_edge(b, count):
        raise ValueError("不属于当前的 D 类")
    if b == cm.U:
        return ep.ROOT
    p = start(b)
    if p < 2 or not is_edge(b[:p], count):
        return b
    t = cap(b[:p], count)
    if t != b[: len(t)]:
        return b
    pair = _tail(b, len(t), p)
    if pair is None or pair[1] != len(b):
        return b
    v = pair[0]
    if v >= b or not bt_standard(v):
        raise ArithmeticError("末组参数错误")
    i = blocks.add_bt(index_bt(b[:p], count), ep.exp_bt(v, check=False), check=False)
    if i >= b:
        raise ArithmeticError("下标未下降")
    return i


@lru_cache(maxsize=8192)
def value_bt(t, count=None):
    if not t:
        return ()

    def compare(b):
        c = floor_bt(b, count)
        z = index_bt(c, count)
        return ((z > t) - (z < t)) or int(c != b)

    return cm._search_bt(compare)


@lru_cache(maxsize=8192)
def value_y(t, count=None):
    if not t:
        return ()
    u = t[1:] if all(x == 1 for x in t) else t
    out = list(ty.INITIAL)
    for x in oy.thin(u):
        if x == 1:
            out.extend(marker(count))
        else:
            out.append(x + 3)
    return ny.normalize(tuple(out))


@lru_cache(maxsize=8192)
def floor_index_y(y, count=None):
    if y < cm.Y_U:
        return ()
    s = cm.Y_U
    for j in range(1, 4):
        if s == y:
            return (1,) * j
        s = ny.normalize(next_raw(s, count))
        if s > y:
            return (1,) * j
    t = y
    while True:
        w = value_y(t, count)
        if w == y:
            return t
        if w < y:
            raise ArithmeticError("上界不足")
        if t[-1] == 1:
            t = t[:-1]
            if value_y(t, count) <= y:
                return t
        else:
            j = cm._first(
                lambda i, t=t: value_y(wy.step(t, i, check=False), count) >= y
            )
            t = wy.step(t, j, check=False)


def surface(b, count=None):
    p = start(b)
    a = b[:p]
    if not cm.is_fixed_bt(a) or b[: p + 2] != cm.next_bt(a):
        raise ArithmeticError("未发现早名入口")
    pos = {0: 0}
    cols = [()]
    roles = [cc.ROOT]
    extra = []
    i = p
    while i < len(b):
        c = b[i]
        if not c:
            raise ArithmeticError("内部空根")
        q = c[0][0]
        if q not in pos:
            raise ArithmeticError(("非活跃首父", q))
        pos = {u: v for u, v in pos.items() if u <= q}
        if len(c) == 1 and not c[0][1]:
            pair = _tail(b, i, q)
            if not q or pair is None:
                raise ArithmeticError("弱尾有误")
            v, end = pair
            if not v or v >= b or not bt_standard(v):
                raise ArithmeticError("不合法的弱尾")
            cols.append(((pos[q], ()),))
            roles.append(v)
            i = end
            del pos[q]
            continue
        pos[i] = len(cols)
        new = []
        for z, h in c:
            if z not in pos:
                raise ArithmeticError(("私段被公用引用", i, z))
            v = cc.unhost(h, i)
            if h and (v >= b or _plant(i, i + 1, v) != h or not bt_standard(v)):
                raise ArithmeticError(("闭槽有误", i, z))
            new.append((pos[z], v))
        cols.append(tuple(new))
        if i + 1 < len(b) and b[i + 1] == _tag(i):
            if len(c) != 2 or any(h for _, h in c):
                raise ArithmeticError("X 的头不是两裸")
            end = i + 2
            while end < len(b) and b[end] == ((i, ()),) * 3:
                end += 1
            j = end - i - 2
            if count is not None and j >= count:
                raise ArithmeticError("超过当前标记层")
            extra.append(j)
            roles.append(cc.FEEDBACK)
            i = end
        else:
            roles.append(cc.PLAIN)
            i += 1
    cols = tuple(cols)
    roles = tuple(roles)
    if not st.ordered(cols):
        raise ArithmeticError("普通表无序")
    for col in st.rows(cols):
        if any(roles[j] == cc.FEEDBACK and h > st.ONE * 2 for j, h in enumerate(col)):
            raise ArithmeticError("越过双裸的授权")
    return a, cols, roles, tuple(extra)


def read(b, rec, count=None):
    if isinstance(count, Shape):
        return count.read(b, rec)
    if isinstance(count, Width):
        a, g, roles = fc.surface(
            b, width=None if count.rows is None else count.rows - 1
        )
        return ny.normalize(cc.materialize(rec(a), g, roles, rec))
    a, g, t, extra = surface(b, count)
    cells, graph, roles, levels = cc.public(g, t)
    material = iter(extra)
    vals = [(2, 1)]
    roots = [(-1,)]
    out = list(ty.strong(rec(a)))

    def attached(z, v, h):
        out.extend(2 * v - vals[z][0] - 1 + r for r in sy.payload(rec(h)))

    for i in range(1, len(cells)):
        ps, side = graph[i]
        roots.append(
            tuple(p if len(roots[p]) == j else roots[p][j] for j, p in enumerate(ps))
        )
        if roles[i] in (cc.PLAIN, cc.FEEDBACK):
            r = [1 + int(side)]
            for j in reversed(range(len(ps))):
                r.append(r[-1] + vals[ps[j]][j])
            vals.append(tuple(reversed(r)))
            out.append(r[-1])
            if roles[i] == cc.FEEDBACK:
                if len(ps) != 2 or side:
                    raise ArithmeticError("X 承载者变形")
                v = 2 + sum(r)
                w = 2 * v - r[-1]
                out.extend((v, w, w + 2))
                out.extend((v - 1,) * next(material))
                continue
            h = levels[len(ps)][-1]
            if side:
                attached(ps[0], r[-1], h)
            elif h:
                z = roots[i][-1]
                start = st.child(cells, i, z)
                if i + 1 == len(graph) or not cells[i + 1][start]:
                    v = 2 + sum(vals[z])
                    out.append(v)
                    attached(z, v, h)
        else:
            if len(ps) != 1 or side:
                raise ArithmeticError("弱块失去隔离")
            m = vals[ps[0]][0]
            out.extend(m + x for x in oy.thin(rec(roles[i])))
            vals.append(())
    if next(material, None) is not None:
        raise ArithmeticError("标记未读尽")
    return ny.normalize(tuple(out))


def convert(b, resolve=None, *, count=None):
    if not bt_standard(b):
        raise ValueError("需要标准项")

    @lru_cache(maxsize=16384)
    def rec(t):
        if t <= cm.U:
            return bridge.from_BT(t, check=False)
        if not cm.is_fixed_bt(t):
            return sy.materialize(cm.map_table(cm.table_bt(t), rec), check=False)
        if not is_edge(t, count):
            return read(t, rec, count)
        i = index_bt(t, count)
        if i < t:
            return value_y(rec(i), count)
        if not resolve:
            raise ValueError(("需要编号类之外的配对", show_bt(t)))
        return resolve(t)

    return rec(b)


def reverse(y, resolve=None, *, count=None):
    if not wy.standard(y):
        raise ValueError("需要标准 Y")

    @lru_cache(maxsize=16384)
    def rec(t):
        if t <= cm.Y_U:
            return bridge.to_BT(t, check=False)
        if not sy.fixed(t):
            g = cm.table_y(t)
            if any(v >= t for c in g for p, v in c):
                raise ArithmeticError("静态表指数未下降")
            return cm.from_table_bt(cm.map_table(g, rec))
        i = floor_index_y(t, count)
        s = value_y(i, count)
        if s == t:
            if i < t:
                return value_bt(rec(i), count)
            if not resolve:
                raise ValueError(("需要编号类之外的配对", t))
            return resolve(t)
        a = rec(s)

        @lru_cache(maxsize=8192)
        def older(b):
            if b == a:
                return s
            if b > a:
                raise ArithmeticError("超过原定编号区间")
            return bridge._locate(s, b, lambda v, n: wy.step(v, n, check=False), rec)

        return bridge._locate(
            cap(a, count), t, bt_step, lambda b: convert(b, older, count=count)
        )

    return rec(tuple(y))


def test():
    for k in (1, 2, 3, 5, 9, None):
        a = cm.U
        y = cm.Y_U
        for j in range(3):
            b = cap(a, k)
            z = ny.normalize(next_raw(y, k))
            assert bt_standard(b) and wy.standard(z)
            assert is_edge(b, k) and floor_bt(b, k) == b
            assert convert(b, count=k) == z and reverse(z, count=k) == b
            if j == 0:
                print(k, show_bt(b), z)
                for r in range(5):
                    t = bt_step(b, r)
                    v = ny.normalize(wy.step(next_raw(y, k), r, check=False))
                    assert convert(t, count=k) == v
                    assert reverse(v, count=k) == t
                if k is not None:
                    assert b == bt_step(cap(a, None), k - 1)
            a, y = b, z
        c = fixed_cap(cm.U, k)
        assert bt_standard(c) and index_bt(c, k) == c
        for r in range(3):
            b = bt_step(c, r)
            v = ny.normalize(wy.step(next_raw(cm.Y_U, k) + (6,), r, check=False))
            assert convert(b, count=k) == v and reverse(v, count=k) == b


if __name__ == "__main__":
    test()

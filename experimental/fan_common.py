"""Θ 价格和两裸用户：把 X 留成核算规则，绝不把早先 X 冻成一个固定高度。"""

from __future__ import annotations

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
from . import fan_epsilon as ep
from .chain_lift import _plant
from .fan_veblen import _tail


def cap(b):
    return cm.next_bt(b) + (((len(b), ()),) * 3,)


def next_raw(y):
    return ty.strong(y) + ty.GROUP + (8,)


def next_y(y):
    return ny.normalize(next_raw(y))


def start(b):
    return max(i for i in range(1, len(b)) if b[i][0][0] == 0)


def is_edge(b):
    if b == cm.U:
        return True
    if not cm.is_fixed_bt(b):
        return False
    p = start(b)
    if b[p] != ep.STRONG[0]:
        return True
    return b >= cap(b[:p])


@lru_cache(maxsize=8192)
def floor_bt(b):
    lower = ()
    upper = cm.U
    for j in range(2, len(b) + 1):
        if b[:j] >= upper:
            lower = b[:j]
            upper = cap(lower)
    return lower


def fixed_cap(b):
    return cap(b) + (((len(b), ()), (0, ())),)


def profile(b):
    # 返回 d 的一枚末组，或空。
    if not b or b == cm.U or not is_edge(b):
        return None
    p = start(b)
    if p < 2:
        return None
    a = b[:p]
    if not is_edge(a) or b[: p + 3] != cap(a):
        return None
    pair = _tail(b, p + 3, p)
    if pair is None or pair[1] != len(b):
        return None
    v = pair[0]
    if v >= b or not bt_standard(v):
        raise ArithmeticError("D 实参未严格降低")
    return a, v


@lru_cache(maxsize=8192)
def index_bt(b):
    if not b:
        return ()
    if not is_edge(b):
        raise ValueError("要求 D 点")
    if b == cm.U:
        return ep.ROOT
    data = profile(b)
    if data is None:
        return b
    a, v = data
    i = blocks.add_bt(index_bt(a), ep.exp_bt(v, check=False), check=False)
    if i >= b:
        raise ArithmeticError("D 下标未严格降低")
    return i


@lru_cache(maxsize=8192)
def value_bt(t):
    if not t:
        return ()

    def compare(b):
        c = floor_bt(b)
        z = index_bt(c)
        return ((z > t) - (z < t)) or int(c != b)

    return cm._search_bt(compare)


@lru_cache(maxsize=8192)
def value_y(t):
    if not t:
        return ()
    u = t[1:] if all(x == 1 for x in t) else t
    out = list(ty.INITIAL)
    for x in oy.thin(u):
        if x == 1:
            out.extend(ty.GROUP + (8,))
        else:
            out.append(x + 3)
    return ny.normalize(tuple(out))


@lru_cache(maxsize=8192)
def floor_index_y(y):
    if y < cm.Y_U:
        return ()
    s = cm.Y_U
    for j in range(1, 4):
        if s == y:
            return (1,) * j
        s = next_y(s)
        if s > y:
            return (1,) * j
    t = y
    while True:
        w = value_y(t)
        if w == y:
            return t
        if w < y:
            raise ArithmeticError("D 上界不足")
        if t[-1] == 1:
            t = t[:-1]
            if value_y(t) <= y:
                return t
        else:
            j = cm._first(lambda i, t=t: value_y(wy.step(t, i, check=False)) >= y)
            t = wy.step(t, j, check=False)


def index_y(y):
    t = floor_index_y(y)
    if value_y(t) != y:
        raise ValueError("要求 D 点")
    return t


def _tag(i):
    return ((i, (((i + 1, ()), (0, ())),)),)


def surface(b, *, check=True, width=2):
    if check and not bt_standard(b):
        raise ValueError("需要真正标准 BT")
    if not cm.is_fixed_bt(b) or (width == 2 and is_edge(b)):
        raise ValueError("要求有早名 X 的内部 E 点")
    p = start(b)
    a = b[:p]
    if not cm.is_fixed_bt(a) or b[: p + 2] != cm.next_bt(a):
        raise ArithmeticError("未发现真实的 L(A) 入口")
    i = p
    pos = {0: 0}
    cols = [()]
    roles = [cc.ROOT]
    while i < len(b):
        c = b[i]
        if not c:
            raise ArithmeticError("内部出现额外的根")
        q = c[0][0]
        if q not in pos:
            raise ArithmeticError(("首父离开可见区", i, q))
        pos = {t: j for t, j in pos.items() if t <= q}
        if len(c) == 1 and not c[0][1]:
            if not q:
                raise ArithmeticError("整项不是 ε 数")
            info = _tail(b, i, q)
            if info is None:
                raise ArithmeticError("不能独立取出弱森林")
            v, end = info
            if not v or v >= b or check and not bt_standard(v):
                raise ArithmeticError("弱森林未严格降低")
            cols.append(((pos[q], ()),))
            roles.append(v)
            del pos[q]
            i = end
            continue
        pos[i] = len(cols)
        t = []
        for z, h in c:
            if z not in pos:
                raise ArithmeticError(("引用私段内部", i, z))
            v = cc.unhost(h, i)
            if h and (_plant(i, i + 1, v) != h or v >= b or not bt_standard(v)):
                raise ArithmeticError("未取得真正较低的闭指数")
            t.append((pos[z], v))
        cols.append(tuple(t))
        if i + 1 < len(b) and b[i + 1] == _tag(i):
            if len(c) < 2 or (width and len(c) > width) or any(h for _, h in c):
                raise ArithmeticError("X 的承载者不满足有限裸列界")
            roles.append(cc.FEEDBACK)
            i += 2
        else:
            roles.append(cc.PLAIN)
            i += 1
    cols = tuple(cols)
    roles = tuple(roles)
    if not st.ordered(cols):
        raise ArithmeticError("可见父表无序")
    for i, col in enumerate(st.rows(cols)):
        if any(
            roles[j] == cc.FEEDBACK and (any(h) or width and len(h) > width)
            for j, h in enumerate(col)
        ):
            raise ArithmeticError(("X 的承载者上有越界要求", i))
    return a, cols, roles


def read_fixed(b, read, *, check=True):
    a, g, roles = surface(b, check=check)
    u = cc.materialize(read(a), g, roles, read)
    return ny.normalize(u)


def convert(b, resolve=None):
    if not bt_standard(b):
        raise ValueError("需要标准 BT")

    @lru_cache(maxsize=32768)
    def rec(t):
        if t < cm.U:
            return bridge.from_BT(t, check=False)
        if t == cm.U:
            return cm.Y_U
        if not cm.is_fixed_bt(t):
            g = cm.table_bt(t)
            return sy.materialize(cm.map_table(g, rec), check=False)
        if not is_edge(t):
            return read_fixed(t, rec)
        index = index_bt(t)
        if index < t:
            return value_y(rec(index))
        if not resolve:
            raise ValueError(("必须另外给定的点", t))
        return resolve(t)

    return rec(b)


def reverse(y, resolve=None):
    y = tuple(y)
    if not wy.standard(y):
        raise ValueError("需要标准 Y")

    @lru_cache(maxsize=16384)
    def rec(t):
        if t <= cm.Y_U:
            return bridge.to_BT(t, check=False)
        if not sy.fixed(t):
            table = cm.table_y(t)
            if any(v >= t for c in table for _, v in c):
                raise ArithmeticError("静态表指数未下降")
            return cm.from_table_bt(cm.map_table(table, rec))
        index = floor_index_y(t)
        z = value_y(index)
        if z == t:
            if index < t:
                return value_bt(rec(index))
            if not resolve:
                raise ValueError(("需要 D 的固定点配对", t))
            return resolve(t)
        a = rec(z)

        @lru_cache(maxsize=16384)
        def older(b):
            if b == a:
                return z
            if b > a:
                raise ArithmeticError("出现了超过已知 D 区间的更早点")
            return bridge._locate(z, b, lambda v, n: wy.step(v, n, check=False), rec)

        return bridge._locate(cap(a), t, bt_step, lambda b: convert(b, older))

    return rec(y)


def test():
    q = cm.U
    y = cm.Y_U
    for _ in range(3):
        t = cap(q)
        assert cm.is_fixed_bt(q) and bt_standard(t)
        v = next_raw(y)
        print(show_bt(t), ny.normalize(v))

        def known(b, q=q, y=y):
            if b == q:
                return y
            raise ValueError(("未标定", show_bt(b)))

        for j in range(6):
            a = bt_step(t, j)
            assert floor_bt(a) == q and cm.is_fixed_bt(a)
            assert not is_edge(a)
            z = convert(a, known)
            assert z == ny.normalize(wy.step(v, j, check=False))
        assert convert(t) == ny.normalize(v)
        assert value_bt(index_bt(t)) == t
        assert reverse(ny.normalize(v)) == t
        q = t
        y = ny.normalize(v)
    z = fixed_cap(cm.U)
    raw = next_raw(cm.Y_U) + (6,)
    assert bt_standard(z) and index_bt(z) == z
    for j in range(5):
        t = bt_step(z, j)
        assert index_bt(t) < t
        assert value_bt(index_bt(t)) == t
        u = ny.normalize(wy.step(raw, j, check=False))
        assert u == convert(t) and reverse(u) == t
    for _ in range(3):
        z = fixed_cap(z)
        assert bt_standard(z) and index_bt(z) == z


if __name__ == "__main__":
    test()

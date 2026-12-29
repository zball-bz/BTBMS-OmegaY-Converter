"""不经过不可数等级的二裸末树归约。见 fan_diagonal.md。"""

from __future__ import annotations

from functools import lru_cache

from full import blocks, cross
from full import embedding as emb
from full import normal_y as ny
from full import ordinal_y as oy
from full import weak_y as wy
from full.veblen_decode import _strong
from low.native_bt import bt_step

from . import fan_epsilon as ep
from .fan_veblen import _tail, order

FIRST = ((), ep.WEAK * 3)
Y_FIRST = (1, 2, 4, 8)


def start(b):
    return max(i for i in range(1, len(b)) if b[i][0][0] == 0)


def is_point(b):
    if not ep.is_epsilon(b):
        return False
    p = start(b)
    return b[p] != ep.STRONG[0] or (len(b) > p + 1 and b[p + 1] >= ((p, ()),) * 3)


def _floor(b):
    while b:
        p = blocks.split_bt(b, check=False)[0]
        if not ep.is_epsilon(p):
            b = ep.log_bt(p, check=False)
        elif is_point(p):
            return index_bt(p)
        else:
            b = p[: start(p)]
    return None


@lru_cache(maxsize=8192)
def index_bt(b):
    if b == FIRST:
        return ()
    if not is_point(b):
        raise ValueError("要求二裸等级的剩余点")
    p = max(i for i in range(1, len(b)) if b[i][0][0] == 0)
    if b[p] != ep.STRONG[0] or p + 1 == len(b) or b[p + 1] != ((p, ()),) * 3:
        return b
    pair = _tail(b, p + 2, p)
    if pair is None or pair[1] != len(b):
        return b
    v = pair[0]
    i = _floor(b[:p])
    if i is None:
        return ep.exp_bt(v, check=False) if v else ()
    return blocks.add_bt(i, ep.exp_bt(v, check=False), check=False)


def compare_bt(b, t):
    if not b:
        return -1
    p = blocks.split_bt(b, check=False)[0]
    if is_point(p):
        c = order(index_bt(p), t)
    elif not ep.is_epsilon(p):
        c = compare_bt(ep.log_bt(p, check=False), t) or 1
    else:
        c = compare_bt(p[: start(p)], t) or 1
    return c if c else int(p != b)


@lru_cache(maxsize=4096)
def value_bt(t):
    if not t:
        return FIRST
    r = emb.LIMIT
    while True:
        j = cross._first(lambda n, r=r: compare_bt(bt_step(r, n), t) >= 0)
        r = bt_step(r, j)
        if compare_bt(r, t) == 0:
            return r


@lru_cache(maxsize=4096)
def value_y(y):
    out = list(Y_FIRST)
    for x in oy.thin(y):
        if x == 1:
            out.extend((4, 8))
        else:
            out.append(3 + x)
    return ny.normalize(tuple(out))


@lru_cache(maxsize=4096)
def index_y(y):
    if y < Y_FIRST:
        return None
    if y == Y_FIRST:
        return ()
    z = y
    while True:
        v = value_y(z)
        if v == y:
            return z
        if v < y or not z:
            return None
        if z[-1] == 1:
            z = z[:-1]
        else:
            n = cross._first(lambda n, z=z: value_y(wy.step(z, n, check=False)) >= y)
            z = wy.step(z, n, check=False)


def _digits(b, p, anc, m, read):
    raw = [m]
    j = p + 1
    while j < len(b) and b[j] and b[j][0][0] >= p:
        if b[j] == ((p, ()),):
            tail = _tail(b, j, p)
            if tail is None:
                raise ArithmeticError("弱区不合格")
            v, j = tail
            raw.extend(m + i for i in oy.thin(read(v)))
            break
        c = b[j]
        if len(c) != 2 or c[0] != (p, ()) or c[1][1]:
            raise ArithmeticError("非二裸标记")
        z = c[1][0]
        sub = anc + (p,) if z == p else anc[: anc.index(z) + 1]
        t, j = _digits(b, j, sub, m + len(sub) + 1, read)
        raw.extend(t)
    return tuple(raw), j


def plain_y(b, read):
    p = start(b)
    a = b[:p]
    base = (1, 2) if a == ep.ROOT else _strong(oy.thin(read(a)))
    w, j = _digits(b, p, (0,), 4, read)
    if j != len(b):
        raise ArithmeticError("未读完二裸段")
    return ny.normalize(base + w)


def convert_bt(b, resolve=None):
    if not emb.bt_standard(b):
        raise ValueError("需要标准 BT")

    @lru_cache(maxsize=8192)
    def rec(t):
        if not t:
            return ()
        chunks = blocks.split_bt(t, check=False)
        if len(chunks) > 1:
            return blocks.pack_y(rec(x) for x in chunks)
        v = ep.log_bt(t, check=False)
        if v < t:
            return oy.exp_omega(rec(v))
        if not is_point(t):
            return plain_y(t, rec)
        i = index_bt(t)
        if i < t:
            return value_y(rec(i))
        if not resolve:
            raise ValueError(("待给定的剩余点", t))
        return resolve(t)

    return rec(b)


def test():
    from low import bridge
    from low.native_bt import show_bt

    for y in [(), (1,), (1, 1), (1, 2), (1, 2, 3), (1, 2, 4), (1, 3), (1, 2, 4, 8)]:
        a = value_y(y)
        t = bridge.to_BT(y)
        b = value_bt(t)
        print(y, a, show_bt(b))
        assert index_y(a) == y and index_bt(b) == t
        assert bridge.from_BT(b) == a


if __name__ == "__main__":
    test()

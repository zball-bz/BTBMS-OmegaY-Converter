"""在所有次数的根级下降树中递归装入整段参数。见 root_family.md。"""

from functools import lru_cache

from full import blocks
from full import graft_y as gy
from full import template_y_weak_epsilon as ep
from full.normal_y import normalize
from low import bridge

from . import fan_epsilon as fe
from . import root_stack as multi
from .high_roots import _need


def plant_b(key, f):
    return multi.as_stack(key).graft_bt(f)


def split_b(t):
    rows, f = multi._read_bt(t)
    key = multi.Stack(rows)
    if f is not None:
        _need(key.graft_bt(f) == t, "内段有越界的父号")
    return key, f


@lru_cache(maxsize=8192)
def _thin(t):
    if len(t) == 1:
        return t
    return gy.thin_power(fe.log_y(t))


def plant_y(key, y):
    key = multi.as_stack(key)
    _need(y and y < key.y(), "内段达到或超过插入上界")
    z = blocks.pack_y(_thin(c) for c in blocks.split_y(y, check=False))
    return key.graft_y(z)


def split_y(y):
    raw = multi._unpack(y)
    rows, more = multi._State().read(raw)
    key = multi.Stack(rows)
    if more is None:
        _need(key.y() == y, "末段复原失败")
        return key, None
    z = tuple(i - key.raw()[-2] + 1 for i in more)
    if all(q == 1 for q in z):
        arg = z + (1,)
    else:
        cols = blocks.split_y(z, check=False)
        _need(all(gy.thin_standard(q) for q in cols), "子树内不是标准薄词")
        arg = blocks.pack_y(normalize(q) for q in cols)
    _need(plant_y(key, arg) == y, "内段复原失败")
    return key, arg


def _nonatom(value, side, target, recurse):
    body = ep.cnf(value, side)
    _need(not isinstance(body, ep.Atom), "在所选子序内找不到这个 ε 字母")
    leaves = {z: recurse(z) for z in set(ep.leaves(body))}
    return ep.restore_cnf(body, target, leaves)


@lru_cache(maxsize=16384)
def to_y(t):
    if t <= bridge.BT_MAX:
        return bridge.from_BT(t)
    if not fe.is_epsilon(t):
        return _nonatom(t, "bt", "y", to_y)
    key, arg = split_b(t)
    if arg is None:
        return key.y()
    _need(arg < t, "内段不早于整表")
    return plant_y(key, to_y(arg))


@lru_cache(maxsize=16384)
def to_bt(y):
    if y <= bridge.Y_MAX:
        return bridge.to_BT(y)
    if not (1 in y[1:]):
        try:
            key, arg = split_y(y)
        except (ValueError, IndexError):
            pass
        else:
            if arg is None:
                return key.bt()
            _need(arg < y, "内段不早于整词")
            return plant_b(key, to_bt(arg))
    return _nonatom(y, "y", "bt", to_bt)

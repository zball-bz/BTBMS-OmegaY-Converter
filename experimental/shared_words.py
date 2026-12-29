"""一枚 K 后接非空的不增闭字母串。两侧的材料采用各自标准代表。"""

from __future__ import annotations

from full import ordinal_y as oy
from full import weak_y as y
from full.closed_fees import Shared as F
from full.closed_fees import canonical, from_bt
from full.embedding import bt_standard
from full.normal_y import normalize

from . import p2_price as p


def skeleton(d, count):
    """省略全部材料后的可见原始词。"""
    if type(count) is not int or count < 1:
        raise ValueError("至少一枚闭材料")
    return y.step(p.raw(d, (1,)), count - 1, check=False)


def place(d, q, g):
    return 2 * g - q - 2 * d


def raw(d, thin):
    thin = tuple(map(tuple, thin))
    yy = skeleton(d, len(thin))
    z = list(yy[:2])
    for i, a in enumerate(thin):
        if not oy.is_thin(a):
            raise ValueError("要求薄森林")
        q, g = yy[2 + 2 * i : 4 + 2 * i]
        z.extend((q, g))
        m = place(d, q, g)
        z.extend(j + m - 1 for j in a)
    return tuple(z)


def build(bt, d, material, check=True):
    """从标准材料列表直接得到同侧的安装结果。空材料也是一个有效位置。"""
    m = tuple(map(tuple, material))
    if not m or any(a < b for a, b in zip(m, m[1:])):
        raise ValueError("需要非空材料串，按秩不增")
    if m[0] >= F.root(bt, d):
        raise ValueError("材料到达第二枚外名")
    valid = bt_standard if bt else y.standard
    if check and not all(map(valid, m)):
        raise ValueError("请使用标准材料")
    if bt:
        b = F.root(True, d)[1][:1] + tuple(F.build(True, d, t)[1][1] for t in m)
        v = ((), b)
        if check:
            assert bt_standard(v)
        return v
    if len(m) == 1 and not m[0]:
        return F.build(False, d, ())
    stage = tuple(tuple(k for z in oy.components(t) for k in canonical(z)) for t in m)
    base = F.origin(d)[0]
    x = raw(d, stage)
    v = base + (base[-1] + 1,) + x[1:]
    if check:
        assert y.standard(v) and v == normalize(x), (d, m, v, normalize(x))
    return v


def read(bt, d, t, check=True):
    """对同侧标准项做完整识别，未命中返回 None。"""
    t = tuple(t)
    if not F.build(bt, d, ()) <= t < F.root(bt, d):
        return None
    if bt:
        if len(t) != 2 or len(t[1]) < 2 or t[1][0] != F.root(bt, d)[1][0]:
            return None
        if any(p0 or h[: d + 1] != F.build(True, d, ())[1][1][1] for p0, h in t[1][1:]):
            return None
        m = tuple(from_bt(d, ((), (entry,))) for entry in t[1][1:])
    else:
        a, b = F.origin(d)
        stem = a + (a[-1] + 1,) + b[:-1]
        if t == a:
            return ((),)
        if t[: len(stem)] != stem:
            return None
        i = 5
        m = []
        pairs = []
        u = 0
        while i < len(t):
            if i + 1 >= len(t):
                return None
            q, g = t[i : i + 2]
            if pairs and q != u - 1:
                return None
            u = place(d, q, g)
            if u <= g:
                return None
            pairs.extend((q, g))
            i += 2
            j = next((k for k in range(i, len(t)) if t[k] < u), len(t))
            v = tuple(k - u + 1 for k in t[i:j])
            if not oy.is_thin(v):
                return None
            m.append(normalize(v))
            i = j
        if skeleton(d, len(m))[2:] != tuple(pairs):
            return None
        m = tuple(m)
    if not m or any(a < b for a, b in zip(m, m[1:])) or m[0] >= F.root(bt, d):
        return None
    if check and build(bt, d, m) != t:
        return None
    return m

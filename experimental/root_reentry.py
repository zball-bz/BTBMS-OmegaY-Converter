"""开放末列再进入和原生相邻支比较，见 root_reentry.md。

graft_bt/graft_y 的定义分别独立。pair 用正文 §6 的新三点组重读，
to_y/to_bt 还接受根部含闭附高的栈及此前已得到的低段。
"""

from functools import lru_cache

from full import strong
from full import weak_y as wy
from full.embedding import bt_standard
from low import bridge
from low.native_bt import _copy, bt_step

from . import fan_epsilon as fe
from . import root_family as family
from . import root_levels as lv
from . import root_stack as stack
from . import strong_crown as crown
from .high_roots import _need


def _root(t):
    return bool(t and not t[0] and () not in t[1:])


def _stop(b):
    _need(_root(b) and len(b) > 1, "上端须为非平凡单根表")
    start = depth = 0
    f = b
    while f[-1][-1][1]:
        start += len(f)
        depth += 1
        f = f[-1][-1][1]
    q = f[-1][:-1]
    _need(
        f[-1][-1] == (0, ()) and q and q[-1][0] == 0,
        "停止处需为向 0 付款的两笔或更多笔",
    )
    _need(
        (not q[0][0] or not q[0][1]) and all(p == 0 for p, h in q[1:]),
        "除首裸外只许使用父 0",
    )
    return start + len(f) - 1, q, depth


def _graft(b, t):
    pos, q, depth = _stop(b)
    _need(_root(t) and t < b, "内段须是严格较早的单根表")
    return _copy(b, 0, 0, depth, (q,) + _copy(t[1:], 0, pos))


def graft_bt(b, t, *, check=True):
    if check:
        _need(bt_standard(b) and bt_standard(t), "两表都必须真标准")
    return _graft(b, t)


def ungraft_bt(b, value):
    pos, q, depth = _stop(b)
    x = value
    for _ in range(depth):
        _need(x and x[-1], "缺少可见层")
        x = x[-1][-1][1]
    f = b
    for _ in range(depth):
        f = f[-1][-1][1]
    _need(len(x) >= len(f) and x[len(f) - 1] == q, "恢复头不符")
    t = ((),) + _copy(x[len(f) :], 0, -pos)
    _need(_graft(b, t) == value, "移入段内发现未恢复的外名")
    return t


def _move(u, z):
    table, pp = lv._known(u)
    seam, a = wy._seam(table, pp[:-1])
    s = len(seam)
    _need(
        a >= 1 and u[-1] >= 5 and z < u and z[: a + 1] == u[: a + 1],
        "上端须有强缝且内词必须共享至付款根",
    )
    old = lv._known(z)[0]
    w = s - a
    out = list(table[:-1]) + [seam]
    for c in old[a + 1 :]:
        cap = wy.moved(c[a], a, w)
        middle = tuple(min(seam[j], pp[j].floor(cap)) for j in range(a, s))
        out.append(c[:a] + middle + tuple(wy.moved(h, a, w) for h in c[a:]))
    return wy.decode(tuple(out))


def graft_y(u, z, *, check=True):
    u, z = tuple(u), tuple(z)
    if check:
        _need(strong.standard(u) and strong.standard(z), "需相对标准强词")
    return _move(u, z)


def ungraft_y(u, value):
    u, value = tuple(u), tuple(value)
    table, pp = lv._known(u)
    seam, a = wy._seam(table, pp[:-1])
    s = len(seam)
    _need(
        a >= 1 and value[:s] == u[:s] and len(value) > s and value[s] == u[-1] - 1,
        "首缝不符",
    )
    body = lv._known(value)[0]
    part = tuple(
        c[:a] + tuple(wy.moved(h, s, a - s) for h in c[s:]) for c in body[s + 1 :]
    )
    z = wy.decode(table[: a + 1] + part)
    _need(_move(u, z) == value, "移回原词后复写失败")
    return z


def _eligible(rows):
    r = rows[-1]
    return len(r) > 1 and r[-1] == lv.ZERO and r[-2][0] > 0 and not r[-2][1]


def _stem(rows):
    _need(_eligible(rows), "本规则要求最后一裸前是正的纯次数")
    return rows[:-1] + (rows[-1][:-1],)


def _lo_y(rows, u):
    return wy.step(u, int(len(rows) == 1), check=False)


def order_pair(rows, n, argument=None, *, check=True):
    """只供子序次序及上端比较。不得在下层当成等秩算法，见 §5 反例。"""
    _need(type(n) is int and n >= 0, "次数应为非负整数")
    rows = lv.levels(rows)
    stem = _stem(rows)
    b, p = lv.bt(rows), lv.bt(stem)
    u = lv.raw(lv.rename(rows, _to_y))
    v = lv.raw(lv.rename(stem, _to_y))
    if argument is None:
        t, z = p, v
    else:
        t = argument
        z = crown.open_crown(to_y(t, check=check), check=check)
    _need(
        _root(t) and bt_step(b, 0) < t <= p and _lo_y(rows, u) < z <= v,
        "不在两侧共同起始段",
    )
    if check:
        _need(bt_standard(b) and strong.standard(u), "上端不标准")
    for _ in range(n):
        t = _graft(b, t)
        z = _move(u, z)
    return t, z


def _replace(f, depth, h):
    if not depth:
        return h
    p, k = f[-1][-1]
    return f[:-1] + (f[-1][:-1] + ((p, _replace(k, depth - 1, h)),),)


def split_bt(t, *, _allow_closed=False):
    """无须先给上端。由含正纯前笔的开放行唯一识别外层操作。"""
    _need(_root(t) and len(t) > 1, "需要单根项")
    f = t
    depth = 0
    x = 1
    j = 1
    while len(f) == j + 1:
        _need(f[j], "不可由空列继续")
        height = f[j][-1][1]
        d = 0
        while height[d : d + 1] == stack._delta(x, 1):
            d += 1
        _need(
            len(height) > d and len(height[d]) >= 2 and height[d][0] == (x, ()),
            "缺少开放列",
        )
        x += d + 1
        j = d
        f = height
        depth += 1
    _need(len(f) > j + 1 and f[j], "缺少移入正文")
    b = _replace(t, depth, f[:j] + (f[j] + ((0, ()),),))
    rows = lv.read_bt(b)
    _need(_eligible(rows) or _allow_closed, "该开放行尚未列入共同子序")
    z = ungraft_bt(b, t)
    _need(lv.I < z < b, "来源不在本组许可区间")
    return b, z


def _has_prior(rows):
    # 降至裸名以前的整个前段由紧前行原样供给。
    return len(rows) > 1 and rows[-2][: len(rows[-1]) - 1] == rows[-1][:-1]


def _prior(rows):
    _need(_has_prior(rows), "须有整段的前行供给")
    d = rows[-2][-1][0]
    return lv.levels(rows[:-2] + (rows[-2][:-1] + ((d - 1, ()),),))


def _extends(rows, z):
    prefix = _stem(rows)
    return z[: len(prefix)] == prefix and z[len(prefix) :] != ((lv.ZERO,),)


@lru_cache(maxsize=256)
def _base(rows):
    stem = _stem(rows)
    frames = []
    v = lv.raw(stem, _frames=frames)
    u = lv.raw(rows)
    return u, v, frames[-1][3]


def _iterate(u, z, n):
    for _ in range(n):
        z = _move(u, z)
    return z


def _new_word(rows, n, z):
    u, v, A = _base(rows)
    if _has_prior(rows) and z == _prior(rows):
        return _iterate(u, lv.raw(z), n)
    _need(_extends(rows, z), "要求先保留完整的正纯行")
    x = _iterate(u, v, n)
    if z == _stem(rows):
        return x
    return lv.raw(z, _resume=(len(rows), x[:-1], x[-1] - 1, A))


def _new_table(rows, n, z):
    b = lv.bt(rows)
    _need(_extends(rows, z) or _has_prior(rows) and z == _prior(rows), "不在开放参数内")
    t = lv.bt(z)
    for _ in range(n):
        t = _graft(b, t)
    return t


def pair(rows, n, argument=None, *, check=True):
    """BT 输入的共同参数。用新三点组重新接上后行，见 §5。"""
    _need(type(n) is int and n >= 0, "次数应为非负整数")
    rows = lv.levels(rows)
    z = _stem(rows) if argument is None else lv.read_bt(argument)
    _need(_extends(rows, z), "内项须为去末裸的正纯行或其允许的续行")
    if check:
        _need(bt_standard(lv.bt(rows)) and bt_standard(lv.bt(z)), "非标准上端或内项")
    return _new_table(rows, n, z), _new_word(
        lv.rename(rows, _to_y), n, lv.rename(z, _to_y)
    )


def actual(rows, n, *, check=True):
    """可沿用紧前整段或位于首行时，计算真正 B[n] 的配对。"""
    _need(type(n) is int and n >= 1, "需要正份数")
    rows = lv.levels(rows)
    if len(rows) == 1:
        return pair(rows, n - 1, check=check)
    z = _prior(rows)
    b = lv.bt(rows)
    if check:
        _need(bt_standard(b), "需要真标准上端")
    t = _new_table(rows, n, z)
    _need(bt_step(b, n) == t, "真正展开不一致")
    return t, _new_word(lv.rename(rows, _to_y), n, lv.rename(z, _to_y))


def read_join_bt(value):
    b, t = split_bt(value)
    rows = lv.read_bt(b)
    cap = lv.bt(_stem(rows))
    n = 1
    while t > cap:
        prev = t
        t = ungraft_bt(b, t)
        _need(t < prev, "外段没有变短")
        n += 1
    src = lv.read_bt(t)
    _need(_new_table(rows, n, src) == value, "根部复写不符")
    return rows, n, src


def _parse(rows, raw):
    u, v, A = _base(rows)
    _need(v < raw < u, "须落在开放区间内")
    x = v
    for n in range(1, len(raw) + 1):
        x = _move(u, x)
        if x < raw:
            continue
        if x == raw:
            return n, _stem(rows)
        if raw[: len(x) - 1] == x[:-1]:
            s = lv.levels(lv._read_y(raw, resume=(_stem(rows), x[:-1], x[-1] - 1, A)))
            if _extends(rows, s) and _new_word(rows, n, s) == raw:
                return n, s
        if _has_prior(rows):
            source = _prior(rows)
            if _new_word(rows, n, source) == raw:
                return n, source
        break
    raise ValueError("不符合开放区间内的续行规则")


def read_join_y(raw):
    """按最早一处可行末缝和首次覆盖，读回整组重复及新的内行。"""
    raw = tuple(raw)
    for s in range(3, len(raw)):
        u = raw[:s] + (raw[s] + 1,)
        try:
            rows = lv.read_raw(u)
            if not _eligible(rows):
                continue
            n, z = _parse(rows, raw)
            return rows, n, z
        except (ValueError, IndexError):
            continue
    raise ValueError("没有可识别的再进入位置")


def split_y(raw):
    """分离最后一次再进入。含新内行时须按 §5 的语法读写。"""
    rows, n, z = read_join_y(raw)
    return lv.raw(rows), _new_word(rows, n - 1, z)


@lru_cache(maxsize=4096)
def _to_y(t):
    if t <= bridge.BT_MAX:
        return bridge.from_BT(t)
    if not fe.is_epsilon(t):
        return family._nonatom(t, "bt", "y", _to_y)

    def rename(r):
        return lv.rename(r, lambda x: _to_y(lv._earlier(x, t)))

    try:
        rows = lv.read_bt(t)
    except (ValueError, IndexError):
        rows, n, z = read_join_bt(t)
        raw = _new_word(rename(rows), n, rename(z))
    else:
        raw = lv.raw(rename(rows))
    return crown.crown(raw, check=False)


@lru_cache(maxsize=4096)
def _to_bt(y):
    if y <= bridge.Y_MAX:
        return bridge.to_BT(y)

    def rename(r):
        return lv.rename(r, lambda x: _to_bt(lv._earlier(x, y)))

    if 1 not in y[1:]:
        try:
            raw = stack._unpack(y)
            rows = lv.read_raw(raw)
        except (ValueError, IndexError):
            try:
                raw = crown.open_crown(y)
                rows, n, z = read_join_y(raw)
            except (ValueError, IndexError):
                pass
            else:
                return _new_table(rename(rows), n, rename(z))
        else:
            return lv.bt(rename(rows))
    return family._nonatom(y, "y", "bt", _to_bt)


def to_y(t, *, check=True):
    if check:
        _need(bt_standard(t), "需要真标准 BT 森林")
    y = _to_y(t)
    if check:
        _need(wy.standard(y) and _to_bt(y) == t, "Y 侧未通过复算")
    return y


def to_bt(y, *, check=True):
    y = tuple(y)
    if check:
        _need(wy.standard(y), "需要标准 Y 词")
    t = _to_bt(y)
    if check:
        _need(bt_standard(t) and _to_y(t) == y, "BT 侧未通过复算")
    return t

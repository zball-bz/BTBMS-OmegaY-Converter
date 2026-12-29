"""沿下降的正父号多轮回填，见 root_ancestry.md。"""

from dataclasses import dataclass
from functools import lru_cache

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import _copy, _word, bt_step

from . import root_levels as lv
from . import root_public as pub
from . import root_release as rel
from . import root_stack as rs
from .high_roots import _need


@lru_cache(maxsize=512)
def _data(degrees, p):
    _, v = pub._carrier(degrees, p)
    cap = pub.dc.lift(False, v)
    z = v + cap
    a = len(z) - p - 4
    g = wy.extend((), a, degrees[-1])
    A, profiles = lv._known(z)
    return z, a, g, A, profiles


@lru_cache(maxsize=4096)
def _marker(degrees, p, t, q):
    z, a, g, A, pp = _data(degrees, p)
    j = a + t + 1
    if q == t:
        return z[j]
    u = wy.extend(g if q else (), a + q, 0)
    v = tuple(min(x, pp[i].floor(u)) for i, x in enumerate(A[j]))
    return wy._save(pp[:j], v, True)


def _triple(degrees, p, q):
    z, a, g, A, pp = _data(degrees, p)
    x = a + q
    b = 2 * z[x + 1] - z[x]
    A = 1 if not q else z[x] - z[x - 1]
    return z[x + 1], b, b + A + 1


@dataclass(frozen=True)
class Source:
    degrees: tuple
    parent: int
    names: tuple

    def __post_init__(self):
        pub.Public(self.degrees, self.parent)
        h = (self.parent,) + self.names
        _need(
            self.names
            and all(
                type(j) is int and j > 0 and type(k) is int and 0 <= k <= j
                for j, k in zip(h, h[1:])
            ),
            "姓名不能增加，各笔都须从正父开始",
        )

    @property
    def current(self):
        return self.names[-1]

    def carrier(self):
        return pub._carrier(self.degrees, self.parent)

    def bt(self, body=None):
        b = self.carrier()[0]
        p = self.parent
        t = p
        d = self.degrees[-1]
        if body is not None:
            _need(not self.current and body and body < self.bt(), "没有可用的零号入口")
        for j, e in enumerate(self.names, p + 1):
            H = (
                lv._height(j, (d - 1, body))
                if body is not None and not e
                else pub._open(j, d, e)
            )
            b += (pub._all(self.degrees[:-1], j, t) + ((t, H),),)
            t = e
        return b

    def raw(self, word=None):
        p = self.parent
        z = _data(self.degrees, p)[0]
        t = p
        if word is not None:
            _need(
                not self.current and word and word < rel._normalized(self.raw()),
                "没有可用的零号入口",
            )
        for q in self.names:
            if q < t:
                z += (_marker(self.degrees, p, t, q),)
            x, b, w = _triple(self.degrees, p, q)
            if word is not None and not q:
                return z + (x,) + tuple(b + v - 1 for v in lv.inside(word))
            z += (x, b, w)
            t = q
        return z

    def lower(self, n, q):
        return Ancestry(self, ((n, q),))


def _names(t, p, P):
    out = []
    d = P[-1]
    for c in t[p + 1 :]:
        h = c[len(P) - 1][1]
        a = h[d - 1]
        q = 0 if len(a) == 1 else a[1][0] + int(bool(a[1][1]))
        if len(c) > len(P):
            q += 1
        out.append(q)
    return tuple(out)


def _read_chain(y, P, p):
    z = _data(P, p)[0]
    _need(y[: len(z)] == z, "缺少高段帽")
    j = len(z)
    t = p
    names = []
    while j < len(y) and t:
        q = next((q for q in range(t + 1) if _marker(P, p, t, q) == y[j]), None)
        _need(q is not None, "缺少下一枚旧名")
        if q < t:
            j += 1
        names.append(q)
        triple = _triple(P, p, q)
        if y[j : j + 3] != triple:
            break
        j += 3
        t = q
    return Source(P, p, tuple(names))


def _location(b, d):
    t = b
    x = depth = 0
    while t[-1][-1][1] != rs._delta(x + len(t) - 1, d - 1):
        x += len(t)
        t = t[-1][-1][1]
        depth += 1
    return t[-1], x + len(t) - 1, depth


def _turn(b, d, n, q, e, body=None):
    z = bt_step(b, n)
    c, x, m = _location(z, d)
    p = c[-1][0]
    first = (p, pub._open(x, d, q - 1))
    if body is None:
        last = (p, pub._open(x, d, e))
    else:
        last = (p, lv._height(x, (d - 1, body)))
    return _copy(z, 0, 0, m, (c[:-1] + (first, last),))


def _masses(base):
    h = pub.dc.lift(False, base.carrier()[1])
    x = h[-base.parent - 4 : -3]
    return (1,) + tuple(j - i for i, j in zip(x, x[1:]))


def _site(base, q):
    return _data(base.degrees, base.parent)[1] + q


def _splice_y(base, y, n, q):
    s = _site(base, q)
    c = y[-1] - 1 - y[s]
    return y[:s] + tuple(v + i * c for i in range(n + 1) for v in y[s:-1])


@dataclass(frozen=True)
class Ancestry:
    base: Source | pub.Public
    path: tuple = ()

    def __post_init__(self):
        if isinstance(self.base, pub.Public):
            b = self.base
            object.__setattr__(
                self, "base", Source(b.degrees, b.parent, (b.parent,) * b.copies)
            )
        p = self.base.current
        for i, (n, e) in enumerate(self.path):
            _need(
                type(n) is int and n >= int(i > 0) and type(e) is int and 0 <= e < p,
                "首次可零，随后取正；老名必须严格变小",
            )
            p = e

    def bt(self, body=None):
        if not self.path:
            return self.base.bt(body)
        t = self.base.bt()
        q = self.base.current
        d = self.base.degrees[-1]
        if body is not None:
            _need(
                self.path and self.path[-1][1] == 0 and body and body < self.bt(),
                "内表超出独立入口",
            )
        for n, e in self.path:
            t = _turn(t, d, n, q, e, body if not e else None)
            q = e
        return t

    def raw(self, word=None):
        if not self.path:
            return self.base.raw(word)
        y = self.base.raw()
        q = self.base.current
        delta = _masses(self.base)
        if word is not None:
            _need(
                self.path
                and self.path[-1][1] == 0
                and word
                and word < rel._normalized(self.raw()),
                "内词超出独立入口",
            )
        for n, e in self.path:
            z = _splice_y(self.base, y, n, q)
            b = z[-1]
            if not e and word is not None:
                return z[:-1] + tuple(b + i - 1 for i in lv.inside(word))
            y = z + (b + delta[e] + 1,)
            q = e
        return y

    def y(self, word=None):
        return rel._normalized(self.raw(word))

    def lower(self, n, e):
        return Ancestry(self.base, self.path + ((n, e),))

    def branch(self, n):
        w = self.lower(n, 0)
        return w.bt(lv.I * 2), w.raw((1, 1))


def _bt_start(t):
    _need(len(t) >= 3 and not t[0] and t[1], "不是正号恢复式")
    row = tuple(len(h) for a, h in t[1])
    _need(all(row), "首列必须全为正档")
    p = 0
    while p + 1 < len(t) and t[p + 1] == pub._all(row, p + 1, p):
        p += 1
    return Source(row, p, _names(t, p, row))


def _floor(x, t):
    _need(t < x, "目标须低于上端")
    m = sum(1 for _ in _word(t))
    lo = 0
    hi = 1
    while hi <= m + 1 and bt_step(x, hi) <= t:
        lo = hi
        hi *= 2
    while hi > lo + 1:
        z = (lo + hi) // 2
        if bt_step(x, z) <= t:
            lo = z
        else:
            hi = z
    _need(bt_step(x, lo) < t < bt_step(x, hi), "不在相邻真实支的开区间内")
    return lo


def read_bt(t):
    base = _bt_start(t)
    g = Ancestry(base)
    x = base.bt()
    q = base.current
    d = base.degrees[-1]
    if not q and x != t:
        last = t[-1][-1][1][d - 1 :]
        j = len(t) - 1
        v = _copy(tuple(() if c == ((j, ()),) else c for c in last), 0, -j - d)
        _need(g.bt(v) == t, "最外入口重写失败")
        return g, v
    while x != t:
        _need(q > 0, "已经抵达根 0")
        n = _floor(x, t)
        z = bt_step(x, n)
        row, j, k = _location(z, d)
        r = pub._body(t, k)[-1]
        _need(
            len(r) == len(row) + 1 and r[-2][1] == pub._open(j, d, q - 1),
            "上一处补回的旧名不对",
        )
        s = r[-1][1][d - 1 :]
        _need(s and s[0] and s[0][0] == (j, ()), "末笔未命中宿主")
        if len(s[0]) == 1:
            v = _copy(tuple(() if c == ((j, ()),) else c for c in s), 0, -j - d)
            z = g.lower(n, 0)
            _need(z.bt(v) == t, "独立内表复写失败")
            return z, v
        p, h = s[0][1]
        e = p + int(bool(h))
        g = g.lower(n, e)
        x = _turn(x, d, n, q, e)
        q = e
    return g, None


def _y_start(y):
    _need(y[:2] == (1, 2) and 4 in y, "缺少 4 处的重写")
    v = y[: y.index(4)]
    r = []
    for j in range(2, len(v)):
        d = v[j] - lv._direct(v[:j], j - 1, 0)
        if d < 0:
            break
        r.append(d)
    p = len(v) - len(r) - 4
    _need(p >= 1 and r and pub._carrier(tuple(r), p)[1] == v, "载体不匹配")
    return _read_chain(y, tuple(r), p)


def read_raw(y):
    y = tuple(y)
    base = _y_start(y)
    g = Ancestry(base)
    cur = base.raw()
    q = base.current
    if not q and cur != y:
        v = lv._body_value(y[len(cur) - 2 :], cur[-2])
        _need(g.raw(v) == y, "最外内词重写失败")
        return g, v
    scale = _masses(base)
    while cur != y:
        _need(q > 0, "超过最深一组的范围")
        s = _site(base, q)
        w = len(cur) - s - 1
        c = cur[-1] - 1 - cur[s]
        end = len(cur) - 1
        n = 0
        while end < len(y) and y[end] == cur[-1] - 1 + n * c:
            n += 1
            end += w
        z = _splice_y(base, cur, n, q)
        _need(y[: end - 1] == z[:-1], "重放的前缀不符")
        b = z[-1]
        value = y[end] - b if end < len(y) else 0
        e = next(
            (
                i
                for i in range(q)
                if value == scale[i] + 1
                and len(y) == end + 1
                or i > 0
                and value == scale[i]
            ),
            None,
        )
        if e is None:
            v = lv._body_value(y[end - 1 :], b)
            g = g.lower(n, 0)
            _need(g.raw(v) == y, "未能复写独立内词")
            return g, v
        g = g.lower(n, e)
        cur = z + (b + scale[e] + 1,)
        q = e
    return g, None


def _translate(t, bt):
    if bt:
        g, v = read_bt(t)
        return g.y(rel.to_y(v, check=False) if v is not None else None)
    g, v = read_raw(rel._open(t))
    return g.bt(rel.to_bt(v, check=False) if v is not None else None)


def to_y(t, *, check=True):
    if check:
        _need(bt_standard(t), "需要真标准 BT 表")
    y = _translate(t, True)
    if check:
        _need(wy.standard(y) and _translate(y, False) == t, "Y 复写失败")
    return y


def to_bt(y, *, check=True):
    if check:
        _need(wy.standard(y), "需要标准 Y 词")
    t = _translate(tuple(y), False)
    if check:
        _need(bt_standard(t) and _translate(t, True) == tuple(y), "BT 复写失败")
    return t

"""固定公共前段时，沿任意实际份数连续计算到第一次改变公共前段。

正文及单侧证明见 root_tower.md。前段 P 使用 root_levels 的 BT 键，
正写和反读均无须给出选择份数的历史。
"""

from dataclasses import dataclass
from functools import lru_cache

from full import graft_y, strong
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step

from . import root_family, root_stack
from . import root_levels as lv
from . import root_reentry as op
from . import strong_crown as crown
from .high_roots import _need


def _prefix(p):
    if not p:
        return ()
    r = lv.levels((p,))[0]
    return r


@lru_cache(maxsize=256)
def _y_prefix(p):
    return lv.rename((p,), op._to_y)[0]


def _rows(p, h):
    return tuple(p + ((d, ()),) for d in h)


def _earlier(h, g):
    """次数串的行序，末行先停止的较大。"""
    for a, b in zip(h, g):
        if a != b:
            return a < b
    return len(h) >= len(g)


def _prior(g):
    return g[:-2] + (g[-2] - 1,)


def _valid(p, h):
    return bool(
        h
        and all(type(d) is int and d >= 0 and (not p or d <= p[-1][0]) for d in h)
        and all(a >= b for a, b in zip(h, h[1:]))
        and (len(h) == 1 or h[-2] > h[-1])
    )


@lru_cache(maxsize=512)
def _b(p, h):
    return lv.bt(_rows(p, h) if h else (p,))


@lru_cache(maxsize=512)
def _u(p, h):
    return lv.raw(_rows(p, h) if h else (p,))


def _write(A):
    digits = []
    pp = []
    for j, c in enumerate(A):
        digits.append(wy._save(pp, c))
        if j + 1 < len(A):
            pp.append(lv._add(A[: j + 1], pp, digits, c))
    return tuple(digits)


def _shift(u, A, count):
    if not count:
        return A
    table, pp = lv._known(u)
    seam, a = wy._seam(table, pp[:-1])
    s = len(seam)
    fixed = table[:-1] + (seam,)
    w = s - a
    saved = {}

    def one(c):
        key = c[a]
        if key not in saved:
            g = wy.moved(key, a, w)
            saved[key] = tuple(min(seam[j], pp[j].floor(g)) for j in range(a, s))
        return c[:a] + saved[key] + tuple(wy.moved(x, a, w) for x in c[a:])

    for _ in range(count):
        _need(A[: a + 1] == table[: a + 1], "压入位置的前段不一致")
        A = fixed + tuple(one(c) for c in A[a + 1 :])
    return A


@lru_cache(maxsize=256)
def _next_closed(q):
    u = _u(q, (0,))
    a = len(u) - 2
    d, v = q[-1]
    p = wy.root(wy.peak(lv._known(u)[0][a]))
    _need(p >= 1 and v, "末笔应为闭段")
    return lv._paid(lv._enter(u, p), p, d, v, True)


def _term_closed(q, gates, m):
    if m == 0:
        if not gates:
            return (1,), ()
        h, n = gates[-1]
        z = lv.raw(_rows(q, h[:-1]) + (q,))
        return z, gates[:-1] + (((h, n - 1),) if n > 1 else ())
    if not gates and m == 1:
        return _u(q, ()), ()
    z = _next_closed(q)
    n = m - 2 + int(bool(gates))
    if n:
        gates = gates + (((0,), n),)
    return z, gates


@dataclass(frozen=True)
class Tower:
    prefix: tuple
    live: tuple
    gates: tuple = ()
    end: int | None = None

    def __post_init__(self):
        p = _prefix(self.prefix)
        object.__setattr__(self, "prefix", p)
        _need(
            isinstance(self.live, tuple) and isinstance(self.gates, tuple),
            "次数串及返回位置须为元组",
        )
        limit = None
        for g, k in self.gates:
            _need(
                isinstance(g, tuple) and _valid(p, g) and len(g) > 1 and not g[-1],
                "需要有前一行的末零位置",
            )
            _need(type(k) is int and k > 0, "重复数必须为正")
            if limit is not None:
                _need(_earlier(g, limit), "内层超过了外层的零份")
            limit = _prior(g)
        if self.end is None:
            _need(_valid(p, self.live), "活动次数串不合法")
            if limit is not None:
                _need(_earlier(self.live, limit), "活动次数串高于所在返回位置的零份")
        else:
            _need(
                not self.live and type(self.end) is int and self.end >= 0,
                "末端参数应为自然数",
            )

    def bt(self):
        p = self.prefix
        if not p:
            b = _b((), self.live) if self.end is None else lv.I * (self.end + 1)
            for g, k in reversed(self.gates):
                port = root_stack.Stack(tuple((d,) for d in g))
                for _ in range(k):
                    b = port.graft_bt(b)
            return b
        if self.end is None:
            b = _b(p, self.live)
        elif self.end == 0:
            b = lv.I
        else:
            b = _b(p, ())
            for _ in range(self.end - 1):
                b = op._graft(_b(p, (0,)), b)
        for g, k in reversed(self.gates):
            b0 = _b(p, g)
            for _ in range(k):
                b = op._graft(b0, b)
        return b

    def raw(self):
        if not self.prefix:
            y = (
                _u((), self.live)
                if self.end is None
                else (1,) * (self.end + int(not self.gates))
            )
            for g, k in reversed(self.gates):
                u = _u((), g)
                unit = u[:-2]
                step = u[-2] - 1
                y = tuple(x + i * step for i in range(k) for x in unit) + tuple(
                    x + k * step for x in y
                )
            return y
        q = _y_prefix(self.prefix)
        gates = self.gates
        if self.end is None:
            A = lv._known(_u(q, self.live))[0]
        elif q[-1][1]:
            z, gates = _term_closed(q, gates, self.end)
            A = lv._known(z)[0]
        elif not self.gates and not self.end:
            return (1,)
        else:
            A = lv._known(_u(q, ()))[0]
            A = _shift(_u(q, (0,)), A, self.end - int(not self.gates))
        for g, k in reversed(gates):
            A = _shift(_u(q, g), A, k)
        return _write(A)

    def y(self):
        z = self.raw()
        return (
            z
            if z[:3] == (1, 2, 3) or all(x == 1 for x in z)
            else crown.crown(z, check=False)
        )

    def step(self, m):
        _need(type(m) is int and m >= 0, "份数必须是非负整数")
        _need(self.end is None, "已到第一次要改动公共前段的位置")
        p, h, g = self.prefix, self.live, self.gates
        if h[-1]:
            return Tower(p, h[:-1] + (h[-1],) * m + (h[-1] - 1,), g)
        if len(h) > 1:
            return Tower(p, _prior(h), g + (((h, m),) if m else ()))
        return Tower(p, (), g, m)

    def path(self, choices):
        s = self
        for m in choices:
            s = s.step(m)
        return s

    def bracket(self, m):
        """返回相对词下、当前、上界，None 表示本步只用严格上界。"""
        z = self.step(m)
        y = self.raw()
        if not self.prefix and z.end is not None:
            k = m - int(bool(self.gates))
            lo = wy.step(y, k - 1, check=False) if k > 0 else None
            hi = wy.step(y, k + 1, check=False)
        elif not self.prefix and self.live[-1] == 1:
            lo = wy.step(y, m - 2, check=False) if m >= 2 else None
            hi = wy.step(y, max(0, m - 1), check=False)
        elif z.end is not None and self.prefix[-1] == lv.ZERO:
            lo = wy.step(y, m - 2, check=False) if m >= 2 else None
            hi = wy.step(y, m, check=False)
        elif z.end is not None and self.prefix[-1][1]:
            k = m - 1 + int(bool(self.gates))
            if not self.prefix[-1][0] and m > 1:
                k += 1
            lo = wy.step(y, k - 1, check=False) if k > 0 else None
            hi = wy.step(y, max(k, 0), check=False)
        elif z.end is not None:
            k = m + int(bool(self.gates))
            lo = wy.step(y, k, check=False) if k else None
            hi = wy.step(y, k + 1, check=False)
        else:
            lo = wy.step(y, m - 1, check=False) if m else None
            hi = wy.step(y, m, check=False)
        out = z.raw()
        _need((lo is None or lo < out) and out < hi, "实际分支不在所需区间内")
        return lo, out, hi


def start(prefix, d):
    return Tower(_prefix(prefix), (d,))


def principal(n):
    """M 的第 n 支，n 从零开始。"""
    _need(type(n) is int and n >= 0, "需要非负的 n")
    return start((), n + 1)


def _single(rows):
    _need(all(len(r) == 1 for r in rows), "入口有多笔，需给非空前段")
    return tuple(r[0] for r in rows)


def _empty_bt(t):
    gates = []
    b = t
    while any(b):
        state, sub = root_family.split_b(b)
        h = _single(state.rows)
        if sub is None:
            z = Tower((), h, tuple(gates))
            break
        _push(gates, h)
        b = sub
    else:
        _need(b, "内项不能为空")
        z = Tower((), (), tuple(gates), len(b) - 1)
    _need(z.bt() == t, "单根复制的 BT 复写失败")
    return z


def _empty_y(raw):
    gates = []
    y = tuple(raw)
    while any(x > 1 for x in y):
        rows, sub = root_stack._State().read(y)
        h = _single(rows)
        if sub is None:
            z = Tower((), h, tuple(gates))
            break
        _push(gates, h)
        b = _u((), h)[-2]
        y = tuple(x - b + 1 for x in sub)
        _need(all(x >= 1 for x in y), "数字低于内段开头")
    else:
        z = Tower((), (), tuple(gates), len(y) - int(not gates))
    _need(z.raw() == tuple(raw), "单根复制的 Y 复写失败")
    return z


def _weights(rows, p):
    _need(all(r[:-1] == p and not r[-1][1] for r in rows), "公共前段不符")
    return tuple(r[-1][0] for r in rows)


def _push(gates, h):
    if gates and gates[-1][0] == h:
        gates[-1] = (h, gates[-1][1] + 1)
    else:
        gates.append((h, 1))


def _literal(rows, p, q, gates):
    if rows[-1] == q:
        h = _weights(rows[:-1], q)
        if not h:
            _need(not gates, "已有返回位置时不能直接在此结束")
            return Tower(p, (), (), 1)
        _push(gates, h + (0,))
        return Tower(p, (), tuple(gates), 0)
    return Tower(p, _weights(rows, q), tuple(gates))


def from_bt(prefix, t):
    if not prefix:
        return _empty_bt(t)
    p = _prefix(prefix)
    b = t
    gates = []
    while b != lv.I:
        try:
            rows = lv.read_bt(b)
        except (ValueError, IndexError):
            top, b = op.split_bt(b, _allow_closed=True)
            h = _weights(lv.read_bt(top), p)
            if h == (0,):
                n = 2
                while b != _b(p, ()):
                    b = op.ungraft_bt(top, b)
                    n += 1
                state = Tower(p, (), tuple(gates), n)
                break
            _push(gates, h)
            continue
        if gates and rows == (p,):
            state = Tower(p, (), tuple(gates), 1)
        else:
            state = _literal(rows, p, p, gates)
        break
    else:
        state = Tower(p, (), tuple(gates), 0)
    _need(state.bt() == t, "BT 返回位置复写失败")
    return state


def _cut_y(z, q):
    for s in range(3, len(z)):
        u = z[:s] + (z[s] + 1,)
        try:
            rows = lv.read_raw(u)
            h = _weights(rows, q)
            if len(h) < 2 or h[-1]:
                continue
            c = lv.raw(rows[:-1] + (q,))
            if not c < z < u:
                continue
            src = op.ungraft_y(u, z)
            if src < z:
                return h, src
        except (ValueError, IndexError):
            continue
    raise ValueError("没有与本前段匹配的返回位置")


def from_raw(prefix, raw):
    if not prefix:
        return _empty_y(raw)
    p = _prefix(prefix)
    q = _y_prefix(p)
    z = tuple(raw)
    if z == (1,):
        return Tower(p, (), (), 0)
    if p == (lv.ZERO,) and z == tuple(range(1, len(z) + 1)):
        return Tower(p, (), (), len(z) - 1)
    v, u0 = _u(q, ()), _u(q, (0,))
    gates = []
    while z >= u0:
        try:
            rows = lv.read_raw(z)
        except (ValueError, IndexError):
            h, z = _cut_y(z, q)
            _push(gates, h)
            continue
        state = _literal(rows, p, q, gates)
        break
    else:
        m = int(not gates)
        if q[-1][1] and (gates or z != v):
            v = _next_closed(q)
            m += 1
        while z != v:
            _need(v < z < u0, "末端不在相应区间")
            z = op.ungraft_y(u0, z)
            m += 1
        state = Tower(p, (), tuple(gates), m)
    _need(state.raw() == tuple(raw), "Y 返回位置复写失败")
    return state


def from_y(prefix, y):
    y = tuple(y)
    if y and all(t == 1 for t in y):
        return from_raw(prefix, y)
    raw = y if y[:3] == (1, 2, 3) else crown.open_crown(y, check=False)
    state = from_raw(prefix, raw)
    _need(state.y() == y, "并非本子序中的标准词")
    return state


def to_y(prefix, t, *, check=True):
    if check:
        _need(bt_standard(t), "需要真标准 BT 表")
    state = from_bt(prefix, t)
    y = state.y()
    if check:
        _need(
            wy.standard(y) and from_y(prefix, y) == state, "未通过 Y 标准性或反读核对"
        )
    return y


def to_bt(prefix, y, *, check=True):
    y = tuple(y)
    if check:
        _need(wy.standard(y), "需要标准 Y 词")
    state = from_y(prefix, y)
    t = state.bt()
    if check:
        _need(
            bt_standard(t) and from_bt(prefix, t) == state, "未通过 BT 标准性或反读核对"
        )
    return t


def verify(prefix, d, path):
    """每步同时核实真实 BT 步与原始 Y 的相邻支。返回最终共同参数。"""
    s = start(prefix, d)
    for m in path:
        b = s.bt()
        s.bracket(m)
        s = s.step(m)
        _need(s.bt() == bt_step(b, m), "BT 真实支未对齐")
        z = s.raw()
        _need(
            all(x == 1 for x in z) or strong.standard(z) or graft_y.thin_standard(z),
            "相对词非标准",
        )
    return s


def _uniform_check(d, c):
    _need(
        type(d) is int and d >= 0 and type(c) is int and c >= 0,
        "次数和份数须为非负整数",
    )


def run_lengths(d, c):
    """由 M[d−1] 起每步均取 c，直到首次释放末端。返回步数、BT 紧凑长度和相对 Y 长度。"""
    _uniform_check(d, c)
    k = (c + 1) ** d
    steps = ((c + 1) * k - 1) // c if c else d + 1
    atoms = c + 1 + c * c * k * d * (d + 1) // 2
    if not c or not d:
        return steps, atoms, c + 1
    # A=sum_i(1+2c)^i，B=sum_i(1+c)^i，i=0,...,d−1。
    A = ((1 + 2 * c) ** d - 1) // (2 * c)
    B = (k - 1) // c
    T = A + 3 * (c + 1) * (A - B) // 2
    W = (2 * c - 1) * T + (3 * c * (c + 1) // 2 - c) * B
    return steps, atoms, c * (1 + W)


def positions(d, c):
    """依次给出每个候归位置；不作中间实际展开。"""
    _uniform_check(d, c)
    for j in range((c + 1) ** d - 1, 0, -1):
        digits = []
        i = 1
        while j:
            j, k = divmod(j, c + 1)
            digits.extend([i] * k)
            i += 1
        yield tuple(reversed(digits)) + (0,)


def uniform(prefix, d, c):
    """固定份数运行的终态直接公式。它会产生 (c+1)^d−1 个不同返回位置。"""
    _uniform_check(d, c)
    p = _prefix(prefix)
    _need(not p or d <= p[-1][0], "超过前段末次")
    return Tower(p, (), tuple((g, c) for g in positions(d, c)), c)

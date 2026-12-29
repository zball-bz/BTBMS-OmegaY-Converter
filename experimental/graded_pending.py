"""多处相同副列、跨私价的早名回落及延迟更新。见 graded_pending.md。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from itertools import combinations_with_replacement, product

from full import graft_y as gy
from full import template_charge as charge
from full import template_y_weak_epsilon as ep
from full import weak_y as w
from low.native_bt import _copy, bt_step

from . import graded_bell as bell
from . import graded_letters as g
from . import graded_static as ph
from . import physical_reverse_checks as phys
from .graded_bell import D, K
from .graded_ledger import Invalid
from .graded_scope import Scope


def quote(V, z, first):
    if V == "*":
        return (g.bare(z, 0),)
    return tuple(g.bare(z) if not c else _copy((c,), 0, first)[0] for c in V)


@dataclass(frozen=True)
class Context:
    ns: tuple[int, ...]
    k: tuple[int, ...] = ()
    r: int = 0
    append: bool = False

    def __post_init__(self):
        object.__setattr__(self, "ns", bell.indices(self.ns))
        if not self.k:
            object.__setattr__(self, "k", (1,) * self.d)
        if len(self.k) != self.d or any(type(x) is not int or x <= 0 for x in self.k):
            raise ValueError("各层须给正整数个副本。")
        if not int(self.append) <= self.r < self.d:
            raise ValueError("停止级别越界。")

    @property
    def d(self):
        return len(self.ns)

    @property
    def base(self):
        return self.r - int(self.append)

    @property
    def width(self):
        return 3 + 2 * self.k[-1]

    @property
    def groups(self):
        return 1 << (self.d - 1 - self.base)

    def y(self, v=(1,)):
        if not v:
            return seed(self)
        p, s, h = bell.y_data(self.ns)
        count = self.d
        a = h[: count + 1]
        z, t = h[count + 1 : count + 3]
        diff = (0,) + tuple(
            a[j] - a[j - 1] - self.ns[j - 1] for j in range(1, count + 1)
        )
        b = tuple(q + v0 + 1 for q, v0 in zip(a, diff))
        y = p + s[1:] + a + (z,) + (t, t + diff[-1]) * self.k[-1]
        for i in range(self.d, self.base + 1, -1):
            y += (a[i],) + (b[i], b[i] + diff[i - 1]) * self.k[i - 2]
        if not self.append:
            y += (a[self.r + 1],)
        m = b[self.r + 1]
        if v == "*":
            return y + (m, m + 2)
        if self.append:
            parts = tuple(ep.restore_cnf(u, "y") for u in charge.parts(ep.cnf(v, "y")))
        else:
            parts = g.old._contract(v)
        return y + tuple(m - 1 + a for part in parts for a in gy.thin_power(part))

    def fee(self, z, i, path, V, broken=False):
        n = self.ns[i]
        base = i - len(path) + 1
        if i == base:
            if broken:
                return (g.bare(z, z),) * (n - 1) + (g.bare(z),)
            if base > self.base or self.append:
                return K(z, path[0], n)
            return (g.bare(z, z),) * (n - 1) + quote(V, z, z + n)
        p = path[-1]
        sub = (g.bare(z, z),) * (n - 1)
        for j in range(1, self.k[i - 1] + 1):
            x = z + len(sub) + 1
            h = (
                K(x, p, self.ns[i - 1])
                if j < self.k[i - 1]
                else self.fee(x, i - 1, path[:-1], V, broken)
            )
            sub += (g.bare(z) + D(x, p, self.ns[: i - 1]) + ((p, h),),)
        if self.append and i == self.r:
            sub += quote(V, z, z + len(sub) + 1)
        return sub

    def body(self, z, x, path, V, broken=False):
        n = self.ns[-1]
        yield (
            D(z, x, self.ns[:-1])
            + ((x, K(z, x, n)),)
            + (D(z, x, (n - 1,)) if n > 1 else ())
            + g.bare(x)
        )
        yield g.bare(z, z)
        for j in range(1, self.k[-1] + 1):
            u = z + 2 * j
            yield g.bare(z + 1, z + 1)
            h = (
                K(u + 1, x, n)
                if j < self.k[-1]
                else self.fee(u + 1, self.d - 1, path, V, broken)
            )
            yield g.bare(u) + D(u + 1, x, self.ns[:-1]) + ((x, h),)

    def compact(self, V=((),), *, broken=False):
        if not V or V == "*":
            raise ValueError("这一短表只用于普通正参数。")
        if broken and not self.append:
            raise ValueError("只在补入后文时测试过早降价。")
        b = [()]
        for j in range(1, self.d):
            b.append(D(j, j - 1, self.ns[:j]))
        m = 0 if broken else self.base
        path = (m,) + tuple(range(m, self.d - 1))
        return tuple(b) + tuple(self.body(self.d, self.d - 1, path, V, broken))

    def block(self, k, V=((),)):
        if k < 0 or k >= self.groups:
            raise IndexError(k)
        z = k * self.width
        entry = (
            D(z, z - self.width * (k & -k), self.ns[: self.d - 1 - bell.v2(k)])
            if k
            else ()
        )
        earlier = tuple(
            (k + 1 - (1 << j)) * self.width for j in range(bell.v2(k + 1), 0, -1)
        )
        path = (earlier[0] if earlier else z,) + earlier
        return (entry,) + tuple(self.body(z + 1, z, path, V))

    def bt(self, V=((),)):
        return tuple(c for k in range(self.groups) for c in self.block(k, V))

    def pair(self, v=(1,), V=((),)):
        return self.y(v), self.bt(V)

    def y_branch(self, j, *, bt=False):
        if type(j) is not int or j < 0:
            raise ValueError("支号须为自然数。")
        p = self.d + 2
        y = self.y((1,) if self.append else (1, 1))
        m = y[-1] - 1
        tail = (seed(self) if bt else y)[p:]
        return (
            y[:p]
            + tuple(i * m + x for i in range(j) for x in y[p:])
            + tuple(j * m + x for x in tail)
        )

    def bt_branch(self, j, *, bt=False):
        if type(j) is not int or j < 0:
            raise ValueError("支号须为自然数。")
        b = () if bt else ((),) * (1 if self.append else 2)
        for _ in range(1 + j):
            b = self.bt(b)
        return b

    def branch(self, j, *, bt=False):
        return self.y_branch(j, bt=bt), self.bt_branch(j, bt=bt)


def marked(t):
    return tuple(g.get(True).tree(x, 0) for x in g.bread(g._encode(t)))


def check_activity(ctx, reps=1):
    q = ctx.r - 1
    assert q >= 0 and ctx.append
    V = ((),) * reps
    wrong = ctx.compact(V, broken=True)
    clean = ctx.compact(V)
    initial = Context(ctx.ns, ctx.k).compact()
    from . import pulse_caps as pc

    host = len(wrong) - 1
    body = wrong[-1][-1][1]
    for _ in range(ctx.d - 1, ctx.r, -1):
        host += len(body)
        body = body[-1][-1][1]
    assert body[-reps:] == (g.bare(host),) * reps
    row = body[-reps - 1]
    s = pc.grade(row, host + len(body) - reps)
    trace = ph.paths(wrong[1 : q + 1], ph.names.ROOT)
    assert ph.port(wrong[q], q, s) == ()
    cut = ph.cover(wrong[q + 1 :], q, s, trace)
    assert cut == initial[q + 1 :]
    try:
        phys.scan(wrong, Counter())
    except phys.Outside as e:
        assert e.args[0] == "fixed", e
    else:
        raise AssertionError("未拒绝提前降价")
    Z = marked(wrong)
    try:
        Scope().apply(Z)
    except Invalid as e:
        assert e.args[0] == "early release", e
    else:
        raise AssertionError("未识别仍在使用的祖先")
    restored = marked(clean)
    Scope().apply(restored)
    h = g.ywrite(Z)
    assert h == g.ywrite(restored)
    assert g.yread(h) == restored and restored != Z
    assert g.yread(ctx.y((1,) * reps)[2 * ctx.d + 4 :]) == restored
    assert ph.deflate(clean) == ctx.bt(V)
    phys.scan(clean, Counter())


def check(ctx, n=2, both=True):
    y, b = ctx.pair()
    U = ctx.compact()
    T, G = ctx.pair("*", "*")
    assert len(b) == ctx.width * ctx.groups
    assert ph.deflate(U) == b
    assert ph.inflate(b) == U
    assert w.standard(y) and g.bt_standard(b)
    assert w.standard(T) and g.bt_standard(G)
    if both:
        assert g.predict(y) == b and g.invert(b) == y
        assert g.predict(T) == G and g.invert(G) == T
    v = (1,) if ctx.append else (1, 1)
    V = ((),) * len(v)
    U = ()
    lower = ()
    for j in range(n):
        previous = v
        v, V = ctx.pair(v, V)
        lower, U = ctx.pair(lower, U)
        assert lower == ctx.y_branch(j, bt=True)
        assert v == ctx.y_branch(j)
        assert w.standard(lower)
        assert U == ctx.bt_branch(j, bt=True)
        assert V == ctx.bt_branch(j)
        assert previous < lower < v
        assert v == w.step(T, j)
        assert U == bt_step(G, j)
        assert U < V < bt_step(G, j + 1)
        if both:
            assert g.predict(v) == V and g.invert(V) == v
            assert g.predict(lower) == U and g.invert(U) == lower
    if ctx.append:
        check_activity(ctx)
        x, p = ctx.pair((), ())
        assert p == bt_step(G, 0)
        if both:
            assert g.predict(x) == p


def audit(n=2, d=3, frequencies=2, m=2, full_d=2):
    st = Counter()
    for k in range(1, d + 1):
        for rev in combinations_with_replacement(range(1, n + 1), k):
            for r in range(k):
                for append in range(1 + int(r > 0)):
                    s = r - append
                    for tail in product(range(1, frequencies + 1), repeat=k - s):
                        point = Context(rev[::-1], (1,) * s + tail, r, bool(append))
                        try:
                            check(point, m, k <= full_d)
                        except Exception:
                            print("FAIL", point, flush=True)
                            raise
                        st["cases"] += 1
                        st["branches"] += m
                        st["both"] += int(k <= full_d)
                        st["early"] += append
        print(k, dict(st), flush=True)


def seed(ctx):
    """星号 BT 第零支的 Y 值。与普通正价的入口分开处理。"""
    from full.chain_mass import direct

    ns = ctx.ns
    d = ctx.d
    r = ctx.r
    a = ns[r]
    b = a - 1
    y = ctx.y()
    if ctx.append:
        return Context(ctx.ns, ctx.k, ctx.r - 1, False).y("*")
    if not b:
        if r:
            return y[:-1]
        prefix, s, _ = bell.y_data(ns)
        q = len(prefix) + len(s) - 1
        first = y[:-2]
        u = y[-2]
        if d == 1 or ctx.k[0] > 1:
            return first + (u - 2,)
        return first + (u - 1,) + first[q + 1 :] + (u - 2,)
    ext = ns[:r] + (b,) + ns[r:]
    h = direct((0, 0) + ext)
    u = [0] + [h[j] - h[j - 1] for j in range(3, len(h))]
    X = h[2:]
    extra = direct((0, 0) + ext[: r + 1], 2)
    C = extra[-1] - extra[-2]
    y = y[:-1] + X[r + 1 :]
    z = X[-1] + u[-1] + 1
    t = z + u[-1] + 2
    y += (z,) + (t, t + u[-1] - ns[-1]) * ctx.k[-1]
    for j in range(d + 1, r + 2, -1):
        q = X[j] + u[j] - ext[j - 1] + 1
        y += (X[j],) + (q, q + u[j - 1] - ext[j - 2]) * ctx.k[j - 3]
    w = y[-1] - 1
    v = w + C
    t = v + C - 3 * (b - 1)
    return y[:-1] + (w, v, t, t + u[r + 2] - a)


if __name__ == "__main__":
    import sys

    audit(*map(int, sys.argv[1:]))

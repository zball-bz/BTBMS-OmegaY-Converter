"""末主列的价格借入先前的内部段。见 loaned.md。"""

from __future__ import annotations

from full import weak_y as wy
from low.static_norm import rise, top

from . import deep_alias as deep
from . import frame
from . import open_price as op
from .activate import translate
from .alias_check import ensure
from .canonical_scope import fields
from .ordinary_check import Inspect, direct_le
from .special_check import Template, append


class Repeated(Inspect):
    def __init__(self, y, owner, times):
        self.supply = owner
        self.times = times
        self.used = False
        super().__init__(y)

    def column(self, x, skip=0):
        if x != self.supply - 1:
            return super().column(x, skip)
        self.used = True
        row = self.parents[x]
        r = len(row) - 1
        ensure(skip <= r, "指示的行已省去")
        h = self.price(x, r)
        ensure(h and h[-1] == ((self.N, ()),), "所借不是特殊末价")
        c = ()
        for j in range(skip, r):
            c = append(c, row[j], self.price(x, j))
        return append(c, row[r], h[:-1], self.times)


def lower(y, f, times, depth):
    T = Repeated(y, f, times)
    _, layers = deep.peel(y, depth, projection=T)
    ensure(T.used, "没有找到收价行")
    D = layers[-1]
    return ((),) * D.start + D.pre


def audit_rows(P, m, p, w, f, M, s):
    if s < 3:
        return
    k = len(P.parents[p])
    v = p + s * w
    stop = min(P.N, v + w + 1)
    carrier = f - 1 + s * w
    growing = set()
    for j in range(v + 1, stop):
        if v not in P.names[j]:
            continue
        ensure(
            P.names[j][k : k + s + 1] == tuple(p + u * w for u in range(s + 1)),
            "插行位置",
        )
        a = P.parents[j][k]
        ensure(P.parents[j][k : k + s + 1] == (a,) * (s + 1), "同父组被分开")

        def cost(u):
            h = P.price(j, u)
            return op.item(P._attach(((0, h),), P.N, m)[0][1], P.N)

        for u in range(s):
            ensure(cost(k + u) == M.coefficient, "早组没有一致的价")
        if j not in P.methods:
            continue
        later = []
        for u in range(k + s, len(P.parents[j])):
            if P.parents[j][u] != a:
                break
            later.append(cost(u))
        if later and max(later) > M.coefficient:
            continue
        ensure(
            len(P.parents[j]) == k + s + 1 and later == [M.coefficient],
            "附带成长的价格不在指定行",
        )
        growing.add(j)
    expected = {carrier}
    if v + w < P.N:
        expected.add(v + w)
        if M.second:
            expected.add(f + s * w)
    ensure(growing == expected, "有额外的多份价格")


def check(y, chain, *, native=True, n=5):
    """chain 是未累计最后那个外部供价主列的活动层表。"""
    y = tuple(y)
    A = Inspect(y)
    A.raw()
    p = A.mark[-1]
    t = len(y) - 1
    ensure(p >= 0, "不是高列")
    f = A.cover[t][p]
    w = t - p
    ensure(
        f in A.hidden and not A.rates[f][1] and A.rates[f][2] == A.N, "不是跨层末借价"
    )
    ensure(
        A.mark[f - 1] == -1 and A.names[f - 1][-1] == p and len(A.parents[p]) >= 1,
        "收价行位置",
    )
    ensure(len(A.parents[t]) == len(A.parents[p]) + 1, "有额外高行")
    second = f != t
    if second:
        ensure(A.parents[t][:2] == (f, p), "末列不是叶副列")
    _, all_layers = deep.peel(y, len(chain))
    ensure(tuple(r.owner for r in all_layers[1:]) == chain, "私段不沿末路")
    k = next(i for i, r in enumerate(all_layers) if p in r.positions)
    above = chain[:k]
    A = frame.scene(Inspect, y, above)
    a = A.vis[p]
    U = A.before
    z = len(U) - 1
    ensure(a < z and U[-1][-1][1], "承接本次变化的价格缺失")
    R = frame.rows(U, A.base)
    alpha = top(R[a])
    host = A.N
    h = A._attach(((0, A.rates[f][0]),), host, A.vis)[0][1]
    ensure(
        h and h[-1] == ((host, ()),) and all(q < a or q >= host for q in fields(h)),
        "有不固定的早名",
    )
    gamma = op.item(h, host)
    prev = op.item(h[:-1], host)
    ensure(bool(prev) == second, "末价不符")
    ensure(
        any(
            R[z][j]
            and U[j]
            and all(q == a for q, H in U[j])
            and R[j][a] >= rise(alpha, gamma)
            for j in range(a + 1, z)
        ),
        "没有足够高的回退祖先",
    )
    M = Template(
        U, frame.normal(A, native), a, True, second, tuple((0, v) for v in alpha), prev
    )
    v = wy.step(y, n, check=False)
    P = frame.scene(Inspect, v, above)
    V = P.before
    m = P.vis
    ensure(frame.valid(P), "支表不合格")
    ensure(V[: a + 1] == U[: a + 1] and m.get(p) == a, "前缀变化")

    def tile(i):
        return -1 if i <= p else (i - p - 1) // w

    for i, (H, full, end) in frame.records(P).items():
        ensure(tile(i) == tile(end - 1), "私段跨缝")
        ensure(all(q >= P.N or q <= P.mark[i] for q in fields(H)), "名称越出")
    last = None
    for s in range(n + 1):
        i = p + s * w
        ensure(i in m and P.mark[i] < 0, "未保留接缝")
        l = m[i]
        end = m[i + w] + 1 if s < n else len(V)
        X = lower(y, f, s + 1, k)
        ensure(X[:-1] == U[:-1] and X[-1] < U[-1], "较早的外列改变")
        ensure(
            direct_le(X, U) and (last is None or direct_le(last, X)), "收价位置不可比较"
        )
        last = X
        block = translate(X[a + 1 :], a, l - a)
        tail = M.tile(s, s == n, l - a)[len(block) :]
        offset = l + 1 + len(block)
        block += op.native(((),) * offset + tail)[offset:]
        ensure(V[l + 1 : end] == block, "块形不符")
        audit_rows(P, m, p, w, f, M, s)
    return M

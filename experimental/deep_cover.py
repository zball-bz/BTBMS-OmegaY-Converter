"""同高续接材料的实际真支覆盖，闭材料用本路径上的有序替身。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from full import weak_y as y
from full.embedding import bt_standard
from full.normal_y import normalize
from full.ordinal_y import components, log_omega
from low.native_bt import _key, _word, bt_step, reachable, show_bt

from . import deep_heads as ap
from . import multik as mk
from .multiall import Chart as old
from .multiall import Sheet as plate
from .packet_cover import (
    Q,
    covers,
    cut,
    lone,
    move,
    norm,
    pay,
    repair,
    replace_slot,
    seen,
    view,
    wire,
)


@dataclass
class Sheet(plate):
    extras: dict
    branches: dict

    def real(self):
        v = []
        for i, a in enumerate(self.Y):
            v.append(a)
            if i in self.branches:
                u = self.Y[i - 1]
                v.extend(z + u - 1 for z in self.branches[i][1:])
                v.extend(z + u - 1 for z in self.extras.get(i, ()))
        return tuple(v)

    def apply(self, n):
        from .v_jump import origin

        Y = self.Y
        x = len(Y) - 1
        M = self.branches.copy()
        e = self.extras.copy()
        typ = "ordinary"
        if e.get(x):
            if e[x][-1] != 1 or not n:
                e[x] = y.step(e[x], n, check=False)
                typ = "extra"
            else:
                e[x] = e[x][:-1]
                Y = Y + (Y[x - 1],)
                typ = "expose"
        elif x in M and len(M[x]) > 1:
            m = tuple(components(y.step(M[x], n, check=False)))
            assert m
            w = Y[-2:]
            Y = Y[:-2] + w * len(m)
            e.pop(x, None)
            for i, z in enumerate(m):
                M[x + 2 * i] = z
            typ = "inside"
        if typ in ("ordinary", "expose"):
            F = origin(Y, n)
            Y = y.step(Y, n, check=False)
            M = {j: M[k] for j, k in enumerate(F) if k in M}
            e = {j: e[k] for j, k in enumerate(F) if k in e}
        v = Sheet(self.d, self.m, Y, {}, {}, (), e, M)
        assert v.real() == y.step(self.real(), n, check=False), (
            self.Y,
            self.real(),
            typ,
            n,
            v.real(),
            y.step(self.real(), n, check=False),
        )
        return typ, v

    @classmethod
    def start(cls, d, W, U):
        b = ap.base_y(d)
        t = tuple(ap.thin_power(a) for a in W)
        Y = b[:-2] + b[-2:] * len(t)
        x = len(Y) - 1
        v = cls(
            d, tuple(W), Y, {}, {}, (), {x: U}, {6 + 2 * i: z for i, z in enumerate(t)}
        )
        assert v.real() == ap.raw(d, W, U)
        return v


def Exact(b, z, w, check=True):
    c = seen(b, z)
    for i in range(len(c)):
        u = norm(*pay(c[: i + 1], z[-1]))
        if u == w:
            return cut(b, z, c[: i + 1])
        if u > w:
            return wire(b, z, w, None, check)
    raise AssertionError((z, w, c))


@dataclass
class Chart(old):
    def __post_init__(self):
        super().__post_init__()
        self.hidden = set(self.X.values())
        self.num = {}
        self.R = {}
        for g, t in self.weak.items():
            self.num[g] = sum(i in self.hidden for i in self.children[g])
            self.R[g] = tuple(
                ((),) * self.levels[log_omega(self.state.branches[i + 1])]
                for i in self.children[g]
                if i in self.hidden
            )
            active = [i for i in self.children[g] if i not in self.hidden]
            if active:
                u = active[0]
                assert self.children[g] == self.children[g][: self.num[g]] + active
                self.real[g] = self.loc[u][len(self.loc[g]) - 1][1]
                self.A[g] = _key(seen(self.B, self.loc[g])[self.real[g]][1], self.id(g))
            else:
                self.A[g] = self.newletter(
                    self.state.extras.get(t, ()), self.src[self.G[g]], self.R[g]
                )

    def newletter(self, t, p, k):
        rank = self.levels[normalize(t)]
        a = self.id(p)
        return _key(ap.fee(self.d, a + 1, a, k, ((),) * rank), a + 1)

    def lift(self, V, W, B, M):
        return Chart(self.d, W, B, M, V, self.levels)

    def check(self):
        prev = {}
        for g, q in self.G.items():
            p = self.src[q]
            a = self.A[g]
            if q in prev:
                assert a <= prev[q]
            prev[q] = a
            if g in self.weak and g not in self.real:
                z = self.loc[g]
                x = self.id(g)
                c = seen(self.B, z)
                w = self.cost(g, Q(p, self.d + 1))
                test = next(i for i in range(len(c)) if norm(*pay(c[: i + 1], x)) >= w)
                assert all(
                    _key(h, x) >= a and r == c[0][0] for r, h in c[: test + 1]
                ), ("shape", self.Y, z, w, c)
            if g in self.real:
                c = seen(self.B, self.loc[g])
                x = self.id(g)
                j = self.real[g]
                P = norm(*pay(c[:j], x))
                V = self.accum(g, q)
                assert P <= V and norm(*P, a) == norm(*V, a), (
                    "recover",
                    self.Y,
                    g,
                    q,
                    P,
                    V,
                    a,
                )
                assert c[j][0] >= self.id(q)
                b = self.id(p)
                h = self.num.get(g, 0)
                lo = (
                    h
                    and _key(ap.fee(self.d, b + 1, b, self.R[g]), b + 1)
                    or lone(self.d)
                )
                hi = _key(ap.fee(self.d, b + 1, b, self.R.get(g, ()) + ((),)), b + 1)
                assert lo < a < hi, ("range", self.Y, g, p, lo, a, hi)
        last = None
        for j, c in enumerate(self.T):
            if j in self.X or j in self.hidden:
                assert self.loc[j] is None
                continue
            loc = self.loc[j]
            V = view(self.B, loc)
            x = self.id(j)
            assert x == len(V) - 1
            last = loc
            root = next(k for k in range(j, -1, -1) if not any(self.T[k]))
            assert covers(V, x, self.id(root), ((), (), ()))
            seen0 = {}
            for i, h in enumerate(c):
                if not h:
                    continue
                a = ((),) if j in self.U else self.cost(j, h)
                k = self.id(i)
                assert self.loc[i][:-1] == loc[: len(self.loc[i]) - 1]
                assert k < x and covers(V, x, k, a), (
                    "cover",
                    self.Y,
                    j,
                    i,
                    h,
                    a,
                    x,
                    k,
                    self.loc,
                    show_bt(self.B),
                )
                seen0[h] = a
            rates = [v for k, v in sorted(seen0.items())]
            assert j in self.U or all(a < b for a, b in zip(rates, rates[1:])), (
                "order",
                self.Y,
                j,
                seen0,
            )
        if last is not None:
            assert self.B == cut(self.B, last), ("ends", self.loc, self.Y)

    def awake(self, n, check):
        t = self.x
        u = self.X[t]
        g = self.U[u]
        p = self.src[self.G[g]]
        assert (
            t == u + 1 and u == g - 1 + 2 * self.num[g] and y.bad_root(self.T[t]) == p
        )
        loc = self.loc[g]
        req = self.cost(g, Q(p, self.d + 1))
        B = Exact(self.B, loc, req, check)

        assert _key(seen(B, loc)[-1][1], self.id(g)) == self.newletter((), p, self.R[g])
        assert norm(*pay(seen(B, loc)[:-1], self.id(g))) <= self.accum(g, self.G[g])
        if check:
            assert reachable(self.B, B)
        from .multih import opens

        S = [bt_step(B, i + 1) for i in range(2 * n + 1)]
        T, flow = opens(
            self.loc[p],
            loc,
            S,
            self.d + self.num[g] - 1 + sum(map(len, self.R[g])),
            n,
            check,
        )
        ml = self.loc[:u]
        for i, (root, marker, arm) in enumerate(flow):
            if i:
                ml.extend(move(m, self.loc[p], root) for m in self.loc[p:u])
            ml.append(arm)
        return T, ml

    def pop(self, n, check):
        """以 u 打开上一层，按两份一个单元选择主点与标点。"""
        u = self.x
        g = self.U[u]
        p = self.G[g]
        assert y.bad_root(self.T[u]) == p
        X = self.loc[g]
        q = self.id(p)
        x = self.id(g)
        assert g in self.real
        C = seen(self.B, X)
        j = self.real[g]
        assert j == len(C) - 1
        c = C[j]
        assert c[0] >= q
        extra = (
            ()
            if len(self.children[g]) == 1
            else seen(cut(self.B, next(m for m in reversed(self.loc[:-1]) if m)), X)[j][
                1
            ]
        )
        if g in self.weak and len(self.children[g]) == self.num[g] + 1:
            extra = ap.fee(self.d, x, self.id(self.src[p]), self.R[g])
        L = self.accum(g, p)
        A = _key(extra, x) if extra else lone(self.d)
        assert A < self.A[g]
        reps = 2 * n + 1
        need = norm(*L, *([A] * reps))
        if not n:
            if not extra:
                B = wire(self.B, X, need, None, check)
                return B, self.loc[:-1]
            pref = repair(C[:j], x, L, A, c[0])
            B = cut(self.B, X, pref + ((c[0], extra),))
            return B, replace_slot(self.loc[:-1], X, j, len(pref))
        if not extra:
            wire0 = wire(self.B, X, need, q, check)
            T = bt_step(wire0, reps)
            # x 为第一真正缝，目标组 q_i 在偶缝，g_i 在奇缝。
            qs = self.loc[p]
            base = self.loc[: g + 1]
            for i in range(1, n + 1):
                new = qs[:-1] + (q + 2 * i * (x - q),)
                base.extend(move(m, qs, new) for m in self.loc[p : g + 1])
            return cut(T, base[-1]), base
        prefix = repair(C[:j], x, L, A, c[0])
        W = norm(*pay(prefix, x), *([A] * reps))
        assert W == need
        T0 = cut(self.B, X, prefix + ((c[0], extra),) * reps + ((q, ()),))
        if check:
            assert reachable(self.B, T0)
        T = bt_step(T0, reps)
        ml = self.loc[: g + 1]
        qs = self.loc[p]

        def priv(i, x0):
            for m in self.loc[g + 1 : u]:
                if not m:
                    ml.append(m)
                    continue
                h = len(X) - 1
                assert m[h] == (x, j)
                ml.append(
                    m[:h]
                    + ((x0, len(prefix) + i),)
                    + tuple((l + x0 - x, y) for l, y in m[h + 1 : -1])
                    + (m[-1] + x0 - x,)
                )

        priv(0, x)
        for i in range(1, n + 1):
            new = qs[:-1] + (q + 2 * i * (x - q),)
            ml.extend(move(m, qs, new) for m in self.loc[p : g + 1])
            priv(i, x + 2 * i * (x - q))
        endpos = next(m for m in reversed(ml) if m)
        return cut(T, endpos), ml

    def extra(self, n, kind, v, check):
        g = self.U[self.X[self.x]]
        q = self.G[g]
        p = self.src[q]
        z = self.loc[g]
        x = self.id(g)
        r = self.id(q)
        copies = 2 * n + 1 if kind == "expose" else 1
        if kind == "inside":
            m = tuple(
                ((),) * self.levels[log_omega(v.branches[i])]
                for i in sorted(v.branches)
                if i >= self.x
            )
            fee = self.newletter((), p, self.R[g][:-1] + m)
        else:
            fee = self.newletter(v.extras[self.x], p, self.R[g])
        w = norm(*self.accum(g, q), *([fee] * copies))
        assert w < self.cost(g, Q(p, self.d + 1))
        b = wire(self.B, z, w, r if kind == "expose" else None, check)
        if kind == "extra":
            return b, self.loc
        if kind == "inside":
            return b, self.loc + [None] * (len(v.Y) - len(self.Y))
        t = bt_step(b, copies)
        M = list(self.loc)
        for i in range(1, n + 1):
            new = z[:-1] + (r + 2 * i * (x - r),)
            M.extend(move(m, self.loc[q], new) for m in self.loc[q:])
        stop = next(m for m in reversed(M) if m)
        return cut(t, stop), M

    def next(self, n, kind, v, check=True):
        if kind not in ("extra", "expose", "inside"):
            return super().next(n, kind, v, check)
        T, M = self.extra(n, kind, v, check)
        result = self.lift(v, v.Y, T, M).settle()
        if check:
            assert result.B < self.B and reachable(self.B, result.B)
        result.check()
        return result


def initial(base, v, step, n, num, check):
    d = base.d
    m = base.m

    def T(f):
        return ((),) * num[normalize(f)]

    X = ap.target(
        d, tuple(((),) * num[a] for a in m), T(next(iter(base.extras.values())))
    )
    if check:
        assert bt_standard(X)
    if step == "tail":
        B = X
    else:
        B1 = bt_step(X, n + 5)
        B = B1[:-1] + (B1[-1][:-1] + ((0, ()),),)
    if check:
        assert bt_standard(B)
    T0 = y.encode(v.Y, check=False)
    ghost = set()
    gs = {}
    for x, c in enumerate(T0):
        par = next((i for i in reversed(range(x)) if c[i]), -1)
        if par in gs:
            q = gs[par]
            if c[q] == mk.price(y.root(T0[par][q]), q, d, 1):
                ghost.add(x)
                ghost.add(x + 1)
                continue
        if (
            par >= 0
            and len(c[par]) == 2
            and c[par][0][1] < par
            and c[par][0][2] == d + 1
        ):
            gs[x] = par
    M = []
    width = 0
    for i in range(len(v.Y)):
        if i in ghost:
            M.append(None)
        else:
            M.append((width,))
            width += 1
    Z = bt_step(B, width - 1)
    first = Chart(d, v.Y, Z, M, v, num)
    first.check()
    return first


def run(d, W, U, n0, ns, check=True):
    assert U and U[-1] == 1 and n0 > 0
    base = Sheet.start(d, W, U)
    ev, v = base.apply(n0)
    assert ev == "expose"
    seq = [base, v]
    log = []
    for n in ns:
        if not v.Y or len(v.Y) > 38 or max(v.Y) > 2**35:
            break
        t, v = v.apply(n)
        seq.append(v)
        log.append((t, n))
    vals = (
        {normalize(t) for z in seq for t in z.extras.values()}
        | {log_omega(t) for z in seq for t in z.branches.values()}
        | {()}
    )
    num = {t: i for i, t in enumerate(sorted(vals))}
    cur = initial(base, seq[1], ev, n0, num, check)
    c = Counter()
    for i, ((kind, n), state) in enumerate(zip(log, seq[2:])):
        if len(tuple(_word(cur.B))) > 780:
            break
        if cur.x in cur.X and kind == "ordinary":
            c["awake"] += 1
        if cur.x in cur.U:
            c["user"] += 1
        try:
            cur = cur.next(n, kind, state, check)
        except:
            print("FAIL", d, W, U, n0, ns[: i + 1], kind, cur.Y)
            raise
        c[kind] += 1
    return c


from random import Random


def sample(d, N=120):
    rng = Random(d + 5123)
    atlas = [(), (1,), (1, 1), (1, 2), (1, 2, 1), (1, 2, 4), (1, 3)]
    c = Counter()
    for i in range(N):
        W = tuple(sorted(rng.choices(atlas, k=rng.randint(1, 3)), reverse=True))
        if W == ((),):
            W = ((1,),)
        U = rng.choice([(), (), (), (1,), (1, 2), (1, 2, 4)]) + (1,)
        ns = [rng.choice((0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 2)) for _ in range(36)]
        c.update(run(d, W, U, rng.randint(1, 2), ns, True))
        c["samples"] += 1
    return c


if __name__ == "__main__":
    import sys

    for d in range(3):
        print(d, sample(d, int(sys.argv[1]) if len(sys.argv) > 1 else 120))

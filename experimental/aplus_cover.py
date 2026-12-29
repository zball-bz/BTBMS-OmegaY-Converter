"""同高续接材料的实际真支覆盖，闭材料用本路径上的有序替身。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from full import weak_y as y
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _key, _word, bt_step, reachable, show_bt

from . import aplus as ap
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
    seen,
    single,
    view,
    wire,
)


@dataclass
class Sheet(plate):
    extras: dict

    def real(self):
        v = []
        for i, a in enumerate(self.Y):
            v.append(a)
            if i in self.material:
                H = y.encode(self.Y[: i + 1], check=False)[-1]
                q = y.bad_root(H)
                val = 2 * a - self.Y[q] - 2 * self.d
                v.extend(k + val - 1 for k in self.material[i])
            if i in self.extras:
                v.extend(k + self.Y[i - 1] - 1 for k in self.extras[i])
        return tuple(v)

    def apply(self, n):
        from .v_jump import origin

        Y = self.Y
        x = len(Y) - 1
        b = self.material.copy()
        e = self.extras.copy()
        typ = "ordinary"
        chosen = None
        if e.get(x):
            chosen = e
        elif b.get(x):
            chosen = b
        if chosen is not None:
            if chosen[x][-1] != 1 or not n:
                chosen[x] = y.step(chosen[x], n, check=False)
                typ = "extra" if chosen is e else "closed"
                v = Sheet(self.d, self.m, Y, b, self.tags, self.ds, e)
            else:
                chosen[x] = chosen[x][:-1]
                if chosen is e:
                    q = x - 3
                    Y = Y + (Y[x - 1],)
                    typ = "expose"
                else:
                    q = y.bad_root(y.encode(Y, check=False)[-1])
                    Y = Y + (2 * Y[x] - Y[q] - 2 * self.d,)
                    typ = "root"
                assert y.bad_root(y.encode(Y, check=False)[-1]) == q
        if typ not in ("extra", "closed"):
            f = origin(Y, n)
            v = Sheet(
                self.d,
                self.m,
                y.step(Y, n, check=False),
                {j: b[k] for j, k in enumerate(f) if k in b},
                {j: self.tags[k] for j, k in enumerate(f) if k in self.tags},
                self.ds,
                {j: e[k] for j, k in enumerate(f) if k in e},
            )
        assert y.step(self.real(), n, check=False) == v.real()
        return typ, v

    @classmethod
    def start(cls, d, extras, m=0, material=(), ds=None):
        c = len(extras) + m + 1
        t = plate.start(d, c, material, ds)
        u = cls(
            d,
            m,
            t.Y,
            t.material,
            t.tags,
            t.ds,
            {6 + 4 * i: z for i, z in enumerate(extras)},
        )
        assert u.real() == ap.raw(d, extras, m, material, ds)
        return u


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
        for g, t in self.weak.items():
            T = self.state.extras.get(t)
            if T:
                self.A[g] = self.newletter(T, self.src[self.G[g]])

    def newletter(self, t, p):
        k = self.levels[normalize(t)]
        a = self.id(p)
        return _key(ap.price(self.d, a + 1, a, ((),) * k), a + 1)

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
            if g in self.weak:
                z = self.loc[g]
                x = self.id(g)
                c = seen(self.B, z)
                w = self.cost(g, Q(p, self.d + 1))
                test = next(i for i in range(len(c)) if norm(*pay(c[: i + 1], x)) >= w)
                assert all(
                    h >= mk.K(x, x) * self.d + mk.K(x, self.id(p)) and r == c[0][0]
                    for r, h in c[: test + 1]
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
                assert lone(self.d) < a < single(self.d, self.id(p))
        last = None
        for j, c in enumerate(self.T):
            if j in self.X or j in self.U and self.U[j] in self.weak:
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
        assert t == u + 1 and u == g + 1 and y.bad_root(self.T[t]) == p
        loc = self.loc[g]
        req = self.cost(g, Q(p, self.d + 1))
        B = Exact(self.B, loc, req, check)

        assert _key(seen(B, loc)[-1][1], self.id(g)) == single(self.d, self.id(p))
        if check:
            assert reachable(self.B, B)
        from .multih import opens

        S = [bt_step(B, i + 1) for i in range(2 * n + 1)]
        T, flow = opens(self.loc[p], loc, S, self.d, n, check)
        ml = self.loc[: g + 1]
        for i, (root, marker, arm) in enumerate(flow):
            if i:
                ml.extend(move(m, self.loc[p], root) for m in self.loc[p : g + 1])
            ml.append(arm)
        return T, ml

    def extra(self, n, kind, v, check):
        g = self.x - 2
        q = self.G[g]
        p = self.src[q]
        z = self.loc[g]
        x = self.id(g)
        r = self.id(q)
        copies = 2 * n + 1 if kind == "expose" else 1
        fee = self.newletter(v.extras[self.x], p)
        w = norm(*self.accum(g, q), *([fee] * copies))
        assert w < self.cost(g, Q(p, self.d + 1))
        b = wire(self.B, z, w, r if kind == "expose" else None, check)
        if kind == "extra":
            return b, self.loc
        t = bt_step(b, copies)
        M = list(self.loc)
        for i in range(1, n + 1):
            new = z[:-1] + (r + 2 * i * (x - r),)
            M.extend(move(m, self.loc[q], new) for m in self.loc[q:])
        stop = next(m for m in reversed(M) if m)
        return cut(t, stop), M

    def next(self, n, kind, v, check=True):
        if kind not in ("extra", "expose"):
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
        d,
        [T(f) for f in base.extras.values()],
        m,
        [T(f) for f in base.material.values()],
        base.ds if step == "tail" else None,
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


def run(d, extras, m, material, ds, n0, ns, check):
    base = Sheet.start(d, extras, m, material, ds)
    ev, v = base.apply(n0)
    if ds is None:
        assert ev in ("expose", "root") or material and not material[-1]
    log = []
    seq = [base, v]
    for n in ns:
        if not v.Y or len(v.Y) > 36 or v.Y[-1] > 2**35:
            break
        t, v = v.apply(n)
        log.append((t, n))
        seq.append(v)
    num = {
        t: i
        for i, t in enumerate(
            sorted(
                {
                    normalize(t)
                    for u in seq
                    for t in list(u.material.values()) + list(u.extras.values())
                }
                | {()}
            )
        )
    }
    cur = initial(base, seq[1], ev if ds is None else "tail", n0, num, check)
    report = Counter()
    for j, ((kind, n), w) in enumerate(zip(log, seq[2:])):
        if len(tuple(_word(cur.B))) > 650:
            break
        if cur.x in cur.X:
            report["pay"] += 1
        if cur.x in cur.U:
            report["u"] += 1
        try:
            cur = cur.next(n, kind, w, check)
        except Exception:
            print("at", j, kind, n, cur.Y, show_bt(cur.B)[:450], flush=True)
            raise
        report[kind] += 1
    return report


def test(d, mode, N, seed=736):
    from random import Random

    r = Random(seed)
    rich = [(1,), (1, 1), (1, 2, 1), (1, 2, 5, 1), (1, 2, 1, 1)]
    small = [()] + rich
    c = Counter()
    for j in range(N):
        extras = tuple(
            sorted(r.choices(rich, k=r.randint(1, 3)), key=normalize, reverse=True)
        )
        if mode == 0:
            m = 0
            material = ()
            ds = None
        else:
            m = r.randrange(2)
            material = tuple(
                sorted(
                    r.choices(small, k=r.randrange(1 if mode == 1 else 0, 3)),
                    key=normalize,
                    reverse=True,
                )
            )
            ds = (
                None
                if mode == 1
                else tuple(
                    sorted(r.choices(range(d + 1), k=r.randrange(3)), reverse=True)
                )
            )
        n0 = r.randrange(1 if ds is None and (not material or material[-1]) else 0, 3)
        ns = [r.choice((0, 0, 0, 0, 0, 0, 1, 1, 1, 2)) for i in range(26)]
        try:
            c.update(run(d, extras, m, material, ds, n0, ns, True))
        except Exception:
            print("failed", j, d, extras, m, material, ds, n0, ns, flush=True)
            raise

    return c


if __name__ == "__main__":
    import sys

    n = int(sys.argv[1]) if len(sys.argv) > 1 else 160
    for d in range(2):
        for m in range(3):
            print(d, m, test(d, m, n))

"""多笔完整 K 附开口、闭段和纯次。以有限有序替身检查每条抽样路径。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from full import weak_y as y
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _key, _word, bt_step, reachable, show_bt

from . import multik as mk
from . import packet_cover as pc
from .cnf_upper import price as low
from .packet_cover import (
    Q,
    covers,
    cut,
    floor,
    lone,
    move,
    norm,
    pay,
    repair,
    replace_slot,
    seen,
    shifted,
    single,
    view,
    wire,
)
from .strong_anchors import I, K


@dataclass
class Sheet:
    d: int
    m: int
    Y: tuple
    material: dict
    tags: dict
    ds: tuple

    def real(self):
        v = []
        for i, a in enumerate(self.Y):
            v.append(a)
            if i in self.material:
                H = y.encode(self.Y[: i + 1], check=False)[-1]
                q = y.bad_root(H)
                val = 2 * a - self.Y[q] - 2 * self.d
                v.extend(k + val - 1 for k in self.material[i])
        return tuple(v)

    def apply(self, n):
        from .v_jump import origin

        Y = self.Y
        if not Y:
            raise ValueError
        x = len(Y) - 1
        b = self.material.copy()
        typ = "ordinary"
        if b.get(x):
            if b[x][-1] != 1 or not n:
                b[x] = y.step(b[x], n, check=False)
                typ = "closed"
                v = Sheet(self.d, self.m, Y, b, self.tags, self.ds)
            else:
                b[x] = b[x][:-1]
                q = y.bad_root(y.encode(Y, check=False)[-1])
                Y = Y + (2 * Y[x] - Y[q] - 2 * self.d,)
                assert y.bad_root(y.encode(Y, check=False)[-1]) == q
                typ = "root"
        if typ != "closed":
            f = origin(Y, n)
            v = Sheet(
                self.d,
                self.m,
                y.step(Y, n, check=False),
                {j: b[k] for j, k in enumerate(f) if k in b},
                {j: self.tags[k] for j, k in enumerate(f) if k in self.tags},
                self.ds,
            )
        assert y.step(self.real(), n, check=False) == v.real()
        return typ, v

    @classmethod
    def start(cls, d, m, material=(), ds=()):
        assert m >= 2
        g = 4 * (m - 1) + 3
        tags = {g + 2 * len(material) + i: k for i, k in enumerate(ds or ())}
        bags = {g + 2 * i + 1: t for i, t in enumerate(material)}
        a = mk.basic(d, m, ((),) * len(material), ds)
        u = cls(d, m, a, bags, tags, tuple(ds or ()))
        assert u.real() == mk.basic(d, m, material, ds)
        return u


def tier(d, rank):
    return _key(K(1, 1) * d + I(1) * (rank + 1), 1)


@dataclass
class Chart(pc.Chart):
    state: Sheet
    levels: dict

    def __post_init__(self):
        self.T = y.encode(self.Y, check=False)
        self.G = {}
        self.U = {}
        self.X = {}
        self.children = {}
        self.src = {}
        self.marks = {}
        self.x = len(self.Y) - 1
        assert len(self.Y) == len(self.loc)
        for j, row in enumerate(self.T):
            parent = next((i for i in range(j - 1, -1, -1) if row[i]), -1)
            if parent in self.U:
                g = self.U[parent]
                q = self.G[g]
                p = self.src[q]
                if row[p] > self.minimum(j):
                    self.X[j] = parent
            if parent in self.G:
                q = self.G[parent]
                p = self.src[q]
                if row[q] == mk.price(p, q, self.d, 1):
                    self.U[j] = parent
                    self.children[parent].append(j)
                    continue
            for p, h in enumerate(row):
                if h == Q(p, self.d + 1):
                    self.src[j] = p
                    other = [r for r in range(p + 1, j) if row[r] == h]
                    if other:
                        (q,) = other
                        assert q == parent
                        self.G[j] = q
                        self.children[j] = []
                        self.marks.setdefault(q, []).append(j)
        self.weak = {self.U[u]: t for t, u in self.X.items()}
        self.real = {}
        self.A = {}
        for g, q in self.G.items():
            p = self.src[q]
            if g in self.weak:
                self.A[g] = single(self.d, self.id(p))
            elif g in self.state.material:
                self.A[g] = self.label(self.state.material[g])
            elif not self.children[g]:
                self.A[g] = lone(self.d)
            else:
                u = self.children[g][0]
                addr = self.loc[u]
                if addr is None:
                    continue
                fixed = addr[len(self.loc[g]) - 1]
                assert fixed[0] == self.id(g)
                self.real[g] = fixed[-1]
                H = seen(self.B, self.loc[g])[fixed[-1]][1]
                self.A[g] = _key(H, self.id(g))
        self.cover = []
        for j, row in enumerate(self.T):
            line = []
            for g, q in self.G.items():
                p = self.src[q]
                val = mk.price(p, q, self.d, 0)
                if g < j and row[g] and row[q] >= val:
                    if j not in self.U or self.U[j] != g:
                        assert row[q] == val, (
                            "unexpected protected",
                            self.Y,
                            j,
                            g,
                            q,
                            row[q],
                        )
                        line.append((q, g))
            line.sort()
            self.cover.append(dict(line))

    def bare(self):
        return ((),)

    def ledger(self, j, p, q):
        out = tuple(
            (r, g) for r, g in self.cover[j].items() if r < q and self.src[r] == p
        )
        tally = int(not out)
        begin = out[-1][0] if out else p + 1
        for i in range(begin, q):
            if self.T[j][i] == mk.price(p, i, self.d, self.d):
                tally += 1
        return norm(single(self.d, self.id(p)), *(self.A[g] for r, g in out)), tally

    def accum(self, j, q):
        return self.ledger(j, self.src[q], q)[0]

    def low(self, h):
        return tuple(
            single(k // 2, self.id(i)) if k % 2 else floor(k // 2)
            for k, i in low(h, ((),) * (h[0][1] + 1), (self.d,))
        )

    def cost(self, j, h):
        self_x = j
        if not h:
            return ()
        if h == self.minimum(j):
            return ((),)
        p = h[0][1]
        if h[0][2] <= self.d:
            return (single(self.d, self.id(p)),) + self.low(h)
        if len(h) > 2:
            q = h[1][1]
            v, t = self.ledger(j, p, q)
            if q in self.cover[j]:
                assert h == mk.price(p, q, self.d, 0)
                return norm(*v, self.A[self.cover[j][q]])
            if q in self.state.tags:
                seq = self.state.ds
                mark = self.block(q, p, q)
                j = next(i for i, k in enumerate(seq) if i >= len(mark) or mark[i] != k)
                assert mark == self.block(self_x, p, q)
                hint = low(h[1:], ((),) * (q + 1), (seq[j],))
                return (
                    v
                    + tuple(floor(a) for a in seq[:j])
                    + tuple(
                        single(k // 2, self.id(i)) if k % 2 else floor(k // 2)
                        for k, i in hint
                    )
                )
            return v + (floor(self.d),) * t + self.low(h[1:])
        if j in self.G:
            q = self.G[j]
            return norm(*self.accum(j, q), self.A[j])
        u, t = self.ledger(j, p, j)
        if j in self.state.tags:
            return u + tuple(floor(a) for a in self.state.ds)
        if j in self.marks:
            return norm(*u, self.A[self.marks[j][0]])
        return u + (floor(self.d),) * (t + 1)

    def check(self):
        prev = {}
        for g, q in self.G.items():
            p = self.src[q]
            a = self.A[g]
            if q in prev:
                assert a <= prev[q]
            prev[q] = a
            if g in self.weak:
                x = self.id(g)
                C = seen(self.B, self.loc[g])
                r, H = C[0]
                assert r >= self.id(q) > self.id(p)
                assert _key(H, x) >= single(self.d, r)
                t = self.weak[g]
                assert self.children[g] == [g + 1] and t == g + 2
                assert y.bad_root(self.T[t]) == p
                assert self.cost(g, Q(p, self.d + 1)) == (a,) * len(
                    self.cost(g, Q(p, self.d + 1))
                )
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
            assert covers(V, x, self.id(root), ((), (), ())), (
                "low",
                self.Y,
                j,
                V[x],
                self.id(root),
                show_bt(self.B),
            )
            if j in self.U:
                g = self.U[j]
                p = self.src[self.G[g]]
                assert (
                    len(V[x]) >= 2
                    and V[x][0] == (self.id(g), ())
                    and V[x][1][0] < self.id(p)
                )
                for k in range(j + 1, len(self.Y)):
                    if not self.T[k][j]:
                        break
                    assert all(
                        not v or v == self.minimum(k) for v in self.T[k][p : j + 1]
                    )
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
        """以两个头打开 t，最后一层保留一枚真实 u。"""
        t = self.x
        u = self.X[t]
        g = self.U[u]
        p = self.src[self.G[g]]
        assert t == u + 1 and u == g + 1 and y.bad_root(self.T[t]) == p
        loc = self.loc[g]
        x = self.id(g)
        q = self.id(p)
        V = view(self.B, loc)
        r = V[x][0][0]
        cnt = len(self.cost(g, Q(p, self.d + 1)))
        B = cut(self.B, loc, ((r, K(x, x) * self.d + K(x, q)),) * cnt)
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

    def ordinary(self, n, check):
        """普通 Y 付款，含空材料标点及跨层情形。"""
        x = self.x
        a = y.bad_root(self.T[x])
        v = y.step(self.Y, n, check=False)
        if not n or a < 0:
            M = self.loc[:-1]
            if not any(M):
                return (), M
            return cut(self.B, next(m for m in reversed(M) if m)), M
        cur = self.loc[x]
        r = self.id(a)
        tmp = self.lift(self.state, v[: x + 1], self.B, self.loc)
        fee = max((tmp.cost(x, h) for h in tmp.T[x][a:]), default=())
        if x in self.G:
            fee += ((floor(self.d),) if self.d else self.bare()) * (n - 1)
        cap = self.cost(x, self.T[x][a])
        assert fee < cap, ("under", self.Y, n, a, fee, cap)
        P = wire(self.B, cur, fee, r, check)
        # 在实际取多份以前，先把沿途活动宿主的旧字补回。
        prepared = self.lift(self.state, self.Y, P, self.loc).settle()
        if check and prepared.B != P:
            assert reachable(self.B, prepared.B)
        T = bt_step(prepared.B, n)
        cur = prepared.loc[x]
        M = prepared.loc[:-1] + shifted(prepared.loc, a, x, n, cur)
        stop = next(m for m in reversed(M) if m)
        return cut(T, stop), M

    def settle(self):
        # 这些附高只会在正在发生的末路上变化。
        cur = self
        for g in sorted(self.real, reverse=True):
            slot = cur.real[g]
            Q = cur.loc[g]
            a = cur.A[g]
            x = Q[-1]
            C = seen(cur.B, Q)
            p = cur.G[g]
            r, H = C[slot]
            U = cur.accum(g, p)
            V = repair(C[:slot], x, U, a, r)
            if V == C[:slot]:
                continue
            assert slot == len(C) - 1
            old = next(m for m in reversed(cur.loc) if m)
            assert old[: len(Q)] == Q[:-1] + ((x, slot),), (g, cur.Y, old, Q, slot)
            M = replace_slot(cur.loc, Q, slot, len(V))
            B = cut(cur.B, Q, V + ((r, H),))
            cur = self.lift(self.state, self.Y, B, M)
        return cur

    def block(self, x, p, b):
        out = []
        H = Q(p, self.d + 1)
        for j in sorted(self.state.tags):
            if p < j < b and j < x and self.T[x][j] >= y.extend(H, j, 0):
                t = self.T[x][j]
                assert (
                    len(t) == 3
                    and t[0] == H[0]
                    and t[1][1] == j
                    and t[1][2] <= self.state.tags[j]
                )
                k = t[1][2]
                while out and out[-1] < k:
                    out.pop()
                out.append(k)
        return tuple(out)

    def label(self, t):
        return tier(self.d, self.levels[normalize(t)])

    def lift(self, V, W, B, M):
        return Chart(self.d, W, B, M, V, self.levels)

    def closed(self, kind, n, v, check):
        g = self.x
        q = self.G[g]
        S = self.loc[g]
        x = self.id(g)
        r = self.id(q)
        reps = 2 * n + 1 if kind == "root" else 1
        fee = norm(*self.accum(g, q), *(self.label(v.material[g]),) * reps)
        assert fee < self.cost(g, self.T[g][q])
        C = wire(self.B, S, fee, r if kind == "root" else None, check)
        if kind == "closed":
            return C, self.loc
        T = bt_step(C, reps)
        M = list(self.loc)
        for i in range(1, n + 1):
            new = S[:-1] + (r + 2 * i * (x - r),)
            M.extend(move(m, self.loc[q], new) for m in self.loc[q:])
        return cut(T, M[-1]), M

    def step(self, n, check=True):
        kind, v = self.state.apply(n)
        return self.next(n, kind, v, check)

    def next(self, n, kind, v, check=True):
        j = self.x
        if kind != "ordinary":
            B, M = self.closed(kind, n, v, check)
        elif j in self.X:
            B, M = self.awake(n, check)
        elif j in self.U:
            B, M = self.pop(n, check)
        else:
            B, M = self.ordinary(n, check)
        fresh = self.lift(v, v.Y, B, M).settle()
        assert fresh.B < self.B
        if check:
            assert reachable(self.B, fresh.B)
        fresh.check()
        return fresh


def initial(base, v, step, n, num, check):
    d = base.d
    m = base.m

    def J(t):
        return K(1, 1) * d + I(1) * (num[normalize(t)] + 1)

    rates = tuple((0, J(t)) for t in base.material.values())
    fixed = mk.target(d, m)[1]
    if step == "tail":
        B = ((), fixed + rates + tuple((0, K(1, 1) * k) for k in base.ds + (0,)))
    else:
        B = ((), fixed + rates)
        assert step == "root" or not tuple(base.material.values())[-1]
        if check:
            assert bt_standard(B)
        B1 = bt_step(B, n + 2 if step == "root" else n + 4)
        B = B1[:-1] + (B1[-1][:-1] + ((0, ()),),)
    if check:
        assert bt_standard(B)
    T = y.encode(v.Y, check=False)
    ghost = set()
    gs = {}
    for x, c in enumerate(T):
        par = next((i for i in reversed(range(x)) if c[i]), -1)
        if par in gs:
            q = gs[par]
            if c[q] == mk.price(y.root(T[par][q]), q, d, 1):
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


def run(d, m, material, ds, n0, ns, check):
    base = Sheet.start(d, m, material, ds)
    ev, v = base.apply(n0)
    if ds is None:
        assert ev == "root" or not material[-1]
    log = []
    seq = [base, v]
    for n in ns:
        if not v.Y or len(v.Y) > 32 or v.Y[-1] > 2**25:
            break
        t, v = v.apply(n)
        log.append((t, n))
        seq.append(v)
    num = {
        t: i
        for i, t in enumerate(
            sorted({normalize(t) for u in seq for t in u.material.values()} | {()})
        )
    }
    cur = initial(base, seq[1], ev if ds is None else "tail", n0, num, check)
    report = Counter()
    for (kind, n), w in zip(log, seq[2:]):
        if len(tuple(_word(cur.B))) > 420:
            break
        if cur.x in cur.X:
            report["pay"] += 1
        if cur.x in cur.U:
            report["u"] += 1
        cur = cur.next(n, kind, w, check)
        report[kind] += 1
    return report


def test(d, kind, N, seed=636):
    from random import Random

    rng = Random(seed)
    c = Counter()
    for r in range(N):
        m = rng.randint(2, 4)
        seq = (
            None
            if kind == 0
            else tuple(
                sorted(rng.choices(range(d + 1), k=rng.randrange(4)), reverse=True)
            )
        )
        atlas = [(), (1,), (1, 1), (1, 2, 1), (1, 2, 5, 1)]
        t = tuple(
            sorted(
                rng.choices(atlas, k=rng.randint(1 if kind == 0 else 0, 3)),
                key=normalize,
                reverse=True,
            )
        )
        n0 = rng.randrange(1 if kind == 0 and t[-1] else 0, 3)
        ns = [rng.choice((0, 0, 0, 0, 0, 1, 1, 2)) for _ in range(24)]
        try:
            c.update(run(d, m, t, seq, n0, ns, True))
        except Exception:
            print("fail", d, m, t, seq, n0, ns, flush=True)
            raise

    return c


if __name__ == "__main__":
    import sys

    total = int(sys.argv[1]) if len(sys.argv) > 1 else 80
    for d in range(3):
        for mode in (0, 1):
            print(d, mode, test(d, mode, total))

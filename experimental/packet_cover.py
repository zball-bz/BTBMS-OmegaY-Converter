"""一裸上界研究。各正式支的嵌套位置和真实 BT 下降。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from random import Random

from full import weak_y as y
from low.native_bt import _key, _word, bt_step, reachable, show_bt

from . import packet_head as head
from .cnf_upper import price as low
from .single_bare import candidate
from .strong_anchors import I, K


def Q(p, k=0):
    return y.extend((), p, k)


def single(d, p):
    return _key(K(p + 1, p + 1) * d + K(p + 1, p), p + 1)


def floor(d):
    return _key(K(1, 1) * d, 1)


def lone(d):
    return _key(K(1, 1) * d + I(1), 1)


def actual(h, x):
    return tuple(tuple((p + x * t, actual(k, x)) for (t, p), k in c) for c in h)


def pay(c, x):
    return tuple(_key(h, x) for p, h in c)


def norm(*c):
    out = []
    for h in c:
        while out and out[-1] < h:
            out.pop()
        out.append(h)
    return tuple(out)


def cut(b, loc, replace=None):
    def read(sec, off, h):
        if len(h) == 1:
            j = h[0] - off
            assert 0 <= j < len(sec)
            if replace is None:
                return sec[: j + 1]
            return sec[:j] + (replace,)
        x, i = h[0]
        j = x - off
        p, H = sec[j][i]
        return sec[:j] + (sec[j][:i] + ((p, read(H, x + 1, h[1:])),),)

    return read(b, 0, loc)


def view(b, loc):
    pref = ()
    sec = b
    for x, j in loc[:-1]:
        i = x - len(pref)
        pref += sec[: i + 1]
        sec = sec[i][j][1]
    return pref + sec[: loc[-1] + 1 - len(pref)]


def seen(b, loc):
    return view(b, loc)[-1]


def move(m, first, last):
    if m is None:
        return None
    n = len(first) - 1
    assert m[:n] == first[:n], (m, first, last)
    if len(m) == n + 1:
        return last[:-1] + (m[-1] + last[-1] - first[-1],)
    return (
        last[:-1]
        + tuple((k + last[-1] - first[-1], i) for k, i in m[n:-1])
        + (m[-1] + last[-1] - first[-1],)
    )


def shifted(B, a, x, n, interval):
    ans = []
    sl = B[a:x]
    goal = interval
    for _ in range(n):
        ans.extend(move(m, B[a], goal) for m in sl)
        goal = move(interval, B[a], goal)
    return ans


def via(view, v, w):
    for j, (p, h) in enumerate(view[v]):
        if norm(*pay(view[v][: j + 1], v)) >= w:
            return p
    return -1


def covers(S, x, p, w):
    if not w:
        return True
    while x > p:
        x = via(S, x, w)
    return x == p


def repair(c, x, U, A, p):
    """保留 c，找出在 A 上方必补的旧字。"""
    P = norm(*pay(c, x))
    if norm(*P, A) == norm(*U, A):
        return c
    idx = 0
    while idx < len(P) and P[idx] == U[idx]:
        idx += 1
    assert P < U
    D = tuple((p, actual(a, x)) for a in U[idx:] if a >= A)
    z = c + D
    R = norm(*pay(z, x))
    assert R <= U and norm(*R, A) == norm(*U, A)
    return z


def replace_slot(M, X, j, k):
    if j == k:
        return list(M)
    top = X[:-1] + ((X[-1], j),)
    new = X[:-1] + ((X[-1], k),)
    return [new + m[len(top) :] if m and m[: len(top)] == top else m for m in M]


def larger(view, x, w):
    for i in range(len(view[x])):
        if norm(*pay(view[x][: i + 1], x)) > w:
            return i, norm(*pay(view[x][:i], x))
    raise AssertionError((view[x], w))


def wire(b, z, target, r=None, check=True):
    """按首差将指定末列降到 target，按需以裸 r 终止。"""
    V = view(b, z)
    x = z[-1]
    i, prev = larger(V, x, target)
    c = V[x][:i]
    if prev != target:
        j = 0
        while j < len(prev) and j < len(target) and prev[j] == target[j]:
            j += 1
        owner = V[x][i][0]
        c += tuple((owner, actual(h, x)) for h in target[j:])
    if r is not None:
        c += ((r, ()),)
    assert norm(*pay(c[:-1] if r is not None else c, x)) == target
    H = cut(b, z, c)
    if check:
        assert H <= b and reachable(b, H), ("wire", show_bt(b), show_bt(H))
    return H


@dataclass
class Chart:
    d: int
    Y: tuple
    B: tuple
    loc: list

    def id(self, i):
        return self.loc[i][-1]

    def degree(self, i):
        return self.d

    def is_marker(self, j, p):
        return self.T[j][p] == Q(p, self.degree(j)+1)

    def moved(self, n):
        return self.d

    def __post_init__(self):
        self.T = y.encode(self.Y, check=False)
        self.G = {}
        self.U = {}
        self.X = {}
        self.children = {}
        self.x = len(self.Y) - 1
        assert len(self.Y) == len(self.loc)
        for j, row in enumerate(self.T):
            parent = next((i for i in range(j - 1, -1, -1) if row[i]), -1)
            if parent >= 0 and self.is_marker(j,parent):
                self.G[j] = parent
                self.children[j] = []
            elif parent in self.G and row[self.G[parent]] == Q(self.G[parent], 1):
                self.U[j] = parent
                self.children[parent].append(j)
            elif parent in self.U:
                g = self.U[parent]
                p = self.G[g]
                if row[p] > self.minimum(j):
                    self.X[j] = parent
        self.weak = {self.U[u]: t for t, u in self.X.items()}
        self.real = {}
        self.A = {}
        for g, q in self.G.items():
            if g in self.weak:
                self.A[g] = single(self.degree(g), self.id(q))
            elif not self.children[g]:
                self.A[g] = lone(self.degree(g))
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
                if g < j and row[g] and row[q] >= Q(q):
                    if j not in self.U or self.U[j] != g:
                        assert row[q] == Q(q), (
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

    def minimum(self, j):
        r = (
            self.Y.index(1)
            if j == 0
            else max(i for i in range(j + 1) if self.Y[i] == 1)
        )
        return Q(r)

    def bare(self):
        return ((), ())

    def accum(self, j, p=None):
        if p is None:
            p = j
        return norm(*(self.A[g] for t, g in self.cover[j].items() if t < p))

    def cost(self, j, h):
        if not h:
            return ()
        if h == self.minimum(j):
            return ((),)
        p = h[0][1]
        if j in self.G and self.G[j] == p:
            return norm(*self.accum(j, p), self.A[j])
        if j in self.U and self.G[self.U[j]] == p:
            return None
        act = self.accum(j, p)
        if p in self.cover[j]:
            assert h == Q(p)
            return norm(*act, self.A[self.cover[j][p]])
        d=self.degree(p)
        begin = max((i + 1 for i in self.cover[j] if i < p), default=0)
        t = sum(
            hh == Q(i, d) and hh != self.minimum(j)
            for i, hh in enumerate(self.T[j][:p])
            if i >= begin and self.degree(i)==d
        )
        L = (floor(d),) if d else self.bare()
        if d:
            W = tuple(
                single(k // 2, self.id(i)) if k % 2 else floor(k // 2)
                for k, i in low(h, ((),) * (p + 1), (d,))
            )
        else:
            W = L
        return norm(*act, *(t * L), *W)

    def closed_bag(self,g):
        """root_material_cover 用单个无出边的用户指示完整的闭材料。"""
        if g not in self.real:return False
        x=self.id(g)
        col=seen(self.B,self.loc[g])
        h=col[self.real[g]][1]
        return h[self.degree(g)]==((x,()),)

    def cutoff(self,j):
        return 0

    def ordered(self,j,a,b):
        return a < b

    def check(self):
        """验证组的形状、物理栈、所有费用和同母顺序。"""
        last = None
        for g, p in self.G.items():
            assert all(
                row[g] <= self.minimum(j) for j, row in enumerate(self.T) if j > g
            )
            if g in self.weak:
                t = self.weak[g]
                assert t == g + 2 and self.children[g] == [g + 1]
                assert self.T[t][p] > self.minimum(t)
                assert y.bad_root(self.T[t]) == p
                assert not any(row[t] for row in self.T[t + 1 :])
        for u, g in self.U.items():
            p = self.G[g]
            assert self.T[u][p] == Q(p, 1)
            assert self.T[u][g] == self.minimum(u)
            assert sum(int(bool(h)) for h in self.T[u][p:]) == 2
            for z in range(u + 1, len(self.T)):
                if not self.T[z][u]:
                    break
                if z not in self.X:
                    assert max(self.T[z][p : u + 1]) <= self.minimum(z)
            if g not in self.weak:
                if self.closed_bag(g):
                    assert self.children[g]==[g+1] and not any(row[u]for row in self.T[u+1:])
                    continue
                C = seen(self.B, self.loc[u])
                assert C[0] == (self.id(g), ()) and len(C) > 1 and C[1][0] < self.id(p)
        self.previous = {}
        for g, p in self.G.items():
            a = self.A[g]
            assert lone(self.degree(g)) <= a <= single(self.degree(g), self.id(p))
            if p in self.previous:
                assert a <= self.previous[p], (
                    "siblings",
                    self.Y,
                    g,
                    p,
                    a,
                    self.previous[p],
                )
            self.previous[p] = a
            if g in self.real:
                c = seen(self.B, self.loc[g])
                x = self.id(g)
                j = self.real[g]
                P = norm(*pay(c[:j], x))
                U = self.accum(g, p)
                assert P <= U and norm(*P, a) == norm(*U, a), (
                    "recover",
                    self.Y,
                    g,
                    p,
                    P,
                    U,
                    a,
                )
                assert c[j][0] >= self.id(p)
                assert len(c[j][1]) > self.degree(g)
                if self.closed_bag(g):
                    assert len(c[j][1]) > self.degree(g)+1
                    assert self.loc[g+1] == self.loc[g][:-1]+((x,j),x+len(c[j][1]))
                else:
                    assert len(c[j][1][self.degree(g)]) >= 2
                    assert c[j][1][self.degree(g)][1][0] < self.id(p)
                assert a < single(self.degree(g), self.id(p))
                assert self.loc[g][:-1] == self.loc[p][:-1]
            if g in self.weak:
                c = seen(self.B, self.loc[g])
                x = self.id(g)
                assert _key(c[0][1], x) >= a, ("weak", self.Y, g, p, c, a)
        for j, c in enumerate(self.T):
            if j in self.X or j in self.U and self.U[j] in self.weak:
                assert self.loc[j] is None
                continue
            loc = self.loc[j]
            V = view(self.B, loc)
            x = self.id(j)
            assert x == len(V) - 1
            last = loc
            seen0 = {}
            start=self.cutoff(j)
            for i, h in enumerate(c):
                if not h or i<start:
                    continue
                a = ((),) if j in self.U else self.cost(j, h)
                if a is None:
                    continue
                k = self.id(i)
                pre = self.loc[i][:-1]
                assert loc[: len(pre)] == pre and seen(self.B, self.loc[i]) == V[k]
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
            assert j in self.U or all(self.ordered(j,a,b) for a, b in zip(rates, rates[1:])), (
                "order",
                self.Y,
                j,
                seen0,
            )
        if last is not None:
            assert self.B == cut(self.B, last), ("ends", self.loc, self.Y)

    @classmethod
    def start(cls, d, n):
        """从 W[n] 及同宽所需的 B[2n+3] 开始。"""
        if type(d) is not int or d < 0 or type(n) is not int or n < 0:
            raise ValueError("次数和份数须为非负整数")
        Y = y.step(candidate(d), n, check=False)
        B = []
        loc = []
        for j in range(len(Y)):
            if j >= 2 and j % 4 < 2:
                loc.append(None)
            else:
                t = len(B)
                loc.append((t,))
                B.append(() if t == 0 else ((t - 1, K(t, t) * d + K(t, t - 1)),))
        return cls(d, Y, tuple(B), loc)

    def awake(self, n, check):
        """以两个头打开 t，最后一层保留一枚真实 u。"""
        t = self.x
        u = self.X[t]
        g = self.U[u]
        p = self.G[g]
        assert t == u + 1 and u == g + 1 and y.bad_root(self.T[t]) == p
        loc = self.loc[g]
        x = self.id(g)
        q = self.id(p)
        V = view(self.B, loc)
        r = V[x][0][0]
        B = cut(self.B, loc, ((r, K(x, x) * self.degree(g) + K(x, q)),))
        if check:
            assert reachable(self.B, B)
        S = bt_step(B, 2 * n + 1)
        offset = loc[-2][0] + 1 if len(loc) > 1 else 0

        def hook(h):
            if not offset:
                return h
            owner = loc[-2][0]
            j = loc[-2][1]
            old = V[owner]
            new = old[:j] + ((old[j][0], h),)
            return cut(S, loc[:-2] + (owner,), new)

        phase = view(S, loc)[offset:]
        assert hook(phase) == S
        T, flow = head.open_step(
            q, (V[:offset], phase, hook), self.degree(g), n, Counter(), check
        )
        ml = self.loc[: g + 1]
        frame = loc[:-1]
        for i, (root, marker, arm) in enumerate(flow):
            if i:
                ml.extend(
                    move(m, self.loc[p], frame + (root,)) for m in self.loc[p : g + 1]
                )
            frame = frame + ((marker, 0),)
            ml.append(frame + (arm,))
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
        L = self.accum(g, p)
        A = _key(extra, x) if extra else lone(self.degree(g))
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
        tmp = type(self)(self.moved(1), v[: x + 1], self.B, self.loc)
        fee = max((tmp.cost(x, h) for h in tmp.T[x][a:]), default=())
        if x in self.G:
            fee += ((floor(self.degree(x)),) if self.degree(x) else self.bare()) * (n - 1)
        cap = self.cost(x, self.T[x][a])
        assert fee < cap, ("under", self.Y, n, a, fee, cap)
        P = wire(self.B, cur, fee, r, check)
        # 在实际取多份以前，先把沿途活动宿主的旧字补回。
        prepared = type(self)(self.d, self.Y, P, self.loc).settle()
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
            cur = type(self)(self.d, self.Y, B, M)
        return cur

    def step(self, n, check=True):
        """取一次原生 Y 支，返回一张严格更低的真 BT 覆盖。"""
        if not self.Y:
            return self
        x = self.x
        if x in self.X:
            B, M = self.awake(n, check)
        elif x in self.U:
            B, M = self.pop(n, check)
        else:
            B, M = self.ordinary(n, check)
        new = type(self)(self.moved(n), y.step(self.Y, n, check=False), B, M).settle()
        B = new.B
        if check:
            assert B < self.B and reachable(self.B, B), (
                "reach",
                show_bt(self.B),
                show_bt(B),
            )
        new.check()
        return new


def exercise(d, total=1500, seed=728, limit=122):
    rng = Random(seed)
    score = Counter()
    for _ in range(total):
        state = Chart.start(d, rng.randrange(4))
        state.check()
        for _ in range(22):
            if not state.Y:
                break
            size = len(tuple(_word(state.B)))
            n = rng.choice((0, 0, 0, 0, 1, 1, 1, 2))
            if size > limit or len(state.Y) > 53:
                if size > limit * 2 or len(state.Y) > 106:
                    break
                n = 0
            score["positive"] += int(bool(n))
            score["multiple"] += int(
                state.x in state.U and len(state.children[state.U[state.x]]) > 1
            )
            score["open"] += int(state.x in state.X)
            state = state.step(n)
            score["depth"] = max(
                score["depth"], len(state.loc[-1] or ()) if state.loc else 0
            )
            score["steps"] += 1
    return dict(score)


def repair_example(n=0):
    """升到同一主点的两个标点，打开第二枚后再降第一枚的材料。"""
    state = Chart.start(1, 0)
    path = [1, 0, 1, 1, 1, 1, 0, 1, 1, 0, 0, 1, 0, 0, 3, 1]
    for k in path:
        state = state.step(k)

    def keep(state, length):
        while len(state.Y) > length:
            state = state.step(0)
        return state

    state = keep(state, 8)
    while state.Y[-1] > 11:
        state = keep(state.step(1), 8)
    state = keep(state.step(1).step(1), 15)
    assert state.Y == (1, 2, 4, 10, 15, 15, 15, 10, 15, 15, 14, 24, 33, 33, 33)
    assert state.real[11] == 0
    new = state.step(n)
    assert new.real[11] == 1
    return state, new


if __name__ == "__main__":
    import sys

    total = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    for d in range(3):
        print(d, exercise(d, total))
    for n in (0, 1, 2):
        a, b = repair_example(n)
        print("repair", n, len(tuple(_word(a.B))), len(tuple(_word(b.B))))

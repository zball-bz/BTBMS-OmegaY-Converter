"""带有末次支付位置的直接树覆盖。母点、私段和通常步沿用 direct_cover。"""

from __future__ import annotations

from dataclasses import dataclass

from experimental import charged_tip_lane as ticket_lane
from experimental.direct_words import (
    Lane,
    child,
    cn,
    dm,
    emit,
    fissure,
    output,
    valid,
    width,
)
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, reachable


@dataclass(frozen=True)
class Unit:
    y: int
    b: int
    v: tuple
    rows: tuple
    stem: bool = False
    ticket: int = 0

    def shifted(self, y, b):
        return Unit(self.y + y, self.b + b, self.v, self.rows, self.stem, self.ticket)

    @property
    def bend(self):
        return self.b + 1 + width(self.rows)

    @property
    def base(self):
        return self.v[:-1] if self.v and (self.stem or not self.v[-1]) else self.v

    def price(self, h):
        assert self.v
        return Lane(self.v[:-1], self.v[-1]).price(h)


@dataclass(frozen=True)
class State:
    y: tuple
    b: tuple
    units: tuple
    conf: tuple
    cert: bool = False

    def alias(self):
        U = self.units
        return max((i for i in range(1, len(U)) if U[i].b == U[i - 1].b), default=0)

    def floor(self, a):
        return cn.word(self.units[a - 1].v) if a else ()

    @property
    def cols(self):
        if not hasattr(self, "_cols"):
            object.__setattr__(self, "_cols", wy.encode(self.y, check=False))
        return self._cols

    def price(self, h, a, receiver=None):
        if not h:
            return ()
        if h[0][1] < self.units[a].y:
            return self.floor(a)
        by = {u.y: u for u in self.units}
        val = by[h[0][1]].price(h)
        W, m = self.conf
        z = ticket_lane.fee(self.cols, W, m, receiver, h, lambda i: by[i].ticket)
        if z is not None:
            val = z
        return tuple((k, by[x].b if k % 2 else x) for k, x in val)

    def check(self):
        y, b, U = self.y, self.b, self.units
        assert bool(y) == bool(b) == bool(U)
        if not y:
            return self
        assert len(b) == U[-1].bend
        cols = self.cols
        by = {u.y: u for u in U}
        ticket_lane.verify(
            cols, tuple(by), *self.conf, lambda i: by[i].ticket, lambda i: by[i].v
        )
        if self.cert:
            assert bt_standard(b)
        pts = tuple(dm._column(c, i, 0) for i, c in enumerate(b))
        idx = {}
        predicted = []
        a = 0
        for j, u in enumerate(U):
            x, z, V, S = u.y, u.b, u.v, u.rows
            assert x == len(predicted)
            assert valid(S, u.base)
            assert all((v > V or v == V and (t or not v[-1])) for v, t in S)
            c = cols[x]
            values = {}
            same = j and z == U[j - 1].b
            if same:
                k = U[j - 1]
                assert S[: len(k.rows)] == k.rows and V > k.v
                assert c[k.y] == wy.extend((), k.y, k.v[-1])
                a = j
            elif j:
                assert z >= U[j - 1].bend
                if a:
                    assert c[U[a].y] >= wy.extend((), U[a].y, 0)
            for i, h in enumerate(c):
                if not h:
                    continue
                root, d = h[0][1:]
                if i == root:
                    m = idx[i].v
                    assert m and m[-1] >= d
                    assert m < V or m == V and d < m[-1], (m, V, i, x, d, self)
                if same or i < U[a].y:
                    continue
                fee = self.price(h, a, x)
                values[h] = fee
                p = z
                while p > idx[i].b:
                    p = next((j for v, j in pts[p] if fee <= v), -1)
                assert p == idx[i].b, (i, x, z, h, fee, p, self)
            seq = [values[h] for h in sorted(values)]
            assert all(u < v or u == v == self.floor(a) for u, v in zip(seq, seq[1:]))
            assert all(v <= cn.word(V[:-1] if V and not V[-1] else V) for v in seq)
            predicted.append(c)
            emit(predicted, x, u.base, S)
            sub = list(b[: z + 1])
            output(sub, z, S)
            assert tuple(sub) == b[: u.bend]
            idx[x] = u
        assert self.alias() < len(U) - 1 or len(U) == 1
        assert tuple(predicted) == cols
        return self

    def reveal(self):
        v = self
        while v.units[-1].rows and v.units[-1].rows[-1][1]:
            p = v.units[-1]
            W, F = p.rows[-1]
            S = p.rows[:-1]
            k = fissure(p.base, W)
            path = list(v.units[:-1])
            x = p.y
            cols = list(wy.encode(v.y[: x + 1], check=False))
            for i in range(k, len(W)):
                V = W[: i + 1]
                A = tuple(r for r in S if r[0][: i + 1] > V) if i < len(W) - 1 else S
                path.append(Unit(x, p.b, V, A, True))
                emit(cols, x, V[:-1], A)
                x = child(cols, x, W[i])
            path.append(Unit(x, p.b + 1 + width(S), W + (0,), F))
            v = State(v.y, v.b, tuple(path), v.conf, v.cert).check()
        return v

    def opening(self, n):
        q = self.units[-1]
        y = wy.step(self.y, n, check=False)
        W, F = q.rows[-1]
        assert not F
        k = fissure(q.base, W)
        earlier = q.rows[:-1]
        bwidth = 1 + width(earlier)
        units = list(self.units[:-1])
        x = q.y
        B = q.b
        cols = list(wy.encode(self.y[: x + 1], check=False))
        for i in range(k, len(W) - 1):
            V = W[: i + 1]
            A = tuple(r for r in earlier if r[0][: i + 1] > V)
            units.append(Unit(x, B, V, A))
            emit(cols, x, V, A)
            x = child(cols, x, W[i])
            B += bwidth
        _, _, t = wy.cut(self.y, check=False)
        assert t == x, (x, t, W, k, q, self)
        ywidth = len(self.y) - 1 - x
        A = W[:-1]
        j = W[-1]
        if j:
            d = j - 1
            extra = len(q.v) + 1
            src = bt_step(self.b, extra + n + int(bool(A)))
            cap = src[:-1] + (src[-1][:-1] + ((q.b, ()),),)
            assert cap <= src
            if self.cert:
                assert reachable(src, cap)

            def lane(l):
                return A + (d,) * (extra + l + 1)
        else:
            cap = self.b

            def lane(l):
                return A + (0,)

        b = bt_step(cap, n + len(A) - k)
        for l in range(n + 1):
            units.append(Unit(x + l * ywidth, B + l * bwidth, lane(l), earlier))
        t = State(y, b, tuple(units), self.conf, self.cert)
        assert t.b < self.b
        return t.check()

    def ordinary(self, n):
        U = self.units
        q = U[-1]
        v = wy.step(self.y, n, check=False)
        a = self.alias()
        empty = not n or self.y[-1] == 1
        if empty and (not a or a != len(U) - 2):
            units = U[:-1]
            b = self.b[: units[-1].bend] if units else ()
        else:
            _, seam, p = wy.cut(self.y, check=False)
            idx = next(i for i, u in enumerate(U) if u.y == p)
            z = U[idx].b
            dY = q.y - p
            dB = q.b - z
            pay = max(self.floor(a), *(self.price(h, a, q.y) for h in seam[p:]))
            release = bool(a and idx == a and (empty or pay == self.floor(a)))
            assert idx >= a
            if empty:
                assert release
                pay = self.floor(a)
            cap = dm._ordinary(self.b, z, pay, 0, self.cert)
            turns = n + int(release)
            units = U[:idx] + tuple(
                u.shifted(j * dY, (j + int(release)) * dB)
                for j in range(n + 1)
                for u in U[idx:-1]
            )
            b = bt_step(cap, turns)[: units[-1].bend]
        assert b < self.b
        return State(v, b, units, self.conf, self.cert).check()

    def step(self, n):
        t = self.reveal()
        return t.opening(n) if t.units[-1].rows else t.ordinary(n)

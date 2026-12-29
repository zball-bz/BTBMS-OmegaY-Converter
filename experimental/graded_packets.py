"""为各个标点保留自己的次数。非负项是当前普通档，负项是尚带费用的高孩子。"""

from __future__ import annotations

from collections import Counter
from random import Random

from full import weak_y as w
from low.native_bt import _word, bt_step, reachable

from .packet_cover import Chart, Q, norm, pay, seen, single
from .root_packets import triplet
from .strong_anchors import I, K


class Var(Chart):
    def degree(self, i):
        n = self.d[i]
        return n if n >= 0 else -1 - n

    def is_marker(self, j, p):
        if self.d[j] >= 0:
            return False
        assert self.T[j][p] == Q(p, self.degree(j) + 1)
        return True

    def moved(self, n):
        x = self.x
        i = w.bad_root(self.T[x])
        a = self.d[:x]
        return a if i < 0 else a + a[i:] * n

    def promote(self):
        x = self.x
        if x in self.X:
            g = self.U[self.X[x]]
        elif x in self.U:
            g = self.U[x]
        elif x in self.G:
            g = x
        else:
            return self
        p = self.G[g]
        d = self.degree(g)
        assert self.degree(p) <= d, (self.Y, self.d, p, g)
        s = self.d[:p] + (d,) + self.d[p + 1 :]
        return type(self)(s, self.Y, self.B, self.loc)

    def step(self, n, check=False):
        s = self.promote()
        return Chart.step(s, n, check=check)

    def inspect(self, st):
        self.check()
        st["positions"] += len(self.Y)
        for j, row in enumerate(self.T):
            for p, h in enumerate(row):
                if h >= Q(p) and j not in self.G and j not in self.U and self.d[j] >= 0:
                    assert self.degree(p) <= self.degree(j), (p, j, self.d, self.Y)
            if j in self.G:
                assert self.degree(self.G[j]) <= self.degree(j)
            if j in self.G or j in self.U or j in self.X or not row:
                continue
            v = seen(self.B, self.loc[j])
            if v and v[0][1]:
                r = v
            else:
                r = v[1:]
            if not r:
                continue
            x = self.id(j)
            amount = norm(*pay(r, x))
            assert amount <= (single(self.degree(j), r[0][0]),), (
                j,
                v,
                r,
                self.d,
                amount,
            )
            st["caps"] += 1
        return self


def start(head, r, n, check=False):
    y = (1, 2, 4)
    b = [()]
    grades = [r]
    part = [0]
    for i, parent in head:
        x = len(b)
        b.append(((0, K(x, x) * i + (K(x, 0) if parent else I(x))),))
        part.append(x)
        grades.append(-1 - i)
        if parent:
            part.extend((None, None))
            grades.extend((i, i))
            y += triplet(i)
        else:
            y += (i + 9,)
    x = len(b)
    y += (r + 9,)
    y = w.step(y, n, check=False)
    v = tuple(b) + (((0, K(x, x) * r + I(x)),),)
    z = bt_step(v, 2 * (n + 3))
    h = z[:-1] + (z[-1][:-1] + ((0, ()),),)
    b = bt_step(h, n + 2)
    if check:
        assert reachable(z, b)
    loc = [(0,), (x,)]
    for k in range(n + 1):
        loc.extend((p + x * (k + 2),) if p is not None else None for p in part)
    return Var((0, r) + tuple(grades) * (n + 1), y, b, loc)


def run(d, N, seed=400):
    rng = Random(seed)
    st = Counter()
    for _ in range(N):
        r = rng.randint(0, d)
        m = rng.randint(1, 4)
        head = [(d, True)]
        for j in range(m - 1):
            head.append((rng.randint(r, d), rng.random() < 0.7))
        head = tuple(sorted(head, reverse=True))
        n = rng.randrange(3)
        z = start(head, r, n)
        trace = []
        try:
            z.inspect(st)
            for i in range(54):
                if not z.Y:
                    break
                width = len(tuple(_word(z.B)))
                if width > 990:
                    break
                k = (
                    rng.choice((0, 0, 0, 0, 0, 1, 1, 2))
                    if len(z.Y) < 51 and width < 280
                    else 0
                )
                trace.append(k)
                st["open"] += z.x in z.X
                st["pay"] += z.x in z.U
                cert = st["steps"] % 233 == 1 and width < 110
                st["cert"] += cert
                st["rise"] += z.promote().d != z.d
                n0 = z.step(k, cert)
                assert n0.B < z.B
                z = n0.inspect(st)
                st["steps"] += 1
        except Exception:
            print("FAIL", head, r, n, trace, z.d, z.Y, flush=True)
            raise
    print(d, st)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))

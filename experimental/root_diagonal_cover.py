"""正次数首部降到较低普通次数和重开较早私段的真步检查。"""

from __future__ import annotations

from collections import Counter
from random import Random

from experimental import cnf_upper as cn
from experimental import root_material_cover as mc
from experimental.graded_packets import Var
from experimental.marked_cover import Lane
from experimental.packet_cover import floor, single
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import _word, bt_step, reachable

from .mixed_roots import Chart, Row, thin
from .root_diagonal import raw, term


class Mixed(Var):
    def degree(self, i):
        n = self.d[i]
        if isinstance(n, Lane):
            return n.degree
        if isinstance(n, tuple):
            return n[0]
        return super().degree(i)

    def is_marker(self, j, p):
        return isinstance(self.d[j], int) and super().is_marker(j, p)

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
        assert d >= self.degree(p)
        # 保留初始普通串长度给出的一致界。
        cap = self.d[p][1] if isinstance(self.d[p], tuple) else self.d[1][1]
        return type(self)(
            self.d[:p] + ((d, cap),) + self.d[p + 1 :], self.Y, self.B, self.loc
        )

    def cost(self, j, h):
        if not h or h == self.minimum(j):
            return super().cost(j, h)
        p = h[0][1]
        if self.d[p] == 0 or (isinstance(self.d[p], tuple) and self.d[p][0] == 0):
            return ((), ())
        if (
            (j in self.G and self.G[j] == p)
            or (j in self.U and self.G[self.U[j]] == p)
            or p in self.cover[j]
        ):
            return super().cost(j, h)
        if isinstance(self.d[p], Lane):
            assert not self.accum(j, p)
            A = self.d[p].price(h)
            return tuple(
                single(k // 2, self.id(i)) if k % 2 else floor(k // 2) for k, i in A
            )
        d = self.degree(p)
        assert d, (j, h, self.Y, self.d)
        # 只取尚未被本次纯字抵消的前缀。
        before = tuple(x for x in self.accum(j, p) if x >= floor(d))
        A = super().cost(j, h)
        assert A[: len(before)] == before, (before, A)
        return before + (floor(d),) * self.d[p][1] + A[len(before) :]


def start(P, V, v, n, check=False):
    X = V.bt()
    top = term(V, v)
    assert bt_standard(top)
    y = raw(P, v)
    T = w.step(y, n, check=False)
    a = w.step(cn.y_diagonal(v), n)
    G = v[:-1] + ((v[-1] - 1,) * n if v[-1] else ())
    assert cn.height(a) == G
    grades = []
    part = [(0, None)]
    names = {}
    x = len(X)
    for i, c in enumerate(P.rows, 1):
        d = c.d
        grades.append(-1 - d)
        part.append((i, None))
        if c.named:
            part.extend([(None, None)] * 2)
            grades.extend((d, d))
        elif c.material:
            z = thin(c.material)
            q = mc.fee(z)
            names[q] = z
            part.append((i, X[i][0][1]))
            grades.append(d)
    w0 = len(a) + 1
    if not v[-1]:
        b = bt_step(top, w0)
    else:
        b = bt_step(top, n + 1)
        assert len(b[-1]) == len(G) + 1
        b = bt_step(b[:-1] + (b[-1][:-1] + ((0, ()),),), w0)
    assert len(b) == (w0 + 1) * x
    if check:
        assert reachable(top, b)
    loc = [(0,), (x,)]
    labels = [0, (0, len(G) + 1)]
    A = T[:2]
    k = 2
    for i, t in enumerate(cn.profiles(a)):
        j = cn.first_gap(t, G) if t < G else len(G)
        labels += [Lane(G[:j], G[j] if j < len(G) else 0)] + grades
        for f, h in part:
            if f is None:
                loc.append(None)
            elif not h:
                loc.append((x * (2 + i) + f,))
            else:
                loc.append(mc.closed_slot((x * (2 + i) + f,), 0, h))
        A += T[k : k + 1]
        k += 1
        for c in P.rows:
            if c.named:
                A += T[k : k + 3]
                k += 3
            else:
                A += T[k : k + 1 + int(bool(c.material))]
                k += 1 + len(thin(c.material))
    assert k == len(T)
    u = mc.View(Mixed(tuple(labels), A, b, loc), names)
    assert u.raw() == T
    u.c.check()
    return u


def run(d, N, seed=8143):
    from convert import pair

    rng = Random(seed)
    vals = (None, None, (), (1,), (1, 1), (1, 2), (1, 2, 1), (1, 2, 3))
    st = Counter()
    for i in range(N):
        r = rng.randint(1, d)
        rows = [Row(d, rng.choice(vals))] + [
            Row(rng.randint(r, d), rng.choice(vals)) for _ in range(rng.randint(0, 3))
        ]
        P = Chart(tuple(sorted(rows, key=Row.key, reverse=True)))
        B = P.convert(lambda y: pair("y", y)[1])
        v = (r,) + tuple(
            sorted(
                [rng.randrange(r + 1) for _ in range(rng.randint(1, 3))], reverse=True
            )
        )
        n = rng.randrange(3)
        trace = []
        try:
            u = start(P, B, v, n, i % 49 == 9)
            for _ in range(51):
                z = u.c
                if not z.Y:
                    break
                size = len(tuple(_word(z.B)))
                if size > 710:
                    break
                k = (
                    rng.choice((0, 0, 0, 0, 1, 1, 2))
                    if size < 205 and len(z.Y) < 55
                    else 0
                )
                trace.append(k)
                st["promote"] += z.promote().d != z.d
                u = u.step(k, st, check=not st["steps"] % 227 and size < 100)
        except Exception:
            print("FAIL", d, v, P, n, trace, flush=True)
            raise
    print(d, st)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))

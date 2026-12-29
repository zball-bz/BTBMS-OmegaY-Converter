"""外名列的首次放出、前方插位、重建同点及再进入。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from full import raw_steps as raw
from full import weak_y as w

from .root_packets import Packet


def Q(p, d=0):
    return w.extend((), p, d)


L = Q(0)
S = Q(1)


def hidden(a, p, k, d):
    for i in range(k):
        j = p + 1 + i * 3
        g, u, t = a[j : j + 3]
        assert g == a[p] + (Q(p, d + 1),) + ((),) * (3 * i)
        assert u == a[p] + (Q(p, 1),) + ((),) * (3 * i) + (L,)
        lo = raw.Lookup(a[:p])
        pre = tuple(min(h, lo.floor(b, S)) for b, h in enumerate(a[p]))
        assert t == pre + (S,) + ((),) * (3 * i) + (L, L), (p, k, d, i, t, pre)


@dataclass
class Frame:
    a: tuple
    d: int
    p: int
    k: int
    g: int
    u: int

    @classmethod
    def start(cls, q, n=6):
        if q.leaves:
            a = raw.step(w.encode(q.raw(), check=False), 4)
            p = 2 + 1 + 3 * q.m + q.leaves - 1
            # 取第一整组以后的一个点，对最后一枚 t 用其真实支付。
            return cls.fire(a, p, q.m - 1, q.d, n)
        a = raw.step(w.encode(q.raw(), check=False), n)
        p = 2
        g = 3 * q.m
        return cls(a[: 1 + n * (3 * q.m + 1) + 1], q.d, p, q.m - 1, g, g + 1)

    @classmethod
    def fire(cls, a, p, k, d, n=6):
        g = p + 1 + 3 * k
        hidden(a, p, k + 1, d)
        assert w.bad_root(a[g + 2]) == p
        b = raw.step(a[: g + 3], n)[: g + 3 + (n - 1) * (g + 2 - p)]
        assert b[-1][:p] == a[p]
        return cls(b, d, p, k, g, g + 1)

    def check(self, st):
        a, d, p, g, u = self.a, self.d, self.p, self.g, self.u
        hidden(a, p, self.k, d)
        assert g >= p + 3 * self.k + 1 and u > g and u < len(a) - 1
        assert a[g][:p] == a[u][:p] == a[p]
        assert a[g][p] == Q(p, d + 1)
        assert a[u][p] == Q(p, 1)
        assert a[u][g] == a[-1][u] == a[-1][g] == L
        assert a[p][1] == S
        st["frames"] += 1
        st["size"] = max(st["size"], len(a))
        return self

    def insert(self):
        p, g, u = self.p, self.g, self.u
        h = len(self.a) - 1 - p
        a = raw.cap(self.a, p, Q(p, self.d + 1), 1, g)
        z = p + h
        assert a[z][p] == Q(p, self.d)
        return Frame(a, self.d, z, self.k, g + h, u + h)

    def visit(self):
        a = raw.cap(self.a, self.u, L, 1)
        return Frame(a, self.d, self.p, self.k, self.g, len(self.a) - 1)

    def recover(self, reps, st):
        a, d, p, g, u = self.a, self.d, self.p, self.g, self.u
        # 以 u 控制，直接截到 u 的像。
        r = len(a) - 1
        y = raw.cap(a, u, L, 1)[: r + 1]
        assert y[-1][:u] == a[u]
        t = raw.cap(y, p, Q(p, 1), reps)
        shift = r - p
        z = p + shift
        for h in range(reps):
            v = p + h * shift
            hidden(t, v, self.k, d)
            for j in range(h + 1, reps + 1):
                x = p + j * shift
                assert t[x][v] == Q(v)
                assert t[x][v + g - p] == L
                assert t[x][:p] == a[p]
                st["pairs"] += 1
        return t, z


def run(d, D=4):
    st = Counter()
    for k in range(1, D + 1):
        for l in (0, 1, 2, 3):
            for visits in (0, 1):
                for H in (3, 4, 6):
                    s = Frame.start(Packet(d, k, l), H).check(st)
                    while True:
                        r = s.insert().check(st)
                        if visits:
                            r = r.visit().check(st)
                        v, j = r.recover(3, st)
                        st["rounds"] += 1
                        if r.k == 0:
                            break
                        s = Frame.fire(v, j, r.k - 1, d, 2).check(st)
    print(d, st)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))

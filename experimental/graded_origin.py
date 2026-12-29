"""实收槽的原生产生位置。对有效性与触界作独立核对，不用 BT 升降。"""

from collections import Counter
from full import weak_y as w
from . import graded_gate as gg, graded_letters as g


def ge(x, y):
    return not g.fee_less(x, y)


def paid(r):
    a = ()
    for p, b in r:
        a = g.fee_add(a, (b,))
        yield p, b, a


class Trace:
    def __init__(self, h):
        a = gg.Audit(h)
        self.a = a
        self.A = A = a.a
        self.T = {u: a.actual(u) for u in range(3, len(A)) if a.public(u)}
        self.full = {}
        self.events = {}
        self.locations = {}
        for u in self.T:
            r = ()
            for h0, p in a.R[u]:
                f = g.up(w.degree(h0)) if w.degree(h0) else a.rate(h0, u)
                self.events[u, h0] = (r, f)
                self.locations.setdefault((u, p), []).append(h0)
                r = g.fee_add(r, (f,))
            self.full[u] = r

    def source(self, x, p, b, D):
        A = self.A
        regular = x + 1 < len(A) and A[x + 1][x] >= g.B
        for y in range(x, len(A)):
            if y > x and not A[y][x]:
                break
            if y not in self.T:
                continue
            for h in self.locations.get((y, p), ()):
                R, c = self.events[y, h]
                if g.fee_add(R, (b,)) != D or g.packets(False, b, c) > 0:
                    continue
                if (
                    not w.degree(h)
                    and b != c
                    and (h != max(A[y]) or (p, b) != self.T[y][-1])
                ):
                    continue
                if not w.degree(h) and b != c and (p, b) != self.T[x][-1]:
                    continue
                if y > x and regular:
                    H = max(A[x])
                    if not w.degree(H) or h < H or A[y][x] < w.extend(H, x, 0):
                        continue
                    if A[x + 1][x] > H:
                        continue
                return y, h
        raise AssertionError(("source", x, p, b, D))

    def audit(self, c):
        A = self.A
        for x, r in self.T.items():
            for k, (p, b, D) in enumerate(paid(r)):
                y, h = self.source(x, p, b, D)
                c["receipt"] += 1
                assert A[y][p] >= h
                if x < y:
                    c["later"] += 1
                    if y > x + 1:
                        c["distant"] += 1
                if not w.degree(h) and b != self.events[y, h][1]:
                    assert k == len(r) - 1
                    c["discount"] += 1
                    if y > x:
                        c["shadow"] += 1
                if p > 2 and p in self.T and A[p + 1][p] >= g.B:
                    H = max(A[p])
                    if w.degree(H):
                        amt = g.amount(self.a.y, A, p, tuple(range(2, p)))
                        if amt[0][1] == g.up(w.degree(H)):
                            continue
                        s = g.fee_add(self.events[p, H][0], (amt[0][1],))
                        assert ge(s, D), ("ceiling", p, x, y)
                        c["ceiling"] += 1


def experiment(h):
    c = Counter()
    Trace(h).audit(c)
    return c


def tests(first=10, n=1000, seed=773):
    c = Counter()
    for h in gg.samples(first, n, seed):
        try:
            c += experiment(h)
        except Exception:
            print("failure", h, flush=True)
            raise
        c["samples"] += 1
    return c


if __name__ == "__main__":
    import sys

    print(tests(*map(int, sys.argv[1:])))

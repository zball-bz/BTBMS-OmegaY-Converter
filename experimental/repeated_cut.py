"""在同一个用户后重复旧价的共同上界。见 repeated_cut.md。"""

from __future__ import annotations

from collections import Counter

from experimental import tri_cover, triplet
from experimental.m_open import bare, bt, bt_standard, key, reachable
from full import weak_y as w
from full.normal_y import normalize
from low.native_bt import bt_step


def phi(x, p, d, n):
    return d, (((x, bare), (p, bare)),) + (((x + 1, bare), (p, bare)),) * n


def term(d, n):
    return (), ((0, phi(1, 0, d, n)),)


def limit(d):
    return (), (
        (0, (d, (((1, bare), (0, bare)), ((2, bare), (0, bare)), ((3, bare),)))),
    )


def raw(d, k):
    if type(d) != int or d < 0 or type(k) != int or k < 1:
        raise ValueError("需要 d≥0 及正的重复数")
    a = triplet.raised(d)
    return a[:-1] + (a[-1] - 1,) * k


def upper_y(d):
    z = raw(d, 1)
    return z + (z[-1] + 1,)


def head(d, k):
    if type(k) != int or k < 1:
        raise ValueError("需保留正数份的重复")
    p, q, g = 3, 4, 5
    J = phi(g, p, d, k + 1)
    wfee = d, (((2, bare), (1, bare)), ((3, bare),))
    return (
        (),
        ((0, phi(1, 0, d, k + 1)),),
        ((1, wfee),),
        ((2, bare), (1, bare)),
        ((p, phi(q, p, d, k + 1)),),
        ((q, phi(g, p, d, k + 1)), (q, J)),
    )


class Cover(tri_cover.Cover):
    def D(self, p, x):
        return key(self.f[x], phi(self.f[x], self.f[p], self.d, self.levels[x]))

    def check(self, cert=False):
        f, s = self.f, self.S
        assert len(self.levels) == len(self.y)
        for g, q in s.marks.items():
            p = f[s.src[g]]
            x = f[g]
            c = self.col(g)
            assert c[0] == (f[q], phi(x, p, self.d, self.levels[g])) and c[1][0] == f[q]
            if g in s.groups:
                assert self.K(s.src[g]) < self.J(g) < self.D(s.src[g], g)
            else:
                assert self.J(g) == self.K(s.src[g])
        for t, g in s.t.items():
            p = f[s.src[g]]
            assert self.col(t) == ((f[g], bare), (p, bare))
        for q, gs in s.owners.items():
            a = [self.J(g) for g in gs]
            assert a == sorted(a, reverse=True)
        for x, C in enumerate(s.a):
            paths = self.trace(x)
            if any(C) and x not in s.t:
                col = self.col(x)
                if all(h == bare for p, h in col):
                    assert len(col) == 2
                    assert all(
                        h <= w.extend((), s.roots[x], 0) or self.levels[h[0][1]] < 0
                        for h in C
                    )
            for i, h in enumerate(C):
                if not h:
                    continue
                P = self.price(x, i, h)
                assert s.path[x][: len(s.path[i])] == s.path[i]
                j = f[x]
                while j > f[i]:
                    j = next((u for v, u in paths[j] if v >= P), -1)
                assert j == f[i], (self.y, x, i, h, P)
        if cert:
            assert bt_standard(bt.decode(self.B))
        return self


def start(d, k, n):
    """在 Y 一侧共 k+1 枚相同的 t，先取支号 n。"""
    y = w.step(raw(d, k + 1), n, check=False)
    levels = (-2, -1) + (k + 1,) * (len(y) - 2)
    f = (0, 1) + tuple(range(3, len(y) + 1))
    return Cover(y, d, bt.step(head(d, k), n), f, levels, 0).check(True)


def check(dmax=4, kmax=5, nmax=3):
    count = 0
    for d in range(dmax + 1):
        hi = limit(d)
        assert bt_standard(bt.decode(hi))
        assert bt.decode(hi) < triplet.target(d)
        special = (
            (),
            (
                (
                    0,
                    (
                        d,
                        (
                            ((1, bare), (0, bare)),
                            ((2, bare), (2, bare)),
                        ),
                    ),
                ),
            ),
        )
        assert hi < special and bt_standard(bt.decode(special))
        for k in range(1, kmax + 1):
            b = head(d, k)
            assert w.step(upper_y(d), k, check=False) == raw(d, k + 1)
            assert (
                normalize(raw(d, k)) < normalize(raw(d, k + 1)) < normalize(upper_y(d))
            )
            assert bt.decode(term(d, k + 2)) == bt_step(bt.decode(hi), k + 1)
            assert b < term(d, k + 2) and reachable(
                bt.decode(term(d, k + 2)), bt.decode(b)
            )
            for n in range(nmax + 1):
                s = start(d, k, n)
                assert len(s.y) == 2 + (k + 4) * (n + 1)
                assert bt.decode(s.B) == bt_step(bt.decode(b), n)
                count += 1
    return count


def sample(N=80):
    c = Counter()
    for d in range(4):
        for k in range(1, 4):
            c.update(tri_cover.sample(d, N, 3, 20015 + k, lambda d, n: start(d, k, n)))
    return sum(c.values()), c


if __name__ == "__main__":
    import sys

    print(check())
    if len(sys.argv) > 1:
        print(sample(int(sys.argv[1])))

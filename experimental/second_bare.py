"""第二层后体先裸后正。只给单向覆盖，不声称等秩。"""

from collections import Counter
from random import Random

from experimental import old_root_lower as lo
from experimental import stack_fee_cover as sf
from experimental.m_open import bare, bt_standard, disp, key
from full import grades as bt
from full import weak_y as w
from full.normal_y import normalize
from low.native_bt import bt_step, reachable


def raw(d):
    y = lo.raw(d)
    return y[:-1] + (y[-1] - 1,)


def standard(d):
    y = lo.standard(d)
    return y[:-1] + (y[-1] - 1,)


def K(x, p, d):
    return d, (((x, bare), (p, bare)),)


def D(x, p, d, n):
    return d, (((x, bare), (p, K(x + 1, p, d))),) + tuple(
        ((u, bare), (p, K(u + 1, p, d))) for u in range(x + 1, x + n + 1)
    )


def endpoint(d):
    return (
        (),
        ((0, (d, (((1, bare), (0, K(2, 0, d))), ((2, bare), (2, bare))))),),
    )


def term(d, n):
    return ((), ((0, D(1, 0, d, n)),))


def rep(d, n):
    m = n + 2
    return (
        (),
        ((0, D(1, 0, d, m)),),
        ((1, D(2, 1, d, m)),),
        ((2, D(3, 1, d, m)), (2, D(3, 1, d, n + 1))),
    )


class Cover(sf.Cover):
    def price(self, x, i, h, s=None):
        if s is None:
            s = self.S
        if h and x in s.t and i > s.src[s.t[x]]:
            return (bare,)
        return super().price(x, i, h, s)

    def D(self, p, x):
        return key(self.f[x], D(self.f[x], self.f[p], self.d, self.levels[x]))

    def check(self, cert=False):
        f, s = self.f, self.S
        assert len(self.levels) == len(f)
        for t, g in s.t.items():
            assert self.col(t) == (
                (f[g], bare),
                (f[s.src[g]], K(f[t], f[s.src[g]], self.d)),
            )
        for g, q in s.marks.items():
            p = s.src[g]
            a = self.col(g)
            assert (
                a[0] == (f[q], D(f[g], f[p], self.d, self.levels[g]))
                and a[1][0] == f[q]
            )
            if g in s.groups:
                assert self.K(p) < self.J(g) < self.D(p, g)
            else:
                assert self.J(g) == self.K(p)
        for gs in s.owners.values():
            seq = [self.J(g) for g in gs]
            assert seq == sorted(seq, reverse=True)
        for x, C in enumerate(s.a):
            if x not in s.t and any(C):
                assert any(h != bare for u, h in self.col(x))
            paths = self.trace(x)
            for i, h in enumerate(C):
                if not h:
                    continue
                P = self.price(x, i, h)
                j = f[x]
                while j > f[i]:
                    j = next((u for v, u in paths[j] if v >= P), -1)
                assert j == f[i], (x, i, h, P, self.y, self.f, disp(self.B)[:600])
        if cert:
            assert bt_standard(bt.decode(self.B)), disp(self.B)[:700]
        return self

    def move(self, n, *, check=False, audit=True):
        a, k = super().move(n, check=check, audit=False)
        s = Cover(a.y, a.d, a.B, a.f, a.levels, a.lev)
        if audit:
            s.check(check)
        return s, k


def branch(d, n, check=False):
    y = w.step(raw(d), n, check=False)
    a = Cover(y, d, rep(d, n), tuple(range(len(y))), (n + 2,) * len(y), 0)
    if check:
        assert reachable(bt.decode(term(d, n + 3)), bt.decode(a.B))
    return a.check(check)


def regression():
    # 在零档用户的早插段里可以重新读到 Q(p)，此时只要求空查询。
    a = branch(0, 0, True)
    for n in (1, 0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 2, 1, 1, 0, 1):
        a, _ = a.move(n, check=True)
    assert a.y == (1, 2, 5, 13, 21, 19, 29, 41, 58, 75, 73, 92)
    assert a.price(9, 2, a.S.a[9][2]) == (bare,)


def test(dmax=3, nmax=5, reps=50):
    regression()
    c = Counter()
    rng = Random(4301)
    for d in range(dmax + 1):
        b = bt.decode(endpoint(d))
        assert (
            bt_standard(b)
            and w.standard(standard(d))
            and normalize(raw(d)) == standard(d)
        )
        for n in range(nmax + 1):
            assert bt_step(b, n) == bt.decode(term(d, n))
            a = branch(d, n, True)
            c["branch"] += 1
            for j in range(reps):
                t = a
                for _ in range(48):
                    if not t.y:
                        break
                    step = (
                        rng.choice((0, 0, 0, 0, 1, 1, 2))
                        if len(t.y) < 24 and t.y[-1] < 10**6
                        else 0
                    )
                    t, k = t.move(step, check=(j % 20 == 0))
                    if k != "drop":
                        c[k] += 1
                    c["steps"] += 1
    print(dict(c))


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))

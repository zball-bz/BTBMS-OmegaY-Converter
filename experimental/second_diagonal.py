"""在同根正链顶端的第二个直接父上，给 K 接非增次数串。"""

from collections import Counter
from dataclasses import dataclass
from itertools import combinations_with_replacement
from random import Random

from experimental import cnf_upper as cn
from experimental import m_open as op
from experimental import old_root_lower as ol
from experimental import second_chain as sc
from experimental import stack_fee_cover as sf
from full import grades as bt
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step, reachable

bare = bt.BARE


def fee(x, p, d, row):
    return ((x, sc.K(x + 1, p, d)),) + tuple((x, (k, ())) for k in row)


def height(x, p, d, row, width, first=0):
    head = sc.D(x, p, d, 0)[1][0] + (((p, (first, ())),) if first else ())
    return d, (head,) + tuple(
        fee(z, p, d, ((first,) if first else ()) + row)
        for z in range(x + 1, x + 1 + width)
    )


def actual(d, row, first=0):
    a = ol.raw(d)[:-1]
    y = a[:-1] + (a[-1] + first,)
    t = w.encode(y, check=False)
    tail = t[-1]
    line = tuple(w.extend((), len(t) - 1 + i, k) for i, k in enumerate(row))
    return w.decode(
        t + tuple(tail + line[: i + 1] for i in range(len(row))), check=False
    )


def signed(d, row, first=0):
    base = ol.standard(d)[:4]
    return base + actual(d, row, first)[1:]


@dataclass(frozen=True, order=True)
class SecondDiagonal:
    d: int
    row: tuple
    first: int = 0

    def __post_init__(self):
        if type(self.d) is not int or self.d < 0 or not self.row:
            raise ValueError("需要非负次数和非空参数")
        v = tuple(self.row)
        cn._valid(v)
        if type(self.first) is not int or not 0 <= self.first <= self.d:
            raise ValueError("需要首付在 0 至 d")
        top = self.first or self.d
        if v[0] > top and v != (top + 1,):
            raise ValueError("第二列首项过高")
        object.__setattr__(self, "row", v)

    def raw(self):
        return actual(self.d, self.row, self.first)

    def y(self):
        return signed(self.d, self.row, self.first)

    def jump(self):
        return bool(self.first and self.row == (self.first + 1,))

    def compact(self):
        earlier = (self.first,) if self.first and not self.jump() else ()
        base = fee(2, 0, self.d, earlier + self.row[:-1])
        k = self.row[-1]
        end = (k - 1, (((3, bare),),)) if k else bare
        h = (self.d, height(1, 0, self.d, (), 0, self.first)[1] + (base + ((2, end),),))
        return ((), ((0, h),))

    def bt(self):
        return bt.decode(self.compact())

    def at(self, bside):
        return self.bt() if bside else self.y()

    def run(self, n):
        if type(n) is not int or n < 0:
            raise ValueError("支号应非负")
        k = self.row[-1]
        seq = self.row[:-1] + ((k - 1,) * n if k else ())
        if self.jump() and not n:
            h = height(1, 0, self.d, (), 0, self.first)[1] + (fee(2, 0, self.d, ()),)
            return bt.decode(((), ((0, (self.d, h)),)))
        if self.jump():
            seq = seq[1:]
        return bt.decode(
            ((), ((0, height(1, 0, self.d, seq, 1 if k else n, self.first)),))
        )

    @classmethod
    def read(cls, bside, t):
        if bside:
            if len(t) != 2 or t[0] or len(t[1]) != 1:
                raise ValueError("需要单根单槽")
            d, seg = bt.encode(t, check=False)[1][0][1]
            if len(seg) != 2 or len(seg[1]) < 2:
                raise ValueError("需要两枚非纯列")
            f = seg[1]
            k = f[-1][1]
            first = seg[0][2][1][0] if len(seg[0]) > 2 else 0
            row = tuple(z[1][0] for z in f[(2 if first else 1) : -1]) + (
                k[0] + int(bool(k[1])),
            )
        else:
            if len(t) < 10 or type(t[1]) is not int:
                raise ValueError("需要至少十位")
            d = t[1] - 3
            if d < 0:
                raise ValueError("首数过小")
            table = w.encode((1,) + t[4:], check=False)
            first = w.degree(table[5][1])
            row = tuple(w.degree(c[-1]) for c in table[6:])
        item = cls(d, row, first)
        if item.at(bside) != t:
            raise ValueError("未命中第二层对角")
        return item

    def branch(self, n, check=False):
        if type(n) is not int or n < 0:
            raise ValueError("支号应非负")
        y = w.step(self.raw(), n, check=False)
        d = self.d
        k = self.row[-1]
        seq = self.row[:-1] + ((k - 1,) * n if k else ())
        width = len(y) - 5
        top = seq + ((k - 1,) if k else ())
        length = 1 if k else width + 1
        p = height(1, 0, d, top, length, self.first)
        q = height(2, 1, d, top, length, self.first)
        g = height(3, 1, d, top, length, self.first)
        j = height(3, 1, d, seq, width, self.first)
        b = ((), ((0, p),), ((1, q),), ((2, g), (2, j)))
        tags = tuple((seq, top, length, min(i - 5, len(seq))) for i in range(len(y)))
        if check:
            outer = self.run(n + 2 + int(self.jump()) if k else width + 2)
            assert reachable(outer, bt.decode(b))
        return Cover(y, d, b, tuple(range(len(y))), tags, self.first).check(check)


class Cover(sc.Cover):
    def D(self, p, x):
        _, top, length, _ = self.levels[x]
        return bt.key(
            height(self.f[x], self.f[p], self.d, top, length, self.lev), self.f[x]
        )

    def owner(self, x):
        # 插入的较晚用户不一定是该标记所属的源。
        s = self.S
        return next(
            s.src[g]
            for g in reversed(s.path[x])
            if s.a[x][s.src[g]] == w.extend((), s.src[g], self.lev)
        )

    def special(self, a):
        seq, _, _, i = self.levels[a]
        return 0 <= i < len(seq)

    def price(self, x, i, h, s=None):
        if s is None:
            s = self.S
        if h and x not in s.t:
            a = h[0][1]
            if self.special(a):
                p = self.owner(a)
                row, _, _, k = self.levels[a]
                return (
                    (self.K(p),)
                    + (((self.lev, ()),) if self.lev else ())
                    + tuple((u, ()) for u in row[:k])
                    + tuple(
                        (j // 2, ()) if not j % 2 else op.named(self.f[l], j // 2)
                        for j, l in cn.price(h, ((),) * (a + 1), (row[k],))
                    )
                )
        return super().price(x, i, h, s)

    def check(self, cert=False):
        f, s = self.f, self.S
        for t, g in s.t.items():
            assert self.col(t) == (
                (f[g], bare),
                (f[s.src[g]], sc.K(f[t], f[s.src[g]], self.d)),
            ) + (((f[s.src[g]], (self.lev, ())),) if self.lev else ())
        for x, C in enumerate(s.a):
            if self.special(x):
                p = self.owner(x)
                row, _, _, k = self.levels[x]
                assert C[p] == w.extend((), p, self.lev)
                for i, h in enumerate(C):
                    if h and h[0][1] == i and i > p:
                        assert self.special(i)
                        assert self.owner(i) == p
                        earlier = self.levels[i][-1]
                        assert earlier <= k and (earlier < k or h[0][2] < row[k])
            if x in s.marks:
                _, top, length, _ = self.levels[x]
                assert self.col(x)[0] == (
                    f[s.marks[x]],
                    height(f[x], f[s.src[x]], self.d, top, length, self.lev),
                )
                if x in s.groups:
                    assert self.K(s.src[x]) < self.J(x) < self.D(s.src[x], x)
                else:
                    assert self.K(s.src[x]) == self.J(x)
            if x not in s.t:
                tags = sorted(
                    {h: self.price(x, i, h) for i, h in enumerate(C) if h}.items()
                )
                assert all(a[1] < b[1] for a, b in zip(tags, tags[1:])), (x, tags)
                if any(C):
                    assert self.col(x)[0][1] != bare
            paths = self.trace(x)
            for i, h in enumerate(C):
                if not h:
                    continue
                P = self.price(x, i, h)
                j = f[x]
                while j > f[i]:
                    j = next((u for v, u in paths[j] if v >= P), -1)
                assert j == f[i], (x, i, h, P, self.y, self.f, op.disp(self.B)[:750])
        for gs in s.owners.values():
            a = [self.J(g) for g in gs]
            assert a == sorted(a, reverse=True)
        if cert:
            assert bt_standard(bt.decode(self.B))
        return self

    def move(self, n, *, check=False, audit=True):
        a, k = sf.Cover.move(self, n, check=check, audit=False)
        b = Cover(a.y, a.d, a.B, a.f, a.levels, a.lev)
        if audit:
            b.check(check)
        return b, k


def cases(dmax=3, maxwidth=4, first_only=False):
    for d in range(dmax + 1):
        for first in range(int(first_only), d + 1):
            top = first or d
            for l in range(1, maxwidth + 1):
                for p in combinations_with_replacement(range(top + 1), l):
                    yield SecondDiagonal(d, p[::-1], first)
            yield SecondDiagonal(d, (top + 1,), first)


def crossing():
    """旧位置进入更晚的两类用户，实际第一笔仍在原源。"""
    t = SecondDiagonal(2, (0, 0), 1).branch(0, True)
    for n in (1, 1, 2, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 2):
        t, _ = t.move(n, check=True)
    assert all(t.owner(i) == 6 for i in (10, 15, 20))
    assert tuple(t.S.src[t.S.path[i][-1]] for i in (15, 20)) == (11, 16)


def test(dmax=3, maxwidth=3, nmax=3, reps=2, seed=142434, first_only=False):
    crossing()
    rng = Random(seed)
    c = Counter()
    for case in cases(dmax, maxwidth, first_only):
        c["points"] += 1
        b = case.bt()
        y = case.y()
        assert w.standard(y) and normalize(case.raw()) == y and bt_standard(b), (
            case,
            y,
        )
        for mode in (False, True):
            assert SecondDiagonal.read(mode, case.at(mode)) == case
        for n in range(nmax + 1):
            assert bt_step(b, n) == case.run(n), (case, n)
            a = case.branch(n, True)
            c["heads"] += 1
            for rep in range(reps):
                t = a
                path = []
                for _ in range(48):
                    if not t.y:
                        break
                    z = (
                        rng.choice((0, 0, 0, 0, 0, 1, 1, 2))
                        if len(t.y) < 23 and t.y[-1] < 1000000
                        else 0
                    )
                    path.append(z)
                    try:
                        t, k = t.move(z, check=(rep % 20 == 0 and n == 1))
                    except Exception:
                        print(case, n, path, t.y, t.f, t.levels, op.disp(t.B)[:650])
                        raise
                    c["steps"] += 1
                    if k != "drop":
                        c[k] += 1
    print(dict(c))


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))

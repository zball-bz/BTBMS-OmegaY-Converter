"""合并首空根，共同最高行之下保留活跃早名。见 active_floor.md。"""

from __future__ import annotations

from dataclasses import dataclass
from random import Random

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step

from . import cnf_upper as cn
from . import dormant, ledge_alias
from .strong_anchors import K


def raw(d):
    if type(d) is not int or d < 1:
        raise ValueError("需要 d≥1")
    a = d + 3
    h = 1 + (a - 1) * a * (a + 4) // 6
    return (1, 2, a + 2, a + 2 + h, a + 2 + 2 * h)


def cap(d):
    if type(d) is not int or d < 1:
        raise ValueError("需要 d≥1")
    return (
        (),
        ((0, K(1, 1) * (d + 1)),),
        ((1, K(2, 2) * d + K(2, 1)), (1, K(2, 2) * d), (1, ())),
    )


def initial(d, m):
    y = wy.step(raw(d), m, check=False)
    b = bt_step(cap(d), len(y) - 3)
    return y, b


def H(p, d):
    return wy.extend((), p, d + 1)


def E(p, q, k, d):
    return wy.extend(H(p, d), q, k)


def owners(a, d):
    sec = {}
    ori = {}
    use = {}
    anchors = set()
    for x, c in enumerate(a):
        for t, h in enumerate(c):
            if h and h[0][2] > d:
                p = h[0][1]
                assert h[0][2] == d + 1
                if len(h) == 2:
                    if p == t:
                        assert x not in ori
                        ori[x] = p
                        anchors.add(p)
                    else:
                        assert (
                            ori[x] == ori[t] == p
                            and t not in sec
                            and x not in sec
                            and not any(c[t + 1 :])
                        )
                        sec[x] = t
                        use.setdefault(t, []).append(x)
                else:
                    assert ori[h[1][1]] == p
    for i in anchors:
        assert i not in ori
    for x, c in enumerate(a):
        for t, h in enumerate(c):
            if not h:
                continue
            if t in sec or not any(a[t]):
                assert len(h) == 2 and h[0][2] == 0 and not any(a[h[0][1]])
            if t in ori:
                assert h <= H(ori[t], d)
            if t in anchors:
                assert h <= H(t, d)
    return ori, sec, use


@dataclass
class Chart:
    a: tuple
    d: int
    sec: dict
    idx: tuple
    width: int
    slots: dict
    roots: tuple

    @classmethod
    def read(cls, y, d):
        a = wy.encode(y, check=False)
        ori, sec, use = owners(a, d)
        w = 0
        idx = []
        roots = []
        memo = {}
        for x, c in enumerate(a):
            idx.append(w)
            if not any(c):
                r = x
            else:
                w += 1
            roots.append(r)
            scan = {}
            for i, h in enumerate(c):
                if i not in ori or h < E(ori[i], i, 0, d):
                    continue
                p = ori[i]
                j, t = scan.get(p, (p, 1))
                if ledge_alias.live(i, x, a, use):
                    j, t = i, 0
                memo[x, p, i] = (j, t)
                if h == E(p, i, d, d):
                    t += 1
                scan[p] = (j, t)
        return cls(a, d, sec, tuple(idx), w, memo, tuple(roots))

    def price(self, x, i, h):
        if not h:
            return ()
        p, k = h[0][1:]
        d = self.d

        def marker(q):
            return ((2 * d + 1, self.idx[q]),)

        def vector(h):
            return tuple(
                (k, self.idx[t] if k % 2 else t)
                for k, t in cn.price(h, ((),) * (h[0][1] + 1), (d,))
            )

        if p == self.roots[x]:
            assert k == 0 and len(h) == 2
            return ((1, -1),) * (1 if i == p else 2)
        if k <= d:
            return marker(p) + vector(h)
        if len(h) == 2:
            if i == p:
                return ((2 * d + 2, 0),)
            assert self.sec[x] == i
            return marker(i)
        q = h[1][1]
        j, t = self.slots[x, p, q]
        return marker(j) + ((2 * d, 0),) * t + vector(h[1:])

    def covers(self, b, err=True):
        if self.width != len(b):
            if err:
                raise AssertionError(("width", self.width, len(b)))
            return False
        paths = tuple(dormant._column(c, x, self.d) for x, c in enumerate(b))
        for x, c in enumerate(self.a):
            if not any(c):
                continue
            if x == self.roots[x] + 1:
                assert not b[self.idx[x]]
                continue
            assert b[self.idx[x]] and b[self.idx[x]][0][1]
            for i, h in enumerate(c):
                if not h:
                    continue
                pay = self.price(x, i, h)
                t = self.idx[x]
                path = []
                while t > self.idx[i]:
                    path.append((t, paths[t]))
                    t = next((p for z, p in paths[t] if z >= pay), -1)
                if t != self.idx[i]:
                    if err:
                        raise AssertionError(
                            ("notcovered", x, i, wy.pairs(h), pay, t, self.idx[i], path)
                        )
                    return False
        return True


def descend(y, b, d, n, *, check=True):
    if not y or type(n) is not int or n < 0:
        raise ValueError("请给出非空词和非负支号")
    x = len(y) - 1
    c = Chart.read(y, d)
    c.covers(b)
    if check:
        assert bt_standard(b)
    v = wy.step(y, n, check=False)
    r = c.roots[x]
    if x == r:
        t = b
    elif x == r + 1 or n == 0:
        t = b[:-1]
    else:
        a = wy.bad_root(c.a[-1])
        nxt = Chart.read(v, d)
        if a == r:
            w = ()
        else:
            w = max(nxt.price(x, i, nxt.a[x][i]) for i in range(a, x))
            if x in c.sec:
                w += ((2 * d, 0),) * (n - 1)
            if a == r + 1:
                w = max(w, ((1, -1),))
        assert w < c.price(x, a, c.a[x][a]), (
            "payment",
            w,
            c.price(x, a, c.a[x][a]),
            a,
            x,
            wy.pairs(c.a[x][a]),
        )
        form = dormant._ordinary(b, c.idx[a], w, d, check)
        t = bt_step(form, n)
    u = Chart.read(v, d)
    u.covers(t)
    assert t < b or (t == b and len(v) < len(y))
    if check:
        assert bt_standard(t)
    return v, t


def test(d, ntrials=300, seed=90, hard=0.1):
    rng = Random(seed + d)
    ns = 0
    for _ in range(ntrials):
        y, b = initial(d, rng.randrange(4))
        for k in range(11):
            if not y or max(y) > 10**6:
                break
            if len(y) > 20 or rng.random() < 0.42:
                t = rng.randrange(1, min(len(y) + 1, 19))
                y = y[:t]
                b = b[: Chart.read(y, d).width]
            if len(y) > 1 and y[-1] > 2 and rng.random() < 0.5:
                final = rng.randint(max(2, y[-1] - 8), y[-1])
                while y[-1] > final:
                    ns += 1
                    z, s = descend(y, b, d, 1, check=rng.random() < hard)
                    y = z[: len(y)]
                    b = s[: Chart.read(y, d).width]
            n = rng.randrange(1, 4)
            ns += 1
            y, b = descend(y, b, d, n, check=rng.random() < hard)
    return ns


def pressure(d, N=1600, seed=181):
    from collections import Counter

    rng = Random(seed + d)
    c = Counter()
    for _ in range(N):
        y, b = initial(d, rng.randrange(1, 6))

        def move(y, b, n):
            t = Chart.read(y, d)
            x = len(y) - 1
            r = t.roots[-1]
            a = wy.bad_root(t.a[-1])
            h = t.a[-1][a] if a >= 0 else ()
            if x == r:
                tag = "root"
            elif x == r + 1:
                tag = "pair"
            elif r == a:
                tag = "duplicate"
            elif h[0][1] == r:
                tag = "lowestfirst" if r + 1 == a else "lowest"
            elif h[0][2] > d:
                tag = (
                    "alias" if len(h) > 2 else "secondary" if x in t.sec else "primary"
                )
            else:
                tag = "ordinary"
            hard = rng.random() < 0.08
            v, z = descend(y, b, d, n, check=hard)
            c[tag] += 1
            c["hard" if hard else "pure"] += 1
            return v, z

        for k in range(14):
            if not y:
                break
            if max(y) > 10**5 or len(y) > 23 or rng.random() < 0.35:
                i = rng.randrange(1, min(len(y) + 1, 18))
                y = y[:i]
                b = b[: Chart.read(y, d).width]
                if max(y) > 10**5:
                    break
            if y[-1] > 2 and rng.random() < 0.65:
                final = rng.randint(max(2, y[-1] - 22), y[-1])
                while y[-1] > final:
                    z, s = move(y, b, 1)
                    y = z[: len(y)]
                    b = s[: Chart.read(y, d).width]
            n = rng.randrange(1, 4) if len(y) < 15 and max(y) < 3000 else 1
            y, b = move(y, b, n)
    return c


if __name__ == "__main__":
    import sys

    from full.normal_y import normalize

    for d in (1, 2, 3):
        assert bt_standard(cap(d))
        a, h = d + 3, 1 + (d + 2) * (d + 3) * (d + 7) // 6
        assert normalize(raw(d), shortcuts=False) == (1, a, h, h + 1) + raw(d)[1:]
        print(d, pressure(d) if "--pressure" in sys.argv else test(d))

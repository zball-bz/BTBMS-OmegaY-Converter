"""任意复制点下的第二次数串。见 relay_rows.md。"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations_with_replacement
from random import Random

from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step, reachable

from . import cnf_upper as cn
from . import dormant
from .strong_anchors import I, K


def one(p, d):
    return w.extend((), p, d)


@dataclass(frozen=True, order=True)
class Relay:
    levels: tuple[int, ...]
    copies: int
    inner: tuple[int, ...]
    plus: bool = True

    def __post_init__(self):
        cn._valid(self.levels)
        cn._valid(self.inner)
        if (
            not self.levels
            or self.levels[-1] < 2
            or not self.inner
            or self.inner[0] > self.d
        ):
            raise ValueError("需要非空、可用的次数串")
        if type(self.copies) is not int or self.copies < 0:
            raise ValueError("复制数必须是自然数")
        if type(self.plus) is not bool or not self.plus and not self.inner[-1]:
            raise ValueError("负号版本仅支持正末次")

    @property
    def d(self):
        return self.levels[-1] - 1

    @property
    def head(self):
        return self.levels[:-1]

    @property
    def p(self):
        return len(self.head)

    @property
    def q(self):
        return self.p + self.copies

    def y(self):
        h = one(self.p, self.d + 1)
        head = tuple(one(i, d) for i, d in enumerate(self.head))
        mid = (h,) * (self.copies + 1)
        low = (one(self.p, self.d),) + tuple(
            w.extend(h, i, self.d) for i in range(self.p + 1, self.q + 1)
        )
        tail = tuple(w.extend(h, self.q + i, k) for i, k in enumerate(self.inner, 1))
        last = head + (mid if self.plus else low) + tail
        base = head + mid + tail
        return w.decode(tuple(base[:i] for i in range(len(base))) + (last,), check=True)

    def cost(self, x):
        return cn._letters(x, self.head) + (
            (x - 1, K(x, x) * self.d + K(x, x - 1)),
            (x - 1, K(x, x) * self.d),
        )

    def bt(self):
        r = self.copies
        x = r + 1
        tail = (
            cn._letters(x, self.inner) + ((x - 1, ()),)
            if self.plus
            else cn._letters(x, self.inner[:-1])
            + ((x - 1, K(x, x) * (self.inner[-1] - 1) + I(x)),)
        )
        return cn.bt_diagonal(self.levels, x) + (self.cost(x) + tail,)

    def at(self, bt):
        return self.bt() if bt else self.y()

    def next(self):
        """在本族端点中紧接着的点。"""
        tail = self.inner + (0,) if self.plus else self.inner
        return Relay(self.levels, self.copies, tail)

    def run(self, n):
        if not self.plus:
            return bt_step(self.bt(), n)
        r = self.copies
        b = cn.bt_diagonal(self.levels, r + 1)
        for x in range(r + 1, r + n + 1):
            c = self.cost(x) + cn._letters(x, self.inner)
            if r:
                c += ((r - 1, K(x, x) * (self.d + 1)),)
            b += (c,)
        return b


def identify(bt, t):
    if bt:
        if len(t) < 2 or len(t[-1]) < 3:
            raise ValueError("末列过短")
        r = len(t) - 2
        seq = tuple(h for _, h in t[-1])
        x = r + 1
        split = next((i for i, h in enumerate(seq) if h != K(x, x) * len(h)), None)
        if split is None or split + 2 >= len(seq):
            raise ValueError("找不到首枚非纯双高")
        levels = tuple(len(h) for h in seq[: split + 1])
        plus = not seq[-1]
        inner = tuple(
            len(h) for h in (seq[split + 2 : -1] if plus else seq[split + 2 :])
        )
    else:
        if len(t) < 3:
            raise ValueError("列数过少")
        a = w.encode(t)
        last = a[-1]
        if len(last[-1]) != 3:
            raise ValueError("末格不含两对")
        p, e = last[-1][0][1:]
        h = one(p, e)
        q = next((i for i in range(len(t) - 3, p - 1, -1) if a[-2][i] == h), None)
        if q is None:
            raise ValueError("缺少共同高点")
        levels = tuple(w.degree(v) for v in last[:p]) + (e,)
        plus = last[p] == h
        inner = tuple(w.degree(v) for v in last[q + 1 :])
        r = q - p
    z = Relay(levels, r, inner, plus)
    if z.at(bt) != t:
        raise ValueError("不是本族端点")
    return z


def to_bt(y):
    return identify(False, tuple(y)).bt()


def to_y(b):
    return identify(True, b).y()


class Chart:
    def __init__(self, y, q: Relay, offset=0):
        assert q.plus
        self.q = q
        self.y = y
        self.offset = offset
        a = self.a = w.encode(y)
        self.ps = tuple(map(cn.summary, a))
        self.high = {}
        self.marks = {}
        self.gamma = {}
        d, r = q.d, q.copies
        for j, c in enumerate(a):
            assert self.ps[j] <= q.levels
            for p, h in enumerate(c):
                if h != one(p, d + 1) or not self.last(p):
                    continue
                chain = (p,) + tuple(i for i in range(p + 1, j) if c[i] == h)
                assert j not in self.high and len(chain) <= r + 1
                self.high[j] = chain
                if len(chain) == r + 1:
                    self.marks[j] = chain
            scan = {}
            for i, h in enumerate(c):
                if i not in self.marks:
                    continue
                chain = self.marks[i]
                p = chain[0]
                high = one(p, d + 1)
                if h < w.extend(high, i, 0):
                    continue
                assert len(h) == 3 and h[0] == high[0] and w.root(h) == i
                ds = scan.setdefault(chain, [])
                while ds and ds[-1] < w.degree(h):
                    ds.pop()
                ds.append(w.degree(h))
            for chain, ds in scan.items():
                assert tuple(ds) <= q.inner
                if self.marks.get(j) == chain:
                    assert tuple(ds) < q.inner
            if j in self.marks:
                self.gamma[j] = tuple(scan.get(self.marks[j], ()))

    def last(self, p):
        ps = self.ps[p]
        q = self.q
        return ps != q.levels and cn.first_gap(ps, q.levels) == q.p

    def price(self, x, i, h):
        if not h:
            return ()
        p, k = h[0][1:]
        q = self.q
        d = q.d

        def vec(h):
            return cn.price(h, ((),) * (h[0][1] + 1), (d,))

        def name(t):
            return ((2 * d + 1, t),)

        pre = cn.word(q.head)
        L = ((2 * d, 0),)
        if not self.last(p):
            v = cn.price(h, self.ps, q.levels)
        elif k <= d:
            v = pre + name(p) + vec(h)
        elif len(h) == 2:
            if x in self.marks and self.marks[x][-1] == i:
                v = pre + name(i) + L + cn.word(q.inner)
            else:
                v = pre + ((2 * d + 2, 0),)
        else:
            g = h[1][1]
            assert self.high[g][0] == p
            if g in self.marks:
                v = (
                    pre
                    + name(self.marks[g][-1])
                    + L
                    + cn.price(h[1:], (self.gamma[g],) * (g + 1), q.inner)
                )
            else:
                v = pre + name(g) + vec(h[1:])
        return cn._shift(v, 0, self.offset)

    def check(self, b):
        assert len(b) == len(self.a) + self.offset
        paths = tuple(dormant._column(c, j, self.q.d) for j, c in enumerate(b))
        for x, c in enumerate(self.a):
            for i, h in enumerate(c):
                if not h:
                    continue
                U = self.price(x, i, h)
                t = x + self.offset
                while t > i + self.offset:
                    t = next((r for z, r in paths[t] if z >= U), -1)
                if t != i + self.offset:
                    raise ValueError(("cover", x, i, U, t, self.q, self.y))
        return self


def initial(q: Relay, n, *, check=True):
    assert q.plus
    y = w.step(q.y(), n)
    r, p = q.copies, q.p
    offset = 0
    if not p or not r:
        b = q.run(len(y) - 1 - r)
    else:
        width = len(y) - p
        src = q.run(width - r)
        short = src[:-1] + (src[-1][:-1] + ((0, ()),),)
        if check:
            assert reachable(src, short)
        pos = ((p + width - 1) // width) * width
        offset = pos - p
        b = bt_step(short, pos // width + 1)[: len(y) + offset]
    if check:
        assert b < q.bt() and bt_standard(b)
    return Chart(y, q, offset).check(b), b


def descend(f, b, n, *, check=True):
    y, q = f.y, f.q
    x = len(y) - 1
    if x < 0:
        raise ValueError("需要非空输入")
    z = w.step(y, n)
    t = Chart(z, q, f.offset)
    if not n or y[-1] == 1:
        ans = b[:-1]
    else:
        c = w.bad_root(f.a[-1])
        cost = max(t.price(x, i, t.a[x][i]) for i in range(c, x))
        assert cost < f.price(x, c, f.a[x][c]), (
            f.y,
            q,
            n,
            c,
            cost,
            f.price(x, c, f.a[x][c]),
        )
        cap = dormant._ordinary(b, c + f.offset, cost, q.d, check)
        ans = bt_step(cap, n)
    assert ans < b
    if check:
        assert bt_standard(ans)
    return t.check(ans), ans


def test(maxd=2, heads=2, length=2, copies=2, loops=3, seed=123, hard=0.15):
    from collections import Counter

    C = Counter()
    rng = Random(seed)
    for d in range(1, maxd + 1):
        for a in range(heads + 1):
            for rev in combinations_with_replacement(range(d + 1, d + 3), a):
                levels = rev[::-1] + (d + 1,)
                for r in range(copies + 1):
                    for m in range(1, length + 1):
                        for gamma in combinations_with_replacement(range(d + 1), m):
                            ds = gamma[::-1]
                            for plus in [False, True]:
                                if not plus and not ds[-1]:
                                    continue
                                q = Relay(levels, r, ds, plus)
                                y, b = q.y(), q.bt()
                                assert w.standard(y) and bt_standard(b)
                                assert identify(True, b) == identify(False, y) == q
                                C["pairs"] += 1
                                if not plus:
                                    for n in (1, 2, 3):
                                        t = to_bt(w.step(y, n))
                                        assert bt_step(b, n) < t <= bt_step(b, n + 1)
                                        C["negative"] += 1
                                    continue
                                for _ in range(loops):
                                    n = rng.randrange(4)
                                    assert q.run(n) == bt_step(b, n)
                                    f, t = initial(q, n, check=rng.random() < hard)
                                    C["start"] += 1

                                    def next_step(f, t, n):
                                        hard_now = rng.random() < hard
                                        C["checks"] += int(hard_now)
                                        C["moves"] += 1
                                        try:
                                            return descend(f, t, n, check=hard_now)
                                        except Exception:
                                            print("ERR", q, f.y, n, flush=True)
                                            raise

                                    for i in range(10):
                                        if len(f.y) < 2:
                                            break
                                        if (
                                            len(f.y) > 21
                                            or max(f.y) > 10**11
                                            or rng.random() < 0.18
                                        ):
                                            v = rng.randrange(1, min(18, len(f.y) + 1))
                                            t = t[: f.offset + v]
                                            f = Chart(f.y[:v], q, f.offset).check(t)
                                        if max(f.y) > 10**12:
                                            break
                                        if rng.random() < 0.48 and f.y[-1] > 2:
                                            for _ in range(
                                                rng.randrange(1, min(f.y[-1] - 1, 7))
                                            ):
                                                z, s = next_step(f, t, 1)
                                                t = s[: len(t)]
                                                f = Chart(
                                                    z.y[: len(f.y)], q, f.offset
                                                ).check(t)
                                        f, t = next_step(
                                            f,
                                            t,
                                            rng.randrange(1, 4) if len(f.y) < 14 else 1,
                                        )
        print("degree", d, C, flush=True)
    return C


if __name__ == "__main__":
    import sys

    print(test(*map(int, sys.argv[1:])))


def locate_relay(bt, t, point):
    """point 是 calibrated.locate 的前一复制点。返回不超过 t 的末个第二次数端点及是否相等。"""
    levels, r = point.levels, point.copies
    if not levels or levels[-1] < 2:
        return None, False
    try:
        candidate = identify(bt, t)
    except ValueError:
        pass
    else:
        if (candidate.levels, candidate.copies) == (levels, r):
            return candidate, True
    degrees = ()
    d = levels[-1] - 1
    best = None
    ceiling = len(t[r + 1]) if bt and len(t) > r + 1 else len(t)
    while len(degrees) <= ceiling:
        lo, hi = -1, 1 + (degrees[-1] if degrees else d)
        while lo + 1 < hi:
            k = (lo + hi) // 2
            z = Relay(levels, r, degrees + (k,), k == 0)
            if z.at(bt) <= t:
                lo = k
            else:
                hi = k
        if lo < 0:
            return best, False
        degrees += (lo,)
        z = Relay(levels, r, degrees)
        hi = z.at(bt)
        if hi == t:
            return z, True
        if hi > t:
            z = Relay(levels, r, degrees, False)
            return z, z.at(bt) == t
        best = z
    raise ArithmeticError("输入未落在指定复制区间内")

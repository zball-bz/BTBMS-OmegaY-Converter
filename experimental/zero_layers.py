"""任意复制点下的多裸付款。"""

from dataclasses import dataclass
from itertools import accumulate
from random import Random

from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step, reachable

from . import cnf_upper as cn
from . import relay_rows, subrelay
from .diagonal import Point
from .strong_anchors import I, K


@dataclass(frozen=True, order=True)
class LayerZero:
    levels: tuple
    copies: int
    m: int
    degree = grade = 0
    plus = True

    def __post_init__(self):
        parent = Point(self.levels, self.copies)
        if (
            not parent.levels
            or parent.levels[-1] < 1
            or type(self.m) is not int
            or self.m < 1
        ):
            raise ValueError("需要正末次和至少两裸")

    @property
    def d(self):
        return self.levels[-1] - 1

    @property
    def head(self):
        return self.levels[:-1]

    @property
    def inner(self):
        return (0,) * self.m

    @property
    def p(self):
        return len(self.head) + int(bool(self.d))

    @property
    def q(self):
        return self.p + self.copies

    def bt(self):
        r = self.copies
        x = r + 1
        return cn.bt_diagonal(self.levels, x) + (
            cn._letters(x, self.head)
            + ((r, K(x, x) * self.d + K(x, r)),)
            + ((r, ()),) * (self.m + 1),
        )

    def at(self, bt):
        return self.bt() if bt else self.y()

    def run(self, n):
        return bt_step(self.bt(), n)

    def raw(self):
        if not self.d:
            return w.step(Point(self.levels, self.copies + 1).y(), self.m)
        t = Point(self.levels, self.copies).y()
        t = (1,) + tuple(accumulate(t, initial=1))[1:]
        v = 2 * t[-1] - t[-2] - (self.copies + 1) * self.d
        a = list(w.encode(t + (v,), check=False))
        u = a[-1][self.q]
        assert w.root(u) == self.q and w.degree(u) == 1
        for j in range(self.m):
            a.append(a[-1] + (w.extend(u, len(a) - 1, 0),))
        return w.decode(tuple(a), check=False)

    def y(self):
        if not self.d:
            return self.raw()
        u = Point(self.levels, self.copies).y()
        return u + (u[-1] + 1,) + self.raw()[1:]

    def next(self):
        return LayerZero(self.levels, self.copies, self.m + 1)


class High(subrelay.Chart):
    def price(self, x, i, h):
        if not h:
            return ()
        p, k = h[0][1:]
        q = self.q
        if (
            self.last(p)
            and not (self.fold and p == self.start[x])
            and not (k == q.d + 1 and len(h) == 2)
        ):
            t = h if not q.copies else h[1:] if k == q.d + 1 else ()
            if t:
                s, j = t[0][1:]
                if self.tab[x, s][0] == s and (
                    not q.copies or len(self.high[s]) == q.copies
                ):
                    n = (
                        0
                        if not j
                        else q.m
                        if len(t) == 2
                        else len(self.gamma[t[1][1]]) + 1
                    )
                    return (
                        cn.word(q.head) + ((2 * q.d + 1, self.idx[s]),) + ((0, 0),) * n
                    )
        return super().price(x, i, h)


class Low(relay_rows.Chart):
    fold = False

    def __init__(self, y, q, offset=0):
        super().__init__(y, q, offset)
        self.width = len(self.a) + offset
        self.start = []
        self.idx = tuple(range(offset, self.width))
        for i, c in enumerate(self.a):
            if not any(c):
                b = i
            self.start.append(b)

    def price(self, x, i, h):
        if not h or not self.last(h[0][1]):
            return super().price(x, i, h)
        t = super().price(x, i, h)
        j = self.q.p + 1
        if len(t) > j:
            return t[:j] + t[j + 1 :]
        return t

    def covers(self, b):
        return self.check(b)


def chart(y, q, offset=0):
    return (High if q.d else Low)(y, q, offset)


def initial(q, n, check=True):
    y = w.step(q.raw(), n, check=False)
    r, a = q.copies, len(q.head)
    offset = 0
    if not a or not r:
        b = q.run(len(y) - 1 - r - int(bool(r and q.d)))
    else:
        width = len(y) - q.p
        src = q.run(width - r)
        short = src[:-1] + (src[-1][:-1] + ((0, ()),),)
        if check:
            assert reachable(src, short)
        pos = ((q.p + width - 1) // width) * width
        offset = pos - q.p
        b = bt_step(short, pos // width + 1)[: len(y) + offset]
    assert b < q.bt()
    if check:
        assert bt_standard(b)
    return chart(y, q, offset).covers(b), b


def descend(f, b, n, check=True):
    y, q = f.y, f.q
    x = len(y) - 1
    r = f.start[x]
    z = w.step(y, n, check=False)
    t = chart(z, q, f.offset)
    if f.fold and x == r:
        ans = b
    elif not n or x <= r + int(f.fold):
        ans = b[:-1]
    else:
        p = w.bad_root(f.a[x])
        if f.fold and p == r:
            cost = ()
        else:
            cost = max(t.price(x, i, t.a[x][i]) for i in range(p, x))
            if q.d and x in f.marks:
                cost += ((2 * q.d, 0),) * (n - 1)
            if f.fold and p == r + 1:
                cost = max(cost, ((1, -1),))
            assert cost < f.price(x, p, f.a[x][p]), (
                f.y,
                q,
                n,
                p,
                cost,
                f.price(x, p, f.a[x][p]),
            )
        cap = subrelay.dormant._ordinary(b, f.idx[p], cost, q.d, check)
        ans = bt_step(cap, n)
    assert ans < b or ans == b and x == r and f.fold
    if check:
        assert bt_standard(ans)
    return t.covers(ans), ans


def test(N=18, seed=18):
    ra = Random(seed)
    cnt = 0
    terms = 0
    for d in range(4):
        for levels in ((d + 1,), (d + 2, d + 1), (d + 1, d + 1), (d + 2, d + 1, d + 1)):
            for r in range(4):
                for m in (1, 2, 3):
                    q = LayerZero(levels, r, m)
                    assert q.y() == normalize(q.raw(), shortcuts=False), (
                        q,
                        q.y(),
                        normalize(q.raw()),
                    )
                    assert bt_standard(q.bt())
                    terms += 1
                    for _ in range(N):
                        f, b = initial(q, ra.randrange(3), check=ra.random() < 0.2)
                        for k in range(9):
                            if not f.y:
                                break
                            if len(f.y) > 24 or max(f.y) > 10**10 or ra.random() < 0.3:
                                t = ra.randrange(1, min(20, len(f.y) + 1))
                                f = chart(f.y[:t], q, f.offset)
                                b = b[: f.width]
                            if max(f.y) > 10**12:
                                break
                            if f.y[-1] > 2 and ra.random() < 0.4:
                                for p in range(ra.randrange(1, min(f.y[-1], 6))):
                                    a, c = descend(f, b, 1, ra.random() < 0.1)
                                    f = chart(a.y[: len(f.y)], q, f.offset)
                                    b = c[: f.width]
                                    cnt += 1
                            f, b = descend(
                                f, b, ra.choice([1, 1, 2]), ra.random() < 0.1
                            )
                            cnt += 1
        print("done", d, terms, cnt, flush=True)
    return terms, cnt


@dataclass(frozen=True)
class Top:
    levels: tuple
    copies: int

    def __post_init__(self):
        Point(self.levels, self.copies)
        if not self.levels or self.levels[-1] < 2:
            raise ValueError("星号上端要求末次至少为二")

    def bt(self):
        q = LayerZero(self.levels, self.copies, 1)
        b = q.bt()
        r = self.copies
        return b[:-1] + (b[-1][:-2] + ((r, I(r + 1)),),)

    def y(self):
        q = LayerZero(self.levels, self.copies, 1)
        t = q.raw()
        a = w.encode(t, check=False)
        z = a[-1][:-1] + (a[-2][q.q],)
        y = w.decode(a[:-1] + (z,), check=False)
        return q.y()[:-1] + (y[-1],)

    def at(self, bt):
        return self.bt() if bt else self.y()


def identify(bt, t):
    from full.calibrated import locate

    point, hit = locate(bt, t, check=False)
    if not point.levels or point.levels[-1] < 1 or hit:
        raise ValueError("非本族")
    d = point.levels[-1] - 1
    if d:
        top = Top(point.levels, point.copies)
        if t == top.at(bt):
            return top
    if bt:
        m = len(t[-1]) - len(point.levels) - 1
    else:
        m = len(t) - len(LayerZero(point.levels, point.copies, 1).y()) + 1
    q = LayerZero(point.levels, point.copies, m)
    if q.at(bt) != t:
        raise ValueError("无法按全式回读")
    return q


def to_y(t):
    return identify(True, t).y()


def to_bt(y):
    return identify(False, tuple(y)).bt()


def locate_bare(bt, t, point):
    if not point.levels or not point.levels[-1]:
        return None, False
    if LayerZero(point.levels,point.copies,1).at(bt)>t:return None,False
    if point.levels[-1] > 1:
        x = Top(point.levels, point.copies)
        if x.at(bt) <= t:
            return x, x.at(bt) == t
    r = point.copies
    lo = 0
    hi = 1 + (len(t[r + 1]) if bt and len(t) > r + 1 else len(t))
    while lo + 1 < hi:
        m = (lo + hi) // 2
        if LayerZero(point.levels, r, m).at(bt) <= t:
            lo = m
        else:
            hi = m
    if not lo:
        return None, False
    x = LayerZero(point.levels, r, lo)
    return x, x.at(bt) == t


def endpoints(depth=4):
    from itertools import combinations_with_replacement

    n = 0
    for a in range(1, 4):
        for ds in combinations_with_replacement(range(1, depth + 1), a):
            levels = ds[::-1]
            for r in range(4):
                u = Point(levels, r)
                top = Top(levels, r) if levels[-1] > 1 else Point(levels, r + 1)
                for m in range(1, 4):
                    term = LayerZero(levels, r, m)
                    assert bt_standard(term.bt()) and w.standard(term.y())
                    for bt in (True, False):
                        assert identify(bt, term.at(bt)) == term and locate_bare(
                            bt, term.at(bt), u
                        ) == (term, True)
                    n += 1
                    assert w.step(top.y(), m) == term.y()
                    assert bt_step(top.bt(), m + 1) == term.bt()
                if levels[-1] > 1:
                    assert bt_standard(top.bt()) and w.standard(top.y())
                    for bt in (True, False):
                        assert identify(bt, top.at(bt)) == top and locate_bare(
                            bt, top.at(bt), u
                        ) == (top, True)
                    n += 1
    return n


if __name__ == "__main__":
    print(endpoints())
    print(test())

"""可变活动次数以下的混合第二次数串。"""

from __future__ import annotations

from dataclasses import dataclass

from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step, reachable

from . import active_cover as ac
from . import cnf_upper as cn
from . import dormant
from .active_points import Active
from .strong_anchors import I, K


@dataclass(frozen=True, order=True)
class Cascade:
    levels: tuple[int, ...]
    copies: int
    grade: int
    inner: tuple[int, ...]
    plus: bool = True

    def __post_init__(self):
        base = self.base
        cn._valid(self.inner)
        if (
            self.grade >= base.d
            or not self.inner
            or self.inner[0] > self.grade
            or not self.plus
            and self.inner[-1] == 0
        ):
            raise ValueError("档号或内次数不适用")

    @property
    def base(self):
        return Active(self.levels, self.copies, self.grade)

    @property
    def d(self):
        return self.levels[-1] - 1

    @property
    def q(self):
        return len(self.levels) + self.copies

    @property
    def head(self):
        return self.levels[:-1]

    @property
    def degree(self):
        return self.grade

    def raw(self):
        t = self.base.raw()
        a = list(w.encode(t, check=False))
        c = a[-1]
        h = c[self.q]
        assert w.root(h) == self.q and w.degree(h) == self.grade + 1
        for e in self.inner:
            c = c + (w.extend(h, len(a) - 1, e),)
            a.append(c)
        if not self.plus:
            a[-1] = (
                c[: self.q]
                + (
                    w.extend(
                        h[:-2] + (w.END,) if len(h) > 2 else (), self.q, self.grade
                    ),
                )
                + c[self.q + 1 :]
            )
        return w.decode(tuple(a), check=False)

    def y(self):
        return self.base.y()[: -len(self.base.raw()) + 1] + self.raw()[1:]

    def bt(self):
        b = self.base.bt()
        x = len(b) - 1
        tail = (
            cn._letters(x, self.inner) + ((x - 1, ()),)
            if self.plus
            else cn._letters(x, self.inner[:-1])
            + ((x - 1, K(x, x) * (self.inner[-1] - 1) + I(x)),)
        )
        return b[:-1] + (b[-1][:-1] + tail,)

    def at(self, bt):
        return self.bt() if bt else self.y()

    def run(self, n):
        return bt_step(self.bt(), n)


def gate(q, high, s):
    h = w.extend((), high[0], q.d + 1) if high else ()
    return w.extend(h, s, q.grade + 1)


class Chart(ac.Chart):
    def __init__(self, y, q, offset=0):
        super().__init__(y, q, offset)
        a = self.a
        self.paid = {}
        self.gamma = {}
        for j, c in enumerate(a):
            scan = {}
            for i, h in enumerate(c):
                if not h:
                    continue
                if i in self.paid:
                    v, U = self.paid[i]
                    assert h < U, ("rich-out", q, y, i, j, U, h)
                    if h >= w.extend(U, i, 0):
                        assert len(h) == len(U) + 1 and w.root(h) == i
                        ds = scan.setdefault(v, [])
                        e = w.degree(h)
                        while ds and ds[-1] < e:
                            ds.pop()
                        ds.append(e)
                if not self.live(i, j) or j in self.marks and self.marks[j] == i:
                    continue
                if q.copies:
                    if i not in self.high or len(self.high[i]) != q.copies:
                        continue
                    high = self.high[i]
                else:
                    if not self.last(i):
                        continue
                    high = None
                U = gate(q, high, i)
                assert h <= U, ("rich-big", y, i, j, w.pairs(h), w.pairs(U))
                if h == U:
                    assert j not in self.paid
                    self.paid[j] = i, U
            for v, ds in scan.items():
                assert tuple(ds) <= q.inner, ("rich-sum", q, y, j, v, ds)
            if j in self.paid:
                v, U = self.paid[j]
                self.gamma[j] = tuple(scan.get(v, ()))
                assert self.gamma[j] < q.inner, ("rich-hig", q, y, j, v, self.gamma[j])

    def price(self, x, i, h):
        if not h:
            return ()
        p, k = h[0][1:]
        q = self.q
        d = q.d
        if (
            self.last(p)
            and not (self.fold and p == self.start[x])
            and not (k == d + 1 and len(h) == 2)
        ):
            if not q.copies:
                t = h
            elif k <= d:
                t = ()
            else:
                t = h[1:]
            if t:
                v, m = t[0][1:]
                b, j = self.tab[x, v]
                if (
                    b == v
                    and (not q.copies or len(self.high[v]) == q.copies)
                    and m == q.grade + 1
                ):
                    fixed = cn.word(q.head) + (
                        (2 * d + 1, self.idx[v]),
                        (2 * q.grade, 0),
                    )
                    if len(t) == 2:
                        return fixed + cn.word(q.inner)
                    g = t[1][1]
                    assert self.paid[g][0] == v
                    vec = cn.price(t[1:], (self.gamma[g],) * (g + 1), q.inner)
                    return fixed + tuple(
                        (e, self.idx[g] if e % 2 else g) for e, g in vec
                    )
        return super().price(x, i, h)


def initial(q, n, check=True):
    r, a = q.copies, len(q.head)
    y = w.step(q.raw(), n, check=False)
    offset = 0
    if not a or not r:
        b = q.run(len(y) - 1 - r - int(bool(r)))
    else:
        width = len(y) - a - 1
        src = q.run(width - r)
        short = src[:-1] + (src[-1][:-1] + ((0, ()),),)
        if check:
            assert reachable(src, short)
        pos = ((a + width) // width) * width
        offset = pos - a - 1
        b = bt_step(short, pos // width + 1)[: len(y) + offset]
    assert b < q.bt()
    if check:
        assert bt_standard(b)
    return Chart(y, q, offset).covers(b), b


def descend(f, b, n, *, check=True):
    y, q = f.y, f.q
    x = len(y) - 1
    r = f.start[x]
    z = w.step(y, n, check=False)
    t = Chart(z, q, f.offset)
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
            if x in f.marks:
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
        cap = dormant._ordinary(b, f.idx[p], cost, q.d, check)
        ans = bt_step(cap, n)
    assert ans < b or ans == b and x == r and f.fold
    if check:
        assert bt_standard(ans)
    return t.covers(ans), ans


@dataclass(frozen=True, order=True)
class Crest:
    levels: tuple[int, ...]
    copies: int
    grade: int

    def __post_init__(self):
        if self.grade >= self.base.d:
            raise ValueError("需要 1≤k<d")

    @property
    def base(self):
        return Active(self.levels, self.copies, self.grade)

    def bt(self):
        b = self.base.bt()
        x = len(b) - 1
        return b[:-1] + (b[-1][:-2] + ((x - 1, K(x, x) * self.grade + I(x)),),)

    def raw(self):
        t = self.base.raw()
        a = w.encode(t, check=False)
        c = a[-1]
        return w.decode(a + (c + (c[-2],),), check=False)

    def y(self):
        return self.base.y() + (self.raw()[-1],)

    def at(self, bt):
        return self.bt() if bt else self.y()


def identify(bt, t):
    from full.calibrated import locate

    from .active_points import locate_active

    point, direct = locate(bt, t, check=False)
    k, hit = locate_active(bt, t, point)
    if direct or hit or not k or k >= point.levels[-1] - 1:
        raise ValueError("不在低活动次数之后的端点上")
    base = Active(point.levels, point.copies, k)
    if bt:
        seq = t[-1][len(base.head) + 2 :]
        if not seq:
            ans = Crest(point.levels, point.copies, k)
        else:
            plus = not seq[-1][1]
            ds = tuple(len(h) for _, h in (seq[:-1] if plus else seq))
            ans = Cascade(point.levels, point.copies, k, ds, plus)
    else:
        if len(t) <= len(base.y()) or t[: len(base.y())] != base.y():
            raise ValueError("活动前缀不符")
        candidate = base.raw() + t[len(base.y()) :]
        a = w.encode(candidate, check=False)
        q = len(point.levels) + point.copies
        U = a[q + 2][q]
        last = a[-1]
        if last[-1] == U:
            ans = Crest(point.levels, point.copies, k)
        else:
            ds = tuple(w.degree(h) for h in last[q + 2 :])
            ans = Cascade(point.levels, point.copies, k, ds, last[q] == U)
    if ans.at(bt) != t:
        raise ValueError("回读不符")
    return ans


def to_y(b):
    return identify(True, b).y()


def to_bt(y):
    return identify(False, tuple(y)).bt()


def locate_cascade(bt, t, point, k):
    if not k or k >= point.levels[-1] - 1:
        return None, False
    top = Crest(point.levels, point.copies, k)
    entry = top.at(bt)
    if t >= entry:
        return top, t == entry
    ds = ()
    best = None
    limit = len(t[point.copies + 1]) if bt and len(t) > point.copies + 1 else len(t)
    while len(ds) <= limit:
        lo, hi = -1, (ds[-1] if ds else k) + 1
        while lo + 1 < hi:
            j = (lo + hi) // 2
            if Cascade(point.levels, point.copies, k, ds + (j,), j == 0).at(bt) <= t:
                lo = j
            else:
                hi = j
        if lo < 0:
            return best, False
        ds += (lo,)
        z = Cascade(point.levels, point.copies, k, ds)
        now = z.at(bt)
        if now == t:
            return z, True
        if now > t:
            z = Cascade(point.levels, point.copies, k, ds, False)
            return z, z.at(bt) == t
        best = z
    raise ArithmeticError("复制区间或活动次数不相符")

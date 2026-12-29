"""一枚外名后至少两裸。见 zero_relay.md。"""

from dataclasses import dataclass
from random import Random

from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step

from . import active_zero, ridge, subrelay
from .strong_anchors import K


@dataclass(frozen=True)
class Zero:
    d: int
    m: int
    copies = degree = grade = 0
    head = ()

    def __post_init__(self):
        if (
            type(self.d) is not int
            or self.d < 0
            or type(self.m) is not int
            or self.m < 1
        ):
            raise ValueError("需要 d≥0，m≥1（末裸数为 m+1）")

    @property
    def levels(self):
        return (self.d + 1,)

    @property
    def inner(self):
        return (0,) * self.m

    def bt(self):
        return ((), ((0, K(1, 1) * self.d + K(1, 0)),) + ((0, ()),) * (self.m + 1))

    def raw(self):
        if not self.d:
            return (1,) + tuple((1 << i) - 1 for i in range(2, self.m + 3))
        tab = list(w.encode(active_zero.y(self.d), check=False))
        h = w.extend((), 1, 1)
        for j in range(self.m):
            tab.append(tab[-1] + (w.extend(h, len(tab) - 1, 0),))
        return w.decode(tuple(tab), check=False)

    def y(self):
        if not self.d:
            return self.raw()
        return active_zero.point(self.d) + self.raw()[4:]

    def at(self, bt):
        return self.bt() if bt else self.y()

    def run(self, n):
        return bt_step(self.bt(), n)


class Chart(subrelay.Chart):
    def __init__(self, y, q, offset=0):
        if q.d:
            super().__init__(y, q, offset)
        else:
            self.q = q
            self.y = y
            self.offset = 0
            self.fold = False
            self.a = w.encode(y)
            self.idx = tuple(range(len(y)))
            self.width = len(y)
            self.start = []
            self.marks = {}
            self.rates = ridge.rates(self.a, 0)
            for i, c in enumerate(self.a):
                if not any(c):
                    r = i
                self.start.append(r)

    def price(self, x, i, h):
        if not h:
            return ()
        p, k = h[0][1:]
        d = self.q.d
        if d == 0:
            n = 0 if not k else self.q.m if len(h) == 2 else self.rates[p, h[1][1]]
            return ((1, p),) + ((0, 0),) * n
        if self.marks.get(x) == i:
            return ((2 * d + 1, i),)
        a, b = self.tab[x, p]
        if a == p:
            n = (
                0
                if not k
                else self.q.m
                if len(h) == 2
                else len(self.gamma[h[1][1]]) + 1
            )
            return ((2 * d + 1, p),) + ((0, 0),) * n
        return super().price(x, i, h)


def initial(q, n):
    y = w.step(q.raw(), n, check=False)
    b = q.run(len(y) - 1)
    return Chart(y, q).covers(b), b


def descend(f, b, n, check=True):
    x = len(f.y) - 1
    z = w.step(f.y, n, check=False)
    t = Chart(z, f.q)
    if not n or f.y[-1] == 1:
        return t.covers(b[:-1]), b[:-1]
    c = w.bad_root(f.a[-1])
    price = max(t.price(x, i, t.a[x][i]) for i in range(c, x))
    if x in f.marks:
        price += ((2 * f.q.d, 0),) * (n - 1)
    assert price < f.price(x, c, f.a[x][c]), (
        f.y,
        c,
        n,
        price,
        f.price(x, c, f.a[x][c]),
    )
    source = subrelay.dormant._ordinary(b, c, price, f.q.d, check)
    answer = bt_step(source, n)
    if check:
        assert bt_standard(answer) and answer < b
    return t.covers(answer), answer


def identify(bt, t):
    if bt:
        if len(t) != 2 or len(t[1]) < 3:
            raise ValueError("末列太短")
        q = Zero(len(t[1][0][1]) - 1, len(t[1]) - 2)
    else:
        if len(t) < 3:
            raise ValueError("至少三列")
        q = Zero(0, len(t) - 2) if t[1] == 3 else Zero(t[1] - 3, len(t) - 6)
    if q.at(bt) != t:
        raise ValueError("不是本族端点")
    return q


def to_bt(y):
    return identify(False, tuple(y)).bt()


def to_y(b):
    return identify(True, b).y()


def test(d, m, N=120, seed=9701):
    q = Zero(d, m)
    assert q.y() == normalize(q.raw(), shortcuts=False) and w.standard(q.y())
    assert bt_standard(q.bt()) and to_y(q.bt()) == q.y() and to_bt(q.y()) == q.bt()
    rng = Random(seed + d * 100 + m)
    nn = 0
    for _ in range(N):
        f, b = initial(q, rng.randrange(4))
        for j in range(10):
            if not f.y:
                break
            if len(f.y) > 18 or max(f.y) > 10**10 or rng.random() < 0.25:
                u = rng.randrange(1, min(len(f.y) + 1, 20))
                f = Chart(f.y[:u], q)
                b = b[:u]
            if max(f.y) > 10**11:
                break
            if f.y[-1] > 2 and rng.random() < 0.55:
                for _ in range(rng.randrange(1, min(f.y[-1], 8))):
                    z, c = descend(f, b, 1, rng.random() < 0.1)
                    f = Chart(z.y[: len(f.y)], q)
                    b = c[: len(b)]
                    nn += 1
            n = rng.choice([1, 1, 2, 3])
            f, b = descend(f, b, n, rng.random() < 0.1)
            nn += 1
    return nn


def locate_zero(bt, t, d):
    """在单枚 K 至 K,I 的半开区间中，取不超过 t 的最后一个 m≥1 端点。"""
    lo, hi = 0, len(t[1]) + 1 if bt and len(t) > 1 else len(t) + 1
    while lo + 1 < hi:
        m = (lo + hi) // 2
        if Zero(d, m).at(bt) <= t:
            lo = m
        else:
            hi = m
    if not lo:
        return None, False
    z = Zero(d, lo)
    return z, z.at(bt) == t


if __name__ == "__main__":
    print(sum(test(d, m, 180) for d in range(5) for m in (1, 2, 3, 4, 6)))

"""不加首空根、仅换活动门槛的覆盖反例。参见 active_front.md §1。"""

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step

from . import cnf_upper as cn
from . import dormant
from .strong_anchors import K


def step(y, n=1):
    return wy.step(y, n)


def witness():
    y = (1, 5, 34, 63)
    assert wy.standard(y)
    a = step(y[:-1] + (59,), 2)
    assert a[6] >= 14789
    w = a[:6] + (14789,)
    u = step(w)
    v = step(u)
    assert v[-1] == 162480
    x = v[:-1] + (14755,)
    z = step(x)[:8]
    assert z == (1, 5, 34, 58, 225, 1592, 14787, 14754)
    return u, x, z, step(z)


class OldPrice:
    def __init__(self, y):
        self.a = wy.encode(y)
        self.ps = tuple(cn.summary(c) for c in self.a)
        self.mark = {}
        for g, c in enumerate(self.a):
            for i, h in enumerate(c):
                if self.last(i) and h == wy.extend((), i, 2):
                    q = next(k for k, v in enumerate(c) if v == wy.extend((), k, 3))
                    self.mark[g] = i, wy.extend((), q, 0)

    def last(self, i):
        return self.ps[i] != (3, 2) and cn.first_gap(self.ps[i], (3, 2)) == 1

    def active(self, i, j):
        return any(
            owner == i and (g == j or g < j and self.a[j][g] >= h)
            for g, (owner, h) in self.mark.items()
        )

    def price(self, j, h):
        if not h:
            return ()
        i, k = h[0][1:]
        if not self.last(i):
            return cn.price(h, self.ps, (3, 2))
        ans = ((6, 0),)
        if k == 2:
            return ans + ((3, i),)
        for s, v in enumerate(self.a[j][: i + 1]):
            if not self.last(s) or not v or v[0][1] != s:
                continue
            if self.active(s, j):
                ans = ((6, 0), (3, s))
            if s < i and v[0][2] == 1:
                ans += ((2, 0),)
        return ans + cn.price(h, ((),) * (i + 1), (1,))

    def check(self, b):
        assert bt_standard(b) and len(b) == len(self.a)
        paths = tuple(dormant._column(c, x, 1) for x, c in enumerate(b))
        for j, c in enumerate(self.a):
            for i, h in enumerate(c):
                if not h:
                    continue
                q = self.price(j, h)
                t = j
                while t > i:
                    t = next((p for v, p in paths[t] if v >= q), -1)
                if t != i:
                    return j, i, q
        return None


def advance(y, b):
    c = OldPrice(y)
    assert c.check(b) is None
    a = wy.bad_root(c.a[-1])
    v = step(y)
    nxt = OldPrice(v)
    x = len(y) - 1
    q = max(nxt.price(x, h) for h in nxt.a[x][a:])
    assert q < c.price(x, c.a[x][a])
    t = dormant._ordinary(b, a, q, 1, True)
    bnew = bt_step(t, 1)
    assert bt_standard(bnew) and bnew < b
    return v, bnew


def audit():
    u, x, z, y = witness()
    b = ((),) + tuple(
        ((i - 1, K(i, i) * 3), (i - 1, K(i, i) + K(i, i - 1)), (i - 1, K(i, i)))
        for i in range(1, 7)
    )
    t, c = advance(u, b)
    assert OldPrice(t).check(c) is None
    t, e = advance(x, c)
    assert OldPrice(t).check(e) is None
    t, f = advance(z, e[:8])
    assert t == y
    c = OldPrice(z)
    assert c.price(6, c.a[6][4]) == ((6, 0), (2, 0))
    failure = OldPrice(t).check(f)
    assert failure == (9, 7, ((6, 0), (2, 0), (2, 0)))
    return failure


if __name__ == "__main__":
    print(audit())

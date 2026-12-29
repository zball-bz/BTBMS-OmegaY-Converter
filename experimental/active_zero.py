"""最低次数的主辅点。"""

from random import Random

from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step

from . import cnf_upper as cn
from . import dormant as dm
from . import ledge_alias as la
from . import ledge_ceiling as ceil
from .strong_anchors import I, K


def y(d):
    return (1, 2, d + 5, d + 8)


def b(d):
    return ((), ((0, K(1, 1) * d + I(1) * 2),))


def initial(d, n):
    z = w.step(y(d), n, check=False)
    t = bt_step(b(d), n + 1)
    v = t[:-1] + (t[-1][:-1] + ((0, ()),),)
    ans = bt_step(v, len(z) - 1)
    return z, ans


class Chart(ceil.Chart):
    @classmethod
    def read(cls, y, d):
        a, marked, users = la.profile(y, d)
        slots = []
        for j, c in enumerate(a):
            pos = []
            active = cnt = 0
            for s, h in enumerate(c):
                live = bool(h and h[0][1] == s and la.live(s, j, a, users))
                if live:
                    assert w.degree(h) in (0, d + 1)
                    active += 1
                    cnt = 0
                pos.append((active, cnt, live))
                if h and h[0][1:] == (s, d):
                    cnt += 1
            slots.append(tuple(pos))
        return cls(a, d, marked, tuple(slots))

    def price(self, x, h):
        if not h:
            return ()
        p, k = h[0][1:]
        a, t, active = self.slots[x][p]
        j = ((2 * self.d + 1, -1),) * a
        if active:
            assert len(h) == 2 and k in (0, self.d + 1)
            return j
        return j + ((2 * self.d, 0),) * t + cn.price(h, ((),) * (p + 1), (self.d,))


def descend(y, b, d, n, check=True):
    c = Chart.read(y, d)
    assert c.covers(b)
    if check:
        assert bt_standard(b)
    if y[-1] == 1 or not n:
        return y[:-1], b[:-1]
    z = w.step(y, n, check=False)
    t = Chart.read(z, d)
    a = w.bad_root(c.a[-1])
    x = len(y) - 1
    W = max(t.price(x, h) for h in t.a[x][a:])
    if x in c.high:
        W += ((2 * d, 0),) * (n - 1)
    assert W < c.price(x, c.a[-1][a]), ("payment", y, W, c.price(x, c.a[-1][a]))
    src = dm._ordinary(b, a, W, d, check)
    out = bt_step(src, n)
    assert t.covers(out), ("coverage", y, n, z)
    if check:
        assert bt_standard(out) and out < b
    return z, out


def test(d, N=500):
    ran = Random(3232 + d)
    i = 0
    for _ in range(N):
        u, f = initial(d, ran.randrange(1, 6))
        for j in range(12):
            if not u:
                break
            if len(u) > 20 or max(u) > 1000000 or ran.random() < 0.32:
                n = ran.randrange(1, min(len(u) + 1, 16))
                u = u[:n]
                f = f[:n]
            if max(u) > 10**7:
                break
            if u[-1] > 2 and ran.random() < 0.5:
                for _ in range(ran.randrange(1, min(u[-1] - 1, 12))):
                    a, c = descend(u, f, d, 1, ran.random() < 0.12)
                    u = a[: len(u)]
                    f = c[: len(f)]
                    i += 1
            u, f = descend(u, f, d, ran.randrange(1, 4), ran.random() < 0.12)
            i += 1
    return i


def point(d):
    if type(d) is not int or d < 1:
        raise ValueError("需要 d≥1")
    return (1, d + 3, d + 4, 2, d + 5, d + 8)


def to_bt(word):
    word = tuple(word)
    if len(word) != 6 or point(word[1] - 3) != word:
        raise ValueError("不在最低活动档")
    return b(word[1] - 3)


def to_y(table):
    if len(table) != 2 or len(table[1]) != 1:
        raise ValueError("不在最低活动档")
    d = len(table[1][0][1]) - 2
    if d < 1 or b(d) != table:
        raise ValueError("不在最低活动档")
    return point(d)


if __name__ == "__main__":
    from full.normal_y import normalize

    for d in range(1, 5):
        assert to_y(b(d)) == normalize(y(d)) == point(d)
        assert to_bt(point(d)) == b(d)
        print(d, test(d, 100))

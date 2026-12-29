"""V_d 及所有孤立顶标分支的活跃老名定价。见 ledge_ceiling.md。"""

from dataclasses import dataclass

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step

from . import cnf_upper as cn
from . import dormant, ledge_alias
from .strong_anchors import K


def cap(d):
    if type(d) is not int or d < 1:
        raise ValueError("需要正次数")
    return ((), ((0, K(1, 1) * d + K(1, 0)), (0, K(1, 1) * d), (0, ())))


def initial(d, m):
    y = wy.step(ledge_alias.raw(d), m, check=False)
    return y, bt_step(cap(d), len(y) - 1)


@dataclass
class Chart:
    a: tuple
    d: int
    high: dict
    slots: tuple

    @classmethod
    def read(cls, y, d):
        a, source, users = ledge_alias.profile(y, d)
        slot = []
        for x, c in enumerate(a):
            j = -1
            cnt = 0
            seen = []
            for i, h in enumerate(c):
                if i in source and h:
                    assert len(h) == 2 and wy.degree(h) == 0 and not any(a[h[0][1]])
                if h and h[0][1] == i:
                    if ledge_alias.live(i, x, a, users):
                        j = i
                        cnt = 0
                seen.append((j, cnt))
                if h and h[0][1:] == (i, d):
                    cnt += 1
            slot.append(tuple(seen))
        return cls(a, d, source, tuple(slot))

    def price(self, x, h):
        if not h:
            return ()
        p, k = h[0][1:]
        d = self.d
        if k == d + 1:
            assert self.high[x] == p and len(h) == 2
            return ((2 * d + 1, p),)
        j, n = self.slots[x][p]
        pre = () if j < 0 else ((2 * d + 1, j),)
        ordinary = cn.price(h, ((),) * (p + 1), (d,))
        return pre + ((2 * d, 0),) * n + ordinary

    def covers(self, b):
        if len(b) != len(self.a):
            return False
        paths = tuple(dormant._column(c, x, self.d) for x, c in enumerate(b))
        for x, c in enumerate(self.a):
            if b[x] and not b[x][0][1]:
                return False
            for i, h in enumerate(c):
                if not h:
                    continue
                price = self.price(x, h)
                t = x
                while t > i:
                    t = next((q for w, q in paths[t] if w >= price), -1)
                if t != i:
                    return False
        return True


def descend(y, b, d, n, *, check=True):
    c = Chart.read(y, d)
    if check:
        assert bt_standard(b) and c.covers(b)
    if not y or y[-1] == 1 or n == 0:
        v, t = y[:-1], b[:-1]
    else:
        v = wy.step(y, n, check=False)
        a = wy.bad_root(c.a[-1])
        new = Chart.read(v, d)
        x = len(y) - 1
        ticket = max(new.price(x, h) for h in new.a[x][a:])
        if x in c.high:
            ticket += ((2 * d, 0),) * (n - 1)
        assert ticket < c.price(x, c.a[x][a])
        w = dormant._ordinary(b, a, ticket, d, check)
        t = bt_step(w, n)
        if check:
            assert new.covers(t)
    if check:
        assert bt_standard(t) and t < b and Chart.read(v, d).covers(t)
    return v, t


def audit_shifted_root():
    """原分量的最低出边随首空根一起移动。"""
    y, b = initial(1, 1)
    y, b = y[:4], b[:4]
    y, b = descend(y, b, 1, 1)
    y, b = descend(y[:4], b[:4], 1, 1)
    for k in range(10, 1, -1):
        y, b = descend(y, b, 1, 1)
        y, b = y[:5], b[:5]
        assert y[-1] == k
    y, b = descend(y, b, 1, 1)
    assert y == (1, 2, 6, 7) * 2
    return y


def audit(d, N=420):
    from random import Random

    rng = Random(1300 + d)
    count = 0
    for i in range(N):
        y, b = initial(d, rng.randrange(5))
        for k in range(12):
            if not y or len(y) > 21 or max(y) > 10**9:
                break
            if rng.random() < 0.4:
                n = rng.randrange(1, len(y) + 1)
                y, b = y[:n], b[:n]
            y, b = descend(y, b, d, rng.randrange(4))
            count += 1
    return count


if __name__ == "__main__":
    audit_shifted_root()
    print([audit(d) for d in (1, 2, 3)])

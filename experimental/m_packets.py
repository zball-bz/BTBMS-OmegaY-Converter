"""用一个低价点 产生任意多组 (t_i,v_i)，再把一次双否定试验的结果搬到两边。"""
from dataclasses import dataclass
from full import weak_y as w
from experimental import p2_price

zero = w.extend((), 0, 0)


def head(d):
    start = p2_price.raw(d, (1,))
    s = start[-1] + d + 4
    return start, s


def raw(d):
    base, s = head(d)
    return base + (s,base[-1]+1)


def standard(d):
    word = raw(d)
    return (1, d + 3, word[3] - word[2], word[3] - word[2] + 1) + word[1:]


def cap(y, c, h, n, via=None):
    """在 c 付 h，取 n 份，允许按早于末端的 via 列插入。"""
    table, profiles = w.packed(y, check=False)
    x = len(y) - 1
    if via is None:
        via = x
    assert c < via <= x
    assert table[via][c] >= h and profiles[c].floor(h) == h
    assert via == x or table[x][via]
    col = tuple(min(a, profiles[i].floor(h, strict=i > c)) for i, a in enumerate(table[via]))
    col += ((),) * (x - via)
    seed = w.decode(table[:x] + (col,), check=True)
    assert seed[:-1] == y[:-1] and seed[-1] <= y[-1]
    assert w.bad_root(col) == c
    return w.step(seed, n, check=False)


def A(p, q, d, k):
    return w.extend(w.extend((), p, d + 1), q, k)


@dataclass
class State:
    y: tuple
    d: int
    p: int
    q: int
    g: int
    bags: tuple
    ordinary: tuple = ()
    older: tuple = ()

    def price(self):
        return w.extend((), self.p, 0)

    def maximum(self):
        return w.extend((), self.p, self.d + 1)

    def edge(self, k):
        return A(self.p, self.q, self.d, k)

    def check(self):
        r = self.p
        a = w.encode(self.y, check=False)
        assert r < self.q < self.g < self.bags[0][0]
        assert self.bags[-1][0] == len(a) - 1
        assert a[self.q][r] >= self.maximum()
        assert a[self.g][self.q] >= self.maximum()
        assert a[self.g][r] >= self.maximum()
        for z, ctrl in self.older:
            assert z < ctrl < self.q
            assert a[z][r] >= self.maximum()
            assert a[self.q][z] >= A(r, z, self.d, 0)
            assert a[self.q][ctrl] >= zero
        for u in self.ordinary:
            assert r < u < self.q and a[u][r] >= self.maximum()
            assert a[self.q][u] >= A(r, u, self.d, self.d)
        for t, v in self.bags:
            assert self.g < t < v
            assert a[t][self.q] >= self.edge(1)
            assert a[t][self.g] >= zero
            if v < len(a):
                assert a[v][self.q] >= self.price()
                assert a[v][self.g] >= zero and a[v][t] >= zero
            else:
                assert t == len(a) - 1
            for u in self.ordinary:
                assert a[t][u] >= A(r, u, self.d, self.d)
            for z, ctrl in self.older:
                assert a[t][z] >= A(r, z, self.d, 0) and a[t][ctrl] >= zero
        return self

    @classmethod
    def start(cls, d, count):
        assert count >= 2
        base, s = head(d)
        y = w.step(raw(d), count - 1, check=False)
        assert y == base[:-1] + (base[-1], s) * count
        return cls(y[:-1], d, 1, 2, 3, tuple((4 + 2*i, 5 + 2*i) for i in range(count))).check()

    def _end(self, y, gap, q, g, p=None, ordinary=None, older=None):
        pp = self.p if p is None else p
        oo = self.ordinary if ordinary is None else ordinary
        zz = self.older if older is None else older
        bags = tuple((t + gap, v + gap) for t, v in self.bags[:-1])
        x = bags[-1][0]
        return State(y[:x+1], self.d, pp, q, g, bags, oo, zz).check()

    def restore(self):
        y = cap(self.y, self.g, zero, 1)
        gap = len(self.y) - 1 - self.g
        return self._end(y, gap, self.q, self.g + gap)

    def insert(self):
        y = cap(self.y, self.q, self.maximum(), 1, self.g)
        gap = len(self.y) - 1 - self.q
        return self._end(y, gap, self.q + gap, self.g + gap, ordinary=self.ordinary+(self.q,))

    def sentinel(self):
        assert not self.ordinary and not self.older
        y = cap(self.y, self.p, self.maximum(), 1, self.q)
        gap = len(self.y) - 1 - self.p
        return self._end(y, gap, self.q + gap, self.g + gap, self.p + gap)

    def test_j(self, rejection="cut"):
        """检查取临时试点及拒绝后的物理还原。rejection 只模拟一次合法访问。"""
        assert len(self.bags)>=3
        h = len(self.y)-1-self.g
        t, v = (i+h for i in self.bags[-2])
        g = self.g+h
        bags = tuple((j+h,k+h) for j,k in self.bags[:-1])
        y = cap(self.y, self.g, zero, 1)[:v+1]
        q1, q2 = v, v + (v - self.q)
        y = cap(y, self.q, self.price(), 2)[:q2+1]
        a = w.encode(y, check=False)
        for k in (q1, q2):
            assert a[k][:self.q] == a[self.q]
            assert a[k][t] >= zero and a[k][g] >= zero
            for u in self.ordinary:
                assert a[k][u] >= A(self.p, u, self.d, self.d)
            for z, k0 in self.older:
                assert a[k][z] >= A(self.p, z, self.d, 0) and a[k][k0] >= zero
        if rejection == "cut":
            z = y[:q1+1]
        elif rejection == "last":
            step = cap(y, t, zero, 1)
            z = step[:q1+q2-t+1]
            t += q2 - t
        else:
            raise ValueError(rejection)
        x = len(z) - 1
        z = cap(z, t, zero, 1)[:x+1]
        a = w.encode(z, check=False)
        assert a[x][self.q] >= self.edge(1) and a[x][g] >= zero
        # 此时任意已选见证在 x 以前，早控制 <g。上次拒绝可有临时控制 g。
        gap = x - self.q
        b = x + gap
        newq = x
        newg = g + gap
        z = cap(z, self.q, self.edge(1), 2)[:b+1]
        a = w.encode(z, check=False)
        assert a[newq][self.q] >= self.edge(0) and a[newq][g] >= zero
        assert a[b][newq] >= A(self.p, newq, self.d, 0) and a[b][newg] >= zero
        # 任何 y<x 的见证皆可落在 y+gap<b。新持久控制只须 <newg。
        zg = cap(z, newg, zero, 1)
        shift = gap + b - newg
        reserve = tuple((j + shift, k + shift) for j, k in bags[:-1])
        live = zg[:reserve[-1][0]+1]
        return State(live, self.d, self.p, newq, b, reserve, self.ordinary,
                     self.older + ((self.q, g),)).check()


def verify(D=5):
    from experimental.strong_crown import crown
    from full.strong import standard as relative
    cases = 0
    width = 0
    for d in range(1, D+1):
        a = raw(d)
        assert relative(a) and w.standard(standard(d)) and crown(a) == standard(d)
        for n in range(2, 9):
            State.start(d, n)
        for variant in ("cut", "last"):
            for first in (True, False):
                s = State.start(d, 10)
                s = s.sentinel() if first else s.restore()
                s = s.insert()
                s = s.test_j(variant)
                s = s.insert()
                s = s.test_j(variant)
                s = s.restore().insert()
                width = max(width, len(s.y))
                cases += 1
    return dict(paths=cases, rejections=2*cases, maximum_width=width)


if __name__ == "__main__":
    import sys
    print(verify(*map(int, sys.argv[1:])))

"""同层同供给者连续叶的通用物理式，无模型论推断。"""

from collections import Counter
from dataclasses import dataclass
from random import Random

from experimental import m_open as op
from experimental.fork_band import G, V, bare
from experimental.m_packets import cap, zero
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import _prefix, _word, bt_step


@dataclass(frozen=True)
class Sibling:
    d: int
    r: int
    m: int

    def __post_init__(self):
        if self.d < 0 or not 0 <= self.r <= self.d or self.m <= 0:
            raise ValueError

    def y(self):
        return (1, self.d + 3) + (self.d + 5 + self.r,) * self.m

    def K(self, x, p):
        return V(self.d, 0, x, p)[0][1]

    def f(self, x, g, p, add=False):
        return (
            ((g, self.K(x, p)),)
            + V(self.d, self.r, x, p)[1:]
            + (((p, bare),) if add else ())
        )

    def g(self, x, p):
        return V(self.d, self.d, x, p) + ((p, bare),)

    def front(self, p, n, close=False):
        return (
            (G(self.d, p),)
            + tuple(self.f(p + 2 + i, p + 1, p, True) for i in range(n))
            + ((self.f(p + 2 + n, p + 1, p),) if close else ())
        )

    def form(self, n=None):
        if n is None:
            return ((),) + self.front(0, self.m)
        return ((),) + sum(
            (self.front((self.m + 1) * i, self.m - 1, i < n) for i in range(n + 1)), ()
        )

    def bt(self, n=None):
        return gr.decode(self.form(n))

    def score(self, T, p):
        out = []
        while T and T[0] == G(self.d, p):
            j = 0
            while len(T) > j + 1 and T[j + 1] == self.f(p + j + 2, p + 1, p, True):
                j += 1
            if len(T) <= j + 1 or T[j + 1] != self.f(p + j + 2, p + 1, p):
                return tuple(out + [2 * j + 1])
            out.append(2 * j + 2)
            T = T[j + 2 :]
            p = p + j + 2
        return tuple(out)

    def example(self, j, inner=False, m0=None):
        # 发生停滞的 n=1 支之下重复族，m0 为实际等号前多出的叶
        m = self.m
        a = m - 2 if m0 is None else m0
        if not 0 <= a < m - 1 or j < 0:
            raise ValueError
        t = ((),)
        for _ in range(j):
            p = len(t) - 1
            t += self.front(p, m - 1)
            g = len(t)
            t += ((((p + 1, bare),) if inner else ()) + self.g(g, p),)
            t += tuple(self.f(g + 1 + i, g, p, True) for i in range(a))
            t += (self.f(g + a + 1, g, p),)
        t += self.front(len(t) - 1, m - 1)
        return gr.decode(t)


def physical(z, n, f, count, anc=()):
    d = z.d
    base = len(anc)
    st = list(anc)
    for i, c in enumerate(f):
        x = i + base
        end = next(
            (j for j in range(i + 1, len(f)) if not f[j] or f[j][0][0] < x), len(f)
        )
        T = f[i + 1 : end]
        key = gr._move(T, lambda u, x=x: (0, u) if u < x else (1, u - x))
        s = z.score(T, x)
        assert all(s[j] >= s[j + 1] for j in range(len(s) - 1))
        assert s <= (2 * z.m,) * n + (2 * z.m - 1,)
        count["positions"] += 1
        st.append([s, key, None])
        price = ()
        for h, (p, w0) in enumerate(c):
            price = op.add(price, gr.key(w0, x))
            K = (op.named(p, d),)
            ceiling = K + (((d, ()),) if d else ()) + (bare,)
            assert price <= ceiling
            if price == ceiling:
                assert h + 1 == len(c)
                a = 0
                while len(T) > a and T[a] == z.f(x + a + 1, x, p, True):
                    a += 1
                assert a < z.m and st[p][0] and 2 * a + 1 <= st[p][0][0]
                st[x][2] = (p, a)
                count["g"] += 1
            if st[p][2] is not None:
                q, a = st[p][2]
                head, key0, _ = st[q]
                assert head and 2 * a + 1 <= head[0]
                if p >= base and x <= p + a:
                    assert c == z.f(x, p, q, True) and not T
                    count["hidden"] += 1
                else:
                    E = (op.named(q, d),)
                    assert price <= E
                    if price == E:
                        after = c[h + 1 :]
                        tail = V(d, z.r, x, q)[1:]
                        assert all(k == q for k, r in after) and after <= tail
                        if after == tail:
                            assert s <= head and key < key0
                            count["tight"] += 1
                            if 2 * a + 2 >= head[0]:
                                assert (
                                    2 * a + 2 == head[0] and s <= head[1:] and s < head
                                )
                                count["exact"] += 1
                            if s == head:
                                assert 2 * a + 2 < head[0]
                                count["stall"] += 1
            if w0[1]:
                physical(z, n, w0[1], count, st)


def shift(z, old=5, reps=3):
    """先移动 g，再取末叶的真支。原后段只保严格低于 λ_p 的直接边。"""
    w0 = z.m + 1
    p = w0
    g = p + 1
    y = w.step(z.y(), old)[: -z.m]
    x = len(y) - 1
    prior = w.encode(y, check=False)

    def A(u, t=0):
        return w.extend((), u, t)

    a = A(p)
    s = cap(y, g, a, 1)
    t0 = x + z.m - 1
    s = s[: t0 + 1]
    assert w.standard(s)
    q = w.encode(s, check=False)
    assert q[x][p] == A(p, z.d + 1)
    assert q[t0][p] == A(p, z.r + 1) and q[t0][x] == a
    assert q[x][g] < a and q[x][g] >= zero
    for j in range(p + 1, x):
        assert q[x][j] <= prior[x][j] and (q[x][j] < a or prior[x][j] >= a)
    t = w.step(s, reps)
    h = t0 - p
    r = w.encode(t, check=False)
    for j in range(reps):
        u = p + j * h
        g0 = x + j * h
        assert r[g0][u] == A(u, z.d + 1)
        for k in range(j + 1, reps + 1):
            v = p + k * h
            assert r[v][u] == A(u, z.r) and r[v][g0] == A(u)
        for k in range(1, z.m - 1):
            assert r[g0 + k][u] == A(u, z.r + 1) and r[g0 + k][g0] == A(u)
    return t


def run(D=2, M=3, N=6, steps=35, seed=907):
    rng = Random(seed)
    st = Counter()
    for d in range(D + 1):
        for r in range(d + 1):
            for m in range(2, M + 1):
                z = Sibling(d, r, m)
                assert bt_standard(z.bt()) and w.standard(z.y())
                for j in range(1, 5):
                    for a in range(m - 1):
                        for inner in (False, True):
                            b = z.example(j, inner, a)
                            assert bt_standard(b) and z.bt(0) < b < z.bt(1)
                            s = Counter()
                            physical(z, 1, gr.encode(b, check=False), s)
                            assert s["stall"] >= j
                            st["examples"] += 1
                for i in range(3):
                    shift(z, 4 + i, 2 + i)
                    st["releases"] += 1
                for n in range(5):
                    assert z.bt(n) == bt_step(z.bt(), n)
                    for _ in range(N):
                        b = z.bt(n)
                        for j in range(steps):
                            if not b:
                                break
                            physical(z, n, gr.encode(b, check=False), st)
                            st["tables"] += 1
                            b = bt_step(b, rng.choice((0, 0, 1, 1, 2, 2, 3)))
                            t = len(tuple(_word(b)))
                            if t > 920:
                                break
                            if t > 155 or (t > 5 and rng.random() < 0.08):
                                b = _prefix(b, rng.randint(1, t - 1))
    return st


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

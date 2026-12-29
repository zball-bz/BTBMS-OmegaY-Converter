"""任意高位同根常前段的早号、缺口、母后体及未读词界。"""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
from itertools import combinations
from random import Random

from full import grades as gr
from low.native_bt import _prefix, _word, bt_step

from .constant_path import canonical
from .constant_path_checks import stream
from .m_open import add
from .sibling_checks import body


def mark(p):
    return 4 * p


def key(F, x, earlier):
    return gr._move(F, lambda q: (1, q - x) if q >= x else (0, earlier[q]))


def actual(F, x):
    return gr._move(F, lambda q: (1, q - x) if q >= x else (0, mark(q)))


def pulses(c):
    W = ()
    for _, h in c:
        W = add(W, h)
        yield W


def residue(k, W):
    c = k[0]
    j = next((i for i, u in enumerate(pulses(c)) if u > W), len(c))
    return (c[j:],) + k[1:]


class Stage:
    def __init__(self, v, N):
        if v.r or v.q or v.whole or v.tight:
            raise ValueError("须单根多列")
        self.v = v
        self.N = N
        f = v.raw()
        m = self.m = len(f) - 2
        self.raw = f
        parts = {m: f[-1:]}
        hats = {}
        for i in reversed(range(m)):
            a = f[i + 1 : i + 2]
            b = parts[i + 1]
            if v.fees[i] >= v.fees[i + 1]:
                parts[i] = a + b
            else:
                prefix, hit = canonical(b, i)
                width = len(prefix)
                hats[i] = prefix if hit else ()
                parts[i] = (
                    prefix
                    + gr._move(a + b, lambda p, i=i, d=width: p + d if p > i else p)
                    if hit
                    else prefix
                )
        assert v.form() == ((),) + parts[0]
        self.hats = hats
        self.parts = parts
        self.l = len(parts[0])
        self.runs = [()]
        self.bar = {i: z[:-1] + (z[-1][:-1],) for i, z in parts.items()}
        for i in range(N + 1):
            self.runs.append(
                self.runs[-1] + gr._move(self.bar[0], lambda p, i=i: p + i * self.l)
            )
        assert gr.step(v.form(), N) == ((),) + self.runs[N] + gr._move(
            parts[0][:-1], lambda p: p + N * self.l
        )
        self.material = lru_cache(2048)(self._material)

    def _material(self, i, L):
        u = self.bar[i]
        return u + gr._move(self.runs[L], lambda p: p + i + len(u))

    def check(self, st):
        for i in range(self.m):
            for L in range(self.N + 1):
                a = self.material(i, L)
                b = self.material(i + 1, L)
                first = self.raw[i + 1]
                if i in self.hats:
                    p = self.hats[i]
                    if p:
                        assert a == p + gr._move(
                            (first,) + b, lambda k, p=p, i=i: k + len(p) if k > i else k
                        )
                    else:
                        assert a == gr._move(b, lambda k, i=i: k - int(k > i))
                else:
                    assert a == (first,) + b
                st["templates"] += 1

    def make(self, T, x, st):
        lev = next((j - 1 for j, q in enumerate(self.runs) if T < key(q, 0, ())), None)
        assert lev is not None, (x, len(T), self.N)
        st["levels"] += 1
        kits = []
        # 以一部分真实早账本及较低的纯比较名，逐一执行虚拟比较。
        for i in range(self.m + 1):
            if i > x:
                break
            if i == 0:
                letters = ((),)
            elif x < 5:
                letters = tuple(tuple(map(mark, s)) for s in combinations(range(x), i))
            else:
                letters = (
                    tuple(map(mark, range(i))),
                    tuple(map(mark, range(x - i, x))),
                )
            for alias in letters:
                a = key(self.material(i, lev), i, alias)
                if T >= a:
                    continue
                st["promoted"] += 1
                p = self.hats.get(i, ())
                pos = i + 1
                extended = alias + (mark(x),)
                if i in self.hats and (not p or T < key(p, i, alias)):
                    late = alias + (mark(x) - 1,)
                    assert T < key(self.material(i + 1, lev), i + 1, late)
                    st["gap" if p else "collapse"] += 1
                    continue
                if p:
                    assert T[: len(p)] == key(p, i, alias)
                    st["fixed"] += 1
                if i == self.m:
                    after = self.runs[lev]
                    row = self.raw[i + 1][:-1]
                    template = (row,) + gr._move(after, lambda j, i=i: j + i + 1)
                else:
                    template = (self.raw[i + 1],) + self.material(i + 1, lev)
                V = key(template, pos, extended)
                kits.append((len(p), V, i))
        return kits

    def profile(self, f, st, prev=(), origin=()):
        base = len(prev)
        stack = list(prev)
        hosts = list(origin)
        for j, c in enumerate(f):
            x = base + j
            t = body(f, j, base)
            H = actual(t, x)
            stack.append(self.make(H, x, st))
            hosts.append(x)
            cc = actual((c,), x)[0]
            W = ()
            for k, (p, h) in enumerate(c):
                r = x if p >= base else hosts[p]
                actualrow = (cc[k:],) + H
                for pre, V, stage in stack[p]:
                    if p < r <= p + pre:
                        st["omit"] += 1
                        continue
                    u = residue(V, W)
                    assert u[0] and u[0][0][0] == (0, mark(p)), (
                        self.v.label(),
                        x,
                        p,
                        W,
                        V[0],
                    )
                    assert actualrow < u, (
                        self.v.label(),
                        self.N,
                        x,
                        p,
                        k,
                        stage,
                        pre,
                        actualrow,
                        u,
                    )
                    st["payments"] += 1
                    if k and c[k - 1][0] != p:
                        st["inside"] += 1
                W = add(W, cc[k][1])
                if h[1]:
                    self.profile(h[1], st, stack, hosts[:base] + [x] * (j + 1))
                st["slots"] += 1


def one(v, st, rng, rounds=5):
    if v.r or v.q or v.whole or v.tight:
        return
    try:
        for n in range(3):
            z = Stage(v, n)
            z.check(st)
            g = gr.decode(gr.step(v.form(), n))
            for _ in range(rounds):
                if not g:
                    break
                f = gr.encode(g, check=False)
                z.profile(f, st)
                st["tables"] += 1
                g = bt_step(g, rng.choice((0, 1, 1, 2, 3)))
                size = len(tuple(_word(g)))
                if size > 1200:
                    break
                if size > 180 or size > 8 and rng.random() < 0.17:
                    g = _prefix(g, rng.randrange(1, size))
        st["input"] += 1
    except Exception:
        print("failure", v.label(), st, flush=True)
        raise


def run(D=1, N=4, rounds=6, seed=18):
    rng = Random(seed)
    st = Counter()
    for v in stream(D, N):
        one(v, st, rng, rounds)
    return dict(st)


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

"""前面直接价与多次整额对位时的后体模板。"""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
from itertools import combinations
from random import Random

from full import grades as gr
from low.native_bt import _prefix, _word, bt_step

from .constant_path import canonical
from .constant_path_checks import stream
from .path_profile import Stage, key, mark


def slide(f, x, w):
    return gr._move(f, lambda j: j + w if j >= x else j)


class Header(Stage):
    def __init__(self, v, n):
        if v.whole or v.tight:
            raise ValueError
        self.v = v
        self.N = n
        f = self.raw = v.raw()
        m = self.m = len(f) - 2
        parts = {m: f[-1:]}
        hats = {}
        for i in reversed(range(m)):
            a = f[i + 1 : i + 2]
            b = parts[i + 1]
            if v.fees[i] >= v.fees[i + 1]:
                parts[i] = a + b
            else:
                p, hit = canonical(b, i)
                hats[i] = p if hit else ()
                parts[i] = p + slide(a + b, i + 1, len(p)) if hit else p
        assert ((),) + parts[0] == v.form()
        self.parts = parts
        self.hats = hats
        q = v.q
        self.l = l = len(parts[q])
        restore = ((q - 1, (v.d + 1, ())),) if q > v.r else ()
        self.bar = {
            i: w[:-1] + (w[-1][:-1] + restore,) for i, w in parts.items() if i >= q
        }
        self.runs = [()]
        for j in range(n + 1):
            self.runs.append(self.runs[-1] + slide(self.bar[q], q, j * l))
        self.material = lru_cache(500)(self._material)
        self.base = key(self.material(0, n), 0, ())
        branch = gr.step(v.form(), n)
        assert branch == ((),) + self.material(0, n)[:-1]
        self.b0 = key(branch[1:], 0, ())

    def _material(self, i, l):
        q = self.v.q
        if i >= q:
            u = self.bar[i]
            return u + slide(self.runs[l], q, i + len(u) - q)
        b = self.material(i + 1, l)
        if i not in self.hats:
            return (self.raw[i + 1],) + b
        p = self.hats[i]
        if p:
            return p + slide((self.raw[i + 1],) + b, i + 1, len(p))
        return slide(b, i + 1, -1)

    def make(self, T, x, st):
        assert T <= self.b0 < self.base
        st["levels"] += 1
        kits = []
        for i in range(min(self.m, x) + 1):
            if i == 0:
                letters = ((),)
            elif x <= 4:
                letters = tuple(tuple(map(mark, s)) for s in combinations(range(x), i))
            else:
                letters = (
                    tuple(map(mark, range(i))),
                    tuple(map(mark, range(x - i, x))),
                )
            for alias in letters:
                lev = self.N
                while lev and T < key(self.material(i, lev - 1), i, alias):
                    lev -= 1
                a = key(self.material(i, lev), i, alias)
                if T >= a:
                    continue
                st["bound"] += 1
                p = self.hats.get(i, ())
                if i in self.hats and (not p or T < key(p, i, alias)):
                    later = alias + (mark(x) - 1,)
                    assert T < key(self.material(i + 1, lev), i + 1, later)
                    st["pre" if i < self.v.r else "inner"] += 1
                    continue
                if p:
                    assert T[: len(p)] == key(p, i, alias)
                    st["anchored" if i < self.v.r else "reuse"] += 1
                if i == self.m:
                    template = self.material(i, lev)
                    st["return" if self.v.q > self.v.r else "drop"] += 1
                else:
                    template = (self.raw[i + 1],) + self.material(i + 1, lev)
                V = key(template, i + 1, alias + (mark(x),))
                kits.append((len(p), V, i))
        return kits


def run(D=2, N=4, rounds=4, seed=1864, zero=0):
    rng = Random(seed)
    st = Counter()
    for v in stream(D, N):
        if not v.q or v.whole or v.tight or int(v.d < 0) != zero:
            continue
        for n in range(3):
            try:
                z = Header(v, n)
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
                    if size > 180 or size > 7 and rng.random() < 0.17:
                        g = _prefix(g, rng.randrange(1, size))
            except Exception:
                print("ERR", v.label(), n, st, flush=True)
                raise
        st["input"] += 1
        if v.r:
            st["prefixed"] += 1
        if v.q > v.r:
            st["copies"] += 1
    return dict(st)


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

"""任意真实末切时，右规约、恢复、逐层重放和母记录剩余上界的机械检查。"""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
from random import Random

from full import grades as gr
from low.native_bt import _prefix, _word, bt_step

from .header_profile import Header, slide
from .path_profile import key
from .terminal_path import Ribbon, first, project
from .terminal_path_checks import gates


class Last(Header):
    def __init__(self, v, n):
        self.cut = v
        f, typ = v.settings()
        if typ != "exit":
            raise ValueError
        self.N = n
        self.v = Ribbon(v.old.s + v.last[-1:])
        self.raw = f
        m = self.m = v.m
        s = self.start = v.root
        parts = {m: f[-1:]}
        hats = {}
        self.kind = {}
        for i in reversed(range(m)):
            a = f[i + 1 : i + 2]
            b = parts[i + 1]
            F = first(a[0], i + 1)
            if F >= first(b[0], i + 2):
                assert self.v.fees[i] >= self.v.fees[i + 1]
                parts[i] = a + b
            else:
                assert self.v.fees[i] < self.v.fees[i + 1]
                p, hit, why = project(b, i, F)
                self.kind[i] = why
                hats[i] = p if hit else ()
                parts[i] = p + slide(a + b, i + 1, len(p)) if hit else p
        assert ((),) + parts[0] == v.form()
        self.parts = parts
        self.hats = hats
        self.l = l = len(parts[s])
        self.acc = gr.rest(f[s], s, f[-1][:-1], m + 1)
        self.bar = {}
        for i, t in parts.items():
            if i >= s:
                assert t[-1][-1] == (s, gr.BARE)
                z = slide((self.acc,), s, i + len(t) - s)[0]
                self.bar[i] = t[:-1] + (t[-1][:-1] + z,)
        self.runs = [()]
        for j in range(n + 1):
            self.runs.append(self.runs[-1] + slide(self.bar[s], s, j * l))
        self.material = lru_cache(500)(self._material)
        self.base = key(self.material(0, n), 0, ())
        branch = gr.step(v.form(), n)
        assert branch == ((),) + self.material(0, n)[:-1], (branch, self.material(0, n))
        self.b0 = key(branch[1:], 0, ())

    def _material(self, i, L):
        s = self.start
        if i >= s:
            a = self.bar[i]
            return a + slide(self.runs[L], s, i + len(a) - s)
        b = self.material(i + 1, L)
        if i not in self.hats:
            return self.raw[i + 1 : i + 2] + b
        p = self.hats[i]
        if p:
            return p + slide((self.raw[i + 1],) + b, i + 1, len(p))
        return slide(b, i + 1, -1)

    def check(self, st):
        super().check(st)
        for i in self.hats:
            p = self.hats[i]
            st[self.kind[i] + str(int(bool(p)))] += 1
            for l in range(self.N + 1):
                later = self.material(i + 1, l)
                if p:
                    old = key(later, i + 1, tuple(range(i + 1)))
                    h = list(key(p, i, tuple(range(i))))
                    r = list(h[-1])
                    j, (d, t) = r[-1]
                    if self.kind[i] == "name":
                        assert t[0][1][0] == (1, 0)
                        r[-1] = (j, (d, ((t[0][0], ((0, i), gr.BARE)),)))
                    else:
                        assert j == (1, 0)
                        r[-1] = ((0, i), gr.BARE)
                    h[-1] = tuple(r)
                    assert tuple(h) <= old, (i, old, h)
                else:
                    for c in later:
                        for t, (d, u) in c:
                            assert t != i, (i, l, later)
                            assert not u or u[0][1][0] != i, (i, l, later)
        st["restore" if self.acc else "bare"] += 1


def run(D=1, N=3, rounds=4, seed=9993):
    st = Counter()
    rng = Random(seed)
    for v in gates(D, N):
        f, c = v.settings()
        if c != "exit":
            continue
        try:
            for n in range(3):
                z = Last(v, n)
                z.check(st)
                g = gr.decode(gr.step(v.form(), n))
                for _ in range(rounds):
                    if not g:
                        break
                    b = gr.encode(g, check=False)
                    z.profile(b, st)
                    st["tables"] += 1
                    g = bt_step(g, rng.choice((0, 1, 1, 2, 3)))
                    size = len(tuple(_word(g)))
                    if size > 1200:
                        break
                    if size > 180 or (size > 7 and rng.random() < 0.17):
                        g = _prefix(g, rng.randrange(1, size))
        except Exception:
            print("ERR", v.y(), v.label(), n, f, st, flush=True)
            raise
        st["input"] += 1
    return dict(st)


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

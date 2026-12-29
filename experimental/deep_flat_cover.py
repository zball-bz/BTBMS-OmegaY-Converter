"""每个普通词中间点都带原树时的开启与耗尽试验。"""

from collections import Counter
from functools import lru_cache
from random import Random

from experimental.deep_flat import Packed, output
from experimental.deep_tail_cover import Layers
from experimental.deep_tree import DeepTree
from experimental.deep_tree_checks import draws
from experimental.deep_tree_cover import B, Grove, gr, lengths, raw, w
from experimental.flat_words import fissure, terminal


def base(v):
    return v[:-1] if v and not v[-1] else v


size = lru_cache(maxsize=2000)(lambda tree, v, s: len(output(tree, s, base(v))) - 1)


class Cover(Layers):
    @classmethod
    def make(cls, t):
        y, b = t.terms()
        return cls(
            t.tree,
            w.encode(y, check=False),
            {},
            (0,),
            gr.encode(b, check=False),
            {0: t.tree.roots},
            {0: ((), t.rows)},
        )

    def extra(self, p):
        if p not in self.early:
            return 0
        return size(self.z, *self.early[p]) - lengths(self.z.roots)[0]

    def check(self, st):
        Grove.check(self, st)
        decoded = gr.decode(self.f)
        r = lengths(self.z.roots)[1]
        for p, (v, s) in self.early.items():
            x = self.pos[self.rank[p]]
            for i, t in enumerate(s, x + 1 + r):
                assert decoded[i] == terminal(t, x, i)
                st["closed"] += 1
            if s:
                st["seen"] += len(s)

    def leaf(self, n, st, cert):
        p = self.picks[-1]
        x = self.pos[-1]
        v, s = self.early[p]
        W = s[-1]
        k = fissure(base(v), W)
        early = self.early.copy()
        pending = self.pending.copy()
        width = len(self.f) - x - 1
        u = p
        pos = list(self.pos[:-1])
        for t in range(k, len(W) - 1):
            U = W[: t + 1]
            a = tuple(j for j in s[:-1] if j[: t + 1] > U)
            early[u] = (U, a)
            pending[u] = self.z.roots
            pos.append(x + width * (t - k))
            u += size(self.z, U, a) + 1
            st["middle"] += 1
        assert u == w.bad_root(self.full[-1])
        A = W[:-1]
        h = len(v) + 1
        cut = gr.step(self.f, h + n + int(bool(A)))
        cap = cut[:-1] + (cut[-1][:-1] + ((x, B),),)
        f = gr.step(cap, n + len(A) - k)
        gap = len(self.full) - 1 - u
        for i in range(n + 1):
            pos.append(x + width * (i + len(A) - k))
            early[u + gap * i] = (A + (W[-1] - 1,) * (h + i + 1), s[:-1])
            pending[u + gap * i] = self.z.roots
        st["open"] += 1
        return Cover(
            self.z, raw.step(self.full, n), self.tags, tuple(pos), f, pending, early
        )


def run(D=3, N=15, S=44, seed=772):
    rng = Random(seed)
    st = Counter()
    for d in range(1, D + 1):
        for i, z in enumerate(draws(d, N, rng, True)):
            if i % 3 != 2:
                z = DeepTree.parse(
                    f"{d}|0,1" if i % 3 == 0 else f"{d}|{d + 1},{d + 1}/0,1"
                )
            rows = tuple(
                sorted(
                    [
                        tuple(
                            sorted(
                                rng.choices(range(1, d + 1), k=rng.randrange(1, 4)),
                                reverse=True,
                            )
                        )
                        for _ in range(rng.randrange(1, 4))
                    ],
                    reverse=True,
                )
            )
            v = Packed(z, rows)
            try:
                y, b = v.terms()
                assert (
                    v
                    == Packed.parse(v.label())
                    == Packed.read(True, b)
                    == Packed.read(False, y)
                )
                for k in range(3):
                    u = Cover.make(v)
                    for j in range(S):
                        if not u.pos:
                            break
                        u.check(st)
                        n = (
                            k
                            if not j
                            else 0
                            if len(u.full) > 68 or len(u.f) > 82
                            else rng.choice((0, 0, 0, 0, 0, 0, 1, 1, 2))
                        )
                        u = u.move(n, st, not st["step"] % 49 and len(u.f) < 42)
                        st["step"] += 1
                    u.check(st)
                st["input"] += 1
            except Exception:
                print("FAIL", v.label(), st, flush=True)
                raise
    return st


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

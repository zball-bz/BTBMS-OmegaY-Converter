"""以真实的 Y 步复查最末纯次叶和前面完整分叉树的换段。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from random import Random

from experimental.deep_tail import B, Tail, gr, letter, w
from experimental.deep_tree_checks import draws
from experimental.deep_tree_cover import (
    Grove,
    compact,
    lengths,
    moved,
    o,
    one,
    shift,
    word,
    write,
)
from experimental.sibling_path_cover import cn
from full import raw_steps as raw
from full.embedding import bt_standard


@dataclass
class Layers(Grove):
    early: dict

    @classmethod
    def make(cls, t):
        y, f = t.plain()
        return cls(
            t.tree,
            w.encode(y, check=False),
            {},
            (0,),
            f,
            {0: t.tree.roots},
            {0: ((), t.leaves)},
        )

    def extra(self, p):
        return len(self.early[p][1]) if p in self.early else 0

    def view(self):
        hide = set()
        for p, row in self.pending.items():
            extra = self.extra(p)
            hide.update(range(p + 1, p + 1 + lengths(row)[0] + extra))
        for g, (p, (j, c, z)) in self.tags.items():
            if self.hidden(g):
                hide.update(range(g + 1, g + 1 + c + z.width - z.qs[c].b))
        self.a, self.picks, self.rank = compact(self.full, hide)
        self.pub = {
            self.rank[g]: (self.rank[p], j, z.qs[c])
            for g, (p, (j, c, z)) in self.tags.items()
        }
        assert len(self.pos) == len(self.a)

    def length(self):
        extra = 0
        if self.picks and self.picks[-1] in self.early:
            extra = len(self.early[self.picks[-1]][1])
        return super().length() + extra

    def check(self, st):
        super().check(st)
        for p, (a, s) in self.early.items():
            x = self.pos[self.rank[p]]
            l, r = lengths(self.pending[p])
            for j, b in enumerate(s, 1):
                assert self.f[x + r + j] == ((x, letter(x + r + j, b - 2)),)
                assert self.full[p + l + j] == self.full[p] + (one(p, b - 2),) + (
                    (),
                ) * (l + j - 1)
                st["leaves"] += 1

    def cost(self, h, x):
        if not h:
            return ()
        p = self.picks[h[0][1]]
        if p not in self.early:
            return super().cost(h, x)
        a = self.early[p][0]
        vals = cn.price(h, ((),) * (x + 1), a[-1:])
        return word(a[:-1]) + tuple(
            (k // 2, ()) if not k % 2 else o.named(self.pos[i], k // 2) for k, i in vals
        )

    def leaf(self, n, st, cert):
        p = self.picks[-1]
        x = self.pos[-1]
        a, c = self.early[p]
        b = c[-1] - 3
        h = len(a) + 1
        step = gr.step(self.f, h + n)
        cap = step[:-1] + (step[-1][:-1] + ((x, B),),)
        f = gr.step(cap, n)
        dy = len(self.full) - 1 - p
        dx = len(cap) - 1 - x
        pos = self.pos[:-1] + tuple(x + i * dx for i in range(n + 1))
        early = self.early | {
            p + i * dy: ((b,) * (h + i + 1), c[:-1]) for i in range(n + 1)
        }
        st["open"] += 1
        return Layers(
            self.z,
            raw.step(self.full, n),
            self.tags,
            pos,
            f,
            shift(self.pending, p, dy, n),
            early,
        )

    def plain(self, n, st, cert):
        x = self.picks[-1]
        p = w.bad_root(self.full[-1])
        a = raw.step(self.full, n)
        tags = moved({g: row for g, row in self.tags.items() if g < x}, p, x - p, n)
        pend = shift(self.pending, p, x - p, n) if p >= 0 else self.pending.copy()
        early = shift(self.early, p, x - p, n) if p >= 0 else self.early.copy()
        if p < 0 or n == 0:
            z = type(self)(self.z, a, tags, self.pos[:-1], self.f, pend, early)
            z.view()
            z.f = z.f[: z.length()]
            return z
        k = self.rank[p]
        root = self.pos[k]
        gap = self.pos[-1] - root
        pos = self.pos[:-1] + tuple(
            v + j * gap for j in range(1, n + 1) for v in self.pos[k:-1]
        )
        z = type(self)(self.z, a, tags, pos, (), pend, early)
        z.profile()
        assert z.a == raw.step(self.a, n)
        t = len(self.a) - 1
        W = ()
        for j in range(n):
            v = k + j * (t - k)
            y = v + t - k
            charge = max(z.cost(h, y) for h in z.a[y][v:y])

            def back(b, j=j):
                return (0, b[1] - j * gap) if not b[0] and b[1] >= root + j * gap else b

            W = max(W, tuple((k, gr._move(h, back)) for k, h in charge))
        assert W < self.cost(self.a[-1][k], t)
        f = write(self.f, root, W, n, cert)
        z.f = f[: z.length()]
        st["across"] += int(bool(early) and p in early)
        return z

    def move(self, n, st, cert=False):
        y = self.picks[-1]
        if y in self.early and self.early[y][1]:
            new = self.leaf(n, st, cert)
        elif y in self.pending or self.hidden(y):
            hot = (
                self.reveal(n, st, cert)
                if y in self.pending
                else self.open_mark(n, st, cert)
            )
            early = {p: r for p, r in self.early.items() if p != y}
            assert all(p < w.bad_root(self.full[-1]) for p in early)
            new = type(self)(
                self.z, hot.full, hot.tags, hot.pos, hot.f, hot.pending, early
            )
            if y in self.early:
                st["enter"] += 1
        else:
            new = self.plain(n, st, cert)
        assert new.f < self.f
        if cert:
            assert bt_standard(gr.decode(new.f))
            st["cert"] += 1
        return new


def run(D=3, N=12, S=75, seed=435):
    st = Counter()
    rng = Random(seed)
    for d in range(D + 1):
        for z in draws(d, N, rng, True):
            l = tuple(
                sorted(rng.choices(range(3, d + 4), k=rng.randint(1, 4)), reverse=True)
            )
            t = Tail(z, l)
            t.terms()
            for k in range(3):
                p = [k]
                u = Layers.make(t)
                try:
                    for i in range(S):
                        if not u.pos:
                            break
                        u.check(st)
                        n = (
                            k
                            if not i
                            else rng.choice((0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2))
                            if len(u.f) < 90 and len(u.full) < 84
                            else 0
                        )
                        p.append(n)
                        u = u.move(n, st, not st["step"] % 101 and len(u.f) < 65)
                        st["step"] += 1
                    u.check(st)
                except OverflowError:
                    st["too_big"] += 1
                except Exception:
                    print("FAIL", t.label(), p, st, flush=True)
                    raise
            st["input"] += 1
    return st


def crossing(D=4, N=32, seed=903):
    from experimental.deep_tree import DeepTree

    rng = Random(seed)
    st = Counter()
    for d in range(D + 1):
        for j in range(N):
            r = rng.choice(("0,1", f"{d + 1},{d + 1}", f"{d},0,{d + 1}", f"{d},0,{d}"))
            z = DeepTree.parse(str(d) + "|" + r)
            leaves = tuple(
                sorted(rng.choices(range(3, d + 4), k=rng.randint(1, 4)), reverse=True)
            )
            t = Tail(z, leaves)
            t.terms()
            u = Layers.make(t)
            for i in range(48):
                if not u.pos:
                    break
                u.check(st)
                root = w.bad_root(u.full[-1])
                cold = root in u.early and root != u.picks[-1]
                if not i:
                    n = 2
                elif len(u.f) > 70:
                    n = 0
                elif cold:
                    n = rng.choice((0, 1, 1, 2))
                else:
                    n = rng.choice((0, 0, 0, 0, 0, 0, 0, 1))
                u = u.move(n, st, cold and len(u.f) < 36 and not st["step"] % 5)
                st["step"] += 1
            st["input"] += 1
    return st


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

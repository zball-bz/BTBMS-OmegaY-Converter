"""分叉树在所有行前缀的末键读数与真实下降。"""

from __future__ import annotations

from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from random import Random

from experimental.fork_forest_cover import o, word
from experimental.fork_neighbor_checks import val
from experimental.fork_tree import Arm, Block, ForkTree, form
from experimental.fork_tree_cover import TreeState
from experimental.sibling import Siblings
from full import grades as gr
from full import raw_steps as raw
from full.embedding import bt_standard
from low.native_bt import _prefix, _word, bt_step


@dataclass(frozen=True)
class Position:
    i: int
    k: int


class Test:
    def __init__(self, z):
        self.d = z.d
        self.z = z
        self.prefixes = {}
        self.step = lru_cache(2500)(self._step)

        def visit(row):
            if row in self.prefixes:
                return
            self.prefixes[row] = tuple(
                form(self.d, row[:i])[1:] for i in range(len(row) + 1)
            )
            for x in row:
                if x.kids:
                    visit(x.kids)

        visit(z.roots)
        self.score = lru_cache(2200)(self._score)

    def _step(self, row, n):
        return gr.step(form(self.d, row), n)[1:]

    def _score(self, T):
        scores = {}
        for row, p in self.prefixes.items():
            i = bisect_right(p, T) - 1
            if i == len(row):
                continue
            assert T[: len(p[i])] == p[i]
            a, b = -1, len(T) + 2
            cur = row[: i + 1]
            if T <= self.step(cur, 0):
                b = 0
            else:
                a = 0
                b = 1
                while T > self.step(cur, b):
                    a = b
                    b *= 2
                    assert a <= len(T) + 2
                while b > a + 1:
                    m = (a + b) // 2
                    if T <= self.step(cur, m):
                        b = m
                    else:
                        a = m
            assert b <= len(T) + 2 and T <= self.step(cur, b)
            scores[row] = Position(i, b)
        return scores

    def inspect(self, f, n, stat, anc=(), path=()):
        d = self.d
        base = len(anc)
        ss = list(anc)
        top = list(path)
        for i, c in enumerate(f):
            x = base + i
            j = i + 1
            while j < len(f) and f[j] and f[j][0][0] >= x:
                j += 1
            T = gr._move(f[i + 1 : j], lambda k, x=x: k - x)
            stat["positions"] += 1
            assert T <= self.step(self.z.roots, n)
            scores = self.score(T)
            stat["scores"] += len(scores)
            ss.append((scores, []))
            top.append(x)

            def drop(row, z, T=T):
                a = row[z.i]
                if a.kids:
                    assert T <= self.step(a.kids, z.k)
                    stat["into"] += 1
                else:
                    assert z.k and T <= self.step(row[: z.i + 1], z.k - 1)
                    stat["self"] += 1

            W = ()
            for l, (p, h) in enumerate(c):
                W = o.add(W, gr.key(h, x))
                assert W < (o.named(x, d),)
                stat["slots"] += 1
                for row, z in ss[p][0].items():
                    r = x if p >= base else top[p]
                    L = len(self.prefixes[row][z.i])
                    if p < r <= p + L:
                        stat["fixed"] += 1
                        continue
                    a = row[z.i]
                    high = a.q.high(d)
                    D = val(d, d, p) + word(a.q.tail if high else (0,))
                    assert W <= D
                    if W == D:
                        assert l + 1 == len(c)
                        if high:
                            drop(row, z)
                        else:
                            k0 = 0
                            rule = Siblings(d, a.q, a.count)
                            while i + 1 + k0 < j and f[i + 1 + k0] == rule.F(
                                x + 1 + k0, x, p, True
                            ):
                                k0 += 1
                            assert k0 < a.count
                            ss[x][1].append((row, z, p, k0))
                            if not a.kids and not z.k and k0 == a.count - 1:
                                assert len(T) == k0
                        stat["sat"] += 1
                for row, z, p0, k0 in ss[p][1]:
                    if p >= base and x <= p + k0:
                        assert not T
                        stat["held"] += 1
                        continue
                    a = row[z.i].q
                    E = val(d, a.h, p0) + word(a.tail)
                    assert W <= E
                    if W == E:
                        target = ((p0, (a.r, ())),) if a.r > a.h else ()
                        assert c[l + 1 :] <= target and all(
                            u == p0 for u, _ in c[l + 1 :]
                        )
                        if c[l + 1 :] == target:
                            if k0 == row[z.i].count - 1:
                                drop(row, z)
                            else:
                                stat["early_hit"] += 1
                        stat["back"] += 1
                if h[1]:
                    self.inspect(h[1], n, stat, ss, top[:base] + [x] * (i + 1))


def draws(d, n, gen):
    def group(leaf):
        h = gen.randint(0, d)
        r = gen.randint(h, d)
        length = gen.choice((0, 0, 1, 2)) if leaf else gen.choice((0, 1, 1, 2, 3))
        return Block(
            h, tuple(sorted(gen.choices(range(h + 1), k=length), reverse=True)), r
        )

    def row(depth):
        arms = []
        for _ in range(gen.randrange(3)):
            q = group(True)
            arms.append(Arm(q, (), 1 if q.high(d) else gen.randint(1, 3)))
        if depth:
            for _ in range(gen.choice((1, 1, 2))):
                q = group(False)
                arms.append(
                    Arm(q, row(depth - 1), 1 if q.high(d) else gen.randint(1, 3))
                )
        # 用不同的首叶保证真子树低于当前表
        arms.append(Arm(Block(d, (d,) * (3 + depth), d)))
        arms.sort(key=lambda u: form(d, (u,)), reverse=True)
        return tuple(arms)

    for _ in range(n):
        yield ForkTree(d, row(gen.randrange(1, 4)))


def run(D=2, N=20, steps=30, seed=2414):
    st = Counter()
    g = Random(seed)
    for d in range(D + 1):
        for z in draws(d, N, g):
            y, b = z.terms()
            assert (
                z
                == ForkTree.read(False, y)
                == ForkTree.read(True, b)
                == ForkTree.parse(z.label())
            )
            st["read"] += 1
            if d == 0:
                from experimental.alias138 import get

                assert get(True).value(b) == y and get(False).value(y) == b
                st["cross"] += 1
            T = Test(z)
            for n in (0, 1, 2):
                v = bt_step(b, n)
                assert gr.encode(v, check=False)[1:] == T.step(z.roots, n)
                for k in range(steps):
                    if not v:
                        break
                    T.inspect(gr.encode(v, check=False), n, st)
                    st["tables"] += 1
                    v = bt_step(v, g.choice((0, 0, 1, 1, 2, 3)))
                    L = len(tuple(_word(v)))
                    if L > 880:
                        break
                    if L > 140 or (L > 5 and g.random() < 0.14):
                        v = _prefix(v, g.randint(1, L - 1))
                a = TreeState.make(z)
                for k in range(steps):
                    if not a.a:
                        break
                    try:
                        n1 = (
                            n
                            if not k
                            else g.choice((0, 0, 0, 0, 1, 1, 2))
                            if len(a.f) < 65
                            else 0
                        )
                        ck = len(a.f) < 38 and st["moves"] % 209 == 0
                        a.audit(st)
                        v = a.move(n1, st, ck)
                        v.audit(st)
                        assert v.complete() == raw.step(a.complete(), n1) and v.f < a.f
                        if ck:
                            assert bt_standard(gr.decode(v.f))
                            st["native"] += 1
                        st["moves"] += 1
                        st["positive"] += int(n1 > 0)
                        a = v
                    except OverflowError:
                        st["cut"] += 1
                        break
                    except Exception:
                        print("ERROR", z.label(), n, k, n1, st)
                        raise
    return st


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

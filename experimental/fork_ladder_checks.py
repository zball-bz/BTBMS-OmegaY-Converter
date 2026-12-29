"""原生双向解码、逐支覆盖、各个转交门槛的有限表检查。"""

from collections import Counter
from random import Random

from experimental import m_open as op
from experimental.fork_band import bare
from experimental.fork_forest import append as attach_b
from experimental.fork_forest_checks import cap as cap_b
from experimental.fork_forest_cover import State, raw_y
from experimental.fork_ladder import Block, ForkLadder, Series
from experimental.fork_neighbor_checks import val
from full import grades as gr
from full import raw_steps as raw
from full.embedding import bt_standard
from low.native_bt import _prefix, _word, bt_step


def start(z):
    a = Series(z.d, z.steps).table()[:-1]
    pos = []
    types = {}
    wait = []
    u = 0
    for i, s in enumerate(z.private):
        pos.append(u)
        wait.append((s, ()))
        u += sum(q.span(z.d) for q in s)
        if i < len(z.steps):
            types[2 * i] = z.steps[i]
            pos.append(u + 1)
            wait.append(((), ()))
            u += 2
    X = State(z.d, a, z.make()[1], tuple(pos), types, tuple(wait), (None,) * len(a))
    assert raw_y(X) == z.make()[0]
    return X


def draws(d, n, rng):
    def randq(short=False):
        h = rng.randint(0, d)
        r = rng.randint(h, d)
        a = (
            ()
            if short
            else tuple(
                sorted(rng.choices(range(h + 1), k=rng.randrange(4)), reverse=True)
            )
        )
        return Block(h, a, r)

    for trial in range(n):
        M = rng.randint(1, 4)
        R = [randq(True) for _ in range(M)]
        if rng.randrange(2):
            R = [R[0]] * M
        R.sort(reverse=True)
        palette = tuple(
            sorted((max(randq(), R[0]) for _ in range(rng.randint(1, 4))), reverse=True)
        )
        if trial % 2 == 0:
            ranks = sorted(
                rng.choices(range(1, len(palette) + 1), k=M + 1), reverse=True
            )
            P = tuple(palette[:x] for x in ranks)
        else:
            P = tuple(
                sorted(
                    (
                        tuple(
                            sorted(
                                (max(randq(), R[0]) for _ in range(rng.randint(1, 3))),
                                reverse=True,
                            )
                        )
                        for _ in range(M + 1)
                    ),
                    reverse=True,
                )
            )
        yield ForkLadder(d, P, tuple(R))


class Observer:
    def __init__(self, z, n):
        self.z = z
        self.fixed = []
        self.ends = []
        for i, row in enumerate(z.private):
            f = [()]
            attach_b(f, 0, z.d, row)
            self.fixed.append(tuple(f[1:]))
            u = ForkLadder(z.d, z.private[i:], z.steps[i:])
            self.ends.append(gr.step(u.make()[1], n)[1:])
        self.n = n

    def inspect(self, f, st, stack=(), levels=()):
        base = len(stack)
        stack = list(stack)
        levels = list(levels)
        z = self.z
        for i, c in enumerate(f):
            x = i + base
            j = i + 1
            while j < len(f) and f[j] and f[j][0][0] >= x:
                j += 1
            T = gr._move(f[i + 1 : j], lambda p, x=x: p - x)
            assert T <= self.ends[0]
            st["position"] += 1
            hits = []
            for k, (P, L) in enumerate(zip(self.fixed, self.ends)):
                if T > L:
                    continue
                if T < P:
                    j = next(i for i in range(len(P) + 1) if T[:i] != P[:i])
                    R = []
                    for q in z.private[k]:
                        if len(R) + q.span(z.d) >= j:
                            break
                        R.extend([None] * q.span(z.d))
                    H = P[: len(R)]
                    b = cap_b(z.d, H, q, 0, T)
                    st["early"] += 1
                    if k == len(z.steps) and len(H) + q.span(z.d) == len(P):
                        assert b <= self.n
                else:
                    assert k < len(z.steps) and T[: len(P)] == P
                    hits.append(k)
            stack.append((hits, []))
            levels.append(x)
            w0 = ()
            for u, (p, h) in enumerate(c):
                st["slot"] += 1
                w0 = op.add(w0, gr.key(h, x))
                assert w0 < (op.named(x, z.d),)
                tags, sats = stack[p]
                for k in tags:
                    r = x if p >= base else levels[p]
                    if p < r <= p + len(self.fixed[k]):
                        st["fixed"] += 1
                        continue
                    C = val(z.d, z.d, p) + (bare,)
                    assert w0 <= C
                    if w0 == C:
                        assert u + 1 == len(c)
                        stack[-1][1].append((k, p))
                        st["sat"] += 1
                for k, v in sats:
                    a = z.steps[k]
                    E = val(z.d, a.h, v)
                    assert w0 <= E
                    if w0 == E:
                        st["second"] += 1
                        rest = c[u + 1 :]
                        target = ((v, (a.r, ())),) if a.r > a.h else ()
                        assert all(p0 == v for p0, _ in rest) and rest <= target
                        if rest == target:
                            assert T <= self.ends[k + 1], (z, k, T, self.ends[k + 1])
                            st["tight"] += 1
                if h[1]:
                    self.inspect(h[1], st, stack, levels[:base] + [x] * (i + 1))


def run(D=2, N=12, rounds=26, seed=4008):
    rng = Random(seed)
    st = Counter()
    for d in range(D + 1):
        for z in draws(d, N, rng):
            y, b = z.terms()
            assert (
                z
                == ForkLadder.read(True, b)
                == ForkLadder.read(False, y)
                == ForkLadder.parse(z.label())
            )
            st["read"] += 1
            if d == 0:
                from experimental.alias138 import get

                assert get(False).value(y) == b and get(True).value(b) == y
                st["cross"] += 1
            for n in (0, 1, 2):
                u = start(z)
                for j in range(rounds):
                    if not u.a:
                        break
                    u.check(st)
                    a = raw_y(u)
                    k = (
                        n
                        if not j
                        else 0
                        if len(a) > 45 or len(u.f) > 100
                        else rng.choice((0, 0, 0, 0, 1, 1, 2))
                    )
                    check = st["moves"] % 73 == 0 and len(u.f) < 60
                    v = u.advance(k, check)
                    assert raw_y(v) == raw.step(a, k) and v.f < u.f
                    if check:
                        assert bt_standard(gr.decode(v.f))
                        st["native"] += 1
                    st["moves"] += 1
                    u = v
                if not n:
                    continue
                obs = Observer(z, n)
                v = bt_step(b, n)
                assert gr.encode(v, check=False)[1:] == obs.ends[0]
                for j in range(rounds):
                    if not v:
                        break
                    obs.inspect(gr.encode(v, check=False), st)
                    st["tables"] += 1
                    v = bt_step(v, rng.choice((0, 0, 1, 1, 2, 3)))
                    m = len(tuple(_word(v)))
                    if m > 880:
                        break
                    if m > 120 or (m > 5 and rng.random() < 0.16):
                        v = _prefix(v, rng.randint(1, m - 1))
    return st


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

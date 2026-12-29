"""早高位置可以共享但不必每一叶都用到底。"""

from collections import Counter
from random import Random

from experimental.sibling_mix_checks import inspect
from experimental.sibling_prefix import Block, SiblingPrefix
from experimental.sibling_prefix_cover import start
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import _prefix, _word, bt_step, reachable


def draws(d, n, rng):
    for i in range(n):
        b = rng.randint(2, 4)
        h = rng.randrange(d)
        Q = Block(
            h,
            tuple(sorted(rng.choices(range(h + 1), k=b), reverse=True)),
            rng.randint(h, d),
        )
        arms = [Q]
        for _ in range(rng.randint(1, 4)):
            a = arms[-1]
            while True:
                j = rng.randint(1, a.m)
                if j > 1:
                    g = a.h
                    tail = a.tail[: j - 1] + (rng.randint(0, a.tail[j - 1]),)
                else:
                    g = rng.randint(0, a.h)
                    tail = () if rng.randint(0, 1) else (rng.randint(0, g),)
                q = Block(g, tail, rng.randint(g, d))
                if q <= a:
                    break
            arms.append(q)
        yield SiblingPrefix(d, tuple(arms))


def rebase(q, p, gs):
    return tuple(
        tuple((u, j if j == p else gs[j - p - 1], d) for u, j, d in h[:-1]) + (w.END,)
        for h in q.q(p)
    )


def shift(z, rng, st):
    L = z.width
    span = L + z.m
    a = raw.step(z.table(), 4)[: 4 * span + 1]
    p = span
    gs = tuple(range(p + 1, p + z.q.m + 1))
    for m in range(z.m - 1, 0, -1):
        q = z.types[m]
        Q = z.types[m - 1]
        v = rebase(q, p, gs)
        assert all(a[-1][u] == h for u, h in zip(gs, v))
        g = gs[-1]
        x = len(a) - 1
        t = x + L - q.m + m
        s = raw.cap(a, g, v[-1], 1)[: t + 1]
        assert w.bad_root(s[-1]) == p
        gs = gs[:-1] + tuple(x + j for j in range(1 + Q.m - q.m))
        v2 = rebase(Q, p, gs)
        assert all(s[-1][u] == h for u, h in zip(gs, v2))
        out = raw.step(s, 2)
        delta = t - p
        for j in (0, 1):
            p1 = p + j * delta
            G = tuple(k + j * delta for k in gs)
            assert out[-1][p1] == w.extend((), p1, Q.r)
            assert all(out[-1][u] == h for u, h in zip(G, rebase(Q, p1, G)))
            for u in range(g, x):
                if a[-1][u] and a[-1][u] < v[-1]:
                    assert out[-1][u + j * delta] == w.moved(a[-1][u], p, j * delta)
                    st["carry"] += 1
        a = out
        j = rng.randrange(2)
        p += j * delta
        gs = tuple(u + j * delta for u in gs)
        st["pulse"] += 1
        st["change"] += int(q.m < Q.m)


def run(D=3, N=45, S=36, seed=6533):
    rng = Random(seed)
    st = Counter()
    for d in range(1, D + 1):
        for z in draws(d, N, rng):
            path = []
            try:
                y, b = z.terms()
                assert (
                    z
                    == SiblingPrefix.read(False, y)
                    == SiblingPrefix.read(True, b)
                    == SiblingPrefix.parse(z.label())
                )
                st["terms"] += 1
                shift(z, rng, st)
                for n in (0, 1, 2):
                    a = start(z, n)
                    path = []
                    for _ in range(S):
                        if not a.pos:
                            break
                        a.audit(st)
                        m = 0 if len(a.f) > 64 else rng.choice((0, 0, 0, 0, 1, 2))
                        if len(a.f) > 1600:
                            break
                        path.append(m)
                        cert = not st["moves"] % 257 and len(a.f) < 36
                        c = a.move(m, st, cert)
                        if cert:
                            assert bt_standard(gr.decode(c.f)) and reachable(
                                gr.decode(a.f), gr.decode(c.f)
                            )
                            st["native"] += 1
                        a = c
                        st["moves"] += 1
                    u = bt_step(b, n)
                    assert gr.encode(u, check=False) == z.form(n)
                    for _ in range(S):
                        if not u:
                            break
                        inspect(z, n, gr.encode(u, check=False), st)
                        st["table"] += 1
                        u = bt_step(u, rng.choice((0, 0, 1, 2, 2, 3)))
                        l = len(tuple(_word(u)))
                        if l > 850:
                            break
                        if l > 135 or (l > 5 and rng.random() < 0.12):
                            u = _prefix(u, rng.randint(1, l - 1))
            except Exception:
                print("ERROR", z.label(), path, st, flush=True)
                raise
    return st


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

"""不同次和不同回到早号的同组终末。"""

from collections import Counter
from random import Random

from experimental.fork_neighbor_checks import val
from experimental.sibling_checks import body, calc, rel
from experimental.sibling_mix import Block, SiblingMix, fee
from experimental.sibling_mix_cover import o, start, word
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import _prefix, _word, bt_step, reachable


def inspect(z, n, f, stat, prev=()):
    d = z.d
    base = len(prev)
    stack = list(prev)
    for i, c in enumerate(f):
        x = base + i
        T = body(f, i, base)
        key = rel(T, x)
        M = calc(T, x, z)
        assert M <= n
        stack.append([key, M, None])
        W = ()
        for u, (p, h) in enumerate(c):
            W = o.add(W, gr.key(h, x))
            stat["slots"] += 1
            C = val(d, d, p) + word((0,))
            assert W <= C
            if W == C:
                assert u + 1 == len(c)
                r = 0
                while (
                    len(T) > r
                    and r < z.m
                    and T[r] == fee(d, z.types[r], x + 1 + r, x, p, True)
                ):
                    r += 1
                assert r < z.m
                q = z.types[r]
                cover = (
                    body(f, i + r + 1, base)
                    if len(T) > r and T[r] == fee(d, q, x + r + 1, x, p)
                    else None
                )
                stack[x][2] = (p, r, cover, x + r + 1)
                stat["G"] += 1
            if stack[p][2]:
                k, r, U, y = stack[p][2]
                if p >= base and x <= p + r:
                    assert c == fee(d, z.types[x - p - 1], x, p, k, True) and not T
                    stat["H"] += 1
                else:
                    q = z.types[r]
                    E = val(d, q.h, k) + word(q.tail)
                    assert W <= E
                    if W == E:
                        D = max(E, val(d, q.r, k))
                        assert all(t == k for t, _ in c[u + 1 :])
                        Z = gr.strength(c, x)
                        assert Z <= D
                        if Z == D:
                            assert (
                                key < stack[k][0] and U is not None and key <= rel(U, y)
                            )
                            stat["F"] += 1
                            if r == z.m - 1:
                                assert M < stack[k][1]
                            elif q != z.q:
                                stat["lift"] += 1
            if h[1]:
                inspect(z, n, h[1], stat, stack)


def shift(z, rng, st):
    L = z.width
    gap = L + z.m
    a = raw.step(z.table(), 4)[: 4 * gap + 1]
    p = gap
    gs = tuple(p + i for i in range(1, L + 1))
    for c in range(z.m - 1, 0, -1):

        def charges(q, p=p, gs=gs):
            return tuple(
                tuple((i, s if s == p else gs[s - p - 1], r) for i, s, r in h[:-1])
                + (w.END,)
                for h in q.q(p)
            )

        q = z.types[c]
        v = charges(q)
        assert all(a[-1][s] == h for s, h in zip(gs, v))
        g = gs[-1]
        assert all(a[g][s] < v[-1] for s in range(p + 1, g))
        x = len(a) - 1
        t = x + c
        s = raw.cap(a, g, v[-1], 1)[: t + 1]
        gs = gs[:-1] + (x,)
        h = z.types[c - 1]
        v2 = charges(h, p, gs)
        assert all(s[t][u] == j for u, j in zip(gs, v2))
        assert w.bad_root(s[t]) == p
        assert v2[-1] >= v[-1]
        S = raw.step(s, 2)
        length = t - p
        for j in range(2):
            p1 = p + length * j
            G = tuple(i + length * j for i in gs)
            hs = charges(h, p1, G)
            assert all(S[-1][u] == e for u, e in zip(G, hs))
            assert S[-1][p1] == w.extend((), p1, h.r)
            for m, k in enumerate(z.types[: c - 1], 1):
                A = S[G[-1] + m]
                assert all(A[s] == e for s, e in zip(G, charges(k, p1, G)))
            for i in range(g, x):
                if a[-1][i] and a[-1][i] < v[-1]:
                    assert S[-1][i + length * j] == w.moved(a[-1][i], p, length * j)
                    st["kept"] += 1
        a = S
        z0 = rng.randint(0, 1)
        gs = tuple(x + length * z0 for x in gs)
        p += length * z0
        st["pulse"] += 1
        st["new_tariff"] += int(q != h)


def draws(d, N, rng):
    for j in range(N):
        L = 1 if j % 2 or d == 0 else rng.randint(2, 4)
        h = rng.randrange(max(1, d))
        first = tuple(sorted(rng.choices(range(h + 1), k=L - 1), reverse=True))
        q = []
        for _ in range(rng.randint(2, 5)):
            if L == 1:
                h = rng.randint(0, d)
                tail = (rng.randint(0, h),) if h < d and rng.randint(0, 1) else ()
            else:
                tail = first + (rng.randint(0, first[-1]),)
            q.append(Block(h, tail, rng.randint(h, d)))
        yield SiblingMix(d, tuple(sorted(q, reverse=True)))


def run(D=3, N=50, steps=35, seed=5548):
    rng = Random(seed)
    st = Counter()
    for d in range(D + 1):
        for z in draws(d, N, rng):
            y, b = z.terms()
            assert (
                z
                == SiblingMix.parse(z.label())
                == SiblingMix.read(False, y)
                == SiblingMix.read(True, b)
            )
            st["terms"] += 1
            st["distinct"] += int(len(set(z.types)) > 1)
            path = []
            try:
                shift(z, rng, st)
                for n in range(3):
                    a = start(z, n, not st["starts"] % 109)
                    st["starts"] += 1
                    p = bt_step(b, n)
                    assert gr.encode(p, check=False) == z.form(n)
                    for _ in range(steps):
                        if not p:
                            break
                        inspect(z, n, gr.encode(p, check=False), st)
                        st["tables"] += 1
                        p = bt_step(p, rng.choice((0, 0, 1, 1, 2, 3)))
                        k = len(tuple(_word(p)))
                        if k > 820:
                            break
                        if k > 150 or (k > 5 and rng.random() < 0.12):
                            p = _prefix(p, rng.randint(1, k - 1))
                    path = []
                    for _ in range(steps):
                        if not a.pos:
                            break
                        a.audit(st)
                        k = 0 if len(a.f) > 140 else rng.choice((0, 0, 0, 1, 1, 2, 3))
                        path.append(k)
                        cert = len(a.f) < 46 and not st["moves"] % 151
                        b1 = a.move(k, st, cert)
                        if cert:
                            assert bt_standard(gr.decode(b1.f)) and reachable(
                                gr.decode(a.f), gr.decode(b1.f)
                            )
                            st["native"] += 1
                        a = b1
                        st["moves"] += 1
            except Exception:
                print("failure", z.label(), n if path else None, path, st, flush=True)
                raise
    return st


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

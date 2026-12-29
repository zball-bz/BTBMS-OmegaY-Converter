"""真实入口、同组补列、未开叶、F₀ 首切比较和一次降标。"""

from collections import Counter
from random import Random

from experimental.fork_forest import one
from experimental.fork_neighbor_checks import val
from experimental.fork_series_cover import o, word
from experimental.m_packets import cap
from experimental.sibling import Block, Siblings
from experimental.sibling_cover import start
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import _prefix, _word, bt_step, reachable


def rel(T, x, atoms=()):
    def label(k):
        if k >= x:
            return (2, k - x)
        if k in atoms:
            return (1, atoms.index(k))
        return (0, k)

    return gr._move(T, label)


def calc(T, x, z):
    s = 0
    while T[: z.m + 1] == z.front(x, z.m - 1, True):
        s += 1
        T = T[z.m + 1 :]
        x += z.m + 1
    return s


def body(f, i, base):
    p = base + i
    j = i + 1
    while j < len(f) and f[j] and f[j][0][0] >= p:
        j += 1
    return f[i + 1 : j]


def audit(z, n, f, stat, prev=()):
    d, q = z.d, z.q
    base = len(prev)
    stack = list(prev)
    for i, c in enumerate(f):
        x = i + base
        T = body(f, i, base)
        key = rel(T, x)
        rank = calc(T, x, z)
        assert rank <= n
        stack.append([key, rank, None])
        W = ()
        for j, (p, h) in enumerate(c):
            W = o.add(W, gr.key(h, x))
            C = val(d, d, p) + word((0,))
            assert W <= C
            stat["slot"] += 1
            if W == C:
                assert j + 1 == len(c)
                r = 0
                while len(T) > r and T[r] == z.F(x + r + 1, x, p, True):
                    r += 1
                assert r < z.m
                F0 = (
                    body(f, i + r + 1, base)
                    if len(T) > r and T[r] == z.F(x + r + 1, x, p)
                    else None
                )
                y = x + r + 1
                stack[-1][2] = (p, r, F0, y)
                stat["sat"] += 1
            if stack[p][2] is not None:
                a, r, F0, y = stack[p][2]
                E = val(d, q.h, a) + word(q.tail)
                D = max(E, val(d, q.r, a))
                assert W <= E
                if p >= base and x <= p + r:
                    assert c == z.F(x, p, a, True) and not T
                    stat["mark"] += 1
                elif W == E:
                    Z = gr.strength(c, x)
                    assert Z <= D and all(k == a for k, h0 in c[j + 1 :])
                    if Z == D:
                        assert key < stack[a][0]
                        assert F0 is not None and key <= rel(F0, y)
                        stat["direct_envelope"] += 1
                        if x != y:
                            stat["indirect"] += 1
                        if r == z.m - 1:
                            assert rank < stack[a][1]
            if h[1]:
                audit(z, n, h[1], stat, stack)


def shift(z, N, L, stat):
    d = z.d
    q = z.q
    span = q.m + z.m
    p = span
    g = p + q.m
    src = w.step(z.y(), N)[: N * span + 1]
    x = len(src) - 1
    h = q.q(p)[-1]
    early = w.encode(src, check=False)
    assert early[x][g] == h
    v = cap(src, g, h, 1)
    tgt = x + z.m - 1
    u = v[: tgt + 1]
    assert w.standard(u)
    tab = w.encode(u, check=False)
    assert w.bad_root(tab[tgt]) == p
    assert tab[x][p] == w.extend((), p, d + 1)
    assert tab[tgt][p] == w.extend((), p, q.r + 1)
    b = w.step(u, L)
    ids = tuple(range(p + 1, g)) + (x,)

    def on(k):
        return x if k == g else k

    fees = tuple(
        tuple((a, on(k), t) for a, k, t in o1[:-1]) + (w.END,) for o1 in q.q(p)
    )
    y = w.encode(b, check=False)
    width = tgt - p
    for i in range(L):
        P = p + i * width
        slots = tuple(a + i * width for a in ids)
        charge = tuple(w.moved(h0, p, i * width) for h0 in fees)
        for j in range(i + 1, L + 1):
            t = p + j * width
            assert y[t][P] == w.extend((), P, q.r)
            for a, v0 in zip(slots, charge):
                assert y[t][a] == v0
                assert y[a][P] == w.extend((), P, d + 1)
                stat["new_edge"] += 1
        for k in range(1, z.m - 1):
            t = slots[-1] + k
            assert w.bad_root(y[t]) == P
            assert all(y[t][a] == v0 for a, v0 in zip(slots, charge))
    stat["shift"] += 1


def trials(z, n, g, st, steps):
    s = start(z, n, not st["starts"] % 43)
    st["starts"] += 1
    b = bt_step(z.bt(), n)
    assert gr.encode(b, check=False) == z.form(n)
    for _ in range(steps):
        if not b:
            break
        audit(z, n, gr.encode(b, check=False), st)
        st["terms"] += 1
        b = bt_step(b, g.choice((0, 0, 1, 1, 2, 3)))
        M = len(tuple(_word(b)))
        if M > 800:
            break
        if M > 155 or M > 5 and g.random() < 0.12:
            b = _prefix(b, g.randint(1, M - 1))
    for _ in range(steps):
        if not s.pos:
            break
        s.inspect(st)
        k = g.choice((0, 0, 0, 0, 1, 2)) if len(s.f) < 105 else 0
        cert = len(s.f) < 36 and not st["moves"] % 107
        t = s.advance(k, st, cert)
        if cert:
            assert bt_standard(gr.decode(t.f))
            assert reachable(gr.decode(s.f), gr.decode(t.f))
            st["native"] += 1
        s = t
        st["moves"] += 1


def repeat_release(z, rng, st):
    q = z.q
    a = q.m + z.m
    y = raw.step(z.table(), 4)[: 4 * a + 1]
    p = a
    gs = tuple(p + i for i in range(1, q.m + 1))

    def price(gs, p):
        t = q.q(p)
        return tuple(
            tuple((i, k if k == p else gs[k - p - 1], j) for i, k, j in h[:-1])
            + (w.END,)
            for h in t
        )

    for m in range(z.m - 1, 0, -1):
        v = price(gs, p)
        g = gs[-1]
        end = len(y) - 1
        old = y
        assert all(old[end][j] == h for j, h in zip(gs, v))
        assert all(old[g][j] < v[-1] for j in range(p + 1, g))
        t = end + m
        s = raw.cap(y, g, v[-1], 1)[: t + 1]
        G = gs[:-1] + (end,)
        original = price(G, p)
        Q = s
        assert w.bad_root(Q[t]) == p
        assert all(Q[t][j] == h for j, h in zip(G, original))
        assert all(Q[end][j] < original[-1] for j in range(p + 1, end))
        new = raw.step(s, 2)
        S = new
        width = t - p
        for j in (0, 1):
            p1 = p + j * width
            just = tuple(x + j * width for x in G)
            fees = price(just, p1)
            assert all(S[-1][x] == h for x, h in zip(just, fees))
            assert S[-1][p1] == one(p1, q.r)
            assert all(S[just[-1] + i][p1] == one(p1, q.r + 1) for i in range(1, m))
            for i in range(g, end):
                if old[end][i] and old[end][i] < v[-1]:
                    assert S[-1][i + j * width] == w.moved(old[end][i], p, j * width)
                    st["kept"] += 1
        j = rng.randrange(2)
        p = p + j * width
        gs = tuple(x + j * width for x in G)
        y = new
        st["pulse"] += 1


def run(D=2, N=20, steps=32, seed=44800):
    st = Counter()
    rng = Random(seed)
    for d in range(D + 1):
        for _ in range(N):
            h = rng.randrange(d + 1)
            r = rng.randint(h, d)
            tail = (
                ()
                if h == d
                else tuple(
                    sorted(rng.choices(range(h + 1), k=rng.randint(0, 4)), reverse=True)
                )
            )
            z = Siblings(d, Block(h, tail, r), rng.randint(2, 5))
            try:
                y, b = z.terms()
                assert (
                    z
                    == Siblings.read(False, y)
                    == Siblings.read(True, b)
                    == Siblings.parse(z.label())
                )
                shift(z, 4, 3, st) if z.d <= 2 and z.m <= 3 and z.q.m <= 2 else None
                repeat_release(z, rng, st)
                for n in (0, 1, 2):
                    trials(z, n, rng, st, steps)
            except Exception:
                print("FAIL", z.label(), st, flush=True)
                raise
    return st


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

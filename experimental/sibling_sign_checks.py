"""多高位混合序列的当场压力和重复步。"""

from collections import Counter
from random import Random

from experimental.sibling_checks import body, rel
from experimental.sibling_sign_cover import B, Signed, high, o, start, val, word
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w
from low.native_bt import _prefix, _word, bt_step


def user(z, p, g, x):
    return z.core(x, g, p) + ((p, (z.d, ())), (p, B))


def score(z, T, g, p):
    u, k = 0, 0
    while u < len(T) and u < z.m and T[u] == z.row(u, g + u + 1, g, p):
        u += 1
    assert u < z.m
    kind = z.phase(u)
    if kind == "-" and len(T) > u:
        t = z.labels[u][0] - 1
        q = z.core(g + u + 1, g, p)
        c = T[u]
        if c[: len(q)] == q:
            for v in c[len(q) :]:
                if v != (g, (t, ())):
                    break
                k += 1
    if kind == "=":
        t = T
        while (
            len(t) > u
            and all(t[i] == z.row(i, g + i + 1, g, p) for i in range(u))
            and t[u] == user(z, p, g, g + u + 1)
        ):
            k += 1
            g += u + 1
            t = t[u + 1 :]
    return u, k


def plus_rank(z, t, p):
    k = 0
    while len(t) > z.m:
        g = p + 1
        L = (z.form()[1],)
        if t[0] != gr._move(L, lambda i, p=p: p + i)[0]:
            break
        if any(t[i + 1] != z.row(i, g + i + 1, g, p) for i in range(z.m - 1)):
            break
        if t[z.m] != z.row(-1, g + z.m, g, p)[:-1]:
            break
        p += z.m + 1
        t = t[z.m + 1 :]
        k += 1
    return k


def inspect(z, n, f, st, path=()):
    d = z.d
    stack = list(path)
    base = len(path)
    for i, c in enumerate(f):
        x = base + i
        t = body(f, i, base)
        key = rel(t, x)
        rank = plus_rank(z, t, x) if z.phase(-1) == "+" else 0
        assert rank <= n
        stack.append([key, rank, None])
        W = ()
        for j, (a, h) in enumerate(c):
            W = o.add(W, gr.key(h, x))
            assert W <= high(d, a)
            st["slots"] += 1
            if W == high(d, a):
                assert j + 1 == len(c)
                u, k = score(z, t, x, a)
                y = x + u + 1
                cap = (
                    body(f, i + u + 1, base)
                    if z.phase(u) == "+"
                    and len(t) > u
                    and t[u] == z.row(u, y, x, a)[:-1]
                    else None
                )
                if u == z.m - 1 and z.phase(u) != "+":
                    assert k <= n
                stack[x][2] = (a, u, k, cap, y)
                st["G"] += 1
            if stack[a][2]:
                p, u, k, cap, y = stack[a][2]
                if a >= base and x <= a + u:
                    assert c == z.row(x - a - 1, x, a, p) and not t
                    st["hidden"] += 1
                else:
                    D = val(d, z.h, p) + word(z.inner)
                    K, I = z.labels[u]
                    s = z.phase(u)
                    if s == "-":
                        assert W < D + word((K - 1,) * (k + 1))
                        st["bound"] += 1
                    elif s == "=":
                        assert W <= D
                        if W == D:
                            Y = user(z, p, a, x)[1 + int(z.h > 0) + len(z.inner) :]
                            assert c[j + 1 :] <= Y
                            if c[j + 1 :] == Y:
                                assert score(z, t, x, p) < (u, k)
                                st["reset"] += 1
                                if u < z.m - 1:
                                    st["early_reset"] += 1
                    else:
                        E = D + word((K,))
                        assert W <= E
                        if W == E:
                            Z = max(E, val(d, I - 1, p))
                            total = gr.strength(c, x)
                            assert total <= Z
                            if total == Z:
                                assert key < stack[p][0]
                                assert cap is not None and key <= rel(cap, y)
                                if u == z.m - 1:
                                    assert rank < stack[p][1]
                                st["transfer"] += 1
            if h[1]:
                inspect(z, n, h[1], st, stack)


def draws(d, N, g):
    for i in range(N):
        h = g.randint(0, d - 1)
        prefix = tuple(sorted(g.choices(range(h + 1), k=g.randint(1, 3)), reverse=True))
        if d > 1 and i % 3:
            h = g.randint(1, d - 1)
            prefix = tuple(
                sorted(g.choices(range(1, h + 1), k=g.randint(1, 3)), reverse=True)
            )
        top = prefix[-1]
        L = []
        for _ in range(g.randint(2, 5)):
            k = g.randint(0, top)
            j = g.randint(h, d + 1) if g.choice((0, 0, 1)) == 0 else h
            L.append((k, j))
        if i % 4 == 0:
            L[-1] = (0, h)
        if top and i % 5 == 1:
            L = [(max(1, k), r) for k, r in L] + [(1, h)]
        yield Signed(d, h, prefix, tuple(sorted(L, reverse=True)))


def stations(z, st):
    m = z.m

    def prep(a, p, gs, c, n):
        g = gs[-1]
        r = z.phase(c - 1)
        assert w.bad_root(a[-1]) == (p if r == "+" else g)
        out = raw.step(a, n)
        if r == "+":
            span = len(a) - 1 - p
            p1 = p + span
            G = tuple(u + span for u in gs)
            assert out[p1][p] == w.extend((), p, z.labels[c - 1][1] - 1)
            assert all(
                out[p1][u] == z.price(p, u, h)
                for u, h in zip(gs, z.inner + (z.labels[c - 1][0],))
            )
            return out, p1, G
        span = len(a) - 1 - g
        if r == "=":
            h0 = z.price(p, gs[-2], z.inner[-1])
        for i in range(n):
            q = g + i * span
            old = z.price(p, q, z.labels[c - 1][0] - 1) if r == "-" else h0
            for j in range(i + 1, n + 1):
                assert out[g + j * span][q] == old
        return out, p, gs[:-1] + (g + span,)

    a = z.table()
    p = 0
    gs = tuple(range(1, z.width + 1))
    for c in range(m, 0, -1):
        a1, p1, b = prep(a, p, gs, c, 2)
        st["open" + z.phase(c - 1)] += 1
        if c == 1:
            break
        if z.phase(c - 1) == "+":
            x = p + 2 * (len(a) - 1 - p)
            G = b[-1]
            h = z.price(p1, G, z.labels[c - 1][0])
            a = raw.cap(a1, G, h, 1, x)[: len(a1) + c - 1]
            b = b[:-1] + (len(a1) - 1,)
        else:
            a = a1[: b[-1] + c]
        p = p1
        gs = b
        assert a[-1][p] == w.extend((), p, z.labels[c - 2][1])
        assert all(
            a[-1][u] == z.price(p, u, k)
            for u, k in zip(gs, z.inner + (z.labels[c - 2][0],))
        )
        st["remains"] += 1


def run(D=3, N=35, S=38, seed=8805):
    g = Random(seed)
    st = Counter()
    for d in range(1, D + 1):
        for z in draws(d, N, g):
            path = []
            try:
                y, b = z.terms()
                assert (
                    z
                    == Signed.parse(z.label())
                    == Signed.read(False, y)
                    == Signed.read(True, b)
                )
                st["terms"] += 1
                stations(z, st)
                for n in range(3):
                    v = bt_step(b, n)
                    for j in range(S):
                        if not v:
                            break
                        inspect(z, n, gr.encode(v, check=False), st)
                        st["tables"] += 1
                        v = bt_step(v, g.choice((0, 0, 1, 1, 2, 3)))
                        m = len(tuple(_word(v)))
                        if m > 880:
                            break
                        if m > 130 or (m > 6 and g.random() < 0.13):
                            v = _prefix(v, g.randint(1, m - 1))
                    a = start(z, n)
                    path = []
                    for j in range(S):
                        if not a.pos:
                            break
                        a.audit(st)
                        s = (
                            0
                            if len(a.f) > 82 or len(a.full) > 28
                            else g.choice((0, 0, 0, 0, 1, 1, 2))
                        )
                        path.append(s)
                        ok = (
                            len(a.f) < 24
                            and z.phase(-1) != "-"
                            and not st["steps"] % 131
                        )
                        c = a.advance(s, st, ok)
                        a = c
                        st["steps"] += 1
            except Exception:
                print("ERROR", z.label(), path, st, flush=True)
                raise
    return st


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

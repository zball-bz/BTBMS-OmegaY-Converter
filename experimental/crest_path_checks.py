from collections import Counter
from random import Random

from experimental.crest_path import Charge, DeepPath
from experimental.crest_path_cover import Live, gr
from experimental.sibling_checks import body, rel
from experimental.sibling_path_checks import ports
from experimental.sibling_path_cover import o, val, word
from low.native_bt import _prefix, _word, bt_step


def draws(d, n, rng):
    for j in range(n):
        L = tuple(sorted(rng.choices(range(d + 1), k=rng.randint(2, 4)), reverse=True))
        if j % 4 == 1:
            L = (d,) * len(L)
        seq = [Charge(d, L, rng.randint(d, d + 1))]
        for _ in range(rng.randint(0, 4)):
            old = seq[-1]
            while True:
                b = rng.randint(1, old.b)
                if b > 1:
                    h = d
                    l = old.L[: b - 1] + (rng.randint(0, old.L[b - 1]),)
                else:
                    h = rng.randint(0, old.h)
                    l = () if rng.randrange(4) == 0 else (rng.randint(0, h),)
                i = rng.randint(h + int(not l and not h), d + 1)
                q = Charge(h, l, i)
                if q <= old:
                    break
            seq.append(q)
        yield DeepPath(d, tuple(seq))


def run(D=2, N=20, S=32, seed=500):
    g = Random(seed)
    st = Counter()
    bg = Random(seed + 1)
    for d in range(D + 1):
        for z in draws(d, N, g):
            path = []
            try:
                y, b = z.terms()
                assert z == DeepPath.read(True, b) == DeepPath.read(False, y)
                if not d:
                    from experimental.alias138 import get

                    assert get(False).value(y) == b and get(True).value(b) == y
                    st["cross"] += 1
                ports(z, st)
                for n in range(3):
                    u = bt_step(b, n)
                    for _ in range(S):
                        if not u:
                            break
                        inspect(z, n, gr.encode(u, check=False), st)
                        st["bt"] += 1
                        u = bt_step(u, bg.choice((0, 0, 1, 1, 2, 3)))
                        length = len(tuple(_word(u)))
                        if length > 840:
                            break
                        if length > 120 or (length > 6 and bg.random() < 0.15):
                            u = _prefix(u, bg.randint(1, length - 1))
                    a = Live.start(z, n, st)
                    path = [n]
                    for _ in range(S):
                        if not a.pos:
                            break
                        a.check(st)
                        k = (
                            0
                            if len(a.f) > 72 or len(a.full) > 30
                            else g.choice((0, 0, 0, 0, 1, 1, 2))
                        )
                        path.append(k)
                        a = a.move(k, st, not st["moves"] % 317 and len(a.f) < 21)
                        st["moves"] += 1
                st["terms"] += 1
            except Exception:
                print("FAIL", z.label(), path, st, flush=True)
                raise
    return st


def complete(z, q, x, g, p):
    A = q.K(z.d, x, g, p)
    return A + gr.rest(z.G(x, p), x, A, x)


def measure(z, t, g, p):
    i = z.absorbed
    u = i
    while (
        u < z.m and u - i < len(t) and t[u - i] == z.qs[u].row(z.d, g + 1 + u - i, g, p)
    ):
        u += 1
    assert u < z.m
    q = z.qs[u]
    l = u - i
    b = 0
    if q.kind == "=":
        while (
            len(t) > l
            and all(t[j] == z.qs[j + i].row(z.d, g + j + 1, g, p) for j in range(l))
            and t[l] == complete(z, q, g + l + 1, g, p)
        ):
            b += 1
            g += l + 1
            t = t[l + 1 :]
    if q.kind == "-" and l < len(t):
        A = q.K(z.d, g + l + 1, g, p)
        if t[l][: len(A)] == A:
            for v in t[l][len(A) :]:
                if v != (g, (q.k - 1, ())):
                    break
                b += 1
    return u, b


def groups(z, t, x):
    n = 0
    if z.qs[-1].kind != "+":
        return n
    m = z.m - z.absorbed
    if not m:
        while t and t[0] == z.G(x + 1, x)[:-1]:
            t = t[1:]
            x += 1
            n += 1
    else:
        while len(t) > m and t[0] == z.G(x + 1, x):
            if any(
                t[j + 1] != z.qs[z.absorbed + j].row(z.d, x + 2 + j, x + 1, x)
                for j in range(m - 1)
            ):
                break
            if t[m] != z.qs[-1].row(z.d, x + m + 1, x + 1, x)[:-1]:
                break
            t = t[m + 1 :]
            x += m + 1
            n += 1
    return n


def inspect(z, n, f, st, path=()):
    d = z.d
    base = len(path)
    stack = list(path)
    for i, c in enumerate(f):
        x = base + i
        T = body(f, i, base)
        k = groups(z, T, x)
        assert k <= n
        key = rel(T, x)
        stack.append([k, key, None])
        W = ()
        for j, (p, h) in enumerate(c):
            W = o.add(W, gr.key(h, x))
            C = gr.strength(z.G(x, p), x)
            assert W <= C
            st["slots"] += 1
            if W == C:
                assert j + 1 == len(c)
                u, b = measure(z, T, x, p)
                if u + 1 == z.m:
                    assert b <= n
                l = u - z.absorbed
                y = x + 1 + l
                q = z.qs[u]
                cap = (
                    body(f, i + l + 1, base)
                    if q.kind == "+" and len(T) > l and T[l] == q.row(d, y, x, p)[:-1]
                    else None
                )
                stack[x][2] = (p, u, b, cap, y)
            if stack[p][2]:
                a, u, b, cap, y = stack[p][2]
                if p >= base and x <= p + u - z.absorbed:
                    assert not T
                    continue
                q = z.qs[u]
                A = val(d, 0 if q.direct else q.h, a) + word(q.L[:-1])
                if q.kind == "-":
                    assert W < A + word((q.k - 1,) * (b + 1))
                    st["negative"] += 1
                elif q.kind == "=":
                    assert W <= A
                    if W == A:
                        tail = complete(z, q, x, p, a)[len(A) :]
                        assert c[j + 1 :] <= tail
                        if c[j + 1 :] == tail:
                            assert measure(z, T, x, a) < (u, b)
                            st["loops"] += 1
                else:
                    E = A + word(q.L[-1:])
                    assert W <= E
                    if W == E:
                        D = max(E, val(d, q.i - 1, a))
                        Z = gr.strength(c, x)
                        assert Z <= D
                        if Z == D:
                            assert (
                                cap is not None
                                and key <= rel(cap, y)
                                and key < stack[a][1]
                            )
                            st["rise"] += 1
                            if u + 1 == z.m:
                                assert k < stack[a][0]
            if h[1]:
                inspect(z, n, h[1], st, stack)


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

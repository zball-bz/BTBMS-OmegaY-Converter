from collections import Counter
from random import Random

from experimental.sibling_checks import body, rel
from experimental.sibling_path import B, Charge, G, Path, one
from experimental.sibling_path_cover import Live, high, o, val, word
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w
from low.native_bt import _prefix, _word, bt_step


def draws(d, N, g):
    def ch(h, L, m):
        a = h + int(not L and not h)
        j = g.randint(a, d + 1) if (not L and not h) or g.randint(0, 1) else h
        return Charge(h, L, j)

    for i in range(N):
        h = g.randint(1 if d > 1 and i % 2 else 0, d - 1)
        L = tuple(
            sorted(
                g.choices(range(int(bool(h) and i % 3 > 0), h + 1), k=g.randint(2, 4)),
                reverse=True,
            )
        )
        seq = [ch(h, L, i)]
        for _ in range(g.randint(1, 4)):
            prev = seq[-1]
            while True:
                j = g.randint(1, prev.b)
                if j == 1:
                    h = g.randint(0, prev.h)
                    L = () if g.randrange(4) == 0 else (g.randint(0, h),)
                else:
                    h = prev.h
                    L = prev.L[: j - 1] + (g.randint(0, prev.L[j - 1]),)
                q = ch(h, L, i)
                if q <= prev:
                    break
            seq.append(q)
        yield Path(d, tuple(seq))


def reset(z, q, x, g, p):
    return q.K(z.d, x, g, p) + ((p, (z.d, ())), (p, B))


def measure(z, t, g, p):
    u = 0
    while u < z.m and u < len(t) and t[u] == z.qs[u].row(z.d, g + u + 1, g, p):
        u += 1
    assert u < z.m
    q = z.qs[u]
    b = 0
    if q.kind == "=":
        while (
            len(t) > u
            and all(t[i] == a.row(z.d, g + i + 1, g, p) for i, a in enumerate(z.qs[:u]))
            and t[u] == reset(z, q, g + u + 1, g, p)
        ):
            b += 1
            t = t[u + 1 :]
            g += u + 1
    elif q.kind == "-" and len(t) > u:
        col = t[u]
        E = q.K(z.d, g + u + 1, g, p)
        if col[: len(E)] == E:
            for a in col[len(E) :]:
                if a != (g, (q.k - 1, ())):
                    break
                b += 1
    return u, b


def count(z, T, x):
    if z.qs[-1].kind != "+":
        return 0
    n = 0
    while len(T) > z.m:
        if T[0] != G(z.d, x):
            break
        if any(
            T[i + 1] != q.row(z.d, x + i + 2, x + 1, x) for i, q in enumerate(z.qs[:-1])
        ):
            break
        if T[z.m] != z.qs[-1].row(z.d, x + z.m + 1, x + 1, x)[:-1]:
            break
        T = T[z.m + 1 :]
        x += z.m + 1
        n += 1
    return n


def inspect(z, n, f, st, prior=()):
    d = z.d
    base = len(prior)
    stack = list(prior)
    for i, c in enumerate(f):
        x = i + base
        t = body(f, i, base)
        L = count(z, t, x)
        assert L <= n
        key = rel(t, x)
        stack.append([L, key, None])
        W = ()
        for j, (p, h) in enumerate(c):
            W = o.add(W, gr.key(h, x))
            st["slots"] += 1
            assert W <= high(d, p)
            if W == high(d, p):
                assert j + 1 == len(c)
                u, b = measure(z, t, x, p)
                q = z.qs[u]
                if u == z.m - 1:
                    assert b <= n
                y = x + u + 1
                cap = (
                    body(f, i + u + 1, base)
                    if q.kind == "+" and len(t) > u and t[u] == q.row(d, y, x, p)[:-1]
                    else None
                )
                stack[-1][2] = (p, u, b, cap, y)
                st["G"] += 1
            if stack[p][2]:
                a, u, b, cap, y = stack[p][2]
                q = z.qs[u]
                if p >= base and x <= p + u:
                    assert c == z.qs[x - p - 1].row(d, x, p, a) and not t
                    st["fixed"] += 1
                else:
                    A = val(d, (0 if q.direct else q.h), a) + word(q.L[:-1])
                    if q.kind == "-":
                        assert W < A + word((q.k - 1,) * (b + 1))
                        st["bound"] += 1
                    elif q.kind == "=":
                        assert W <= A
                        if W == A:
                            assert c[j + 1 :] <= ((a, (d, ())), (a, B))
                            if c[j + 1 :] == ((a, (d, ())), (a, B)):
                                assert measure(z, t, x, a) < (u, b)
                                st["feedback"] += 1
                    else:
                        E = A + word(q.L[-1:])
                        assert W <= E
                        if W == E:
                            Z = gr.strength(c, x)
                            D = max(E, val(d, q.i - 1, a))
                            assert Z <= D
                            if Z == D:
                                assert (
                                    key < stack[a][1]
                                    and cap is not None
                                    and key <= rel(cap, y)
                                )
                                if u + 1 == z.m:
                                    assert L < stack[a][0]
                                st["send"] += 1
            if h[1]:
                inspect(z, n, h[1], st, stack)


def ports(z, st):
    p = 0
    g = z.qs[-1].b
    data = z.table()
    for k in range(z.m - 1, -1, -1):
        q = z.qs[k]
        assert w.bad_root(data[-1]) == (p if q.kind == "+" else g)
        N = 2
        v = raw.step(data, N)
        if not k:
            break
        next = z.qs[k - 1]
        b = next.b - q.b
        if q.kind == "+":
            L = len(data) - 1 - p
            P = p + L
            U = g + L
            x = p + N * L
            t = q.branch(P, U, q.b - 1)
            assert v[x][U] == t
            shifted = raw.cap(v, U, t, 1, x)
            x0 = len(v) - 1
            for i in range(U, x):
                if v[x][i] and v[x][i] < t:
                    assert shifted[x0][i] == v[x][i]
                    st["strict"] += 1
            p = P
            g = x0 + b
            data = shifted[: x0 + (z.width - q.b) + k + 1]
        else:
            L = len(data) - 1 - g
            g += L + b
            data = v[: g + z.width - next.b + k + 1]
        assert data[-1][p] == one(p, next.i)
        assert data[-1][g] == next.branch(p, g, next.b - 1)
        st["ports"] += 1
        st["new"] += int(b > 0)


def run(D=3, N=50, S=35, seed=8875):
    g = Random(seed)
    st = Counter()
    for d in range(1, D + 1):
        for z in draws(d, N, g):
            path = []
            try:
                y, b = z.terms()
                assert (
                    z
                    == Path.parse(z.label())
                    == Path.read(True, b)
                    == Path.read(False, y)
                )
                st["inputs"] += 1
                ports(z, st)
                for n in range(3):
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
                        cert = not st["moves"] % 199 and len(a.f) < 25
                        a = a.move(k, st, cert)
                        st["moves"] += 1
                    t = bt_step(b, n)
                    for _ in range(S):
                        if not t:
                            break
                        inspect(z, n, gr.encode(t, check=False), st)
                        st["terms"] += 1
                        t = bt_step(t, g.choice((0, 0, 1, 2, 2, 3)))
                        L = len(tuple(_word(t)))
                        if L > 830:
                            break
                        if L > 130 or (L > 6 and g.random() < 0.16):
                            t = _prefix(t, g.randint(1, L - 1))
            except Exception:
                print("FAIL", z.label(), path, st, flush=True)
                raise
    return st


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

"""最高档共用高位。逐支价格、未开叶及首笔恢复。"""

from collections import Counter
from random import Random

from experimental.sibling_checks import body, rel
from experimental.sibling_crest import Crest
from experimental.sibling_crest_cover import high, o, start, val, word
from experimental.sibling_sign_checks import stations
from full import grades as gr
from low.native_bt import _prefix, _word, bt_step


def restart(z, g, p, x):
    return z.core(x, g, p) + z.main(p, x)[len(z.core(x, p, p)) :]


def spot(z, t, g, p):
    u = z.hidden
    while (
        u < z.m
        and u - z.hidden < len(t)
        and t[u - z.hidden] == z.row(u, g + u - z.hidden + 1, g, p)
    ):
        u += 1
    assert u < z.m
    b = 0
    n = u - z.hidden
    if z.phase(u) == "=":
        while (
            len(t) > n
            and all(t[j] == z.row(j + z.hidden, g + j + 1, g, p) for j in range(n))
            and t[n] == restart(z, g, p, g + n + 1)
        ):
            b += 1
            g += n + 1
            t = t[n + 1 :]
    if z.phase(u) == "-" and len(t) > n:
        x = t[n]
        q = z.core(g + n + 1, g, p)
        if x[: len(q)] == q:
            for a in x[len(q) :]:
                if a != (g, (z.labels[u][0] - 1, ())):
                    break
                b += 1
    return u, b


def main_rank(z, T, x):
    if z.phase(-1) != "+":
        return 0
    m = z.m - z.hidden
    k = 0
    if not m:
        while T and T[0] == z.main(x, x + 1)[:-1]:
            k += 1
            x += 1
            T = T[1:]
        return k
    while len(T) > m and T[0] == z.main(x, x + 1):
        g = x + 1
        if any(T[j + 1] != z.row(j + z.hidden, g + 1 + j, g, x) for j in range(m - 1)):
            break
        if T[m] != z.row(-1, g + m, g, x)[:-1]:
            break
        k += 1
        x += m + 1
        T = T[m + 1 :]
    return k


def inspect(z, n, f, st, path=()):
    d = z.d
    base = len(path)
    stack = list(path)
    for i, c in enumerate(f):
        x = i + base
        t = body(f, i, base)
        Q = rel(t, x)
        L = main_rank(z, t, x)
        assert L <= n
        stack.append([Q, L, None])
        W = ()
        for j, (p, h) in enumerate(c):
            W = o.add(W, gr.key(h, x))
            C = high(z, p)
            assert W <= C
            st["slots"] += 1
            if W == C:
                assert j + 1 == len(c)
                u, b = spot(z, t, x, p)
                k = u - z.hidden
                y = x + 1 + k
                upper = (
                    body(f, i + 1 + k, base)
                    if z.phase(u) == "+"
                    and k < len(t)
                    and t[k] == z.row(u, y, x, p)[:-1]
                    else None
                )
                stack[x][2] = (p, u, b, y, upper)
                if u == z.m - 1:
                    assert b <= n
                st["G"] += 1
            if stack[p][2]:
                a, u, b, y, upper = stack[p][2]
                if p >= base and x <= p + u - z.hidden:
                    assert c == z.row(x - p - 1 + z.hidden, x, p, a) and not t
                    st["leaf"] += 1
                else:
                    D = val(d, d, a) + word(z.inner)
                    k = z.labels[u][0]
                    if z.phase(u) == "=":
                        assert W <= D
                        if W == D:
                            suffix = z.main(a, x)[len(D) :]
                            assert c[j + 1 :] <= suffix
                            if c[j + 1 :] == suffix:
                                assert spot(z, t, x, a) < (u, b)
                                st["equal"] += 1
                    elif z.phase(u) == "-":
                        assert W < D + word((k - 1,) * (b + 1))
                        st["negative"] += 1
                    else:
                        E = D + word((k,))
                        assert W <= E
                        if W == E:
                            assert j == len(c) - 1
                            assert upper is not None and Q <= rel(upper, y)
                            assert Q < stack[a][0]
                            if u + 1 == z.m:
                                assert L < stack[a][1]
                            st["transfer"] += 1
            if h[1]:
                inspect(z, n, h[1], st, stack)


def draw(d, N, g):
    for j in range(N):
        seq = tuple(sorted(g.choices(range(d + 1), k=g.randint(1, 3)), reverse=True))
        labels = [
            (g.randint(0, seq[-1]), g.randint(d, d + 1)) for k in range(g.randint(1, 5))
        ]
        if j % 7 == 0:
            labels = [(0, d)] * len(labels)
        if d and j % 6 == 0:
            seq = (d,) * len(seq)
            labels = [(g.randint(0, d), d) for _ in labels] + [(d, d)]
        yield Crest(d, d, seq, tuple(sorted(labels, reverse=True)))


def run(D=2, N=24, S=34, seed=3774):
    g = Random(seed)
    st = Counter()
    for d in range(D + 1):
        for z in draw(d, N, g):
            path = []
            try:
                y, b = z.terms()
                assert (
                    z
                    == Crest.parse(z.label())
                    == Crest.read(True, b)
                    == Crest.read(False, y)
                )
                if not d:
                    from experimental.alias138 import get

                    assert get(False).value(y) == b and get(True).value(b) == y
                    st["cross"] += 1
                stations(z, st)
                st["terms"] += 1
                for n in range(3):
                    u = bt_step(b, n)
                    for _ in range(S):
                        if not u:
                            break
                        inspect(z, n, gr.encode(u, check=False), st)
                        st["tables"] += 1
                        u = bt_step(u, g.choice((0, 0, 1, 2, 3)))
                        L = len(tuple(_word(u)))
                        if L > 960:
                            break
                        if L > 136 or (L > 4 and g.random() < 0.1):
                            u = _prefix(u, g.randint(1, L - 1))
                    a = start(z, n)
                    path = [n]
                    for j in range(S):
                        if not a.pos:
                            break
                        a.audit(st)
                        k = (
                            0
                            if len(a.f) > 82 or len(a.full) > 32
                            else g.choice((0, 0, 0, 0, 1, 1, 2))
                        )
                        path.append(k)
                        ok = len(a.f) < 20 and not st["steps"] % 257
                        a = a.advance(k, st, ok)
                        st["steps"] += 1
            except Exception:
                print("FAIL", z.label(), path, st, flush=True)
                raise
    return st


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))

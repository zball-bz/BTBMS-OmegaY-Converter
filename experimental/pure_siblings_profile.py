"""纯次不完整位置的首差界，对所有内部列一并检验。"""

from collections import Counter
from random import Random

from experimental import m_open as o
from experimental.lifted_back_checks import stop
from experimental.pure_siblings import Group
from full import grades as gr
from low.native_bt import _prefix, _word


def inspect(z, n, b, cap, r):
    d = z.d
    L = z.grades[0], ()
    length_bound = len(tuple(_word(gr.decode(b)))) + 2

    def walk(f, prev):
        stack = list(prev)
        start = len(stack)
        for j, c in enumerate(f):
            x = j + start
            r["positions"] += 1
            if c:
                i = int(not c[0][1][0] and not c[0][1][1])
                if i < len(c):
                    p, H = c[i]
                    D = H[0] + 1
                    node = H
                    while node[0] + 1 == D and node[1] and len(node[1][0]) >= 2:
                        a, v = node[1][0][1]
                        assert a <= p
                        if a < p:
                            break
                        assert v[0] < D
                        r["levels"] += 1
                        node = v
            t = stop(f, j + 1, x)
            T = f[j + 1 : t]
            M = tuple(((x, (j, ())),) for j in z.grades)
            assert T <= M[:-1] + (((x, o.seal(x + z.m, x, d, n)),),), (z, n, b, x, T)
            k = 0
            while k < z.m and T[k : k + 1] == M[k : k + 1]:
                k += 1
            assert k < z.m
            u = z.grades[k] - 1
            h = 2
            while h <= length_bound and not T < M[:k] + (
                ((x, o.seal(x + k + 1, x, u, h)),),
            ):
                h += 1
            assert h <= length_bound, (z, n, x, T, k, h, cap)
            r["nmax"] = max(h, r["nmax"])
            r["partial"] += bool(k < z.m - 1 and h > 2)
            r["large"] += h > n + 1
            q = ()
            for i, (p, a) in enumerate(c):
                r["fees"] += 1
                q = o.add(q, gr.key(a, x))
                assert q <= (L,)
                a0, k0, d0, j0 = stack[p]
                if a0 == start and x - p <= k0:
                    assert c == ((p, (z.grades[x - p - 1], ())),), (x, p, c)
                    assert not T, (z, n, x, c, T)
                    r["full"] += 1
                else:
                    assert q < (o.E(p, d0, j0),), (z, n, x, c, p, i, q, d0, j0, T)
                    r["switch"] += int(p != c[0][0])
            stack.append((start, k, u, h))
            for p, (e, t) in c:
                if t:
                    walk(t, stack)

    walk(b, ())


def test(seeds=100, dmax=2, steps=65, seed=3382):
    r = Counter()
    R = Random(seed)
    for _ in range(seeds):
        z = Group(
            tuple(
                sorted(
                    (R.randint(1, dmax + 1) for _ in range(R.randint(2, 5))),
                    reverse=True,
                )
            )
        )
        n = R.randint(1, 4)
        u = gr.step(z.form(), n)
        cap = max(2, n)
        for i in range(steps):
            if not u:
                break
            inspect(z, n, u, cap, r)
            r["tables"] += 1
            step = R.choice((0, 0, 1, 1, 2, 3, 4, 6))
            cap = max(cap, step)
            u = gr.step(u, step)
            b = gr.decode(u)
            if len(tuple(_word(b))) > 185:
                u = gr.encode(_prefix(b, R.randint(15, 140)), check=False)
    print(dict(r), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))

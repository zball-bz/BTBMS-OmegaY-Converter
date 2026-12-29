"""给实际后裔中的每个可读父亲检验包括私段的局部支付界。"""

from collections import Counter
from functools import lru_cache
from random import Random

from experimental import lifted_back_checks as aux
from experimental import m_open as op
from experimental import right_plateau as rp
from experimental import visible_tip_checks as tests
from full import grades as gr
from low.native_bt import _prefix, _word, bt_step


@lru_cache(16000)
def bounds(z, n):
    out = []
    k = len(tuple(rp.route(z.rows)))
    F = gr.encode(bt_step(z.bt(), n), check=False)
    if z.inner:
        F = F[1][0][1][1]
        x = 2
        F = F[1:]
    else:
        x = 0
        F = F[1:]
    for j, A in enumerate(tuple(rp.route(z.rows))):
        w = A[-1][0]
        h = rp.dt.width(A[:-1])
        assert F[h][0][0] == x
        out.append((x, F, h, w, j + 1 == k))
        F = F[h + 1 :]
        x += h + 1
    assert not F
    return out


def verify(z, b, n, s):
    pool = bounds(z, n)

    def walk(f, prior):
        stack = list(prior)
        base = len(prior)
        for i, c in enumerate(f):
            x = base + i
            T = f[i + 1 : aux.stop(f, i + 1, x)]
            q = ()
            for j, (p, h) in enumerate(c):
                q = op.add(q, gr.key(h, x))
                s["fees"] += 1
                for r, v, skip, cap, short in stack[p]:
                    if base <= p and x - p <= skip:
                        s["exceptions"] += 1
                        continue
                    assert q <= cap, (z, n, r, p, x, v, cap, q, T)
                    s["short" if short else "whole"] += 1
                    if j:
                        s["switched"] += int(p != c[0][0])
                    if q == cap:
                        if short:
                            assert j + 1 == len(c) and not T
                            s["edge"] += 1
                        else:
                            assert j + 1 == len(c)
                            q0, J, h1, _, _ = pool[r + 1]
                            u = gr._move(
                                J,
                                lambda t: (
                                    v
                                    if not t and z.inner
                                    else p
                                    if pool[r + 1][-1] and t == pool[r][0]
                                    else t + x - q0
                                ),
                            )
                            assert T <= u, (z, n, r, p, x, v, T, u)
                            s["full"] += 1
            targets = []
            for v in range(x) if z.inner else (0,):
                K = aux.price(z.d, z.a, v) if z.inner else ()
                for j, (u, F, h, w, end) in enumerate(pool):
                    U = K + tuple((a, ()) for a in w)
                    if q > U:
                        continue
                    Y = gr._move(F, lambda p: v if not p and z.inner else p + x - u)
                    if end:
                        if not c:
                            continue
                        Y = gr._move(
                            F,
                            lambda p: (
                                v
                                if not p and z.inner
                                else (c[-1][0] if p == pool[-2][0] else p + x - u)
                            ),
                        )
                    if not Y[:h] <= T <= Y:
                        continue
                    if end:
                        if q != U:
                            continue
                        d = w[-1] - 1
                        U = U[:-1] + (op.named(c[-1][0], d),) + ((d, ()),) * n
                    targets.append((j, v, h, U, end))
            stack.append(targets)
            for p, (d, F) in c:
                if F:
                    walk(F, stack)
            s["positions"] += 1

    walk(b, ())


def test(count=55, d=2, steps=14, seed=71334):
    rng = Random(seed)
    s = Counter()
    for z in tests.inputs(rng, count, d):
        n = rng.randint(0, 4)
        u = bt_step(z.bt(), n)
        for j in range(steps):
            if not u:
                break
            verify(z, gr.encode(u, check=False), n, s)
            s["tables"] += 1
            u = bt_step(u, rng.choice((0, 0, 1, 1, 2, 3)))
            if len(tuple(_word(u))) > 140:
                u = _prefix(u, rng.randrange(25, 111))
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))

"""在所有实际后体上同时核对普通子表和第一处没有配完的高表。"""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
from random import Random

from full import grades as gr
from full.embedding import bt_standard
from low.native_bt import _prefix, _word, bt_step

from .marked_trees_checks import samples
from .root_forest_checks import border, o
from .varying_tree import Node


@lru_cache(maxsize=2048)
def target(S):
    return gr.encode(S.bt(), check=False)[1:]


def before(S):
    return Node(S.labels, S.rows[:-1])


def family(S):
    while S.rows:
        yield S
        v = S.rows[-1][1]
        if v:
            yield from family(v)
        S = before(S)


def tail(S):
    while S.rows and S.rows[-1][1]:
        S = S.rows[-1][1]
    return S.rows[-1][0] if S.rows else (S.labels[-1].d+1,)


def uniform(P, R):
    return Node(P.rows, tuple((W, uniform(P, F) if F else None) for W, F in R))


@lru_cache(maxsize=4096)
def gate(S, n):
    return gr.step(((),) + target(S), n - int(len(tail(S)) == 1))[1:]


def value(S, T):
    n = 1
    if T < gate(S, 1):
        return 0
    while n < 1024 and gate(S, n + 1) <= T:
        n += 1
    assert n < 1024
    return n


def local(S, T, own):
    W, F = S.rows[-1]
    if F:
        cat = "active"
        cut = tuple((d, ()) for d in W)
        if own > cut:
            return None
    elif not W[-1]:
        cat = "zero"
        cut = tuple((d, ()) for d in W[:-1])
        if own > cut:
            return None
    else:
        cat = "positive"
        n = value(S, T)
        cut = tuple((d, ()) for d in W[:-1] + (W[-1] - 1,) * (n + 1))
        if W == (1,) and any(a != gr.BARE for a in own):
            return None
    if cat != "positive":
        n = value(S, T)
    return len(target(before(S))), cut, cat, n, S


def bills(P):
    prices = []
    for row in P:
        h = (row.d, row.material)
        if not prices or prices[-1][:2] != h:
            prices.append(h + ((),))
        prices[-1] = h + (prices[-1][2] + (gr.encode(row.exponent, check=False),),)

    return prices


def verify(b, tree, N, st):
    if not isinstance(tree, Node):
        tree = uniform(tree.chart, tree.rows)
    sub = set(family(tree))
    upper = gate(tree, N + int(len(tail(tree)) == 1))
    base={R.labels for R in sub if R.labels}
    for S in sub:
        z=S.rows[-1][1]
        if z and not z.rows:base.add(z.labels)
    headers = {P:bills(P) for P in base}

    def walk(f, anc=(), oldpos=()):
        stack = list(anc)
        start = len(stack)
        for j, c in enumerate(f):
            x = len(stack)
            stop = next(
                (i for i in range(j + 1, len(f)) if not f[i] or f[i][0][0] < x), len(f)
            )
            T = f[j + 1 : stop]
            body = gr._move(T, lambda i: i - x)
            assert body <= upper
            charge = ()
            for l, (p, h) in enumerate(c):
                charge = o.add(charge, gr.key(h, x))
                npos = x if p >= start else oldpos[p]
                for width, cap, kind, v, R in stack[p]:
                    if p < npos <= p + width:
                        st["fixed"] += 1
                        continue
                    st[kind] += 1
                    if kind in ("positive", "private"):
                        assert charge < cap, (x, p, h, R, v, charge, cap)
                        continue
                    assert charge <= cap
                    if charge != cap:
                        continue
                    st[kind + "_full"] += 1
                    assert l == len(c) - 1
                    if kind == "active":
                        F = R.rows[-1][1]
                        assert body < target(F)
                        assert value(F, body) <= v

                    elif body >= target(before(R)):
                        assert value(R, body) < v
            seen = []
            for P, prices in headers.items():
                if body < target(Node(P, ())):
                    n, cap = border(x, T, P[0].d, prices, 0, st)
                    seen.append((n, cap, "private", None, None))
            for R in sub:
                if target(before(R)) <= body < target(R):
                    hit = local(R, body, charge)
                    if hit:
                        seen.append(hit)
            stack.append(seen)
            st["positions"] += 1
            for _, h in c:
                if h[1]:
                    walk(h[1], stack, oldpos[:start] + (x,) * (j + 1))

    walk(gr.encode(b, check=False))
    st["tables"] += 1


def run(d, N, seed=312, steps=24, power=True, varying=False):
    gen = samples
    if varying:
        from .varying_checks import samples as gen
    r = Random(seed)
    result = Counter()
    for _, b in (gen(d,N,seed,power,varying)if varying>=2 else gen(d,N,seed,power)):
        t = b.bt()
        if not bt_standard(t):
            continue
        j = r.randint(1, 4)
        p = bt_step(t, j)
        trace = []
        result["heads"] += 1
        for _ in range(steps):
            if not p:
                break
            try:
                verify(p, b, j, result)
            except Exception:
                print("FAIL", b, j, trace, flush=True)
                raise
            n = r.choice((0, 0, 1, 1, 2, 2, 3))
            p = bt_step(p, n)
            trace.append(n)
            size = len(tuple(_word(p)))
            if size > 870:
                break
            if size > 160 or size > 8 and not r.randrange(6):
                v = r.randint(1, size - 1)
                trace.append(-v)
                p = _prefix(p, v)
    print(d, result)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))

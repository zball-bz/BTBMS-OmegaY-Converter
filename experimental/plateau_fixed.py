"""重复共同起点以后的整段。兼验完整块退休时的实际费用界。"""

from __future__ import annotations

from collections import Counter
from random import Random

from full import grades as gr
from full import weak_y as w
from full.plateau import Plateau, Run
from low.native_bt import _prefix, _word, bt_step

from .dormant_copy import J
from .fork_rows_cover import o, word
from .plateau_checks import shadow


def inspect(z, n, f, stat):
    D = z.D
    d = D - 1
    r = z.r
    positive = hasattr(z,"c")
    q = 0 if positive else z.g - 1
    count = 1 if positive else z.copies - 1
    e = getattr(z,"local_c",z.c)-3 if positive else -1
    P=word(getattr(z,"head",()))
    C = P+word((D,))
    T = gr.step(z.form(), n)

    def walk(t, head, inside=()):
        st = list(head)
        start = len(st)
        for i, c in enumerate(t):
            x = len(st)
            body = t[
                i + 1 : next(
                    (j for j in range(i + 1, len(t)) if not t[j] or t[j][0][0] < x),
                    len(t),
                )
            ]
            W = ()
            v = 0
            bound = None
            for u, (p, h) in enumerate(c):
                W = o.add(W, gr.key(h, x))
                assert W <= C
                depth, a, b, z0, limit = st[p]
                stat["slots"] += 1
                if depth == r - 1:
                    assert W <= P+(o.named(p, d), gr.key(J(d, 0), 0))
                fixed = depth == q and (p in inside or p >= start and p < x <= z0)
                if fixed:
                    stat["fixed"] += 1
                if W == C:
                    assert u == len(c) - 1
                    v = depth + 1
                    if not fixed:
                        bound = limit
                if limit is not None and not fixed:
                    if b:
                        assert W < P+word((e,) * limit), (z, p, W, e, limit)
                        stat["leaf"] += 1
                    elif depth == r - 1:
                        assert W < P+(o.named(p, d),) + word((d,) * limit), (
                            z,
                            p,
                            W,
                            d,
                            limit,
                        )
                        stat["final"] += 1
            assert v < r
            assert body <= gr._move(T[v + 1 :], lambda j: j + x - v if j >= v else j), (
                z,
                v,
                x,
            )
            if bound is not None:
                assert body < shadow(z, x, v, bound)
                stat["passed"] += 1
            j = 0
            k = 0
            leave = False
            limit = bound
            if v == q:
                X = shadow(z, x, v)
                G = ()
                while j < count:
                    nxt = G + gr._move(X, lambda a: a + len(G) if a > x else a)
                    if body < nxt:
                        break
                    assert body[: len(nxt)] == nxt
                    G = nxt
                    j += 1
                after = body[len(G) :]
                if after:
                    assert after[0][0][0] == x
                if positive and j == count:
                    leave = True
                    if after and after[0][:len(P)]==tuple((x,h)for h in P):
                        for p0, h0 in after[0][len(P):]:
                            if p0 != x or h0 != (e, ()):
                                break
                            k += 1
                elif after[: len(X) - 1] == gr._move(
                    X[:-1], lambda a: a + len(G) if a > x else a
                ) and len(after) >= len(X):
                    last = after[len(X) - 1]
                    pos = x + len(G) + len(X)
                    u=len(P)+1
                    if (
                        last[:u]
                        == gr._move(X[-1:], lambda a: a + len(G) if a > x else a)[0][:u]
                    ):
                        for p0, h0 in last[u:]:
                            if (
                                p0 != pos - 1
                                and len(X) > 1
                                or p0 != x
                                and len(X) == 1
                                or h0 != (d, ())
                            ):
                                break
                            k += 1
                limit = k + 1
                if not leave:
                    cap = gr._move(
                        shadow(z, x, v, limit), lambda a: a + len(G) if a > x else a
                    )
                    assert after < cap, (z, x, k, after, cap)
                if j == count:
                    assert k <= n + 1
                stat["groups"] += 1
            st.append((v, j, leave, x + j * (r - q), limit))
            for p, h in c:
                if h[1]:
                    older = tuple(
                        j for j in range(start, x) if st[j][0] == q and x <= st[j][3]
                    )
                    walk(h[1], st, inside + older)

    walk(f, ())


def test(R=5, D=4, n=240, seed=678):
    rng = Random(seed)
    stat = Counter()
    for _ in range(n):
        d, r = rng.randint(1, D), rng.randint(1, R)
        if rng.randrange(3):
            z = Run(d, r, rng.randint(1, r), rng.randint(2, 5))
            assert w.step(z.source.y(), z.copies - 1) == z.y()
            assert bt_step(z.source.bt(), z.copies - 1) == z.bt()
            assert Run.read(True, z.bt()) == Run.read(False, z.y()) == z
        else:
            z = Plateau(d, r, rng.randint(3, d + 2))
        for j in range(1, 4):
            b = bt_step(z.bt(), j)
            for i in range(22):
                if not b:
                    break
                f = gr.encode(b, check=False)
                try:
                    inspect(z, j, f, stat)
                except:
                    print("failure", z, j, i, gr.format_compact(f)[:385], flush=True)
                    raise
                stat["tables"] += 1
                b = bt_step(b, rng.choice((0, 0, 1, 2, 3)))
                size = len(tuple(_word(b)))
                if size > 300 or size > 15 and rng.randrange(14) == 0:
                    b = _prefix(b, rng.randint(13, min(153, size)))
        stat["terms"] += 1
    print(stat, flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))

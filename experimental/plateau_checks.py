"""各层全额、私人余表、早费用恢复和层数的实际严格下降。"""

from __future__ import annotations

from collections import Counter
from random import Random

from experimental.dormant_copy import J
from experimental.fork_rows_cover import o, word
from experimental.ridge_line import receipt
from full import grades as gr
from full.plateau import Plateau
from low.native_bt import _prefix, _word, bt_step


def shadow(z, start, k, j=None):
    out = tuple(((i, (z.D, ())),) for i in range(start, start + z.r - k - 1))
    p = start + len(out)
    term = receipt(z.D, p + 1, p)
    if j is not None:
        term = term[:1] + ((p, (z.d, ())),) * j
    P=getattr(z,'head',())
    return tuple(tuple((row[0][0],(i,()))for i in P)+row for row in out+(term,))


def quota(z, body, x, depth):
    if depth >= z.r:
        return None
    exact = shadow(z, x, depth)
    if body >= exact:
        return None
    count = 0
    if body[: len(exact) - 1] == exact[:-1] and len(body) >= len(exact):
        row = body[len(exact) - 1]
        p = x + len(exact) - 1
        j=len(getattr(z,"head",()))+1
        if row[:j] == exact[-1][:j]:
            count = next(
                (i for i, item in enumerate(row[j:]) if item != (p, (z.d, ()))),
                len(row) - j,
            )
    assert body < shadow(z, x, depth, count + 1), (z, x, depth, body, count)
    return count


def inspect(z, n, t, cnt):
    G = z.g
    D = z.D
    d = z.d
    r = z.r
    P=word(getattr(z,"head",()))
    C = P+word((D,))
    end = z.form()[-1]
    s = end[-1][0]
    high = end[-1][1] != gr.BARE
    assert s <= G <= r
    T = gr.step(z.form(), n)
    J0 = gr.key(J(d, 0), 0)
    assert r + 2 <= len(T) or z.tip
    W = r + 1 - s
    M = word((d,))

    def walk(f, pre):
        stack = list(pre)
        for off, c in enumerate(f):
            x = len(stack)
            tail = f[
                off + 1 : next(
                    (i for i in range(off + 1, len(f)) if not f[i] or f[i][0][0] < x),
                    len(f),
                )
            ]
            path = ()
            total = ()
            depth = 0
            trans = []
            for j, (p, h) in enumerate(c):
                k, chain, q, ell, idx, Tp = stack[p]
                total = o.add(total, gr.key(h, x))
                cnt["slots"] += 1
                assert total <= C, (z, total, p, x)
                bound = P+(o.named(p, d), J0) if k == r - 1 else C
                if k == r - 1:
                    assert total <= bound, (z, x, p, k, total, bound, c)
                if k < r and total == bound:
                    assert j + 1 == len(c)
                    path = chain + (p,)
                    depth = k + 1
                    cnt["full"] += 1
                    if k == r - 1:
                        cnt["M"] += 1
                    if c[0][0] != p:
                        cnt["transfer"] += 1
                if k == r - 1 and q is not None:
                    assert total < P+(o.named(p, d),) + M * (q + 1)
                    cnt["short_final"] += 1
                if k == G and q is None and (not z.tip or getattr(z,"j",0)>0):
                    # 包含起首的私人固定子树时跳过它内部的每个节点
                    if idx is not None and off <= idx and p >= len(pre):
                        cnt["fixed"] += 1
                        continue
                    ref = T[r + 1]

                    def sub(j):
                        return (
                            (0, chain[j])
                            if j < k
                            else ((0, p) if j == k else (1, j - r - 1))
                        )

                    rel = gr._move((ref,), sub)[0]
                    m = next((l for l, v in enumerate(ref) if v[0] != k), len(ref))
                    cap = tuple(h0 for _, h0 in rel[:m])
                    assert total <= cap, (z, n, x, p, k, q, ell, c, total, cap, rel)
                    cnt["outside"] += 1
                    if total == cap:
                        R = rel[m:]
                        used = tuple(((0, t0), gr.key(h0, x)) for t0, h0 in c[j + 1 :])
                        assert used <= R, (z, n, p, x, used, R)
                        cnt["paid"] += 1
                        if used == R:
                            if high:
                                assert not tail
                            else:
                                trans.append((chain, ell))

            cnt["nodes"] += 1
            assert depth <= r
            if depth:
                k, chain, q, ell, idx, _ = stack[path[-1]]
                if q is not None:
                    assert depth < r and tail < shadow(z, x, depth, q + 1), (
                        z,
                        x,
                        c,
                        k,
                        q,
                    )
                    cnt["short_copy"] += 1
            cap = gr._move(
                T[depth + 1 :], lambda j: path[j] if j < depth else j - depth + x
            )
            assert tail <= cap, (z, n, x, depth, tail, cap)
            q = quota(z, tail, x, depth)
            k = depth
            if k < r and q is None:
                assert tail[: r - k] == shadow(z, x, k), (z, x, c, k, tail)
                cnt["pre"] += 1
            ell = 0
            if s <= k <= G and not high:
                m = r + 1 - depth
                while ell < n and tail >= cap[: m + W * ell]:
                    assert tail[: m + W * ell] == cap[: m + W * ell]
                    ell += 1
                if depth > s:
                    assert ell <= stack[path[-1]][3]
            if trans:
                for earlier, prev in trans:
                    assert depth == s and path == earlier[:s] and ell < prev, (
                        z,
                        n,
                        x,
                        c,
                        path,
                        s,
                        earlier,
                        ell,
                        prev,
                    )
                    cnt["reset"] += 1
            stack.append(
                (depth, path, q, ell, off + (r - k) if q is None else None, tail)
            )
            for p, h in c:
                if h[1]:
                    walk(h[1], stack)

    walk(t, ())


def run(D, r, maxcount=90, seed=2957, L=32):
    rng = Random(seed)
    cnt = Counter()
    z = Plateau(D, r, 1)
    m = z.D + 3
    size = z.ceiling - m + 1
    vals = (
        range(m, z.ceiling + 1)
        if size <= maxcount or not maxcount
        else sorted(
            {
                *(rng.randint(m, z.ceiling) for _ in range(maxcount)),
                *(u + j for u in z.top[1:-2] for j in (1, 2)),
                z.ceiling,
            }
        )
    )
    for c in vals:
        z = Plateau(D, r, c)
        if z.tip:
            continue
        cnt["cases"] += 1
        for n in range(1, 5):
            b = bt_step(z.bt(), n)
            assert gr.encode(b) == gr.step(z.form(), n)
            path = []
            for i in range(L):
                if not b:
                    break
                f = gr.encode(b, check=False)
                try:
                    inspect(z, n, f, cnt)
                except:
                    print("fail", z, n, path, gr.format_compact(f)[:465], flush=True)
                    raise
                cnt["tables"] += 1
                j = rng.choice((0, 0, 1, 1, 2, 2, 3))
                path.append(j)
                b = bt_step(b, j)
                le = len(tuple(_word(b)))
                if le > 480 or le > 18 and rng.randrange(10) == 0:
                    b = _prefix(b, rng.randint(10, min(le, 175)))
    print(cnt)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))

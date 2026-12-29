"""从实际旧父、旧高的自由延长、真复制边界出发检查两向入口。"""

from __future__ import annotations

from collections import Counter
from random import Random

from full import double_code as dc
from full import template_self as ts
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import _word, show_bt

from . import graded_ledger as ledger
from . import graded_letters as g
from . import graded_low_surface as lower
from . import graded_old_bridge as old_bridge
from . import graded_preledger as pl
from . import (
    graded_scope,
    graded_seal,
    graded_surface_cut,
    graded_typed_cut,
    physical_exits,
    physical_passive,
)
from . import graded_static as ph
from . import graded_support as support
from . import physical_low_image as low_image
from . import physical_reverse_checks as rev


def choices(Y, A, P, r):
    """按当前所有未分出首差的原生返回直接算界；故意多取旧地址和取整临界点。"""
    n = len(Y)
    bound = min(
        (
            w._save(P, w._copy(P, A, A[n - z + i], i, z - i))
            for z in range(3, n)
            for i in range(2, z)
            if A[z][:i] == A[i]
            and all(
                A[j] == w._copy(P, A, A[j - z + i], i, z - i) for j in range(z + 1, n)
            )
        ),
        default=min(5000, 2 * max(Y) + 1),
    )
    pool = [bound] * 6 + [bound - 1] * 2 + [bound - 2]
    for k in range(5):
        x = r.choice(Y[3:])
        pool.extend((x, x + 1, x + 3, x + 4))
    anc = [n - 1]
    anc.extend(i for i in reversed(range(2, n - 1)) if A[-1][i])

    def seek(q, last):
        items = P[q].available
        options = [w.extend((), q, 0), w.extend((), q, 1)]
        if items:
            options.extend([items[-1]] * 3)
            for i in range(4):
                h = r.choice(items)
                options.append(h)
                if w.degree(h) and w.root(h) < q:
                    options.append(w.extend(h, q, 0))
        elig = [h for h in options if last < h and h >= g.L]
        if not elig:
            return None
        return r.choice(elig)

    for _ in range(11):
        q = r.choice(anc)
        h = r.choice((g.L, g.B, g.P)) if r.randrange(4) == 0 else seek(q, ())
        c = [()] * n
        for _ in range(r.randrange(1, 5)):
            if not h:
                break
            if P[q].floor(h) != h or not (h[0][1] <= q):
                break
            c[q] = h
            for i, k in enumerate(A[q]):
                c[i] = min(k, P[i].floor(h))
            v = w._save(P, c)
            if v <= bound:
                pool.extend((v, v + 1, v - 1, v))
            nxt = next((j for j in reversed(range(2, q)) if A[q][j] > h), None)
            if nxt is None:
                break
            q = nxt
            h = seek(q, h)
    if bound >= 8:
        pool.append(r.randint(8, bound))
    return bound, [a for a in pool if 8 <= a <= bound]


def heads(start, count, seed, width=18):
    rng = Random(seed)
    for step in range(count):
        Y = (1, 2, 4, start)
        A, P = w._unpack(Y + (1,), False)
        A = A[:-1]
        used = []
        for k in range(rng.randint(4, width)):
            m, pool = choices(Y, A, P, rng)
            if step % 8 == 0:
                pool += [m] * 15 + [m - 1] * 8
            if step % 8 == 1:
                pool += [Y[rng.randrange(3, len(Y))] + 3 for _ in range(6)]
            if step % 8 == 2:
                pool += [Y[-1] + 1, Y[-1] + 4, m] * 6
            if step % 8 == 3 and k % 3:
                pool += [m] * 9
            rng.shuffle(pool)
            for digit in pool:
                if digit < 8 or digit > m:
                    continue
                c = w._read(P, digit)
                if c[1] == g.B and c[2] < g.B:
                    continue
                if c[1] == g.L and rng.randrange(4):
                    continue
                try:
                    p = w._profile(P, c, digit, adaptive=True)
                except w._Compress:
                    continue
                A += (c,)
                Y += (digit,)
                P.append(p)
                if ts.stable(False, Y[2:]):
                    used.append(Y[2:])
                break
            else:
                break
        if used:
            yield used[-1]
            if len(used) > 1:
                k = rng.choice(used[:-1])
                yield k


def run_one(h, st, extra=1):
    assert ts.stable(False, h)
    dc.least(False, h)
    m = len(ts.leaves(False, h))
    tree = g.yread(h)
    assert g.ywrite(tree) == h
    ledger.validate(tree, st)
    graded_scope.Scope(st).apply(tree)
    f = g.get(False)
    btree = tuple(f.tree(t, m) for t in tree)
    T = g._decode(g.bwrite(btree))
    assert g.bread(g._encode(T)) == btree
    low_image.check_low(T, st)
    U = ((),) + ph.low(T[1:], True)
    assert ((),) + ph.low(U[1:]) == T
    graded_seal.inspect(U, st)
    R = rev.reverse(U, st)
    assert bt_standard(R)
    b = g._encode(R)
    assert ts.stable(True, b) and tuple(
        ts.index(True, e) for e in ts.leaves(True, b)
    ) == tuple(range(m))
    assert f.head(h) == b
    assert g.get(True).head(b) == h
    if extra:
        physical_exits.inspect(U, "post", st)
        physical_exits.inspect(R, "native", st)
        for v in g.bread(g._encode(U)):
            pl.visit((ledger.ROOT,), g.get(True).tree(v, m), st)
        old_bridge.inspect(U, st)
        graded_surface_cut.inspect(U, st)
        if extra >= 2:
            lower.audit(h, st)
            graded_typed_cut.inspect(U, st, m)
            physical_passive.visit(R, b, Counter())
    st["checked"] += 1
    st["names"] += bool(m)
    st["longest"] = max(st["longest"], len(h))
    st["largest fee table"] = max(st["largest fee table"], sum(1 for _ in _word(U)))
    return b


def audit(start, count, seed, width=18, extra=1):
    st = Counter()
    batch = {}
    for init in heads(start, count, seed, width):
        try:
            h = support.canonical(False, init)
            if h in batch:
                continue
            b = run_one(h, st, extra)
            batch[h] = b
        except Exception:
            print("FAIL", init, h, flush=True)
            raise
    prev = None
    for y, b in sorted(batch.items()):
        if prev is not None and b <= prev[1]:
            raise ArithmeticError(("order", prev, (y, show_bt(b))))
        prev = (y, b)
    return st


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))

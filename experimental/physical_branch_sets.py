"""严格记录上的实见证、可能前驱和终末费用。初步核对不需构造另一侧的基本列。"""

from __future__ import annotations
from collections import Counter
from dataclasses import dataclass
from random import Random
import sys

from full import grades as gr, weak_y as w, grade_order_y as gy
from full.embedding import bt_standard
from low.native_bt import _word, show_bt
from experimental import grade_gap as gap, graded_letters as g


def prior(V):
    return {e - 1 for e in V if e > 1}


def paid(B):
    return set(gap.active(gr.encode(B, check=False))) - {0}


@dataclass
class Signals:
    R: set
    A: set
    C: set


def facts(y, trace=None):
    rows = w.encode(y, check=False)
    records = tuple(map(gy.records, rows))
    father = [r[0][0] if r else -1 for r in records]
    A = set()
    C = set()
    R = set()
    for z, c in enumerate(records):
        vnext = rows[z + 1] if z + 1 < len(rows) else None
        entry = vnext[z] if vnext else ()
        for i, (m, h) in enumerate(c):
            tail = i + 1 == len(c)
            pairs = w.pairs(h)
            for _, e in pairs:
                if e:
                    R.add(e)
            d = w.degree(h)
            if d:
                if not i or not tail or entry >= h:
                    A.add(d)
                    if trace is not None:
                        trace.append(("A1", d, z, i, m, pairs, w.pairs(entry)))
                if tail and entry < h and (i or entry):
                    C.add(d)
                    if trace is not None:
                        trace.append(("C1", d, z, i, m, pairs, w.pairs(entry)))
            H = ()
            for j, (p, d) in enumerate(pairs):
                if not d:
                    break
                H = w.extend(H, p, d)
                if j + 1 < len(pairs):
                    C.add(d)
                    end = pairs[j + 1][0]
                    if trace is not None:
                        trace.append(("C2", d, z, i, m, pairs, j))
                else:
                    end = z - 1
                for v in range(p + 1, end + 1):
                    if rows[v][p] < H:
                        continue
                    low = w.extend(H, v, 0)
                    if rows[z][v] < low:
                        continue
                    F = z
                    while father[F] > v:
                        F = father[F]
                    assert father[F] == v
                    if rows[F][v] < H:
                        continue
                    if (
                        h == low
                        and tail
                        and not (vnext and (vnext[F] or vnext[v] >= H))
                    ):
                        continue
                    A.add(d)
                    if trace is not None:
                        trace.append(
                            ("A2", d, z, i, m, pairs, j, v, F, h == low and tail)
                        )
                    break
    return Signals(R, A, C)


def check(t, S):
    return t.A <= S <= t.A | prior(t.C) and (t.R - {1}) <= S | {d + 1 for d in S}


def details(y):
    log = []
    z = facts(y, log)
    print("word", y, "sets", z, "witnesses", log, flush=True)


def test(y, B, st, N=2, *, cross=False):
    f = facts(y)
    S = paid(B) if B is not None else None
    if S is not None:
        if not check(f, S):
            print("failed fees", show_bt(B), S, flush=True)
            details(y)
            raise ArithmeticError("fees")
    st["terms"] += 1
    st["inner"] += bool(f.A)
    for n in range(N + 1):
        v = w.step(y, n, check=False)
        a = facts(v)
        if not a.A <= f.A | prior(f.R) or not a.C <= f.R:
            print("failed step", n, flush=True)
            details(y)
            details(v)
            raise ArithmeticError("step")
        if S is not None:
            assert a.A | prior(a.C) <= S | prior(S)
            if cross:
                V = paid(g.predict(v, check=False))
                if not check(a, V) or not V <= S | prior(S):
                    print("failed output", n, S, V, flush=True)
                    details(y)
                    details(v)
                    raise ArithmeticError("output")
                st["whole"] += 1
        st["steps"] += 1
        st["newA"] += bool(a.A - f.A)
        st["newC"] += bool(a.C - f.C)
    return f


def source(d, n, seed, mode, lim):
    if mode in (0, 1):
        from experimental.high_slice_checks import cases

        for y in cases(d, lim, n, seed, False):
            if mode == 0:
                yield y, g.predict(y, check=False)
            else:
                yield y, None
    elif mode == 2:
        from experimental.bridge_audit import heads
        from experimental.strong_crown import crown
        from full import strong

        for a in heads(d, n, seed, lim):
            y = crown(strong.least(a) + a, check=True)
            yield y, g.predict(y, check=False)
    elif mode == 3:
        if __package__:
            from .physical_shells import candidates
        else:
            from physical_shells import candidates
        for b in candidates(((),), d, d, Counter(), True):
            if not bt_standard(b):
                continue
            z = gr.encode(b, check=False)
            t = gr.decode(gap.move_bt(z, lambda q: q * seed))
            y = g.invert(t, check=False)
            if len(y) <= lim:
                yield y, t
    elif mode == 4:
        from experimental import graded_preledger as pl

        rng = Random(seed)
        for b in pl.cases(d, n, seed, 0):
            if not b or len(tuple(_word(b))) > lim or not bt_standard(b):
                continue
            f = {0: 0}
            r = 0
            for k in sorted(paid(b)):
                r += rng.choice([1, 2, 3, 4])
                f[k] = r
            t = gr.decode(gap.move_bt(gr.encode(b), f.__getitem__))
            y = g.invert(t, check=False)
            if len(y) <= 48:
                yield y, t


def audit(d=7, n=300, seed=44, mode=0, lim=10, N=2, cross=0):
    st = Counter()
    for y, b in source(d, n, seed, mode, lim):
        test(y, b, st, N, cross=cross)
    return dict(st)


if __name__ == "__main__":
    print(audit(*map(int, sys.argv[1:])))

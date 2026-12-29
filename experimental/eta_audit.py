from .alias138 import *
from . import pulse_caps as pc, eta138_caps as ec, a138_high as gen, a138_flow as flow
from low.native_bt import _copy, show_bt
from collections import Counter


def audit(t, n, anc=(), marked=()):
    k = len(anc)
    c = Counter()
    for i, col in enumerate(t):
        z = k + i
        A = [()] * z
        grades = pc.weights(col, z)
        for (p, h), v in zip(col, grades):
            A[p] = max(A[p], v)
            for j, d in enumerate(anc[p]):
                A[j] = max(A[j], min(v, d))
        D = ec.receipt(col, z) if col else None
        if D and (
            A[0] <= pc.BASE or A[D[0]] != pc.grade(col, z) or len(A[D[0]]) != D[1] + D[2] + 1
        ):
            D = None
        a = tuple(A)
        anc += (a,)
        marked += (D,)
        if D and D[1] < n and D[2] > 1:
            x, e, r = D
            assert t[i + 1] == ec.crown(z, x, pc.grade(col, z)[: e + 2], r), ("crown", z)
        if not col or a[0] <= pc.BASE:
            continue
        for q in range(k, z):
            p = marked[q]
            if p and p[1] < n:
                assert a[q] <= pc.grade(t[q - k], q)[: p[1] + 2], ("over", z, q)
            if a[:q] != anc[q]:
                continue
            if a[q] < pc.SINGLE * 2:
                continue
            if p and p[1] < n and p != D:
                c["waive"] += 1
                continue
            j = pc._high(t, i + 1, z, pc.SINGLE, k)
            f = pc._high(t, q - k + 1, q, pc.SINGLE, k)
            left = t[i + 1 : j]
            right = _copy(t[q - k + 1 : f], q, z - q)
            if not left < right:
                raise ValueError(("pressure", z, q, p, D, left, right))
            c["hold"] += 1
    return c


def trial(n=2300):
    c = Counter()
    for source in (gen.corpus(n, 512), flow.corpus(n, 317)):
        for v in source:
            t = v
            try:
                for j in range(ec.limit(t)):
                    c.update(audit(t, j))
                    t = ((),) + ec.wave(t[1:], (pc.BASE,), j, False)
                c.update(audit(t, ec.limit(v)))
            except:
                print("fail", show_bt(v), j, show_bt(t), flush=True)
                raise
            c["total"] += 1
    return c


if __name__ == "__main__":
    print(trial())

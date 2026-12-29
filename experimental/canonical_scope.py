"""Horizontal normal form of individual open scopes via a strong prefix.

Input and output are tuples in native BT numbering. Internal consistency
checks on real prices are by query_price. Synthetic diagonals are reserved
and only used during local computation. No numerical finite-row surrogate.
"""

from __future__ import annotations

from collections import Counter
from functools import lru_cache

from . import dynamic_norm as d
from . import open_price as op
from . import query_price as qp


def fields(H):
    for c in H:
        for p, h in c:
            yield p
            yield from fields(h)


def closed_copy(H, x):
    out = []
    for c in H:
        if c == ((x, ()),):
            out.append(())
        elif any(p <= x for p in fields((c,))):
            return None
        else:
            out.append(remap((c,), lambda p: p - x - 1)[0])
    return tuple(out)


def implant(H, x):
    return tuple(remap((c,), lambda p: p + x + 1)[0] if c else ((x, ()),) for c in H)


stats = Counter()


def remap(T, f):
    return tuple(tuple((f(p), remap(h, f)) for p, h in c) for c in T)


def prefix(B, l):
    """τ_i has a fresh atom above the finite set of actual first tags."""
    mark = 2 + max((z[0] for c in B for _, e in c for z in qp.atoms(e)), default=0)
    return tuple(
        tuple(((1, (i, (mark, 0, 1, 0)), ()),) for i in range(j)) for j in range(l)
    )


def local(V, x, verify=False):
    """V already recursively processed, owner x and external support nonempty."""
    l = x + 1
    B = op.encode(((),) * l + V)
    A = prefix(B, l)
    G = d.parents(A) + B[l:]
    C = d.rows(G)
    if verify:
        if not d.admissible(C) or d.parents(C) != G:
            raise ValueError("local table failure")
    D = d.normalize_table(C, verify, allow_gap=qp.allow_gap)
    if D[:l] != A:
        raise AssertionError("prefix moved")
    return op.native(((),) * l + d.parents(D)[l:])[l:]


@lru_cache(maxsize=80000)
def scope(T, x, verify=False):
    if not T:
        return ()
    E = sorted({p for p in fields(T) if p < x})
    k = len(E)
    names = {q: j for j, q in enumerate(E)}

    def low(p):
        return names[p] if p < x else p + (k - x)

    def high(p):
        return E[p] if p < k else p + (x - k)

    U = remap(T, low)
    V = tuple(
        tuple((p, scope(H, j, verify)) for p, H in c) for j, c in enumerate(U, k + 1)
    )
    if not E:
        P = closed_copy(V, 0)
        if P is None:
            raise ValueError("closed height does not have the required shape")
        W = implant(qp.normalize(P, verify), 0)
    else:
        W = local(V, k, verify)
    if U != W:
        stats["adjusted"] += 1
    return remap(W, high)


def normal(V, verify=False):
    T = tuple(tuple((p, scope(H, j, verify)) for p, H in c) for j, c in enumerate(V))
    return qp.normalize(T, verify)

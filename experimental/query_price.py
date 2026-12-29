"""Horizontal projection with local query constraints on external names.

The representation is that of open_price.py. An external name z, tested at
query W following exposed root u, requires z=u or e(z,u)>W. All occurrences
of the current owner are bare first entries of an immediate column.
This file only handles the horizontal quotient, not internal standardization.
"""

from __future__ import annotations

from functools import lru_cache

from low.static_norm import rise

from . import dynamic_norm as d
from . import open_price as op


@lru_cache(maxsize=65536)
def atoms(e):
    if not e:
        return ()
    if e[0] == 0:
        return e[1]
    return ((0, 1, 1, 0), (1, 0, 0, e[1][0])) + e[1][1:]


def raw(w):
    return tuple(atoms(e) for e in w)


@lru_cache(maxsize=65536)
def terminal_query(e):
    """Query at the last atom, from the shifted term at its own host."""
    if len(e[1]) == 1:
        return d.ONE
    host = 1 + e[1][0]
    C = op.forest(e, host)
    while True:
        host += len(C)
        V = C[-1]
        if not V[-1][1]:
            break
        C = V[-1][1]
    w = ()
    for _, h in V[:-1]:
        w = rise(w, tuple(op.atoms(h, host)))
    return w


def allow_gap(e, H):
    return raw(H) > terminal_query(e)


def response(c, W):
    """First parent whose boundary strictly exceeds the query; None is top."""
    w = ()
    for p, h in c:
        if h is None:
            return p
        w = rise(w, h)
        if w > W:
            return p
    raise ValueError("no route to the exterior")


@lru_cache(maxsize=65536)
def constraints(e, i):
    """Return (external name, previous exposed name, query) requirements."""
    if not d.moving(e):
        return ()
    x = i + 1
    if e[1][0] > i:
        raise ValueError("external name beyond the outer parent")
    H = op.forest(e, x)
    checks = []

    def walk(C, host, visible):
        stack = visible.copy()
        for t, c in enumerate(C, host + 1):
            if not c or c[0][0] < host:
                raise ValueError("internal first parent")
            w = ()
            V = []
            for b, (p, B) in enumerate(c):
                if p >= t:
                    raise ValueError("out-of-scope internal parent")
                if p == x and (host != x or b or B):
                    raise ValueError("noninitial or positive owner")
                if p < x:
                    if not V:
                        raise ValueError("external first parent")
                    u = V[-1][0]
                    while u > x:
                        u = response(stack[u], w)
                    if u == x:
                        if w != d.ONE:
                            raise ValueError("nonunit external owner query")
                        u = i
                    if p > u:
                        raise ValueError("external name beyond exposed parent")
                    checks.append((p, u, w))
                if B:
                    stack[t] = V + [(p, None)]
                    walk(B, t, stack)
                h = tuple(op.atoms(B, t))
                w = rise(w, h)
                V.append((p, h))
            stack[t] = V

    walk(H, x, {})
    return tuple(checks)


def eligible(A):
    if not d.admissible(A):
        return False
    try:
        return all(
            z == u or raw(A[u][z]) > W
            for c in A
            for i, w in enumerate(c)
            for e in w
            for z, u, W in constraints(e, i)
        )
    except (ValueError, KeyError):
        return False


def normalize_table(A, verify=False, fast_rounds=None, trace=None):
    if not eligible(A):
        raise ValueError("external query failed")
    B = d.normalize_table(A, verify, fast_rounds, trace, allow_gap)
    if verify and not eligible(B):
        raise AssertionError("output failed an external query")
    return B


def normalize(G, verify=False, fast_rounds=None, trace=None):
    g = op.encode(G)
    A = d.rows(g)
    if d.parents(A) != g:
        raise ValueError("column record mismatch")
    B = normalize_table(A, verify, fast_rounds, trace)
    return op.native(d.parents(B))

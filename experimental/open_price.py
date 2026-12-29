"""Horizontal normalization in the finite-word auxiliary price model.
Actual standardness of output heights requires a separate check.
All public input/output are native BT tuples, with zero-based absolute parents.
"""

from __future__ import annotations

from functools import lru_cache

from . import dynamic_norm as D


def atoms(H, host, dep=0):
    for c in H:
        if not c:
            raise ValueError("empty internal column")
        for k, (p, h) in enumerate(c):
            yield (
                2 * dep + int(k != 0),
                int(k == 0),
                int(p >= host),
                p - host if p >= host else p,
            )
            yield from atoms(h, host, dep + 1)


def unflatten(Z, host):
    i = 0

    def parse(depth):
        nonlocal i
        H = []
        cur = []
        while i < len(Z) and Z[i][0] >= 2 * depth:
            a, f, relative, p = Z[i]
            i += 1
            if a not in (2 * depth, 2 * depth + 1):
                raise ValueError("invalid height word")
            if a == 2 * depth:
                if cur:
                    H.append(tuple(cur))
                cur = []
            elif not cur:
                raise ValueError("missing column")
            sub = parse(depth + 1) if i < len(Z) and Z[i][0] >= 2 * depth + 2 else ()
            cur.append((p + host if relative else p, sub))
        if cur:
            H.append(tuple(cur))
        return tuple(H)

    ans = parse(0)
    if i != len(Z):
        raise ValueError("invalid tail")
    return ans


@lru_cache(maxsize=131072)
def item(H, host):
    if not H:
        return ()
    z = tuple(atoms(H, host))
    if not any(not r for _, _, r, _ in z):
        if H[0] != ((host, ()),):
            raise ValueError("not in the static cone")
        return (0, z)
    if len(z) < 2 or z[0] != (0, 1, 1, 0) or z[1][:3] != (1, 0, 0):
        raise ValueError("not external-led")
    q = z[1][-1]
    if any(v > q for _, _, r, v in z if not r):
        raise ValueError("external overflow")
    return (1, (q,) + z[2:], ())


def forest(e, host):
    if not e:
        return ()
    zs = e[1] if e[0] == 0 else ((0, 1, 1, 0), (1, 0, 0, e[1][0])) + e[1][1:]
    return unflatten(zs, host)


def encode(A):
    return tuple(tuple((p, item(H, x)) for p, H in c) for x, c in enumerate(A))


def native(A):
    return tuple(tuple((p, forest(e, x)) for p, e in c) for x, c in enumerate(A))


def normalize(G, **kw):
    return native(D.normalize(encode(G), **kw))


def horizontal(G):
    A = encode(G)
    B = D.rows(A)
    return A == D.parents(B) and D.admissible(B) and D.scan(B) is None

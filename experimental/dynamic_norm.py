"""Order normalization of primitive open BT tables.

The symbolic alphabet consists of () (unit), (0,C) for an already
standard closed positive exponent C, and (1,names,T) for a weakly
decreasing series of [host,q] markers followed by an independent closed tail T. External supports are ordinary nonnegative integers.
This realizes the auxiliary order in dynamic_norm.md. Equality to
the raw BT rank of nonstandard expressions is not an API contract.
"""

from __future__ import annotations

from functools import lru_cache

from low.static_norm import (
    ONE,
    ZERO,
    check,
    child,
    clip,
    end,
    gate,
    higher,
    is_successor,
    parents,
    rows,
    succ,
    top,
    up,
    winner,
)


def K(q, tail=()):
    return (1, (q,), tail)


def block(names, tail=()):
    names = tuple(names)
    if not names:
        return closed(tail)
    if any(a < b for a, b in zip(names, names[1:])):
        raise ValueError("increasing external name")
    return (1, names, tail)


def closed(h):
    return (0, h) if h else ()


def moving(h):
    return bool(h) and h[0] == 1


def contains(w, a):
    return bool(w) and moving(w[0]) and w[0][1][0] == a


def atom_name(t):
    if isinstance(t, int):
        return t
    return t[-1] if t[-2] == 0 else -1


def rename(t, q):
    return q if isinstance(t, int) else t[:-1] + (q,)


def named(w):
    return (q for h in w if moving(h) for t in h[1] if (q := atom_name(t)) >= 0)


def admissible(A):
    return check(A) and all(
        q <= i and (q == i or A[i][q] > ONE)
        for c in A
        for i, w in enumerate(c)
        for q in named(w)
    )


@lru_cache(maxsize=131072)
def move(w, a, d):
    if not d or not w or not moving(w[0]) or w[0][1][0] < a:
        return w
    return tuple(
        (
            1,
            tuple(t if (q := atom_name(t)) < a else rename(t, q + d) for t in h[1]),
            h[2],
        )
        if moving(h)
        else h
        for h in w
    )


def pull(w, a, v):
    out = []
    for c in w:
        if moving(c):
            names = []
            for t in c[1]:
                q = atom_name(t)
                if a <= q < v:
                    return tuple(out) + ((1, tuple(names) + (rename(t, a),), ()),), True
                names.append(t if q < a else rename(t, q + a - v))
            c = (1, tuple(names), c[2])
        out.append(c)
    return tuple(out), False


def copy(A, a, v, c):
    rest = tuple(move(z, a, v - a) for z in c[a:])
    return c[:a] + clip(A[v][a:], rest[0]) + rest


def scan(A):
    if len(A) < 3:
        return None
    a, w, h = gate(A, 1)
    for x in range(2, len(A)):
        v = a + (x - a - 1) // w * w
        f = x - v + a
        c = copy(A, a, v, A[f])
        if higher(c, A[x]):
            a, w, h = gate(A, x)
        elif c != A[x]:
            return a, w, h, x, v, f
    return None


def shortest(A):
    first = scan(A)
    if first is None:
        return None
    a, w, h, x, v, f = first
    for m in range(1, x):
        p, u, k = gate(A, m)
        if u >= w:
            continue
        for j in range(m + 1, x + 1):
            b = p + (j - p - 1) // u * u
            z = j - b + p
            c = copy(A, p, b, A[z])
            if j < x and c != A[j]:
                break
            if j == x and higher(A[j], c):
                a, w, h, v, f = p, u, k, b, z
    return a, w, h, x, v, f


def from_raised_prefix(A, f, m):
    if f == m:
        return True
    a, w, h = gate(A, f)
    for j in range(f + 1, m + 1):
        v = a + (j - a - 1) // w * w
        c = copy(A, a, v, A[j - v + a])
        need = A[j] if j < m else up(A, A[m])
        if higher(need, c):
            return False
        if j < m and c != need:
            a, w, h = gate(A, j)
    return True


def latest(A):
    first = scan(A)
    if first is None:
        return None
    for m in range(len(A) - 2, first[0] + first[1], -1):
        a, w, h = gate(A, m)
        for x in range(m + 1, len(A)):
            v = a + (x - a - 1) // w * w
            f = x - v + a
            c = copy(A, a, v, A[f])
            if higher(c, A[x]):
                break
            if c != A[x]:
                if from_raised_prefix(A, f, m):
                    return a, w, h, x, v, f
                break
    return first


def paste(A, t, F):
    d = len(F) - t
    M = list(F)
    for c in A[t:]:
        if d < 0:
            assert not any(c[len(F) : t])
        M.append(
            c[: min(t, len(F))] + (ZERO,) * d + tuple(move(w, t, d) for w in c[t:])
        )
    return tuple(M)


def minimal(A, a, v, c, H, allow_gap=None):
    r, k = winner(c)
    if (
        moving(k[-1])
        and atom_name(k[-1][1][-1]) == a
        and not k[-1][2]
        and H > ONE
        and (allow_gap is None or allow_gap(move(k, a, v - a)[-1], H))
    ):
        R = r + v - a
        m = move(k, a, v - a)
        q = m[:-1] + ((1, m[-1][1][:-1] + (rename(m[-1][1][-1], a),), ()),)
        return clip(A[R], q) + (q,) + tuple(move(u, a, v - a) for u in c[r + 1 :])
    if r == a and not contains(k, a) and k <= H and is_successor(k):
        return (
            clip(A[a], k)
            + (k,)
            + clip(A[v][a + 1 :], k[:-1])
            + (k[:-1],)
            + tuple(move(u, a, v - a) for u in c[a + 1 :])
        )
    return copy(A, a, v, c)


def split(A, a, h, l, allow_gap=None):
    v = a + 1
    T = A[:v] + (A[a] + (h,),)
    T += tuple(copy(T, a, v, c) for c in A[v:l])
    T += (minimal(T, a, v, A[l], h, allow_gap),)
    return paste(A, l + 1, T)


def change(A, g, trace=None, allow_gap=None):
    a, w, h, x, v, f = g
    H = h[:-1]
    if not H:
        if trace is not None:
            trace.append((g, "sibling"))
        return paste(A, v, A[:a])
    c = A[x]
    suffix = []
    for i in reversed(range(v, x)):
        val, gap = pull(c[i], a, v)
        if gap or i == v and top(c[a:v]) > c[v]:
            if not gap:
                val = succ(val)
            u = clip(A[i + a - v], val) + (val,) + tuple(reversed(suffix))
            kind = "gap" if gap else "cross"
            break
        suffix.append(val)
    else:
        u = c[:a] + tuple(reversed(suffix))
        kind = "direct"
    F = A[:f] + (u,)
    J = minimal(A, a, v, u, H, allow_gap)
    b = child(A, x, a)
    more = x + 1 < len(A) and bool(A[x + 1][b])
    t = b if more or c != J else x + 1
    l = -1 if contains(H, a) else end(A, a, h)
    if trace is not None:
        trace.append(
            (
                g,
                kind,
                "keep" if t == b else "minimal",
                "split" if l >= t else "self" if contains(H, a) else "paste",
            )
        )
    return paste(split(A, a, h, l, allow_gap), a + 1, F) if l >= t else paste(A, t, F)


def normalize_table(A, verify=False, fast_rounds=None, trace=None, allow_gap=None):
    if fast_rounds is None:
        fast_rounds = 2048 + 64 * len(A)
    turns = 0
    while True:
        g = latest(A) if turns < fast_rounds else shortest(A)
        if not g:
            return A
        B = change(A, g, trace, allow_gap)
        if verify:
            f = g[-1]
            if B[:f] != A[:f] or not higher(B[f], A[f]) or not admissible(B):
                raise AssertionError((g, A, B))
        A = B
        turns += 1


def normalize(g, verify=False, fast_rounds=None, trace=None, allow_gap=None):
    A = rows(g)
    if not admissible(A) or parents(A) != g:
        raise ValueError("not an ordered primitive table")
    return parents(normalize_table(A, verify, fast_rounds, trace, allow_gap))

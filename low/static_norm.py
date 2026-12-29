"""Normalize ordered static parent tables, with exact limit cut handling.

Input table: tuple of columns, column tuple of (parent, exponent) pairs.
Parents are zero based. Exponents are comparable totally ordered tuples,
with () the least (finite unit). An exponent can itself be a canonical
static table, e.g. ((),) is 1. The order of exponents is external.

A strength is a weakly decreasing word of exponents denoting a Cantor
sum. No fake finite predecessor is ever taken at a limit strength.
"""

from __future__ import annotations

ZERO = ()
ONE = ((),)


def succ(a):
    return a + ONE


def is_successor(a):
    return bool(a) and a[-1] == ()


def clip(c, h):
    return tuple(min(x, h) for x in c)


def top(c):
    return max(c, default=())


def last(c, k):
    return len(c) - 1 - c[::-1].index(k)


def winner(c):
    h = top(c)
    if not h:
        raise ValueError("no positive strength")
    return last(c, h), h


def higher(c, d):
    return c[::-1] > d[::-1]


def rise(w, h):
    i = len(w)
    while i and w[i - 1] < h:
        i -= 1
    return w[:i] + (h,)


def rows(g):
    A = []
    for j, p in enumerate(g):
        a = [ZERO] * j
        w = ZERO
        for i, h in p:
            if not 0 <= i < j:
                raise ValueError(f"invalid parent {i} in column {j}")
            w = rise(w, h)
            a[i] = w
            for k in range(i):
                a[k] = max(a[k], min(w, A[i][k]))
        A.append(tuple(a))
    return tuple(A)


def parents(A):
    g = []
    for c in A:
        old = ZERO
        p = []
        for i in reversed(range(len(c))):
            h = c[i]
            if h > old:
                k = 0
                while k < len(old) and h[k] == old[k]:
                    k += 1
                p.extend((i, v) for v in h[k:])
                old = h
        g.append(tuple(p))
    return tuple(g)


def check(A):
    for j, c in enumerate(A):
        if len(c) != j:
            return False
        for i, k in enumerate(c):
            if higher(c[:i], A[i]):
                return False
            if any(min(u, k) != min(v, k) for u, v in zip(c, A[i])):
                return False
    return True


def ordered(g):
    try:
        A = rows(g)
    except (TypeError, ValueError):
        return False
    return check(A) and parents(A) == g


def up(A, c):
    for i in reversed(range(len(c))):
        if c[:i] == A[i]:
            h = succ(c[i])
            assert top(c[i + 1 :]) < h
            return clip(A[i], h) + (h,) + c[i + 1 :]
    raise ValueError("first column has no successor")


def gate(A, m):
    for a in reversed(range(m)):
        if A[m][:a] == A[a]:
            return a, m - a, succ(A[m][a])
    raise ValueError("first column has no gate")


def copy(A, a, v, c):
    return c[:a] + clip(A[v][a:], c[a]) + c[a:]


def scan(A):
    """Earliest column overflow, with a locally reachable controller."""
    if len(A) < 3:
        return None
    a, w, h = gate(A, 1)
    for j in range(2, len(A)):
        v = a + (j - a - 1) // w * w
        f = j - v + a
        c = copy(A, a, v, A[f])
        if higher(c, A[j]):
            a, w, h = gate(A, j)
        elif c != A[j]:
            return a, w, h, j, v, f
    return None


def shortest(A):
    g = scan(A)
    if not g:
        return None
    a, w, h, x, v, f = g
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
    """Check an actual scan certificate A[f]^+ ->* A[m]^+."""
    if f == m:
        return True
    a, w, h = gate(A, f)
    for j in range(f + 1, m + 1):
        v = a + (j - a - 1) // w * w
        need = A[j] if j < m else up(A, A[m])
        predicted = copy(A, a, v, A[j - v + a])
        if higher(need, predicted):
            return False
        if j < m and need != predicted:
            a, w, h = gate(A, j)
    return True


def latest(A):
    """Try later admissible gates before processing the leftmost mismatch."""
    first = scan(A)
    if first is None:
        return None
    for m in range(len(A) - 2, first[0] + first[1], -1):
        a, w, h = gate(A, m)
        for x in range(m + 1, len(A)):
            v = a + (x - a - 1) // w * w
            f = x - v + a
            expected = copy(A, a, v, A[f])
            if higher(expected, A[x]):
                break
            if expected != A[x]:
                if from_raised_prefix(A, f, m):
                    return a, w, h, x, v, f
                break
    return first


def standard(A):
    return check(A) and scan(A) is None


def paste(A, t, F):
    new = list(F)
    for c in A[t:]:
        if len(F) < t:
            assert not any(c[len(F) : t])
        new.append(c[: min(t, len(F))] + (ZERO,) * (len(F) - t) + c[t:])
    return tuple(new)


def child(A, j, a):
    if not A[j][a]:
        raise ValueError("not an ancestor")
    return next((t for t in range(a + 1, j) if A[j][t]), j)


def end(A, a, h):
    for j in reversed(range(a + 1, len(A))):
        if A[j][a] > h:
            b = child(A, j, a)
            return next((l for l in reversed(range(b + 1, len(A))) if A[l][b]), b)
    return -1


def corrected(A, a, v, c, h):
    """Least eligible terminal over the transported prefix.

    c belongs to the short table. h is the unprimed seam value e(a,v).
    At a genuine limit, the transported terminal itself is necessary.
    """
    r, k = winner(c)
    if r != a or k > h or not is_successor(k):
        return copy(A, a, v, c)
    left = clip(A[a], k) + (k,)
    return left + clip(A[v][a + 1 :], k[:-1]) + (k[:-1],) + c[a + 1 :]


def split(A, a, h, l):
    v = a + 1
    T = A[:v] + (A[a] + (h,),)
    T += tuple(copy(T, a, v, c) for c in A[v:l])
    T += (corrected(T, a, v, A[l], h),)
    return paste(A, l + 1, T)


def change(A, g, trace=None):
    a, w, h, x, v, f = g
    H = h[:-1]

    def note(*rec):
        if trace is not None:
            trace.append((g,) + rec)

    if not H:
        note("sibling")
        return paste(A, v, A[:a])
    c = A[x]
    if top(c[a:v]) > c[v]:
        k = succ(c[v])
        u = clip(A[a], k) + (k,) + c[v + 1 :]
        kind = "cross"
    else:
        u = c[:a] + c[v:]
        kind = "direct"
    F = A[:f] + (u,)
    J = corrected(A, a, v, u, H)
    b = child(A, x, a)
    more = x + 1 < len(A) and bool(A[x + 1][b])
    keep = more or c != J
    t = b if keep else x + 1
    l = end(A, a, h)
    note(
        kind,
        "continuing" if more else "excess" if c != J else "minimal",
        "split" if l >= t else "plain",
        l,
        not is_successor(top(u)),
    )
    return paste(split(A, a, h, l), a + 1, F) if l >= t else paste(A, t, F)


def normalize_table(A, trace=None, verify=False, fast_rounds=None):
    """Input is already an ordered min-triangle table."""
    if fast_rounds is None:
        fast_rounds = 2048 + 64 * len(A)
    turns = 0
    while True:
        g = latest(A) if turns < fast_rounds else shortest(A)
        if not g:
            return A
        T = change(A, g, trace)
        f = g[-1]
        if verify:
            if not check(T) or T[:f] != A[:f] or not higher(T[f], A[f]):
                raise AssertionError((g, A, T))
        A = T
        turns += 1


def normalize(g, trace=None, verify=False, fast_rounds=None):
    A = rows(g)
    if parents(A) != g or not check(A):
        raise ValueError("input is not an ordered static table")
    return parents(normalize_table(A, trace, verify, fast_rounds))


def display(g, offset=0):
    def fmt(i, c):
        if not c:
            return "(0)" if not offset else "(" + str(offset) + ")"
        return (
            "("
            + ",".join(
                str(offset + p + 1) + ("^" + display(h, offset + i + 1) if h else "")
                for p, h in c
            )
            + ")"
        )

    return "".join(fmt(j, c) for j, c in enumerate(g)) or "∅"


def from_starred(g):
    return tuple(tuple((u, ()) if u >= 0 else (~u, ONE) for u in col) for col in g)


if __name__ == "__main__":
    G = from_starred(((), (-1, 0), (1,), (-1,), (-4, 3), (4, -4)))
    print(display(G))
    print(display(normalize(G, verify=True)))

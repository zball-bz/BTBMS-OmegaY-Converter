"""只在一层整数对上实现三种高度的双向操作。无次行表、无压名。"""

from __future__ import annotations

from functools import lru_cache

BARE = (0, -2)
TWO = (BARE, BARE)


def add(W, g):
    cut = len(W)
    while cut and W[cut - 1] < g:
        cut -= 1
    return W[:cut] + (g,)


def diff(W, U):
    k = 0
    while k < len(W) and W[k] == U[k]:
        k += 1
    return U[k:]


def slide(t, u, d):
    if not d:
        return t
    return tuple(
        tuple((p + d if p >= u else p, (b, i + d if i >= u else i)) for p, (b, i) in c)
        for c in t
    )


def price(h, z):
    d = 0
    while d < len(h) and h[d] == ((z, ()), (z, ())):
        d += 1
    if len(h) == d:
        return d, -2
    if h[d:] == (((z, ()),),):
        return d, -1
    if (
        d + 1 != len(h)
        or len(h[d]) != 2
        or h[d][0] != (z, ())
        or h[d][1][1]
        or h[d][1][0] >= z
    ):
        raise ValueError(("height", z, h))
    return d, h[d][1][0]


def compress(t):
    return tuple(tuple((p, price(h, z)) for p, h in c) for z, c in enumerate(t))


def install(z, h):
    d, q = h
    a = (((z, ()), (z, ())),) * d
    if q == -2:
        return a
    if q == -1:
        return a + (((z, ()),),)
    return a + (((z, ()), (q, ())),)


def expand(t):
    return tuple(tuple((p, install(z, a)) for p, a in c) for z, c in enumerate(t))


@lru_cache(maxsize=32768)
def weights(c):
    w = ()
    out = []
    for _, a in c:
        w = add(w, a)
        out.append(w)
    return tuple(out)


def partial(p, w):
    for j, (_, x) in enumerate(w):
        if x >= p:
            tail = w[j + 1 :]
            return x > p or (
                bool(tail)
                and not (len(tail) == 1 and tail[0][0] > 0 and tail[0][1] == -2)
            )
    return False


@lru_cache(maxsize=32768)
def cap(c):
    for i, ((p, _), W) in enumerate(zip(c, weights(c))):
        if partial(p, W):
            return W, c[i + 1 :]
    return None


def port(c, s):
    for i, W in enumerate(weights(c)):
        if s == W:
            return None
        if s < W:
            return c[i:] if partial(c[i][0], s) else None
    return ()


def fee(c, q):
    out = []
    for p, a in c:
        if p != q:
            break
        out.append(a)
    return tuple(out)


def pure(t, q):
    if q + 1 == len(t) or t[q + 1][0][0] != q:
        return None
    k = weights(t[q])[-1] if q else TWO
    h = fee(t[q + 1], q)
    if h <= k:
        return None
    a = diff(k, h)[0]
    if a[0] > 0 and a[1] == -2 and a == h[0]:
        return add(k, a)
    return None


def end(t, i, x):
    while i < len(t) and t[i][0][0] >= x:
        i += 1
    return i


def above(t, i, x, s):
    while i < len(t) and (t[i][0][0] > x or fee(t[i], x) > s):
        i += 1
    return i


def target(x, s, R, short=False):
    if short and R:
        p, (d, k) = R[-1]
        if d > 0 and k == -2:
            R = R[:-1] + ((p, (d - 1, x)),)
    return tuple((x, h) for h in s) + R


def bare(A, start):
    while len(A) >= 2:
        a = cap(A[-2])
        if not a or not a[1] or A[-1] != target(start + len(A) - 2, *a, True):
            break
        A = A[:-1]
    return A


def close(A, start):
    while A:
        a = cap(A[-1])
        if not a or not a[1]:
            break
        A += (target(start + len(A) - 1, *a, True),)
    return A


def cover(A, q, s):
    d, u = s[-1]
    pure_end = d > 0 and u == -2
    low = add(s[:-1], (d - 1, q)) if pure_end else s
    allowed = {q}
    for i, c in enumerate(A):
        costs = weights(c)
        if c[0][0] == q and s in costs:
            return A[:i]
        for j, ((p, h), w) in enumerate(zip(c, costs)):
            if p not in allowed:
                continue
            if low <= w <= s:
                z = (d - 1, q) if pure_end else h
                return close(A[:i] + (c[:j] + ((p, z),),), q + 1)
            if w > s:
                allowed.add(q + 1 + i)
    return A


def first(V, q):
    out = []
    for c in V:
        col = []
        for p, (d, u) in c:
            if p == q:
                col.append((q, BARE))
                return tuple(out) + (tuple(col),)
            col.append((p - int(p > q), (d, u - int(u > q))))
            if u == q:
                return tuple(out) + (tuple(col),)
        out.append(tuple(col))
    return tuple(out)


def intro(A, q, s, R, w, top):
    c = target(q, s, R, top and not A)
    M = slide(A if top else bare(A, q + 1), q, 1)
    if M:
        p, (d, u) = M[-1][-1]
        if u == q + 1:
            M = M[:-1] + (M[-1][:-1] + ((p, (d, q)),),)
        elif (d, u) == BARE and p == q + 1 and weights(M[-1])[-1] <= s:
            M = M[:-1] + (M[-1][:-1] + ((q, BARE),),)
    return slide((c,) + (M if top else close(M, q + 2)), q + 1, w - q - 1)


def move(t, q, s, R, top, back):
    j = above(t, q + 1, q, s)
    A = t[q + 1 : j]
    must = top and bool(R)
    if not back:
        P = () if top else cover(A, q, s)
        if P == A and not must:
            return t
        w = q + 1 + len(P)
        z = intro(A, q, s, R, w, top)
        if (
            j < len(t)
            and t[j][0][0] == q
            and z < slide(t[j : end(t, j + 1, j)], j, w - j)
        ):
            z = ()
        return t[: q + 1] + P + z + slide(t[j:], j, w + len(z) - j)
    if top and A:
        raise ValueError(("too high", q, s))
    if j == len(t) or t[j] != target(q, s, R):
        if must:
            low = target(q, s, R, True)
            if j == len(t) or t[j] < low:
                raise ValueError(("missing", q, s))
            if t[j] == low and end(t, j + 1, j) == j + 1:
                return t[:j] + slide(t[j + 1 :], j + 1, -1)
        return t
    k = above(t, j + 1, j, s)
    P = first(slide(t[j + 1 : k], j, q + 1 - j), q)
    if not top:
        P = close(P, q + 1)
    if P <= A and not must:
        return t
    if not top and cover(P, q, s) != A:
        raise ValueError(("prefix", q, s))
    stop = end(t, k, j)
    if intro(P, q, s, R, j, top) != t[j:stop]:
        stop = j
    return t[: q + 1] + P + slide(t[stop:], stop, q + 1 + len(P) - stop)


def keys(t, q):
    for c in t[q + 1 : end(t, q + 1, q)]:
        for W in weights(c):
            if W > TWO and all(k < q for _, k in W):
                yield W
            d, k = W[-1]
            if k >= 0:
                a = add(W[:-1], (d + 1, -2))
                if all(j < q for _, j in a):
                    yield a


def layer(t, top, back):
    first = top != back
    q = 0 if first else len(t) - 1
    while 0 <= q < len(t):
        m = cap(t[q])
        if top:
            if m:
                t = move(t, q, *m, True, back)
            elif s := pure(t, q):
                t = move(t, q, s, (), True, back)
        elif q + 1 < len(t) and t[q + 1][0][0] == q:
            for s in sorted(set(keys(t, q)), reverse=not back):
                R = port(t[q], s)
                if R is not None and (m or pure(t, q) != s):
                    t = move(t, q, s, R, False, back)
        q += 1 if first else -1
    return t


def apply(t, back=False):
    if back:
        return layer(layer(t, False, True), True, True)
    return layer(layer(t, True, False), False, False)

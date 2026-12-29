"""Terminal K opening: native tuples; all parents zero based in visible scopes."""


def marker(g):
    x = len(g) - 1
    if not g or not g[-1]:
        raise ValueError("missing marker")
    p, h = g[-1][-1]
    if len(h) != 1 or len(h[0]) != 2 or h[0][0] != (x, ()) or h[0][1][1]:
        raise ValueError("not the bare two-slot key")
    q = h[0][1][0]
    if not 0 <= q < x:
        raise ValueError("not an external name")
    return q, x


def translate(g, q, d):
    return tuple(
        tuple((v + (d if v >= q else 0), translate(h, q, d)) for v, h in c) for c in g
    )


def base(S):
    return S[:-1] + (S[-1][:-1] + ((S[-1][-1][0], ()),),)


def rooted(C, q):
    return all(c and c[0][0] >= q for c in C[q + 1 :])


def opened(S, C):
    q, x = marker(S)
    if not base(S) <= C < S or not rooted(C, q):
        raise ValueError("outside rooted window")
    R = C[q]
    d = x + 1 - q
    if R and not R[0][1]:
        R = R[1:]
    J = translate((R,) + C[q + 1 :], q, d)
    J = (((x, ()),) + J[0],) + J[1:]
    return S[:-1] + (S[-1][:-1] + ((S[-1][-1][0], J),),)

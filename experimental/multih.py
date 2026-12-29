from low.native_bt import _copy, bt_step, reachable, show_bt

from .packet_cover import cut, move, seen, view
from .relay_letters import chain


def opens(P, X, S, d, n, check):
    b = S[-1]

    def verify(A, B):
        if check:
            assert A >= B and reachable(A, B), (
                "head",
                show_bt(A)[:500],
                show_bt(B)[:500],
            )

    assert len(S) == 2 * n + 1
    j = len(seen(b, X)) - 1
    x = X[-1]
    p = P[-1]
    u = x + d + 1
    room = X[:-1] + ((x, j),)
    UR = room + (u,)
    first = seen(b, UR)
    assert first[0] == (x, ()) and len(first) > 1 and first[1][0] < p
    here = [(P, X, UR)]
    if not n:
        v = cut(b, UR)
        verify(b, v)
        return v, here
    z = x if len(P) == len(X) else X[len(P) - 1][0]
    Z = z + u - p
    xz = room + (Z,)
    large = seen(b, xz)
    low = seen(S[-2], xz)
    assert large[:-1] == low[:-1] and large[-1] > low[-1]
    r = low[-1][0]
    assert r >= u and r < Z
    ready = cut(b, xz, low + ((r, ()),))
    verify(b, ready)
    two = bt_step(ready, 2)
    v = Z + Z - r
    V = room + (v,)
    layer = view(two, V)
    assert u in chain(layer, v, 1), ("second", u, v, chain(layer, v, 1))
    chi = cut(two, V, ((u, ()), (u, ())))
    verify(two, chi)
    actual = bt_step(chi, 1)
    restored = ((u, ()),) + _copy((first[1:],), u, v - u)[0]
    assert seen(actual, V) == restored
    old = view(actual, V)
    X1 = move(X, P, V)

    def lifted(C):
        A = seen(C, X)[j][1]
        fresh = (
            A[: d + 1]
            + tuple(old[u + 1 : v])
            + (restored,)
            + _copy(A[d + 1 :], u, v - u)
        )
        current = seen(b, X)
        return cut(b, X, current[:j] + ((current[j][0], fresh),))

    S1 = [lifted(C) for C in S[1:-1]]
    verify(actual, S1[-1])
    result, trail = opens(V, X1, S1, d, n - 1, check)
    return result, here + trail

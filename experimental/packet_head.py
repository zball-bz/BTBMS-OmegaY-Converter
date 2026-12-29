"""对 K_q[n] 每一层加上一个可由最低行实付恢复的首列。"""

from collections import Counter

from low.native_bt import _copy, _key, _word, bt_step, reachable, show_bt

from .strong_anchors import K


def shift(c, q, n):
    return _copy((c,), q, n)[0]


def chain(view, b, z=()):
    marks = [b]
    while True:
        i, j = 0, 0
        while i < len(view[b]) and j < len(z):
            left, right = _key(view[b][i][1], b), z[j]
            i += int(left <= right)
            j += int(left >= right)
        if i == len(view[b]):
            break
        b = view[b][i][0]
        marks.append(b)
    return marks


def open_step(root, cols, d, n, trace, debug):
    # 上层各已结算位置的列可直接通过 col 对照，不必在同层重新构造根。
    stack, phase, hook = cols
    offset = len(stack)
    q = root
    x = offset + len(phase) - 1
    assert offset <= q < x
    old = stack + phase
    p, A = phase[-1][-1]
    S = phase[-1][:-1]
    L = K(x, x) * d
    u = x + d + 1
    R = old[q][int(not old[q][0][1]) :]
    assert R
    delta = u - q
    head = ((x, ()),) + tuple((p, _copy(h, q, delta)) for p, h in R)
    assert A[: d + 1] == L + (head,)
    assert len(A) >= d + 1 + (n > 0) * (x - q)
    trace["open"] += 1
    trace["nonempty"] += int(bool(S))
    trace["old"] += len(R)
    trace["deep"] += int(offset > 0)

    def fill(H):
        return hook(phase[:-1] + (S + ((p, H),),))

    def verify(A, B):
        if debug:
            assert A >= B and reachable(A, B), (show_bt(A), show_bt(B))

    if n == 0:
        end = fill(A[: d + 1])
        verify(fill(A), end)
        return end, [(q, x, u)]
    # 取从第 u 号开始到宿主像 x' 为止的一层。
    here = old + L
    E = A[d:]
    assert len(E) == x - q + 1
    h1 = E[-1][-1][1]
    v = x + delta
    suffix = E[-1][:-1]
    parent = E[-1][-1][0]
    assert parent >= u
    assert E[1:-1] == _copy(old[q + 1 : x], q, delta)
    assert suffix == shift(S, q, delta)
    assert h1[:d] == K(v, v) * d

    # 原来 n'−1 层的真前缀 n'−2 层。
    def shorten(H):
        if len(H) == d:
            return None
        if len(H[-1][-1][1]) == d:
            return H[:d]
        return H[:-1] + (H[-1][:-1] + ((H[-1][-1][0], shorten(H[-1][-1][1])),),)

    B = shorten(h1)
    assert B and B < h1 and len(B) > d
    assert B[d][1][0] <= q - 1
    before = fill(A)
    prepared = E[:-1] + (suffix + ((parent, B), (u, ())),)
    T = fill(L + prepared)
    verify(before, T)
    full = bt_step(T, 2)
    x0 = E[:-1] + (suffix + ((parent, B),),)
    expected = x0 + _copy(x0[1:], u, v - u)
    verify(full, fill(L + expected))
    full = fill(L + expected)
    assert u in chain(here + expected, len(here) + len(expected) - 1, ((),))
    bridge = expected[:-1] + (((u, ()), (u, ())),)
    ready = fill(L + bridge)
    verify(full, ready)
    two = bt_step(ready, 1)
    v2 = u + len(expected) - 1
    fresh = ((u, ()),) + tuple((p, _copy(h, u, v2 - u)) for p, h in head[1:])
    new = (fresh,) + _copy(x0[1:], u, v2 - u)
    subshell = here + bridge[:-1]

    def inner(G):
        return fill(L + bridge[:-1] + G)

    verify(two, inner(new))
    trace["copies"] += 2
    trace["height"] = max(trace["height"], len(tuple(_word(two))))
    final, history = open_step(v2, (subshell, new, inner), d, n - 1, trace, debug)
    return final, [(q, x, u)] + history


def demo(d, w, n, debug=True):
    q = 1
    x = q + w
    initial = ((),) + tuple(((j, K(j + 1, j + 1) * d + K(j + 1, j)),) for j in range(x))
    base = initial[:-1] + (((x - 1, K(x, x) * d + K(x, q)),),)
    assert reachable(initial, base)
    S = bt_step(base, 2 * n + 1)
    trace = Counter()
    result, history = open_step(q, ((), S, lambda x: x), d, n, trace, debug)
    assert reachable(initial, result)
    return trace, history

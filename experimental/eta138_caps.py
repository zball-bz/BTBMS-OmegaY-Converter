"""任意有限高度的 η 行加帽及终末同源链。"""

from . import pulse_caps as pc
from .move_caps import _end, _first
from low.native_bt import _copy


def receipt(c, z):
    if len(c) < 2 or c[-1][1]:
        return None
    x = c[-1][0]
    i = len(c)
    while i and c[i - 1] == (x, ()):
        i -= 1
    n = len(c) - i
    j = i
    while j and not c[j - 1][1]:
        j -= 1
    if j and c[j - 1][1] == (((z, ()), (x, ())),):
        return x, i - j, n


def crown(q, x, s, n):
    return pc.term(q, q + 1, s) + ((x, ()),) * (n - 1)


def hat(A, q, x, s, n):
    lead = (crown(q, x, s, n),)
    if not A:
        return lead
    return lead + pc._last(_copy(A, q, 1), q, s, q + 2)


def up(t, i, q, x, s, n):
    j = pc._high(t, i + 1, q, s, q - i)
    if j == i + 1 and n == 1:
        return t
    z = hat(t[i + 1 : j], q, x, s, n)
    k = _end(t, j + 1, q + 1) if j < len(t) else j
    if j < len(t) and t[j][0][0] == q and z < _copy(t[j:k], q + j - i, i + 1 - j):
        z = ()
    return t[: i + 1] + z + _copy(t[j:], q + j - i, i + 1 + len(z) - j)


def down(t, i, q, x, s, n):
    if i + 1 >= len(t) or t[i + 1] != crown(q, x, s, n):
        if n > 1:
            raise ValueError(("缺满连位", t, i, q, x, n))
        return t
    j = pc._high(t, i + 2, q + 1, s, q - i)
    if j == i + 2 and n == 1:
        return t
    b, _ = _first(t[i + 2 : j], q)
    k = _end(t, j, q + 1)
    cut = k if hat(b, q, x, s, n) == t[i + 1 : k] else i + 1
    return t[: i + 1] + b + _copy(t[cut:], q + cut - i, i + 1 + len(b) - cut)


def wave(t, stack, e, back):
    out = []
    k = len(stack)
    for c in t:
        a = pc.active(c, stack)
        stack += (pc.grade(c, len(stack)) if a else None,)
        out.append(tuple((p, wave(v, stack, e, back)) for p, v in c))
    z = tuple(out)
    for i in range(len(z) - 1, -1, -1):
        if stack[k + i] is None:
            continue
        p = receipt(z[i], k + i)
        if p and p[1] == e:
            x, _, n = p
            s = stack[k + i][: e + 2]
            z = (down if back else up)(z, i, k + i, x, s, n)
    return z


def limit(t):
    return max([0] + [max([len(c)] + [limit(v) for _, v in c if v]) for c in t])


def inflate(t):
    for e in range(limit(t)):
        t = ((),) + wave(t[1:], (pc.BASE,), e, False)
    return pc.inflate(t)


def deflate(t):
    t = pc.deflate(t)
    for e in reversed(range(limit(t))):
        t = ((),) + wave(t[1:], (pc.BASE,), e, True)
    return t

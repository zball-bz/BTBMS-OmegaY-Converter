"""依复合行数逐层开闭。收到整份 I 的标记允许保留一串满孩子。"""

from low.native_bt import _copy
from . import pulse_caps as pc, eta138_caps as ec
from .move_caps import _first, _end


def infinite(c, z):
    """None 或者 (x,e)。不把共享叶的可见重复项当作发射点。"""
    if len(c) < 2 or c[-1][1] != (((z, ()),),):
        return
    x = c[-1][0]
    j = len(c) - 1
    while j and not c[j - 1][1]:
        j -= 1
    if j and c[j - 1][1] == (((z, ()), (x, ())),):
        return x, len(c) - 1 - j


def D(q, x, u):
    return ((q, (((u, ()), (x, ())),)), (q, (((u, ()),),)))


def boundary(q, x, e):
    K = pc.price((((q + 1, ()), (x, ())),), q + 1)
    return (K,) + ((),) * (e + 1)


def intro(A, q, x, s, w):
    lead = pc.term(q, w, s) + ((x, (((w, ()),),)),)
    return (lead,) + _copy(pc._last(_copy(A, q, 1), q, s, q + 2), q + 1, w - q - 1)


def event(t, i, q, x, e, back):
    # 在层中从 0 起的序号是 i，实际位置是 q。y 处先安帽首列。
    s = boundary(q, x, e)
    l = i + 1
    while l < len(t) and t[l] == D(q, x, q + l - i):
        l += 1
    # 开头的满孩子既保留在外，又必须整份复制到新帽里面。
    u = q + l - i
    if not back:
        j = pc._high(t, l, q, s, q - i)
        if j == l:
            return t
        z = intro(t[i + 1 : j], q, x, s, u)
        k = _end(t, j + 1, q + 1) if j < len(t) else j
        if j < len(t) and t[j][0][0] == q and z < _copy(t[j:k], q + j - i, l - j):
            z = ()
        return t[:l] + z + _copy(t[j:], q + j - i, l + len(z) - j)
    if l == len(t) or t[l] != pc.term(q, u, s) + ((x, (((u, ()),),)),):
        return t
    j = pc._high(t, l + 1, u, s, q - i)
    if j - l <= u - q:
        return t
    # 先把保留的满孩子作为间隙删去，再将 u 抬至 q。
    # 帽中满孩子不够，或只有满孩子而没有高正文，都不反投影。
    b, _ = _first(_copy(t[l + 1 : j], u, q + 1 - u), q)
    k = _end(t, j, u)
    cut = k if intro(b, q, x, s, u) == t[l:k] else l
    if b[: l - i - 1] != t[i + 1 : l]:
        return t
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
        p = ec.receipt(z[i], k + i)
        if p and p[1] == e:
            x, _, n = p
            s = stack[k + i][: e + 2]
            z = (ec.down if back else ec.up)(z, i, k + i, x, s, n)
        inf = infinite(z[i], k + i)
        if inf and inf[1] == e:
            z = event(z, i, k + i, inf[0], e, back)
    return z


def inflate(t):
    for e in range(ec.limit(t)):
        t = ((),) + wave(t[1:], (pc.BASE,), e, False)
    return pc.inflate(t)


def deflate(t):
    t = pc.deflate(t)
    for e in reversed(range(ec.limit(t))):
        t = ((),) + wave(t[1:], (pc.BASE,), e, True)
    return t

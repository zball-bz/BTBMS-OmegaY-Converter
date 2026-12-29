"""只由实际列与累计价开口的高档变换。低接以前不读任何 Y 地址。"""

from __future__ import annotations

from functools import lru_cache
from typing import NamedTuple

from low.native_bt import _copy

from . import graded_letters_caps as g
from . import graded_named as names
from . import pulse_caps as pc
from .move_caps import _end, _first


class Data(NamedTuple):
    grade: tuple
    mark: tuple | None

    @property
    def open(self):
        return self.mark is None


ROOT = Data(pc.BASE, None)


@lru_cache(maxsize=65536)
def fine(p, W):
    """第一件涉及 p 或以后实号的费，排除单独 K 和 K 加一枚正纯价。"""
    for i, h in enumerate(W):
        if g.earlier(h, p):
            continue
        d, _ = g.split(h)
        if h > g.ref(p, d):
            return True
        n = len(W) - i - 1
        return n > 1 or (n == 1 and (not W[-1] or bool(g.split(W[-1])[1])))
    return False


@lru_cache(maxsize=32768)
def line(c, z):
    """在最早未满处停。开口以后只留真实余串。"""
    if not c:
        return ROOT
    mark = None
    W = ()
    for i, ((p, _), W) in enumerate(zip(c, pc.weights(c, z))):
        if mark is None and fine(p, W):
            mark = (p, W, g.data(c[i + 1 :], z))
    return Data(W, mark)


def port(c, z, s):
    """None 不办理。() 在总价以上。其它是给各父的实际余串。"""
    if s <= pc.BASE:
        return None
    for i, W in enumerate(pc.weights(c, z)):
        if W == s:
            return None
        if W > s:
            return g.data(c[i:], z) if fine(c[i][0], s) else None
    return ()


def append(a, c):
    return a + (names.next_chain(c, a, names.has(c, a)),)


def paths(t, a):
    for c in t:
        a = append(a, c)
    return a


def bare(t, a):
    """只在实际末路去掉强制最低首列。"""
    n = len(a)
    b = paths(t, a)
    while len(t) >= 2:
        z = n + len(t) - 2
        mark = line(t[-2], z).mark if b[z] else None
        if not mark:
            break
        p, s, R = mark
        if not R or t[-1] != g.target(s, p, R, z, z + 1, True):
            break
        t = t[:-1]
    if not t:
        return ()
    z = n + len(t) - 1
    c = t[-1]
    p, h = c[-1]
    if not h or h[0] == ((z, ()),):
        return t
    v = bare(h, b[: z + 1])
    if h == v:
        return t
    return t[:-1] + (c[:-1] + ((p, v),),)


def close(t, a):
    if not t:
        return ()
    n = len(a)
    b = paths(t, a)
    z = n + len(t) - 1
    c = t[-1]
    p, h = c[-1]
    if h and h[0] != ((z, ()),):
        v = close(h, b)
        if h != v:
            c = c[:-1] + ((p, v),)
            t = t[:-1] + (c,)
            b = append(b[:-1], c)
    while b[z]:
        mark = line(c, z).mark
        if not mark:
            break
        p, s, R = mark
        if not R:
            break
        c = g.target(s, p, R, z, z + 1, True)
        t += (c,)
        z += 1
        b = append(b, c)
    return t


def cover(A, q, s, a):
    t = g.cutthrough(A, q, s)
    return t if t == A else close(t, a)


def intro(A, q, s, R, w, a):
    u = q + 1
    B = g.target(s, q, R, q, u)
    shifted = _copy(bare(A, a), q, 1)
    if shifted:
        shifted = pc._last(shifted, q, s, q + 2)
    return _copy((B,) + close(shifted, append(a, B)), u, w - u)


def shift(t, i, q, s, R, a, back):
    """a 为包括 q 的公用次行链数组。"""
    j = pc._high(t, i + 1, q, s, q - i)
    A = t[i + 1 : j]
    u = q + j - i
    if not back:
        P = cover(A, q, s, a)
        if P == A:
            return t
        l = i + 1 + len(P)
        w = q + l - i
        Z = intro(A, q, s, R, w, a)
        if j < len(t) and t[j][0][0] == q:
            k = _end(t, j + 1, q + 1)
            if Z < _copy(t[j:k], u, w - u):
                Z = ()
        return t[: i + 1] + P + Z + _copy(t[j:], u, l + len(Z) - j)
    if j == len(t) or t[j] != g.target(s, q, R, q, u):
        return t
    k = pc._high(t, j + 1, u, s, q - i)
    V = _copy(t[j + 1 : k], u, q + 1 - u)
    p = close(_first(V, q)[0], a)
    if p <= A:
        return t
    if cover(p, q, s, a) != A:
        raise ValueError(("wrong protection", q, s, R))
    end = _end(t, k, u)
    cut = end if intro(p, q, s, R, u, a) == t[j:end] else j
    return t[: i + 1] + p + _copy(t[cut:], q + cut - i, i + 1 + len(p) - cut)


def act(t, i, q, s, chains, back):
    R = port(t[i], q, s)
    if R is None or not R and g.pure_top(t, i, q, line(t[i], q)) == s:
        return t
    return shift(t, i, q, s, R, chains[: q + 1], back)


def top_step(t, i, q, back):
    r = line(t[i], q)
    if r.mark:
        p, s, R = r.mark
    else:
        s = g.pure_top(t, i, q, r)
        if s is None:
            return t
        p = q
        R = ()
    return g.process(t, i, q, p, s, R, bool(R), False, back)


def layer(t, chains, H, back):
    """最高档先母后子，保护档先子后母；反读逐项逆序。"""
    if not t:
        return t
    z = t
    base = len(chains)
    i = 0
    first = back if H is not None else not back

    def step(t, i):
        q = base + i
        path = chains[q]
        if not path:
            return t
        if H is None:
            return top_step(t, i, q, back)
        key = names.local(H, path[:-1])
        return t if key is None else act(t, i, q, key, chains, back)

    while i < len(z):
        c = z[i]
        chains = append(chains, c)
        if first:
            z = step(z, i)
        if any(h for _, h in c):
            v = tuple((p, layer(h, chains, H, back) if h else ()) for p, h in c)
            if v != c:
                z = z[:i] + (v,) + z[i + 1 :]
        i += 1
    if not first:
        for i in reversed(range(len(z))):
            z = step(z, i)
    return z


def wave(t, H, back):
    key = names.local(H, ()) if H else None

    def begin(t):
        if H is None:
            return top_step(t, 0, 0, back)
        return t if key is None else act(t, 0, 0, key, names.ROOT, back)

    first = back if H is not None else not back
    if first:
        t = begin(t)
    v = ((),) + layer(t[1:], names.ROOT, H, back)
    return v if first else begin(v)


def ordered(t, back, trace=None):
    last = None
    while True:
        for H in sorted(set(names.keys(t[1:])), key=pc.key, reverse=not back):
            k = pc.key(H)
            if last is not None and (k <= last if back else k >= last):
                continue
            v = wave(t, H, back)
            last = k
            if v != t:
                if trace is not None:
                    trace(t, H, v)
                t = v
                break
        else:
            return t


def by_waves(t, back=False, trace=None):
    if back:
        return wave(ordered(t, True, trace), None, True)
    return ordered(wave(t, None, False), False, trace)


def letter_candidates(t, base, q):
    """在 q 的底树内收取所有真实累计和虚拟纯价。"""
    for z, c in enumerate(t, base):
        for s in pc.weights(c, z):
            if s > pc.BASE and all(g.earlier(h, q) for h in s):
                yield s
            d, h = g.split(s[-1])
            if h and len(h[0]) >= 2:
                alt = pc.raise_grade(s[:-1], g.L(d + 1))
                if all(g.earlier(x, q) for x in alt):
                    yield alt
        for _, H in c:
            if H:
                yield from letter_candidates(H, z + 1, q)


def local_list(t, i, q):
    j = _end(t, i + 1, q)
    return set(letter_candidates(t[i + 1 : j], q + 1, q))


def local_pass(t, i, chains, back, trace=None):
    """固定一个根的全部动作只用一张初始清单，按完整费用词比较。"""
    q = len(chains) - 1
    if not chains[q] or i + 1 == len(t) or t[i + 1][0][0] != q:
        return t
    for s in sorted(local_list(t, i, q), reverse=not back):
        v = act(t, i, q, s, chains, back)
        if v != t:
            if trace is not None:
                trace(t, i, q, s, v, chains, back)
            t = v
    return t


def post(t, back=False, trace=None, chains=names.ROOT, root=True):
    """先内层、再从同层的最右列回到空根。逆过程从空根开始。"""
    base = 0 if root else len(chains)
    i = 0
    while i < len(t):
        c = t[i]
        if i + base:
            chains = append(chains, c)
        if back:
            t = local_pass(t, i, chains, True, trace)
        if any(h for _, h in c):
            v = tuple(
                (p, post(h, back, trace, chains, False) if h else ()) for p, h in c
            )
            if v != c:
                t = t[:i] + (v,) + t[i + 1 :]
        i += 1
    if not back:
        for i in reversed(range(len(t))):
            t = local_pass(t, i, chains[: base + i + 1], False, trace)
    return t


def upper(t, back=False, trace=None):
    if back:
        return wave(post(t, True, trace), None, True)
    return post(wave(t, None, False), False, trace)


def low_gate(c, z, parent):
    """None 不低接，False 有高正文才接，True 即使没有正文也接。"""
    if not c or not c[0][1]:
        return None
    q = c[0][0]
    n = 1
    while n < len(c) and c[n][0] == q:
        n += 1
    U = tuple(pc.price(h, z) for _, h in c[:n])
    for i, a in enumerate(U):
        if g.earlier(a, q):
            continue
        d, _ = g.split(a)
        if a > g.ref(q, d):
            return None
        # 第一件出现 q 的价格是一枚最低开价 K_d(q)。
        if i + 1 == n:
            return n < len(c)
        h = U[i + 1]
        j, V = g.split(h)
        if j and not V and i + 2 == n:
            return True
        if not d or h >= g.L(d):
            return None
        cut = i + 1 + int(bool(j and not V))
        return bool(U[cut]) or cut + 1 < len(c)
    if not g.split(U[-1])[1]:
        return None
    r = line(parent, q)
    if r.mark and r.mark[1] == U:
        return n < len(c)
    if U > r.grade:
        return False
    return n < len(c) if port(parent, q, U) is not None else None


def low(t, back=False, chains=names.ROOT):
    """低接只看当前列和首父列。逆向先保留收到的实际内价。"""
    if not t:
        return t
    base = len(chains)

    def move(f, i):
        z = base + i
        if chains[z] is None or not f[i][0][1]:
            return f
        q = f[i][0][0]
        parent = f[q - base] if q else ()
        force = low_gate(f[i], z, parent)
        if force is None:
            return f
        return g.wrap(f, i, z, f[i], force, back)

    out = []
    i = 0
    while i < len(t):
        c = t[i]
        chains = append(chains, c)
        if back:
            t = move(t, i)
        out.append(
            tuple((p, low(h, back, chains) if h else ()) for p, h in c)
            if any(h for _, h in c)
            else c
        )
        i += 1
    z = tuple(out)
    if not back:
        for i in reversed(range(len(z))):
            z = move(z, i)
    return z


def inflate(t):
    b = upper(t)
    return ((),) + low(b[1:])


def deflate(t):
    return upper(((),) + low(t[1:], True), True)

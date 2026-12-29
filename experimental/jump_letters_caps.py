"""到第一枚双宿主加一裸的升降帽。见 jump_letters.md。

top 逐个露出最高实价。orders 只在较低界作保护前段。
low 把共用的高行转换成单裸挂接。同一份价可能在移位时多次出现。
"""

from low.native_bt import _copy
from . import pulse_caps as pc
from .move_caps import _first, _end


def I(z):
    return (((z, ()),),)


def K(z, x):
    return (((z, ()), (x, ())),)


DELTA = pc.price(K(0, 0), 0)


def receipt(c, z):
    """逐个扫描真实付款槽恢复直付高行 (根, 原低费, 结余)，无则返回 None。"""
    # 同一真实父可多次付费。只在第一次跨过当前父的开高度时分割。
    W = ()
    for i, (u, h) in enumerate(c):
        k = (pc.price(K(z, u), z),)
        t = pc.raise_grade(W, pc.price(h, z))
        if t > k:
            P = max(W, k)
            R = tuple((v, pc.price(g, z)) for v, g in c[i:])
            return u, P, R
        W = t


def target(s, x, R, q, y, short=False):
    """空正文中最后一笔闭合双宿主按当前开界 K_q 写最低合法首项。"""
    lead = pc.term(q, y, s)
    tail = tuple((u, pc.mount(h, y)) for u, h in R)
    if short and R and R[-1][1] == DELTA:
        tail = tail[:-1] + ((R[-1][0], K(y, q)),)
    return lead + tail


def flags(t, base, stack):
    cur = stack if stack else (pc.BASE,) * base
    assert len(cur) == base
    for c in t:
        cur += (pc.BASE if pc.active(c, cur) else None,)
    return cur


def bare_end(t, base, stack=()):
    """在真正的末路去掉所有只由剩余费用强迫的首列。"""
    slots = flags(t, base, stack)
    while len(t) >= 2:
        z = base + len(t) - 2
        m = receipt(t[-2], z) if slots[z] is not None else None
        if not m:
            break
        x, P, R = m
        if len(R) <= 1 or t[-1] != target(
            pc.raise_grade(P, R[0][1]), x, R[1:], z, z + 1, True
        ):
            break
        t = t[:-1]
    if not t or not t[-1] or not t[-1][-1][1]:
        return t
    z = base + len(t) - 1
    x, h = t[-1][-1]
    if h[0] == I(z)[0]:
        return t
    return t[:-1] + (t[-1][:-1] + ((x, bare_end(h, z + 1, slots[: z + 1])),),)


def intro(A, q, x, s, R, w, protected, stack):
    lead = target(s, x, R, q, w, not A)
    if not A:
        return (lead,)
    if protected:
        A = bare_end(A, q + 1, stack)
    L = pc._last(_copy(A, q, 1), q, s, q + 2)
    if protected:
        L = close_end(L, q + 2, stack + (pc.BASE,))
    return (lead,) + _copy(L, q + 1, w - q - 1)


def close_end(t, base, stack=()):
    """补出切口的全部强制后继，先从末原子所属的最内层开始。"""
    slots = flags(t, base, stack)
    if not t:
        return ()
    c = t[-1]
    q = base + len(t) - 1
    if c and c[-1][1] and c[-1][1][0] != ((q, ()),):
        x, H = c[-1]
        c = c[:-1] + ((x, close_end(H, q + 1, slots)),)
        t = t[:-1] + (c,)
    m = receipt(c, q) if slots[q] is not None else None
    if m:
        x, P, R = m
        while len(R) > 1:
            c = target(pc.raise_grade(P, R[0][1]), x, R[1:], q, q + 1, True)
            t += (c,)
            q += 1
            m = receipt(c, q)
            if not m:
                break
            x, P, R = m
    return t


def through(t, q, s, stack):
    p = pc.through(t, q, s)
    return p if p == t else close_end(p, q + 1, stack=stack)


def process(t, i, q, x, s, R, force, protected, back, stack=()):
    """本层第 i 列的实际号为 q，帽首给 q 段 s、接带原父的 R。"""

    j = pc._high(t, i + 1, q, s, q - i)
    A = t[i + 1 : j]
    if not back:
        P = through(A, q, s, stack) if protected else ()
        if A == P and not force:
            return t
        l = i + 1 + len(P)
        w = q + l - i
        z = intro(A, q, x, s, R, w, protected, stack)
        k = _end(t, j + 1, q + 1) if j < len(t) else j
        if j < len(t) and t[j][0][0] == q and z < _copy(t[j:k], q + j - i, l - j):
            z = ()
        return t[: i + 1] + P + z + _copy(t[j:], q + j - i, l + len(z) - j)
    if A and not protected:
        raise ValueError(("overload reverse", q, s, A))
    u = q + j - i
    if j == len(t) or t[j] != target(s, x, R, q, u):
        if force:
            if j < len(t) and t[j] >= target(s, x, R, q, u, True):
                if t[j] == target(s, x, R, q, u, True) and _end(t, j + 1, u) == j + 1:
                    return t[:j] + _copy(t[j + 1 :], u + 1, -1)
                return t
            raise ValueError(("missing entry", q, x, s, R, t))
        return t
    k = pc._high(t, j + 1, u, s, q - i)
    # 先把间隙收成一格，以取得首次旧号处的最小上取。
    p, fix = _first(_copy(t[j + 1 : k], u, q + 1 - u), q)
    if fix and protected:
        p = close_end(p, q + 1, stack=stack)
    if p <= A and not force:
        return t
    if protected and through(p, q, s, stack) != A:
        raise ValueError(("prefix", q, x, s, A, p, through(p, q, s, stack)))
    end = _end(t, k, u)
    cut = end if intro(p, q, x, s, R, u, protected, stack) == t[j:end] else j
    return t[: i + 1] + p + _copy(t[cut:], q + cut - i, i + 1 + len(p) - cut)


def wrap(t, i, q, cols, force, back):
    """在共用高点处低接一整份原列，保留各笔的实际旧名。"""
    lead = ((q, ()),) + _copy((cols,), q, 1)[0]
    if not back:
        j = pc._high(t, i + 1, q, pc.SINGLE, q - i)
        if j == i + 1 and not force:
            return t
        z = (lead,) + _copy(t[i + 1 : j], q, 1)
        k = _end(t, j + 1, q + 1) if j < len(t) else j
        if j < len(t) and t[j][0][0] == q and z < _copy(t[j:k], q + j - i, i + 1 - j):
            z = ()
        return t[: i + 1] + z + _copy(t[j:], q + j - i, i + 1 + len(z) - j)
    if i + 1 == len(t) or t[i + 1] != lead:
        if force:
            raise ValueError(("missing low", q, lead, t))
        return t
    j = pc._high(t, i + 2, q + 1, pc.SINGLE, q - i)
    if j == i + 2 and not force:
        return t
    p = _copy(t[i + 2 : j], q + 1, -1)
    k = _end(t, j, q + 1)
    cut = k if k == j else i + 1
    return t[: i + 1] + p + _copy(t[cut:], q + cut - i, i + 1 + len(p) - cut)


def low(t, stack, marks, back):
    out = []
    k = len(stack)
    for c in t:
        a = pc.active(c, stack)
        h = receipt(c, len(stack)) if a else None
        stack += (pc.grade(c, len(stack)) if a else None,)
        marks += (h,)
        out.append(tuple((p, low(v, stack, marks, back)) for p, v in c))
        if a:
            stack = stack[:-1] + (pc.grade(out[-1], len(stack) - 1),)
            marks = marks[:-1] + (receipt(out[-1], len(stack) - 1),)
    z = tuple(out)
    for i in range(len(z) - 1, -1, -1):
        if stack[k + i] is None:
            continue
        u = z[i][0][0]
        p = marks[u]
        if p and p[2][0][1]:
            l = 0
            while l < len(z[i]) and z[i][l][0] == u:
                l += 1
            h = pc.price(z[i][l - 1][1], k + i)
            s = pc.raise_grade(p[1], h)
            if (
                h
                and h <= p[2][0][1]
                and h <= pc.price(K(k + i, u), k + i)
                and z[i][:l] == pc.term(u, k + i, s)
            ):
                z = wrap(z, i, k + i, z[i], len(z[i]) > l, back)
                continue
        if not marks[k + i] and pc._marked(z[i], stack, k + i):
            z = (pc.unwrap if back else pc.wrap)(z, i, k + i)
    return z


def wave(t, stack, key, back):
    out = []
    k = len(stack)
    for c in t:
        a = pc.active(c, stack)
        stack += (pc.grade(c, len(stack)) if a else None,)
        out.append(tuple((p, wave(v, stack, key, back)) for p, v in c))
    z = tuple(out)
    H = key
    h = H[-1]
    for i in range(len(z) - 1, -1, -1):
        q = k + i
        if stack[q] is None:
            continue
        m = receipt(z[i], q)
        if m:
            x, P, R = m
            if H != pc.raise_grade(P, h):
                continue
            if h < R[0][1] and pc.earlier(h, q):
                z = process(z, i, q, x, H, R, False, True, back, stack[: q + 1])
        elif pc.earlier(h, q) and H == pc.raise_grade(stack[q], h):
            z = process(z, i, q, q, H, (), False, True, back, stack[: q + 1])
    return z


def orders(t, back):
    """按价键的方向重收实际费用，开出新号后重新定位已办过的边界。"""
    last = None
    while True:
        keys = sorted(set(pc.available(t[1:])), key=pc.key, reverse=not back)
        for H in keys:
            key = pc.key(H)
            if last is None or (key > last if back else key < last):
                v = ((),) + wave(t[1:], (pc.BASE,), H, back)
                if pc.earlier(H[-1], 0) and H == pc.raise_grade(pc.BASE, H[-1]):
                    v = process(v, 0, 0, 0, H, (), False, True, back, (pc.BASE,))
                last = key
                if v != t:
                    t = v
                    break
        else:
            return t


def top(t, stack, back):
    """正向一定先处理本列，再进它所带的价和后文。反向顺序相反。"""
    k = len(stack)
    if back:
        rows = []
        data = []
        for c in t:
            q = len(stack)
            a = pc.active(c, stack)
            stack += (pc.grade(c, q) if a else None,)
            d = tuple((j, top(v, stack, True)) for j, v in c)
            data.append(receipt(d, q) if a else None)
            rows.append(d)
        z = tuple(rows)
        for i in reversed(range(len(z))):
            if not data[i]:
                continue
            x, P, R = data[i]
            z = process(
                z,
                i,
                k + i,
                x,
                pc.raise_grade(P, R[0][1]),
                R[1:],
                len(R) > 1,
                False,
                True,
            )
        return z
    z = t
    i = 0
    while i < len(z):
        q = k + i
        c = z[i]
        a = pc.active(c, stack)
        stack += (pc.grade(c, q) if a else None,)
        m = receipt(c, q) if a else None
        if m:
            x, P, R = m
            z = process(
                z, i, q, x, pc.raise_grade(P, R[0][1]), R[1:], len(R) > 1, False, False
            )
        if any(h for p, h in c):
            z = z[:i] + (tuple((p, top(h, stack, False)) for p, h in c),) + z[i + 1 :]
        i += 1
    return z


def inflate(t):
    t = ((),) + top(t[1:], (pc.BASE,), False)
    t = orders(t, False)
    return ((),) + low(t[1:], (pc.BASE,), (None,), False)


def deflate(t):
    t = ((),) + low(t[1:], (pc.BASE,), (None,), True)
    t = orders(t, True)
    return ((),) + top(t[1:], (pc.BASE,), True)

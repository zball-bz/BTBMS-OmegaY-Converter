"""任意有限次数下的分档升降，配合 graded_letters 读写真行。

中间表尚未全部展开，read 只提供在当前付款栈上可判定的开口。
对真实字母的逐行编译及最终严格检查在 graded_letters.py。
"""

from collections import namedtuple

from full import weak_y as wy
from low.native_bt import _copy

from . import graded_coordinates as coords
from . import pulse_caps as pc
from .move_caps import _end, _first


def I(z):
    return (((z, ()),),)


def K(z, x):
    return (((z, ()), (x, ())),)


DELTA = pc.price(K(0, 0), 0)


def L(t):
    return DELTA * t


def ref(u, d):
    return L(d) + pc.price(K(u + 1, u), u + 1)


def split(h):
    n = 0
    while n < len(h) and h[n] == DELTA[0]:
        n += 1
    return n, h[n:]


def earlier(f, u):
    d, h = split(f)
    return pc.earlier(h, u)


def low_event(h, m):
    """高 h 在付款父 m 上对应的首个自由低位。"""
    if m > wy.root(h):
        return wy.extend(h, m, 0)
    return h[:-2] + ((0, m, 0), wy.END)


def high_event(g, d=1):
    """升到延长所允许的上端时，回到延长前的实高。"""
    if len(g) > 2 and d == g[-3][-1]:
        return g[:-2] + (wy.END,)
    return g[:-2] + ((0, wy.root(g), d), wy.END)


def add(a, b):
    for v in b:
        a = pc.raise_grade(a, v)
    return a


def minus(a, b):
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    return b[i:]


Atom = namedtuple("Atom", "x P R gamma address")
Reg = namedtuple("Reg", "low D e q")
Row = namedtuple("Row", "grade slots marks open nominal turn", defaults=(None,))
ROOT = Row(pc.BASE, (), (), True, None)


def spaces(r, q):
    for h, f in r.slots:
        if wy.degree(h):
            yield True, low_event(h, q), wy.degree(h)
        else:
            yield False, h, f
    yield True, wy.extend((), q, 0), None


def data(c, z):
    return tuple((u, pc.price(h, z)) for u, h in c)


def read(c, z, stack):
    """读当前实际列。尚待开出的某一段只记整组实付，不预设有新高。"""
    if not pc.active(c, stack):
        return None
    first = next((i for i, (u, h) in enumerate(c) if h), len(c))
    r = data(c[min(2, first) :], z)
    grade = pc.grade(c, z)
    if not r:
        return None
    marks = []
    axes = []
    fees = []
    lookup = {}
    calc = pc.BASE
    bill0 = pc.BASE
    i = 0
    nominal = None
    turn = None
    opened = True
    while i < len(r):
        start = i
        q = r[i][0]
        while i < len(r) and r[i][0] == q:
            i += 1
        charge = tuple(h for _, h in r[start:i])
        target = add(bill0, charge)

        def record(h, mark):
            nonlocal bill0, calc
            if not mark or (axes and h <= axes[-1]):
                raise ValueError(("not ordered", z, q, c, h, axes))
            bill0 = add(bill0, mark)
            calc = add(calc, mark)
            axes.append(h)
            fees.append(mark)
            lookup[h] = mark

        own = stack[q]
        if own is None:
            raise ValueError(("inactive", z, q, c))
        for fresh, lo, spot in spaces(own, q):
            if bill0 == target:
                break
            if not fresh:
                if axes and lo <= axes[-1]:
                    continue
                mark = minus(bill0, target) if target < add(bill0, spot) else spot
                record(lo, mark)
                continue
            lim = spot
            if lim is not None and axes and high_event(lo, lim) <= axes[-1]:
                continue
            if not axes or lo > axes[-1]:
                rem = minus(bill0, target)
                d, v = split(rem[0])
                D = d + int(bool(v))
                if lim is not None:
                    D = min(D, lim)
                if D == 0:
                    record(lo, rem)
                    continue
                crossing = (ref(q, D - 1),)
                mark = rem if target < add(bill0, crossing) else crossing
                record(lo, mark)
            elif lo in lookup:
                oldfee = lookup[lo]
                d, v = split(oldfee[0])
                # 先前只有一笔裸或整组尚未拆开，不能在这里另造已经饱和的高父。
                if oldfee != (ref(q, d),):
                    bill0 = target
                    break
                D = d + 1
                if lim is not None:
                    D = min(D, lim)
            else:
                continue
            if bill0 == target:
                break
            for t in range(1, D + 1):
                h = high_event(lo, t)
                if axes and h <= axes[-1]:
                    continue
                # 真实同父组可能在看不见的行继续付费。新高必须能
                # 在已登记的公用地址上重放，并严格超过当前实付。
                if bill0 >= pc.raise_grade(calc, L(t)):
                    bill0 = target
                    break
                boundary = pc.raise_grade(bill0, L(t))
                post = target > boundary or (target == boundary and i < len(r))
                sr = minus(bill0, target)
                tail = tuple((q, g) for g in sr) + r[i:]
                if post:
                    fee = (L(t),)
                    marks.append(Atom(q, bill0, tail, L(t), h))
                else:
                    marks.append(Atom(q, bill0, tail, sr[0], h))
                    fee = sr
                    nominal = Reg(lo, D, t, q)
                    opened = sr[0] == L(t)
                record(h, fee)
                # 只有该次实高恰好付完本父组且还可升档，才是实际提前换父。
                # 末付款的虚拟结余也可能恰以 K_d,L_e 收尾，不能按末两槽猜。
                if post and bill0 == target and i < len(r) and q == c[0][0] and t < D:
                    turn = Reg(lo, D, t, q)
                if nominal or bill0 == target:
                    break
            if nominal:
                break
            if bill0 != target and (lim is None or D < lim):
                bill0 = target
                break
        if nominal:
            break
        if bill0 != target:
            bill0 = target
    return Row(grade, tuple(zip(axes, fees)), tuple(marks), opened, nominal, turn)


def receipt(row):
    if row is None or row.open:
        return None
    t = row.marks[-1]
    return t.x, t.P, t.R


def pure_top(t, i, q, row):
    """纯档只在它也是最大前缀时先行开出。较低的纯档参加按价移动。"""
    if not row.open or i + 1 == len(t) or not t[i + 1] or t[i + 1][0][0] != q:
        return None
    H = pc._force(t[i + 1], q, q + 1)
    if H <= row.grade:
        return None
    h = minus(row.grade, H)[0]
    d, tail = split(h)
    if d and not tail and H[0] == h:
        return pc.raise_grade(row.grade, h)


def topmark(row, z, t, i):
    pure = pure_top(t, i, z, row)
    if pure:
        return z, pure, (), False
    m = receipt(row)
    if m:
        x, P, R = m
        return x, pc.raise_grade(P, R[0][1]), R[1:], len(R) > 1


def target(s, x, R, q, y, short=False):
    lead = pc.term(q, y, s)
    tail = tuple((u, pc.mount(h, y)) for u, h in R)
    if short and R and R[-1][1]:
        d, v = split(R[-1][1])
        if not v:
            tail = tail[:-1] + ((R[-1][0], pc.mount(ref(q, d - 1), y)),)
    return lead + tail


def flags(t, base, stack):
    cur = stack
    assert len(cur) == base
    for c in t:
        cur += (read(c, len(cur), cur),)
    return cur


def bare_end(t, base, stack=()):
    """沿末路去掉由仍有结余而必备的后继。"""
    slots = flags(t, base, stack)
    while len(t) >= 2:
        z = base + len(t) - 2
        m = receipt(slots[z])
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


def locals_top(t, stack, back, freeze=None):
    """换栈时沿受影响位置撤开最高档，整件只用早于 freeze 的名字则照搬。"""

    def shift_height(h, z, sub):
        # freeze 是这次保护移动的固定原点。不得把全段本身当作一笔内价。
        if not h or (freeze is not None and earlier(pc.price(h, z), freeze)):
            return h
        return locals_top(h, sub, back, freeze)

    k = len(stack)
    if back:
        data = []
        rows = []
        for c in t:
            q = len(stack)
            row = read(c, q, stack)
            if any(h for _, h in c):
                new = tuple((u, shift_height(h, q, stack + (row,))) for u, h in c)
                if new != c:
                    row = read(new, q, stack)
                c = new
            stack += (row,)
            data.append(receipt(row))
            rows.append(c)
        z = tuple(rows)
        for i in reversed(range(len(z))):
            op = data[i]
            if not op:
                continue
            x, P, R = op
            fee = pc.raise_grade(P, R[0][1])
            if pc._high(z, i + 1, k + i, fee, k) > i + 1:
                continue
            # 移动中的列只在真实回复已可见时撤去这一局部首项。
            if len(R) > 1:
                lowest = target(fee, x, R[1:], k + i, k + i + 1, True)
                if i + 1 == len(z) or z[i + 1] < lowest:
                    continue
            z = process(z, i, k + i, x, fee, R[1:], len(R) > 1, False, True)
        return z
    z = t
    i = 0
    while i < len(z):
        q = k + i
        c = z[i]
        row = read(c, q, stack)
        stack += (row,)
        m = receipt(row)
        if m:
            x, P, R = m
            z = process(
                z, i, q, x, pc.raise_grade(P, R[0][1]), R[1:], len(R) > 1, False, False
            )
        if any(h for _, h in c):
            z = (
                z[:i]
                + (tuple((u, shift_height(h, q, stack)) for u, h in c),)
                + z[i + 1 :]
            )
        i += 1
    return z


def bare_local(t, base, stack, freeze=None):
    # 局部撤帽已经取走本轮的强制项。后面的真子列可能恰好
    # 与它相同，不再沿末路删第二次。
    return locals_top(t, stack, True, freeze)


def close_local(t, base, stack, freeze=None):
    return locals_top(t, stack, False, freeze)


def intro(A, q, x, s, R, w, protected, stack):
    """末裸是否要降号由原价决定。撤掉其它内价的强制项后才实际移位。"""
    lead = target(s, x, R, q, w, not A)
    if not A:
        return (lead,)
    lower = True
    if protected:
        measured = _copy(bare_end(A, q + 1, stack), q, 1)
        lower = pc._last(measured, q, s, q + 2) != measured
        A = bare_local(A, q + 1, stack, q)
    L = _copy(A, q, 1)
    if lower:
        L = pc._last(L, q, s, q + 2)
    if protected:
        lead0 = target(s, x, R, q, q + 1, False)
        L = close_local(L, q + 2, stack + (read(lead0, q + 1, stack),), q)
    return (lead,) + _copy(L, q + 1, w - q - 1)


def close_end(t, base, stack=()):
    """在真实末路由里向外逐一复补最小强制首列。"""
    slots = flags(t, base, stack)
    if not t:
        return ()
    c = t[-1]
    q = base + len(t) - 1
    if c and c[-1][1] and c[-1][1][0] != ((q, ()),):
        x, H = c[-1]
        c = c[:-1] + ((x, close_end(H, q + 1, slots)),)
        t = t[:-1] + (c,)
    slots = slots[:q] + (read(c, q, slots[:q]),)
    m = receipt(slots[q])
    if m:
        x, P, R = m
        while len(R) > 1:
            c = target(pc.raise_grade(P, R[0][1]), x, R[1:], q, q + 1, True)
            t += (c,)
            q += 1
            slots += (read(c, q, slots),)
            m = receipt(slots[q])
            if not m:
                break
            x, P, R = m
    return t


def cutthrough(t, x, s):
    """沿 s 的保护前段。开价内部若先触界，也切到该处。"""

    d, v = split(s[-1])
    if not d or v:
        return pc.through(t, x, s)
    low = ref(x, d - 1)
    extra = pc.raise_grade(s[:-1], low)

    def clip(f, base, types):
        out = []
        for i, c in enumerate(f):
            k = base + i
            if base == x + 1 and c[0][0] == x:
                # 普通直接孩子在这一步应当收入帽内。
                if s in set(pc.weights(c, k)):
                    return tuple(out), True
            n = ()
            full = False
            a = []
            for p, w in c:
                # 只有指向满足累计覆盖的旧正号时才关心幂值。
                relevant = p >= x and types[p - x]
                n = pc.raise_grade(n, pc.price(w, k))
                # 整件价先到达闭区间时，不再进入这笔价的内部。
                if relevant and extra <= n <= s:
                    a.append((p, pc.mount(low, k)))
                    return tuple(out) + (tuple(a),), True
                if w and w[0] != ((k, ()),):
                    v, stop = clip(w, k + 1, types + [False])
                    a.append((p, v))
                    if stop:
                        return tuple(out) + (tuple(a),), True
                else:
                    a.append((p, w))
                if relevant:
                    if n > s:
                        full = True
            out.append(tuple(a))
            types.append(full)
        return tuple(out), False

    return clip(t, x + 1, [True])[0]


def through(t, q, s, stack):
    p = cutthrough(t, q, s)
    return p if p == t else close_end(p, q + 1, stack=stack)


def process(t, i, q, x, s, R, force, protected, back, stack=()):
    """本层第 i 列的实际号为 q。首列向 q 付 s，随后按各自的父恢复 R。"""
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
    moved = _copy(t[j + 1 : k], u, q + 1 - u)
    if protected:
        lead0 = target(s, x, R, q, q + 1, False)
        moved = bare_local(moved, q + 2, stack + (read(lead0, q + 1, stack),), q)
    p, fix = _first(moved, q)
    if protected:
        p = close_local(p, q + 1, stack, q)
    if p <= A and not force:
        return t
    if protected and through(p, q, s, stack) != A:
        raise ValueError(("prefix", q, x, s, A, p, through(p, q, s, stack)))
    end = _end(t, k, u)
    cut = end if intro(p, q, x, s, R, u, protected, stack) == t[j:end] else j
    return t[: i + 1] + p + _copy(t[cut:], q + cut - i, i + 1 + len(p) - cut)


def wrap(t, i, q, cols, force, back):
    """低接时保留整个原列及实父的先后，先写一枚指向本列的裸。"""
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


def low_step(z, i, q, stack, back):
    row = stack[q]
    if row is None:
        return z
    u = z[i][0][0]
    own = stack[u]
    if own is None:
        return z
    l = 0
    while l < len(z[i]) and z[i][l][0] == u:
        l += 1
    h = pc.price(z[i][l - 1][1], q)
    d, v = split(h)
    if row.turn is not None:
        z = wrap(z, i, q, z[i], True, back)
    elif row.nominal and row.nominal.e < row.nominal.D and row.nominal.q == u:
        z = wrap(
            z,
            i,
            q,
            z[i],
            bool(row.marks[-1].gamma or len(row.marks[-1].R) > 1),
            back,
        )
    elif v and h <= ref(u, d):
        for atom in own.marks:
            if h <= atom.gamma and z[i][:l] == pc.term(u, q, pc.raise_grade(atom.P, h)):
                z = wrap(z, i, q, z[i], len(z[i]) > l, back)
                break
        else:
            if (
                own.open
                and l == len(z[i])
                and pc.raise_grade(own.grade, h) == row.grade
            ):
                z = (pc.unwrap if back else pc.wrap)(z, i, q)

    return z


def low(t, stack, back, *, unwind=True):
    """最低档。正向先内再外，降向先撤本层，再逐列还原内部。"""
    if back and unwind:
        return recover(t, stack, None)

    out = []
    k = len(stack)
    for c in t:
        row = read(c, len(stack), stack)
        sub = stack + (row,)
        updated = (
            tuple((p, low(v, sub, back, unwind=False)) for p, v in c)
            if any(h for _, h in c)
            else c
        )
        out.append(updated)
        stack += (row if c == updated else read(updated, len(stack), stack),)
    z = tuple(out)
    for i in range(len(z) - 1, -1, -1):
        z = low_step(z, i, k + i, stack, back)
    return z


def action(z, i, q, key, row, stack, back):
    h = key[-1]
    if row is None or not earlier(h, q):
        return z
    for p in row.marks:
        if h < p.gamma and key == pc.raise_grade(p.P, h):
            z = process(z, i, q, p.x, key, p.R, False, True, back, stack[: q + 1])
            break
    else:
        if (
            row.open
            and key == pc.raise_grade(row.grade, h)
            and key != pure_top(z, i, q, row)
        ):
            z = process(z, i, q, q, key, (), False, True, back, stack[: q + 1])
    return z


def wave(t, stack, key, back, read=read, bases=None):
    out = []
    k = len(stack)
    for c in t:
        row = read(c, len(stack), stack)
        stack += (row,)
        out.append(
            tuple(
                (
                    p,
                    wave(
                        v,
                        stack,
                        key,
                        back,
                        read,
                        None if bases is None else bases + (len(stack),),
                    ),
                )
                for p, v in c
            )
            if any(h for _, h in c)
            else c
        )
    z = tuple(out)
    if bases is not None:
        key = coords.local(key, bases)
        if key is None:
            return z
    h = key[-1]
    for i in range(len(z) - 1, -1, -1):
        q = k + i
        row = stack[q]
        if row is None or not earlier(h, q):
            continue
        if out[i] != t[i]:
            row = read(out[i], q, stack[:q])
        z = action(z, i, q, key, row, stack, back)
    return z


def recover(t, stack, H, read=read, bases=(0,)):
    """H 为本轮的分层键，None 表示最后的低接。

    z 保持同层的附高未撤，out 保存已还原的列。升向保护档用
    原账本，低接用内价处理后的账本。因此两者留给下列的记账不同。
    """
    if not t:
        return ()
    local = None if H is None else coords.local(H, bases)
    z = t
    out = []
    i = 0
    while i < len(z):
        q = len(stack)
        c = z[i]
        row = read(c, q, stack)
        if any(h for _, h in c):
            sub = stack + (row,)
            v = tuple((p, recover(h, sub, H, read, bases + (q + 1,))) for p, h in c)
        else:
            v = c
        out.append(v)
        saved = row if H is None or c == v else read(v, q, stack)
        stack += (saved,)
        if H is None:
            z = low_step(z, i, q, stack, True)
        elif local is not None:
            z = action(z, i, q, local, row, stack, True)
        i += 1
    return tuple(out)


def one_round(t, H, back, read=read, *, layered=True, unwind=True, branches=False):
    """只办一个键。逆序撤销时先在空根，再进入每张水平森林。"""
    if branches == "tiers":
        from . import graded_tiers

        return graded_tiers.once(t, H, back, read)
    if branches:
        from . import graded_named

        return graded_named.once(t, H, back, read)
    actual = coords.local(H, ()) if layered else H

    def outer_step(v):
        if actual is not None:
            return action(v, 0, 0, actual, ROOT, (ROOT,), back)
        return v

    if back and layered and unwind:
        v = outer_step(t)
        return ((),) + recover(v[1:], (ROOT,), H, read)
    v = ((),) + wave(t[1:], (ROOT,), H, back, read, (0,) if layered else None)
    return outer_step(v)


def candidates(t, *, layered=False, branches=False):
    """可见费用以及有早名的开价所需的上一级纯界。"""
    if branches == "tiers":
        from . import graded_tiers

        yield from graded_tiers.keys(t[1:])
        return
    if branches:
        from . import graded_named

        yield from graded_named.keys(t[1:])
        return
    for key in (coords.available if layered else pc.available)(t[1:]):
        yield key
        d, h = split(key[-1])
        if h and len(h[0]) >= 2:
            yield pc.raise_grade(key[:-1], L(d + 1))


def orders(t, back, *, layered=True, trace=None, unwind=True, branches=False):
    """开口会向右移动早号。每次实际改动以后重新收取所有候选界。"""
    cache = {}

    def local(c, z, stack):
        # read 只接触本列各父的实记录。保留所引用的旧对象，
        # 使同一次换算中这些 id 不会被复用。不同栈仍分别开列。
        if not pc.active(c, stack):
            return None
        parents = tuple(stack[p] for p, _ in c)
        key = (c, z, tuple(map(id, parents)))
        item = cache.get(key)
        if item is None:
            item = cache[key] = (parents, read(c, z, stack))
        return item[1]

    last = None
    while True:
        keys = sorted(
            set(candidates(t, layered=layered, branches=branches)),
            key=pc.key,
            reverse=not back,
        )
        for H in keys:
            key = pc.key(H)
            if last is None or (key > last if back else key < last):
                v = one_round(
                    t, H, back, local, layered=layered, unwind=unwind, branches=branches
                )
                last = key
                if v != t:
                    if trace is not None:
                        trace(t, H, v)
                    t = v
                    break
        else:
            return t


def top(t, stack, back):
    """升帽先做本列，再进入内价和后文。降帽顺序相反。"""
    k = len(stack)
    if back:
        rows = []
        data = []
        for c in t:
            q = len(stack)
            row = read(c, q, stack)
            sub = stack + (row,)
            d = (
                tuple((j, top(v, sub, True)) for j, v in c)
                if any(h for _, h in c)
                else c
            )
            row = row if c == d else read(d, q, stack)
            stack += (row,)
            data.append(row)
            rows.append(d)
        z = tuple(rows)
        for i in reversed(range(len(z))):
            if not data[i]:
                continue
            op = topmark(data[i], k + i, z, i)
            if not op:
                continue
            x, H, E, force = op
            z = process(z, i, k + i, x, H, E, force, False, True)
        return z
    z = t
    i = 0
    while i < len(z):
        q = k + i
        c = z[i]
        row = read(c, q, stack)
        stack += (row,)
        m = topmark(row, q, z, i) if row else None
        if m:
            x, H, E, force = m
            z = process(z, i, q, x, H, E, force, False, False)
        if any(h for p, h in c):
            z = z[:i] + (tuple((p, top(h, stack, False)) for p, h in c),) + z[i + 1 :]
        i += 1
    return z


def outer(t, back):
    s = pure_top(t, 0, 0, ROOT)
    return process(t, 0, 0, 0, s, (), False, False, back) if s else t


def inflate(t, *, branches=True):
    t = outer(t, False)
    t = ((),) + top(t[1:], (ROOT,), False)
    t = orders(t, False, branches=branches)
    return ((),) + low(t[1:], (ROOT,), False)


def deflate(t, *, branches=True):
    t = ((),) + low(t[1:], (ROOT,), True)
    t = orders(t, True, branches=branches)
    return outer(((),) + top(t[1:], (ROOT,), True), True)

"""允许 μ 的用户再使用 η 行。原生标准项覆盖至 Y=(1,3,8)。

参见 eta138.md。get(False).value(y) 及 get(True).value(b) 处理原生项。
translate(d, bt, change) 单独换一枚双裸字母，并可同时替换普通 ε 叶。
"""

from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from full import template_self as s, double_code as dc
from full import template_weak as tw, template_y_weak as yy
from full import weak_y as wy, template_y_weak_epsilon as ep, template_charge as ch
from low.native_bt import _copy
from . import open_front as op, self_front as sf
from .elevated import bare, L, B, reindex
from .pulse_caps import K
from .eta138_caps import inflate, deflate


P = wy.extend((), 2, 0)
Y1 = (4, 9, 22)
B1 = (op.EB[0], ((1, (bare(2, 1),)), (1, (bare(2),))))


def border(bt):
    return B1 if bt else Y1


def sat(n):
    return 2 * n + 1


def dual(n):
    return 2 * n + 2


@dataclass(frozen=True)
class Packet:
    kids: tuple = ()
    v: tuple = ()


@dataclass(frozen=True)
class Tip:
    k: int
    core: tuple


@dataclass(frozen=True)
class Tree:
    tip: Tip
    low: Packet = Packet()


EMPTY = Packet()


def _stop(y, i, m):
    while i < len(y) and y[i] > m:
        i += 1
    return i


class ReadTable(tuple):
    pass


def _bill(powers):
    data = ch.number(tuple(ep.cnf(v, "y") for v in powers))
    a = ep.restore_cnf(data, "y")
    return a if any(t > 1 for t in a) else (1,) + a


def _contract(price):
    if not price:
        raise ValueError("必须正价")
    tail = price if any(t > 1 for t in price) else price[1:]
    return tuple(ep.restore_cnf(c, "y") for c in ch.parts(ep.cnf(tail, "y")))


def bill(seq):
    """从副列序列构造公用价，按 tower_shape.md 式 (6)–(7)。"""
    heavy = []
    i = 0
    while i < len(seq) and seq[i].kids:
        z = seq[i].kids[0]
        w = seq[i] if z.low != EMPTY else Packet(seq[i].kids[1:], seq[i].v)
        heavy.append(Tree(z.tip, w))
        i += 1
    light = [w.v for w in seq[i:]]
    tail = (
        ep.restore_cnf(ch.number(tuple(ep.cnf(v, "y") for v in light)), "y")
        if heavy
        else _bill(light)
    )
    return Packet(tuple(heavy), tail)


def contract(grade):
    """从非空公用价恢复各副列的完整低片。"""
    if grade == EMPTY:
        raise ValueError("费用为零")
    for z in grade.kids:
        w = z.low
        if w.kids and w.kids[0].tip == z.tip and w.kids[0].low != EMPTY:
            yield w
        else:
            yield Packet((Tree(z.tip),) + w.kids, w.v)
    if not grade.kids:
        for v in _contract(grade.v):
            yield Packet((), v)
    else:
        for v in ch.parts(ep.cnf(grade.v, "y")):
            yield Packet((), ep.restore_cnf(v, "y"))


def rows(a):
    """单对和二元复合行，按地址排序后在真实旧列中取最晚供应者。"""
    out = []
    for i, c in enumerate(a):
        if i < 3 or c[2] < P:
            out.append(())
            continue
        events = []
        for r, h in enumerate(c):
            if not h or wy.root(h) != r:
                continue
            if len(h) == 2:
                if wy.degree(h) > 1:
                    raise ValueError("单对次数越界")
                events.extend(wy.extend((), r, d) for d in range(1 + wy.degree(h)))
            elif len(h) == 3 and h[0][2] == 1 and h[1][2] == 0:
                events.append(h)
            else:
                raise ValueError("复合行越界")
        slots = []
        for h in sorted(events):
            r = wy.root(h)
            j = next(t for t in range(i - 1, r - 1, -1) if c[t] >= h and (t == r or a[t][r] >= h))
            slots.append((h, j))
        out.append(tuple(slots))
    return tuple(out)


def opened(seq, n):
    return bool(seq and seq[0].kids and seq[0].kids[0].tip.k >= 2 * (n - 1))


UNIT = (EMPTY,)


def charge(seq, n):
    if opened(seq, n):
        return tuple(seq)
    return (bill(seq),)


def parts(grades, n):
    if opened(grades, n):
        return grades
    if len(grades) != 1:
        raise ValueError(("低价含有多笔", grades))
    return tuple(contract(grades[0]))


def fee_add(a, b):
    j = len(a)
    while j and packets(False, a[j - 1], b[0]) < 0:
        j -= 1
    return a[:j] + b


def fee_less(a, b):
    return _lex(a, b, lambda x, y: packets(False, x, y)) < 0


def fee_minus(a, b):
    k = 0
    while k < min(len(a), len(b)) and a[k] == b[k]:
        k += 1
    return b[k:]


def prepare(y):
    """先按原始位置识别主列、副列、顶价及借价，不预先计算价值。"""
    a = ReadTable(wy.encode(y, check=False))
    r = rows(a)
    a.levels = {}
    a.omit = set()
    a.stop = {}
    a.cost = {}
    a.raw = {}
    # 需要 K_x 后再加整段裸槽的主列。其余主列沿用 pulse 的单价规则。
    a.plus = set()
    owner = {}
    for i in range(3, len(a)):
        if a[i][2] < P:
            continue
        c = r[i]
        h, v = c[-1]
        if not wy.degree(h):
            continue
        if c[0][1] != v:
            continue
        if wy.degree(h) != 1 or not all(t == v for _, t in c):
            raise ValueError(("异常主列", i, c))
        j = i + 1
        parts = []
        while j < len(y):
            old = r[j]
            if not (old and a[j][i] == L and old[0][1] == i and old[-1] == (h, v)):
                break
            k = _stop(y, j + 1, y[j])
            parts.append((j, k))
            j = k
        a.stop[i] = j
        a.raw[i] = tuple(parts)
        if i + 1 < len(y) and a[i + 1][i] >= B:
            a.plus.add(i)
            a.stop[i] = i + 1
        elif parts:
            f, e = parts[0]
            if e > f + 1 and a[f + 1][v] >= B:
                atom = e == f + 2 and a[f + 1][2] == B and a[f + 1][v] == B
                if not atom:
                    a.plus.add(i)
                    a.stop[i] = i + 1
                elif len(parts) > 1:
                    a.plus.add(i)
                    a.stop[i] = e + (parts[1][1] == e + 1)
        owner[i] = v
    a.owner = owner
    # 按未隐藏的真实行求同源满连长度。随后即使活跃分列也按这个数定价。
    a.length = [1] * len(a)
    for i in range(len(a) - 2, 2, -1):
        if a[i][2] < P:
            continue
        h = wy.peak(a[i])
        if wy.degree(h) == 1 and a[i + 1][wy.root(h)] == h and a[i + 1][i] == wy.extend(h, i, 0):
            a.length[i] = 1 + a.length[i + 1]
    active = {}
    for i in range(3, len(a)):
        if a[i][2] < P:
            continue
        if i in a.stop:
            active[owner[i]] = i
        c = r[i]
        primary = i in a.stop
        if primary:
            c = c[:-1]
        slots = []
        for j, (h, v) in enumerate(c):
            q = wy.root(h)
            fee = None
            z = active.get(q)
            if not wy.degree(h) and z is not None and (i == z or a[i][z]):
                if i == z or j + 1 < len(c) or primary or i + 1 < len(a) and a[i + 1][z]:
                    fee = z
                elif i + 1 < len(a) and owner.get(i + 1) == q:
                    fee = i + 1
                    u = a.stop[i + 1]
                    if (u == len(y) or not a[u][i + 1]) and i + 1 not in a.plus:
                        a.omit.add(i + 1)
            slots.append((v, fee))
        if not primary and wy.degree(c[-1][0]):
            slots.extend([slots[-1]] * (a.length[i] - 1))
        a.levels[i] = tuple(slots)
    return a


def ypacket(y, a, i, end, m, S):
    out = []
    while i < end:
        if i in a.omit:
            i = a.stop[i]
            continue
        if y[i] == m + 1:
            v = sf.gy.unweak((m,) + y[i:end])[1]
            return Packet(tuple(out), v)
        j = _stop(y, i + 1, y[i])
        out.append(ychild(y, a, i, j, S))
        i = j
    return Packet(tuple(out))


def ychild(y, a, i, end, S):
    c = a[i]
    # S 以位置 p=2 起首，随后是各活跃的饱和位置。
    j = max(k for k, x in enumerate(S) if c[x] >= B)
    t = S[: j + 1]
    if c[2] >= P:
        levels = []
        for q, flag in a.levels[i][2:]:
            r = t.index(q)
            mark = UNIT
            if flag:
                root = a.owner[flag]
                cut = t[: t.index(root) + 1]
                if flag not in a.cost:
                    if flag in a.plus:
                        a.cost[flag] = (highest(len(cut)), EMPTY)
                    else:
                        z = [ypacket(y, a, d + 1, b, y[d], cut) for d, b in a.raw[flag]]
                        a.cost[flag] = charge(z, len(cut))
                mark = a.cost[flag][:1]
                if flag == i and len(a.cost[flag]) > 1:
                    mark += (EMPTY,) * a.length[i]
                while levels and levels[-1][0] == r and packets(False, levels[-1][1], mark[0]) < 0:
                    levels.pop()
            levels.extend((r, m) for m in mark)
        r = tuple(levels)
        own = sat(j)
        w = ypacket(y, a, a.stop.get(i, i + 1), end, y[i], t + (i,))
        split = next((k for k, x in enumerate(w.kids) if x.tip.k <= own), len(w.kids))
        return Tree(Tip(own, (r, w.kids[:split])), Packet(w.kids[split:], w.v))
    if c[2] != B:
        raise ValueError(("低孩子首列异常", y, i, c))
    return ydual(y, a, i, end, t)


def ydual(y, a, i, end, t):
    k = 2 * (len(t) - 1)
    q = t[-1]
    j = i + 1
    raw = [(), (L,), (L, B)]
    # 新字母的前缀是 1,2,4。0 与次行名字保留。
    old = {0: 0, 1: 1, i: 2}
    real = [i]
    marks = []
    while j < end:
        z = a[j]
        u = next(r for r in reversed(real) if z[r])
        if u == i and z[i] == L:
            break
        if z[q] == B:
            f = (L, B) + tuple(reindex(z[v], old) for v in real)
            old[j] = len(raw)
            raw.append(f)
            real.append(j)
            j += 1
        else:
            if z[q] != L:
                raise ValueError(("保留区有其它强度", y, j))
            e = min(end, _stop(y, j, y[u]))
            if e <= j:
                raise ArithmeticError("低片为空")
            w = ypacket(y, a, j, e, y[u], t[:-1])
            marks.append((len(raw), old[u], w))
            j = e
    d = wy.decode(tuple(raw))
    g = list(d)
    for b, v, w in reversed(marks):
        g.insert(b, yy.Weak(d[v], w))
    w = ypacket(y, a, j, end, y[i], t)
    return Tree(Tip(k, tuple(g)), w)


def highest(n):
    return Packet((Tree(Tip(2 * (n - 1), (1, 2, 4))),))


def yread(h):
    y = (1, 2) + h
    a = prepare(y)
    p = ypacket(y, a, 3, len(y), 4, (2,))
    if p.v or any(t.tip.k != 1 for t in p.kids):
        raise ValueError("须为空根饱和列")
    return p.kids


def stop_b(t, i, m):
    while i < len(t) and t[i][0][0] >= m:
        i += 1
    return i


def bpacket(t, base, i, end, u, S):
    a = []
    while i < end:
        c = t[i]
        if c == bare(u):
            v = tuple(() if z == c else _copy((z,), 0, -base - i)[0] for z in t[i:end])
            return Packet(tuple(a), v)
        j = min(end, stop_b(t, i + 1, base + i))
        a.append(bchild(t, base, i, j, S))
        i = j
    return Packet(tuple(a))


def bchild(t, base, i, end, S):
    c = t[i]
    if not c:
        raise ValueError(("新首列应为双裸或较高列", base, i, c, S))
    highpos = next((j for j, (_, w) in enumerate(c) if w), len(c))
    if highpos < 2:
        c = c[:highpos] + bare(*((c[highpos][0],) * (2 - highpos))) + c[highpos:]
    j = S.index(c[1][0])
    path = S[: j + 1]
    if len(c) >= 3:
        r = tuple(
            (
                path.index(u),
                bpacket(w, base + i + 1, 0, len(w), base + i, path[: path.index(u) + 1]),
            )
            for u, w in c[2:]
        )
        own = sat(j)
        w = bpacket(t, base, i + 1, end, base + i, path + (base + i,))
        split = next((k for k, x in enumerate(w.kids) if x.tip.k <= own), len(w.kids))
        return Tree(Tip(own, (r, w.kids[:split])), Packet(w.kids[split:], w.v))
    return bdual(t, base, i, end, path)


def bdual(t, base, i, end, path):
    r = base + i
    q = path[-1]
    j = i + 1
    while j < end:
        c = t[j]
        if c[0] == (r, ()) and (len(c) == 1 or (c[1][0] < q or c[1][0] == q and not c[1][1])):
            break
        j += 1

    def internal(f, b, idx):
        out = []
        a = 0
        n = len(idx)
        while a < len(f):
            c = f[a]
            u = c[0][0]
            if c == bare(u) or (len(c) > 1 and c[1][0] < q):
                e = stop_b(f, a + 1, u)
                w = bpacket(f, b, a, e, u, path[:-1])
                out.append(tw.Weak(idx[u], w))
                a = e
            else:
                ids = idx | {b + a: n}
                out.append(tuple((idx[p], internal(h, b + a + 1, ids)) for p, h in c))
                idx = ids
                n += 1
                a += 1
        return tuple(out)

    core = ((), sf.tg.HEAD) + internal(t[i + 1 : j], r + 1, {q: 0, r: 1})
    return Tree(Tip(2 * (len(path) - 1), core), bpacket(t, base, j, end, r, path))


def bread(h):
    t = ((),) + _copy(h[1:], 1, -1)
    p = bpacket(t, 0, 1, len(t), 0, (0,))
    if p.v or any(z.tip.k != 1 for z in p.kids):
        raise ValueError("须为外层饱和列")
    return p.kids


def unpack(bt, h):
    return (bread if bt else yread)(h)


def _yprefix(a, u):
    return tuple(L if t else () for t in a[u]) + (L,) + ((),) * (len(a) - u - 1)


def put_ykids(a, u, S, w):
    for t in w.kids:
        put_y(a, u, S, t)
    if w.v:
        first = len(a)
        left = _yprefix(a, u)
        for c in wy.encode(sf.gy.thin_power(w.v), check=False)[1:]:
            a.append(left + tuple(wy.moved(h, 1, first - 1) for h in c[1:]))


def put_y(a, u, S, g):
    z = len(a)
    n = g.tip.k // 2
    path = S[: n + 1]
    if len(path) != n + 1:
        raise ValueError("次行祖先不足")
    c = list(_yprefix(a, u))
    c[1] = B
    for r in path:
        c[r] = B
    if g.tip.k % 2:
        r, high = g.tip.core
        axes = [L, B]
        fees = [UNIT, UNIT]
        bill0 = (EMPTY, EMPTY)
        i = 0
        while i < len(r):
            start = i
            index = r[i][0]
            q = path[index]
            source = a.axes[q]
            spots = a.fees[q]
            while i < len(r) and r[i][0] == index:
                i += 1
            charges = tuple(v for _, v in r[start:i])
            target = fee_add(bill0, charges)
            while bill0 != target:
                depth = len(axes)
                # 同一 μ_x 的晚用户可在 λ_x 以后多付一裸给 x。
                is_shared = (
                    q != u
                    and len(target) >= 2
                    and target[0] == highest(index + 1)
                    and all(p == EMPTY for p in target[1:])
                )
                if depth > len(source) and not is_shared:
                    raise ValueError(("父行跳跃", depth, source, q, z, r))
                h = (
                    source[depth]
                    if depth < len(source)
                    else wy.extend((), q, int(depth > len(source)))
                )
                if q in a.mu and depth == len(source):
                    h = wy.extend(wy.extend((), a.mu[q], 1), q, 0)
                if is_shared and depth > len(source):
                    mark = fee_minus(bill0, target)
                elif is_shared and depth == len(source):
                    mark = (highest(index + 1),)
                elif depth < len(source) and not fee_less(target, fee_add(bill0, spots[depth])):
                    mark = spots[depth]
                else:
                    mark = fee_minus(bill0, target)
                if not mark:
                    raise ValueError(("逆差为空", bill0, target))
                bill0 = fee_add(bill0, mark)
                c[q] = h
                axes.append(h)
                fees.append(mark)
                for j, v in enumerate(a[q]):
                    if v >= h:
                        c[j] = wy.extend((), j, 0) if len(h) == 3 and j == h[0][1] else h
        a.axes[z] = tuple(axes)
        a.fees[z] = tuple(fees)
        primary = False
        if fees[-1] != UNIT and wy.degree(axes[-1]) == 0:
            root = wy.root(axes[-1])
            if root == u:
                c[u] = wy.extend((), u, 1)
                primary = True
                a.fees[z] = tuple(fees[:-1]) + (fees[-1][:1],)
            else:
                a.signal[z] = (root, fees[-1], path[: path.index(root) + 1])
        if primary and len(fees[-1]) > 1:
            a.mu[z] = u
        if not primary and wy.degree(axes[-1]) == 1:
            a.mu[z] = wy.root(axes[-1])
            a.axes[z] = tuple(axes[:-1])
            a.fees[z] = tuple(fees[:-1])
        a.append(tuple(c))
        if primary:
            if len(fees[-1]) > 1:
                # 没有高孩子才可能在首个可见用户以前压过私人副列。
                hidden = []
                if not high:
                    first = g.low.kids[0] if g.low.kids else None
                    more = first.low if first and first.tip == g.tip else EMPTY
                    key = highest(len(path))
                    if packets(False, more, key) <= 0:
                        hidden.append(key)
                        if more == EMPTY:
                            hidden.append(EMPTY)
                for w in hidden:
                    m = len(a)
                    a.append(a[z] + (L,) + ((),) * (m - z - 1))
                    put_ykids(a, m, path, w)
                a.primary[z] = (u, fees[-1], len(a))
            else:
                private(a, z, u, fees[-1], path)
        for m in high:
            put_y(a, z, path + (z,), m)
    else:
        a.append(tuple(c))
        short = g.tip.core
        letters = tuple(t for t in short if type(t) is int)
        cols = wy.encode(letters, check=False)
        names = {0: 0, 1: 1, 2: z}
        actors = {4: z}
        k = 3
        for d in short[3:]:
            if isinstance(d, yy.Weak):
                put_ykids(a, actors[d.owner], path[:-1], d.name)
            else:
                col = list(a[z]) + [()] * (len(a) - z)
                for j, t in enumerate(cols[k][2:], 2):
                    col[names[j]] = reindex(t, names)
                actors[d] = len(a)
                names[k] = len(a)
                a.append(tuple(col))
                k += 1
    put_ykids(a, z, path, g.low)


class WriteTable(list):
    pass


def private(a, z, q, price, early):
    for w in parts(price, len(early)):
        m = len(a)
        a.append(a[z] + (L,) + ((),) * (m - z - 1))
        put_ykids(a, m, early, w)
    a.primary[z] = (q, price, len(a))


def render(a, start=0, nextitem=None):
    """合并终末信号，私人段末尾要保留原来的下一项作判断。"""
    y = wy.decode(tuple(a))
    prof = wy.packed(y + (1,), False)[1]
    out = []
    for j in range(start, len(y)):
        out.append(y[j])
        if j not in a.signal:
            continue
        q, c, early = a.signal[j]
        marker = y[q] + prof[q].mass(wy.extend((), q, 1))
        future = nextitem
        if j + 1 < len(y):
            if j + 1 in a.primary:
                r, d, k = a.primary[j + 1]
                future = (y[j + 1], r, d[:1], len(d) > 1 or k < len(y) and bool(a[k][j + 1]))
            else:
                future = (y[j + 1], None, None, False)
        if future:
            val, r, d, full = future
            if val > marker or val == marker and q == r and d == c and full:
                continue
        b = WriteTable(a[: j + 1])
        b.primary = {}
        b.signal = {}
        b.axes = dict(a.axes)
        b.fees = dict(a.fees)
        # 未来位置号即将用到私人尾，不能沿用外层同号的 μ 记录。
        b.mu = {q: v for q, v in a.mu.items() if q <= j}
        b.append(a[q] + (wy.extend((), q, 1),) + ((),) * (j - q))
        private(b, j + 1, q, c, early)
        out.extend(render(b, j + 1, future))
    return tuple(out)


def ywrite(gs):
    a = WriteTable(wy.encode((1, 2, 4), check=False))
    a.axes = {2: (L, B)}
    a.fees = {2: (UNIT, UNIT)}
    a.mu = {}
    a.primary = {}
    a.signal = {}
    for g in gs:
        put_y(a, 2, (2,), g)
    return render(a, 2)


def put_bkids(out, base, u, S, w):
    for g in w.kids:
        put_b(out, base, u, S, g)
    if w.v:
        k = base + len(out)
        out.extend(bare(u) if not c else _copy((c,), 0, k)[0] for c in w.v)


def put_b(out, base, u, S, g):
    z = base + len(out)
    n = g.tip.k // 2
    t = S[: n + 1]
    if len(t) != n + 1:
        raise ValueError("次行祖先不足")
    if g.tip.k % 2:
        r, high = g.tip.core
        c = bare(u, t[-1])
        for j, mark in r:
            p = t[j]
            if mark != EMPTY:
                h = []
                put_bkids(h, z + 1, z, t[: j + 1], mark)
                h = tuple(h)
                while c and c[-1][0] == p and c[-1][1] < h:
                    c = c[:-1]
                c += ((p, h),)
            else:
                c += bare(p)
        out.append(c)
        for m in high:
            put_b(out, base, z, t + (z,), m)
    else:
        out.append(bare(u, t[-1]))

        def inner(f, org, stack):
            a = []
            for c in f:
                if isinstance(c, tw.Weak):
                    put_bkids(a, org, stack[c.parent], t[:-1], c.name)
                else:
                    stack += (org + len(a),)
                    a.append(tuple((stack[p], inner(h, org + len(a) + 1, stack)) for p, h in c))
            return tuple(a)

        out.extend(inner(g.tip.core[2:], z + 1, (t[-1], z)))
    put_bkids(out, base, z, t, g.low)


def bwrite(gs):
    r = [()]
    for g in gs:
        put_b(r, 0, 0, (0,), g)
    return (sf.tg.HEAD,) + _copy(tuple(r[1:]), 0, 1)


def build(bt, gs):
    return (bwrite if bt else ywrite)(gs)


def _cmp(a, b):
    return (a > b) - (a < b)


def _lex(a, b, compare):
    for x, y in zip(a, b):
        if x is y:
            continue
        d = compare(x, y)
        if d:
            return d
    return _cmp(len(a), len(b))


def packets(bt, p, q):
    if p is q:
        return 0
    return _lex(p.kids, q.kids, lambda x, y: trees(bt, x, y)) or _cmp(p.v, q.v)


def trees(bt, x, y):
    return tips(bt, x.tip, y.tip) or packets(bt, x.low, y.low)


def ops(bt):
    return tw if bt else yy


def _ordered(values, fun):
    from functools import cmp_to_key

    return tuple(sorted(set(values), key=cmp_to_key(fun)))


@lru_cache(maxsize=16384)
def tips(bt, x, y):
    if x == y:
        return 0
    if x.k != y.k:
        return _cmp(x.k, y.k)
    if x.k % 2:
        a, p = x.core
        b, q = y.core
        return _lex(a, b, lambda c, d: _cmp(c[0], d[0]) or packets(bt, c[1], d[1])) or _lex(
            p, q, lambda r, t: trees(bt, r, t)
        )
    op1 = ops(bt)
    zones = _ordered(
        tuple(op1.names(x.core)) + tuple(op1.names(y.core)), lambda p, q: packets(bt, p, q)
    )
    tags = {w: (((),) if bt else (1,)) * (j + 1) for j, w in enumerate(zones)}

    def build(h):
        return op1.build(op1.relabel(h, tags))

    return _cmp(build(x.core), build(y.core))


def heads(w):
    for g in w.kids:
        yield g.tip
        yield from heads(g.low)


def pack(bt, tip, m):
    op1 = ops(bt)
    atoms = _ordered(
        (k for w in op1.names(tip.core) for k in heads(w)), lambda x, y: tips(bt, x, y)
    )
    labels = {u: m + i for i, u in enumerate(atoms)}
    side = s.side(bt)

    def val(v):
        u = ep.cnf(v, side)
        return ep.rename_cnf(u, {x: s.index(bt, x) for x in set(ep.leaves(u))})

    def child(t):
        return ch.step(labels[t.tip], tuple(map(child, t.low.kids)), val(t.low.v))

    def weight(w):
        z = ch.number(tuple(map(child, w.kids)) + ch.parts(val(w.v)))
        return ep.restore_cnf(z, side, {i: s.epsilon(bt, i) for i in set(ep.leaves(z))})

    tab = {w: weight(w) for w in set(op1.names(tip.core))}
    t = op1.build(op1.relabel(tip.core, tab))
    return t[(1 if bt else 2) :], atoms


def unroll(bt, d, k, atoms, m):
    side = s.side(bt)
    op1 = ops(bt)
    h = s.raw(bt, d)

    def highest(z):
        return max(ep.leaves(z), default=-1)

    def packet(x):
        z = ch.parts(x)
        i = 0
        out = []
        while i < len(z) and highest(z[i]) >= m:
            v = highest(z[i])
            a = ch.parts(z[i])
            if a[0] == ep.Atom(v):
                a = a[1:]
            out.append(Tree(atoms[v - m], packet(ch.number(a))))
            i += 1
        b = ch.number(z[i:])
        return Packet(
            tuple(out), ep.restore_cnf(b, side, {j: s.epsilon(bt, j) for j in set(ep.leaves(b))})
        )

    def read(w):
        y = ep.cnf(w, side)
        return packet(ep.rename_cnf(y, {x: s.index(bt, x) for x in set(ep.leaves(y))}))

    return Tip(k, op1.relabel(h, {v: read(v) for v in set(op1.names(h))}))


class Front(s.Translator):
    def __init__(self, bt, *, check=True):
        super().__init__(bt, self.resolve, check=check)

    def tree(self, g, m):
        new = Packet(
            tuple(self.tree(q, m) for q in g.low.kids), s.map_cnf(g.low.v, self.bt, self.move_small)
        )
        return Tree(self.tip(g.tip, m), new)

    @lru_cache(maxsize=32768)
    def tip(self, t, m):
        bt = self.bt
        if t.k % 2:
            r, hi = t.core

            def packet(w):
                return Packet(
                    tuple(self.tree(z, m) for z in w.kids), s.map_cnf(w.v, self.bt, self.move_small)
                )

            return Tip(
                t.k,
                (
                    tuple((q, packet(v)) for q, v in r),
                    tuple(self.tree(q, m) for q in hi),
                ),
            )
        d, a = pack(bt, t, m)
        if self.check:
            dc.least(bt, d)
            if dc.tree(bt, d).head != d:
                raise ValueError("压缩后不是实头")
            if unroll(bt, d, t.k, a, m) != t:
                raise ValueError("压缩前后不一致")
        b = tuple(self.tip(q, m) for q in a)
        z = self.head(d)
        r = unroll(not bt, z, t.k, b, m)
        if self.check and pack(not bt, r, m) != (z, b):
            raise ValueError("压缩复算不一致")
        return r

    def resolve(self, bt, h):
        if h == border(bt):
            return border(not bt)
        if h < op.border(bt):
            return op.translate(h, bt)
        if h > border(bt):
            raise s.Missing(bt, h)
        m = max((s.index(bt, v) + 1 for v in s.leaves(bt, h)), default=0)
        pure = h
        if bt:
            a = ((),) + _copy(h[1:], 1, -1)
            expected = inflate(a)
            if self.check and deflate(expected) != a:
                raise ValueError(("升降帽失败", a, expected))
            pure = (sf.tg.HEAD,) + _copy(expected[1:], 0, 1)
        g = unpack(bt, pure)
        if self.check and build(bt, g) != pure:
            raise ValueError(("次行表未能还原", h, g))
        z = tuple(self.tree(t, m) for t in g)
        r = build(not bt, z)
        if self.check and unpack(not bt, r) != z:
            raise ValueError(("输出次行表未能还原", r, z))
        if not bt:
            a = ((),) + _copy(r[1:], 1, -1)
            expected = deflate(a)
            if self.check and inflate(expected) != a:
                raise ValueError(("降升帽失败", a, expected))
            r = (sf.tg.HEAD,) + _copy(expected[1:], 0, 1)
        return r

    @lru_cache(maxsize=32768)
    def head(self, h):
        if h <= op.border(self.bt):
            return op.translate(h, self.bt, check=self.check)
        if h > border(self.bt):
            raise s.Missing(self.bt, h)
        return super().head(h)


@lru_cache(maxsize=4)
def get(bt, check=True):
    return Front(bt, check=check)


def translate(z, bt=False, change=None, *, check=True):
    if z > border(bt):
        raise ValueError("超过指定字母段")
    if check:
        dc.least(bt, z)
    if z <= op.border(bt):
        return op.translate(z, bt, change, check=check)
    f = get(bt, check)
    if change is None:
        change = f.move_small
    out = s.map_word((z,), bt, lambda h: f.alphabet(h, change), change)[0]
    if check:
        dc.least(not bt, out)
    return out

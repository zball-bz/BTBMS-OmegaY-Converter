"""弱 ω-Y 和 BTBMS 在 ω-Y 极限以下的通用算法，见 ../PROOF.md。

支持任意有限次的真地址和带多父的有序结余。predict 及 invert 默认核对两端
标准性和字面回读。全域等秩的纸面证明稿待独立复核，分档计算见 graded_letters.md。
"""

from functools import lru_cache
from full import weak_y as wy, double_code as dc, template_self as s
from full.embedding import bt_standard
from low.native_bt import parse_bt
from low.native_bt import _copy
from . import alias138 as old
from .alias138 import (
    bare,
    tw,
    P,
    L,
    B,
    EMPTY,
    UNIT,
    Tree,
    Tip,
    Packet,
    _stop,
    sf,
    _yprefix,
    packets,
    parts,
    fee_add,
    fee_less,
    fee_minus,
    sat,
    yy,
    reindex,
)
from .graded_letters_caps import low_event, high_event
from .graded_static import inflate, deflate

B_TOP = parse_bt("(0)(1^(2,2)(3))")
BT = dc.encode(True, B_TOP, check=False)[0]

# 一个双宿主只作大小顺序及计数，标记本身不参与任何实数运算。
DELTA = Packet((Tree(Tip(float("inf"), ((), ()))),))


@lru_cache(maxsize=2048)
def up(d, p=EMPTY):
    """在同一个高度中并排 d 列双宿主。"""
    return Packet(DELTA.kids * d + p.kids, p.v)


def split(p):
    d = 0
    while d < len(p.kids) and p.kids[d] == DELTA.kids[0]:
        d += 1
    return d, Packet(p.kids[d:], p.v)


def prepare(y):
    """直接在真实祖先表识别每个自由行的发出者、活动段和有效末次。"""
    a = old.ReadTable(wy.encode(y, check=False))
    a.rr = wy.rows(y, check=False)
    a.levels = {}
    a.owner = {}
    a.plus = set()
    a.end = {}
    a.stop = {}
    a.raw = {}
    a.fees = {}
    a.visiting = set()
    a.omit = set()
    a.mark = {}
    a.orig = {}
    a.cover = [{} for i in a]
    a.parents = {}
    a.main = {}
    a.ownD = {}
    a.effective = {}
    a.transfer = {}
    a.low = {}
    a.lowindex = {}
    for i in range(3, len(a)):
        if a[i][2] < P:
            continue
        r = a.rr[i]
        a.parents[i] = tuple(t for h, t in r if wy.degree(h) == 0)
        # 相同的起始低位只登记最高的实际次数。
        issued = {}
        same_parent = True
        for k, (h, m) in enumerate(r):
            same_parent = same_parent and m == r[0][1]
            if not wy.degree(h):
                continue
            l = low_event(h, m)
            if k + 1 == len(r):
                a.mark[i] = m
                a.orig[i] = h
                a.low[i] = l
            if r[0][1] != m:
                continue
            if not same_parent:
                raise ValueError(("full", i, y))
            issued[l] = k, h, m
            if k + 1 == len(r):
                a.owner[i] = m
                a.ownD[i] = wy.degree(h)
                a.lowindex[i] = next(k1 for k1, (f, u) in enumerate(r) if f == l)
        if not issued:
            continue
        a.end[i] = _stop(y, i + 1, y[i])
        for l, (k, h, m) in issued.items():
            a.main[i, l] = k
            flag = i if k + 1 == len(r) else ("complete", m, i, wy.degree(h))
            for j in range(i, a.end[i]):
                a.cover[j][l] = flag
    for i, m in a.owner.items():
        j = i + 1
        D = a.ownD[i]
        l = a.low[i]
        a.effective[i] = D
        body = []

        def subsidiary(j):
            return (
                a.mark.get(j) == m
                and a[j][i] == L
                and a.low[j] == l
                and a.parents[j][-1] == m
            )

        while j < a.end[i] and subsidiary(j) and wy.degree(a.orig[j]) == 1:
            t = _stop(y, j + 1, y[j])
            body.append((j, t))
            j = t
        a.stop[i] = j
        a.raw[i] = body
        p = i + 1
        # 低接点刚完成较低一档就换父。整个余段要在上一位置已有记录。
        if p < a.end[i] and a[p][i] == L:
            r = a.rr[p]
            ix = next((k for k, (h, q) in enumerate(r) if h == l and q == m), None)
            if ix is not None:
                k = ix + 1
                while k < len(r) and r[k][1] == m:
                    k += 1
                if ix + 1 < k < len(r) and wy.degree(r[k - 1][0]) and k - ix - 1 < D:
                    a.plus.add(i)
                    a.stop[i] = i + 1
                    a.effective[i] = wy.degree(r[k - 1][0])
                    a.transfer[i] = p, k - 1
                    continue
        if i + 1 < a.end[i] and (
            a[i + 1][i] >= B or a.mark.get(i + 1) == m and a.parents[i + 1][-1] != m
        ):
            a.plus.add(i)
            a.stop[i] = i + 1
        elif i + 1 < a.end[i] and subsidiary(i + 1) and wy.degree(a.orig[i + 1]) > 1:
            a.plus.add(i)
            a.stop[i] = i + 1
            a.effective[i] = wy.degree(a.orig[i + 1])
            if i + 2 == len(y) or y[i + 2] <= y[i + 1]:
                a.stop[i] = i + 2
        elif body:
            u, v = body[0]
            if v > u + 1 and a[u + 1][m] >= B:
                iso = v == u + 2 and a[u + 1][2] == a[u + 1][m] == B and a[u + 1][u] < B
                if not iso:
                    a.plus.add(i)
                    a.stop[i] = i + 1
                    a.effective[i] = 1
                elif len(body) > 1:
                    a.plus.add(i)
                    a.stop[i] = v + int(body[1][1] == v + 1)
                    a.effective[i] = 1
    # 满接在本名的自由位开始。未饱和的返回接只核对到发出点的第一低位。
    a.link = {}
    for i, m in a.mark.items():
        j = a.stop.get(i, i + 1)
        if j >= len(y):
            continue
        r = a.rr[j]
        H = a.orig[i]
        low = low_event(H, i)
        t = next((k for k, (h, p) in enumerate(r) if h >= H), None)
        f = next((k for k, (h, p) in enumerate(r) if h == low), None)
        if f is not None and all(p == i for _, p in r[: f + 1]):
            if t is not None:
                if not all(p == i for _, p in r[:t]):
                    continue
                a.link[i] = (j, True, t, f)
                if (
                    t + 1 == len(r)
                    and a.owner.get(j) == i
                    and j not in a.plus
                    and a.stop[j] == a.end[j]
                ):
                    a.omit.add(j)
            elif (j, low) in a.main:
                t = a.main[j, low]
                a.link[i] = (j, True, t, f)
                if (
                    t + 1 == len(r)
                    and a.owner.get(j) == i
                    and j not in a.plus
                    and a.stop[j] == a.end[j]
                ):
                    a.omit.add(j)
        elif i in a.owner and i not in a.plus:
            s0 = a.lowindex[i] + 1
            if (
                len(r) > s0
                and r[s0][1] < m
                and tuple(p for _, p in r[:s0]) == (i,) + (m,) * (s0 - 1)
                and r[s0 - 1][0] == a.low[i]
            ):
                a.link[i] = (j, False, s0, None)
    for i in range(3, len(a)):
        if a[i][2] < P:
            continue
        r = a.rr[i]
        vals = []
        for k, (h, t) in enumerate(r):
            if wy.degree(h):
                if k + 1 < len(r):
                    if (
                        i in a.owner
                        and k > a.lowindex[i]
                        and (i not in a.plus or wy.degree(h) >= a.effective[i])
                    ):
                        continue
                    vals.append((t, ("high", wy.degree(h))))
                continue
            owner = a.cover[i].get(h)
            fee = None
            if owner is not None:
                if type(owner) is tuple:
                    j0 = owner[2]
                else:
                    j0 = owner
                if i == j0 or k + 1 < len(r) or i + 1 < a.end[j0]:
                    fee = owner
                elif (i + 1, h) in a.main:
                    fee = a.cover[i + 1][h]
                    if (
                        type(fee) is int
                        and fee not in a.plus
                        and a.end[fee] == a.stop[fee]
                    ):
                        a.omit.add(fee)
            vals.append((t, fee))
        a.levels[i] = tuple(vals)
    return a


def price(y, a, i, path):
    """由有效的次行名表开价。主价只给一件高度，不把纯前缀拆成多笔。"""
    if type(i) is tuple:
        if i[0] == "high":
            return up(i[1])
        return up(i[3] - 1, highest(path.index(i[1]) + 1))
    p = a.owner[i]
    D = a.ownD[i]
    cut = path[: path.index(p) + 1]
    if i in a.plus:
        return up(D - 1, highest(len(cut)))
    # 同一实位在压过的次行名表和完整物理名表上的外号不同。
    cache_key = i, tuple(cut)
    if cache_key in a.fees:
        return a.fees[cache_key]
    if i in a.visiting:
        raise ValueError(("cycle", i, y))
    a.visiting.add(i)
    seq = [ypacket(y, a, u + 1, v, y[u], cut) for u, v in a.raw[i]]
    H = old.bill(seq)
    if packets(False, H, highest(len(cut))) > 0:
        raise ValueError(("price", i, path, y))
    a.visiting.remove(i)
    a.fees[cache_key] = up(D - 1, H)
    return a.fees[cache_key]


def amount(y, a, i, path):
    """末高的全部有序结余。内有切换实父时，旧物理槽仍留在原父。"""
    m = a.mark[i]
    l = a.low[i]
    source = a.cover[i].get(l)
    out = (
        ((m, EMPTY),)
        if type(source) is tuple
        or source in a.plus
        or (source is not None and a.ownD[source] > wy.degree(a.orig[i]))
        else ()
    )
    if i in a.transfer:
        z, t = a.transfer[i]
        base = tuple(
            (u, EMPTY if fee is None else price(y, a, fee, path))
            for u, fee in a.levels[z][t:]
        )
        if z in a.mark:
            base += amount(y, a, z, path)
        return base
    if (
        i in a.owner
        and i in a.plus
        and a.effective[i] < a.ownD[i]
        and a.stop[i] == i + 1
    ):
        z = i + 1
        if a.mark.get(z) == m and a.low[z] == l and a[z][i] == L:
            return amount(y, a, z, path)
    if i not in a.link:
        return out
    z, full, t, f = a.link[i]
    owns = a.rr[z][t][1] == i
    post = t + 1 < len(a.rr[z])
    H = a.rr[z][t][0]
    if owns:
        out = (
            (
                m,
                up(wy.degree(H) - 1, highest(len(path) + 1))
                if post
                else price(y, a, z, path + (i,)),
            ),
        )
    elif full and f + 1 < t:
        out = ((m, up(wy.degree(a.rr[z][t - 1][0]))),)
    p = (path + (i,)) if full else path[: path.index(a.rr[z][1][1]) + 1]
    if post:
        if not owns:
            out += tuple(
                (u, EMPTY if fee is None else price(y, a, fee, p))
                for u, fee in a.levels[z][t:]
            )
            if z in a.mark:
                out += amount(y, a, z, p)
    else:
        out += amount(y, a, z, p)
    if full:
        # 首次越过本名开界的整件费用，改成高一阶的纯价。
        key = highest(len(path) + 1)
        for k, (u, h) in enumerate(out):
            d, r = split(h)
            if packets(False, r, key) >= 0:
                out = out[:k] + ((u, up(d + 1)),)
                break
    return out


def grant(a, c, q, h):
    """装入 h，并在 q 以前逐格下取。"""
    c[q] = h
    a.flush()
    for j, v in enumerate(a[q]):
        c[j] = min(v, a.profs[j].floor(h))


def emit_shared(a, i, h, price, path):
    """向 i 发出实际高。高次价格的私人段只用次一的真实事件。"""
    z = len(a)
    c = list(a[i] + ((),) * (z - i))
    grant(a, c, i, h)
    a.append(tuple(c))
    use = path[: path.index(i) + 1] if i in path else path + (i,)
    d, p = split(price)
    assert d + 1 == wy.degree(h), (i, h, d, p)
    for val in old.contract(p):
        t = len(a)
        addm(a, z, i, h, 1)
        put_ykids(a, t, use, val)
    a.shared[z] = (i, price, len(a))


def addm(a, z, i, h, j):
    t = len(a)
    c = list(a[z] + (L,) + ((),) * (t - z - 1))
    grant(a, c, i, high_event(low_event(h, i), j))
    a.append(tuple(c))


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
        inputs = [
            (q, EMPTY if flag is None else price(y, a, flag, t))
            for q, flag in a.levels[i][2:]
        ]
        if i in a.mark:
            inputs += list(amount(y, a, i, t))
        for q, fee in inputs:
            k = t.index(q)
            while (
                levels and levels[-1][0] == k and packets(False, levels[-1][1], fee) < 0
            ):
                levels.pop()
            levels.append((k, fee))
        own = sat(j)
        w = ypacket(y, a, a.stop.get(i, i + 1), end, y[i], t + (i,))
        split = next((k for k, x in enumerate(w.kids) if x.tip.k <= own), len(w.kids))
        return Tree(
            Tip(own, (tuple(levels), w.kids[:split])), Packet(w.kids[split:], w.v)
        )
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


@lru_cache(maxsize=1024)
def highest(n):
    return Packet((Tree(Tip(2 * (n - 1), (1, 2, 4))),))


def yread(h):
    y = (1, 2) + h
    a = prepare(y)
    p = ypacket(y, a, 3, len(y), 4, (2,))
    if p.v or any(t.tip.k != 1 for t in p.kids):
        raise ValueError("须为空根饱和列")
    return p.kids


def put_ykids(a, u, S, w):
    for t in w.kids:
        put_y(a, u, S, t)
    if w.v:
        first = len(a)
        left = _yprefix(a, u)
        for c in wy.encode(sf.gy.thin_power(w.v), check=False)[1:]:
            a.append(left + tuple(wy.moved(h, 1, first - 1) for h in c[1:]))


def spaces(a, q):
    for h, f in zip(a.axes[q], a.fees[q]):
        if wy.degree(h):
            yield True, low_event(h, q), wy.degree(h)
        else:
            yield False, h, f
    yield True, wy.extend((), q, 0), None


def allocate(a, z, u, path, r, c):
    """给定逐笔付款，依次找供应父、首个尚未使用的地址、可用次数和末标。"""
    axes = [L, B]
    fees = [UNIT, UNIT]
    lookup = {L: UNIT, B: UNIT}
    bill0 = (EMPTY, EMPTY)
    i = 0
    result = ()
    nominal = None
    bridge = None
    a.holders[z] = []
    while i < len(r):
        start = i
        index = r[i][0]
        q = path[index]
        while i < len(r) and r[i][0] == index:
            i += 1
        charges = tuple(v for _, v in r[start:i])
        target = fee_add(bill0, charges)
        before = len(axes)

        def record(h, mark):
            nonlocal bill0
            if not mark:
                raise ValueError(("null", z, r))
            if h <= axes[-1]:
                raise ValueError(("back", z, q, h, axes))
            bill0 = fee_add(bill0, mark)
            axes.append(h)
            fees.append(mark)
            lookup[h] = mark

        for fresh, low, spot in spaces(a, q):
            if bill0 == target:
                break
            if not fresh:
                if low <= axes[-1]:
                    continue
                mark = (
                    fee_minus(bill0, target)
                    if fee_less(target, fee_add(bill0, spot))
                    else spot
                )
                record(low, mark)
                continue
            lim = spot
            if lim is not None and high_event(low, lim) <= axes[-1]:
                continue
            if low > axes[-1]:
                rem = fee_minus(bill0, target)
                d, v = split(rem[0])
                # 纯价 L_d 属于第 d 次，L_d 后另有正文则属第 d+1 次。
                D = d + int(v != EMPTY)
                if lim is not None:
                    D = min(D, lim)
                if D == 0:
                    record(low, UNIT)
                    continue
                crossing = (up(D - 1, highest(index + 1)),)
                mark = (
                    rem[:1] if fee_less(target, fee_add(bill0, crossing)) else crossing
                )
                record(low, mark)
            elif low in lookup:
                prev = lookup[low][0]
                d, v = split(prev)
                D = d + 1
                if lim is not None:
                    D = min(D, lim)
            elif lim is not None:
                D = lim
            else:
                continue
            if bill0 == target:
                break
            for t in range(1, D + 1):
                h = high_event(low, t)
                if h <= axes[-1]:
                    continue
                cap = fee_add(bill0, (up(t),))
                post = fee_less(cap, target) or cap == target and i < len(r)
                sr = fee_minus(bill0, target)
                if post:
                    fee = (up(t),)
                    a.holders[z].append((h, bill0, up(t - 1, highest(len(path) + 1))))
                else:
                    result = tuple((index, x) for x in sr) + r[i:]
                    d, v = split(sr[0])
                    mark = (
                        up(d - 1, highest(len(path) + 1)) if d and v == EMPTY else sr[0]
                    )
                    a.holders[z].append((h, bill0, mark))
                    fee = sr
                    nominal = (low, D, t, q)
                    i = len(r)
                record(h, fee)
                # 在本次最高档以前就换父，原主点保存高档，低接点承担实际余段。
                if not result and bill0 == target and i < len(r) and q == u and t < D:
                    bridge = low, D, t, q
                if result or bill0 == target:
                    break
            if result:
                break
        # 同父后一次写入覆盖此前的整个前缀。在换父前只需实写一次。
        if len(axes) != before:
            grant(a, c, q, axes[-1])
        if bill0 != target:
            raise ValueError(("not covered", z, q, bill0, target, axes, r))
    return axes, fees, result, nominal, bridge


def put_y(a, u, S, g):
    """在实际底父 u 的后面写回一个带有次行名表 S 的头及其后体。"""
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
        if path[-1] == u and u in a.holders:
            w = tuple(b for j, b in r if j == n)
            for h, before, top in a.holders[u]:
                if (
                    w
                    and split(w[-1])[1] != EMPTY
                    # 剥掉纯次数后，私段还须不高于本号的开界。
                    # 用较高档的总界单独比较，会把较低档的多笔开价误作共享。
                    and packets(False, split(w[-1])[1], highest(n + 1)) <= 0
                    and packets(False, w[-1], top) <= 0
                    and w == fee_add(before, w[-1:])
                ):
                    if high:
                        raise ValueError(("unexpected G body", z, g))
                    d, v = split(w[-1])
                    emit_shared(a, u, high_event(low_event(h, u), d + 1), w[-1], path)
                    put_ykids(a, z, path, g.low)
                    return
        axes, fees, result, nominal, bridge = allocate(a, z, u, path, r, c)
        primary = False
        if bridge:
            low, D, e, q = bridge
            grant(a, c, u, high_event(low, D))
            primary = True
        elif result:
            low, D, e, q = nominal
            primary = q == u
            if primary and e < D:
                grant(a, c, u, high_event(low, D))
            src = axes[-1]
            del axes[-1]
            del fees[-1]
        elif fees[-1] != UNIT:
            low = axes[-1]
            root = wy.root(low)
            if root == u:
                d, v = split(fees[-1][0])
                if v == EMPTY:
                    raise ValueError(("no private", z, g))
                grant(a, c, u, high_event(low, d + 1))
                primary = True
            else:
                a.signal[z] = (root, fees[-1], path[: path.index(root) + 1])
        a.axes[z] = tuple(axes)
        a.fees[z] = tuple(fees)
        if result and not bridge:
            a.axes[z] += (src,)
            a.fees[z] += ((result[0][1],),)
        a.append(tuple(c))
        if bridge:
            a.primary[z] = (u, fees[axes.index(low)] + (EMPTY,), z + 1)
        elif (
            result and primary and e < D and (result[0][1] != EMPTY or len(result) > 1)
        ):
            a.primary[z] = (u, fees[axes.index(low)] + (EMPTY,), z + 1)
        elif result and result[0][1] != EMPTY:
            j0 = len(path)
            d, v = split(result[0][1])
            unbounded = v == EMPTY
            top = up(d - 1, highest(j0 + 1)) if unbounded else result[0][1]
            prefix = ()
            for w in fees:
                prefix = fee_add(prefix, w)
            header = tuple((j0, v) for v in fee_add(prefix, (top,)))
            explicit = False
            if high and high[0].tip.k == sat(j0):
                hr, hk = high[0].tip.core
                if unbounded:
                    explicit = (
                        old._lex(
                            hr,
                            header,
                            lambda w, v: (
                                old._cmp(w[0], v[0]) or packets(False, w[1], v[1])
                            ),
                        )
                        > 0
                        or hr == header
                        and (bool(hk) or high[0].low != EMPTY)
                    )
                else:
                    explicit = hr[: len(header)] == header and (
                        len(hr) > len(header) or high[0].low != EMPTY
                    )
            if not explicit:
                if len(result) > 1:
                    raise ValueError(("no carry", z, result, high, header))
                h = high_event(low_event(src, z), split(top)[0] + 1)
                emit_shared(a, z, h, top, path)
            if primary:
                a.primary[z] = (u, fees[axes.index(low)] + (EMPTY,), z + 1)
        elif primary:
            if result:
                hidden = []
                if not high:
                    first = g.low.kids[0] if g.low.kids else None
                    more = first.low if first and first.tip == g.tip else EMPTY
                    key = highest(len(path))
                    if first and old.tips(False, first.tip, g.tip) > 0:
                        pass
                    elif e > 1:
                        if not first or first.tip != g.tip or first.low == EMPTY:
                            hidden.append(EMPTY)
                    elif packets(False, more, key) <= 0:
                        hidden.append(key)
                        if more == EMPTY:
                            hidden.append(EMPTY)
                for w in hidden:
                    m = len(a)
                    addm(a, z, u, c[u], e)
                    put_ykids(a, m, path, w)
                a.primary[z] = (u, fees[axes.index(low)] + (EMPTY,), len(a))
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
    def flush(self):
        if not hasattr(self, "profs"):
            self.profs = []
        while len(self.profs) < len(self):
            t = self[len(self.profs)]
            v = wy._save(self.profs, t, False)
            self.profs.append(wy._profile(self.profs, t, v))


def private(a, z, q, price, early):
    d, v = split(price[0])
    for w in parts((v,), len(early)):
        m = len(a)
        addm(a, z, q, a[z][q], 1)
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
        low = a.axes[j][-1]
        related = len(low) > 2
        d, private0 = split(c[0])
        h = high_event(low, d + 1)
        # 较低历史档的临界数字须把本点以前的各格一并截低。
        marker = wy._save(
            prof[: q + 1],
            tuple(min(v, prof[j0].floor(h)) for j0, v in enumerate(a[q])) + (h,),
        )
        future = nextitem
        if j + 1 < len(y):
            if j + 1 in a.shared:
                qi, J, idx = a.shared[j + 1]
                future = (y[j + 1], qi, (J,), idx < len(y) and y[idx] > y[j + 1])
            elif j + 1 in a.primary:
                r, d, k = a.primary[j + 1]
                future = (
                    y[j + 1],
                    r,
                    d[:1],
                    len(d) > 1 or k < len(y) and bool(a[k][j + 1]),
                )
            else:
                future = (y[j + 1], None, None, False)
        if future:
            val, r, d, full = future
            if val > marker or val == marker and q == r and d == c and full:
                continue
        b = WriteTable(a[: j + 1])
        b.primary = {}
        b.shared = {}
        b.signal = {}
        b.axes = dict(a.axes)
        b.fees = dict(a.fees)
        # 未来位置号即将用到私人尾，不能沿用外层同号的 μ 记录。
        b.holders = {q: v for q, v in a.holders.items() if q <= j}
        if related:
            if len(c) != 1:
                raise ValueError(("bad quarter", c))
            emit_shared(b, q, h, c[0], early)
        else:
            b.append(a[q] + (h,) + ((),) * (j - q))
            private(b, j + 1, q, c, early)
        out.extend(render(b, j + 1, future))
    return tuple(out)


def ywrite(gs):
    a = WriteTable(wy.encode((1, 2, 4), check=False))
    a.axes = {2: (L, B)}
    a.fees = {2: (UNIT, UNIT)}
    a.holders = {}
    a.shared = {}
    a.primary = {}
    a.signal = {}
    for g in gs:
        put_y(a, 2, (2,), g)
    return render(a, 2)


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


def bfee(w, z, path):
    """开头每一枚双宿主都占一个实际位置，早名仍在同一条栈上。"""
    t = 0
    while t < len(w) and w[t] == bare(z, z):
        t += 1
    return up(t, bpacket(w, z + 1, t, len(w), z, path))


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
                bfee(w, base + i, path),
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
        if c[0] == (r, ()) and (
            len(c) == 1 or (c[1][0] < q or c[1][0] == q and not c[1][1])
        ):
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
                d, tail = split(mark)
                h.extend([bare(z, z)] * d)
                put_bkids(h, z + 1, z, t, tail)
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
                    a.append(
                        tuple(
                            (stack[p], inner(h, org + len(a) + 1, stack)) for p, h in c
                        )
                    )
            return tuple(a)

        out.extend(inner(g.tip.core[2:], z + 1, (t[-1], z)))
    put_bkids(out, base, z, t, g.low)


def bwrite(gs):
    r = [()]
    for g in gs:
        put_b(r, 0, 0, (0,), g)
    return (sf.tg.HEAD,) + _copy(tuple(r[1:]), 0, 1)


def build(bt, g):
    return (bwrite if bt else ywrite)(g)


def unpack(bt, h):
    return (bread if bt else yread)(h)


def _decode(h):
    return ((),) + _copy(h[1:], 1, -1)


def _encode(t):
    return (sf.tg.HEAD,) + _copy(t[1:], 0, 1)


class Front(old.Front):
    def tip(self, t, m):
        return t if t == DELTA.kids[0].tip else super().tip(t, m)

    def resolve(self, bt, h):
        if bt and h >= BT:
            raise s.Missing(bt, h)
        m = max((s.index(bt, v) + 1 for v in s.leaves(bt, h)), default=0)
        pure = h
        if bt:
            a = _decode(h)
            expected = inflate(a)
            if self.check and deflate(expected) != a:
                raise ValueError(("升降帽失败", a, expected, deflate(expected)))
            pure = _encode(expected)
        g = unpack(bt, pure)
        if self.check and build(bt, g) != pure:
            raise ValueError(("次行表未能还原", h, g, build(bt, g)))
        z = tuple(self.tree(t, m) for t in g)
        r = build(not bt, z)
        if self.check and unpack(not bt, r) != z:
            raise ValueError(("输出次行表未能还原", r, z, unpack(not bt, r)))
        if not bt:
            a = _decode(r)
            expected = deflate(a)
            if self.check and inflate(expected) != a:
                raise ValueError(("降升帽失败", a, expected, inflate(expected)))
            r = _encode(expected)
        return r

    @lru_cache(maxsize=32768)
    def head(self, h):
        return s.Translator.head(self, h)


@lru_cache(maxsize=4)
def get(bt, check=True):
    return Front(bt, check=check)


def translate(z, bt=False, change=None, *, check=True):
    if bt and z >= BT:
        raise ValueError("超过指定字母段")
    if check:
        dc.least(bt, z)
    f = get(bt, check)
    if change is None:
        change = f.move_small
    out = s.map_word((z,), bt, lambda h: f.alphabet(h, change), change)[0]
    if check:
        dc.least(not bt, out)
    return out


def predict(y, *, check=True):
    y = tuple(y)
    if check and not wy.standard(y):
        raise ValueError("需要标准 Y 词")
    out = get(False, check).value(y)
    if check and (
        out >= B_TOP or not bt_standard(out) or get(True, True).value(out) != y
    ):
        raise ArithmeticError("BT 标准性或重读失败")
    return out


def invert(b, *, check=True):
    b = tuple(b)
    if b >= B_TOP or (check and not bt_standard(b)):
        raise ValueError("需要严格低于 ω-Y 极限的标准 BT 表")
    out = get(True, check).value(b)
    if check and (not wy.standard(out) or get(False, True).value(out) != b):
        raise ArithmeticError("Y 标准性或重读失败")
    return out

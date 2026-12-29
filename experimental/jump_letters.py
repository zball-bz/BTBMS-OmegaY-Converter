"""弱 ω-Y 与 BTBMS 的双裸字母换算，至 (1,3,9)。研究稿见 jump_letters.md。

公用表中按实际祖先和有序地址读出每笔费用。另一真双裸头在自身的根系内递归。
predict 和 invert 核对标准性和字面往返。运行断言不担保纸面证明的前提。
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
from .jump_letters_caps import inflate, deflate

Y_TOP = (1, 3, 9)
B_TOP = parse_bt("(0)(1^(2,2),1)")
Y = (4, 9, 23)
BT = dc.encode(True, B_TOP)[0]


def border(bt):
    """按双裸实头坐标给出本次开放区间的上端。"""
    return BT if bt else Y


# 在一个费用中，闭合的 [z,z] 严格大于每个有有限早名支持的开价格。
# 该符号只用于相等判断及全序比较，绝不参与地址、费用次数的算术。
CEILING = Tip(float("inf"), ((), ()))
DELTA = Packet((Tree(CEILING),))


def prepare(y):
    """识别高地址的原根、实父、私人根，以及同一高地址的继续支付。"""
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
    for i in range(3, len(a)):
        if a[i][2] < P:
            continue
        r = a.rr[i]
        a.parents[i] = tuple(t for h, t in r if wy.degree(h) == 0)
        if not r or not wy.degree(r[-1][0]):
            continue
        h, m = r[-1]
        if wy.degree(h) != 1:
            raise ValueError("rank")
        a.mark[i] = m
        a.orig[i] = wy.root(h)
        if r[0][1] != m:
            continue
        if not all(t == m for _, t in r):
            raise ValueError(("full", i, y))
        a.owner[i] = m
        a.end[i] = _stop(y, i + 1, y[i])
        for j in range(i, a.end[i]):
            a.cover[j][m] = i
    for i, m in a.owner.items():
        j = i + 1
        body = []
        while (
            j < a.end[i]
            and a.mark.get(j) == m
            and a[j][i] == L
            and a.parents[j][-1] == m
        ):
            t = _stop(y, j + 1, y[j])
            body.append((j, t))
            j = t
        a.stop[i] = j
        a.raw[i] = body
        if i + 1 < a.end[i] and (
            a[i + 1][i] >= B or a.mark.get(i + 1) == m and a.parents[i + 1][-1] != m
        ):
            a.plus.add(i)
            a.stop[i] = i + 1
        elif body:
            u, v = body[0]
            if v > u + 1 and a[u + 1][m] >= B:
                iso = v == u + 2 and a[u + 1][2] == a[u + 1][m] == B
                if not iso:
                    a.plus.add(i)
                    a.stop[i] = i + 1
                elif len(body) > 1:
                    a.plus.add(i)
                    a.stop[i] = v + int(body[1][1] == v + 1)
    # 满接时下一点的所有低行由 i 供应。旧名续接只替换第一行父。
    a.link = {}
    for i, m in a.mark.items():
        j = a.stop.get(i, i + 1)
        if j >= len(y) or a.orig.get(j) != a.orig[i]:
            continue
        if a.parents[j] == (i,) * (len(a.parents[i]) + 1):
            a.link[i] = j
            if a.owner.get(j) == i and j not in a.plus and a.stop[j] == a.end[j]:
                a.omit.add(j)
        elif (
            i in a.owner
            and i not in a.plus
            and a.mark[j] < m
            and a.parents[j] == (i,) + a.parents[i][1:]
        ):
            a.link[i] = j
    for i in range(3, len(a)):
        if a[i][2] < P:
            continue
        r = a.rr[i]
        vals = []
        for k, (h, t) in enumerate(r):
            if wy.degree(h):
                continue
            q = wy.root(h)
            owner = a.cover[i].get(q)
            fee = None
            if owner is not None:
                if i == owner or k + 1 < len(r) or i + 1 < a.end[owner]:
                    fee = owner
                elif a.owner.get(i + 1) == q:
                    fee = i + 1
                    if fee not in a.plus and a.end[fee] == a.stop[fee]:
                        a.omit.add(fee)
            vals.append((t, fee))
        a.levels[i] = tuple(vals)
    return a


def price(y, a, i, path):
    """以当时的有效次行名表，求一次主列的费用。"""
    p = a.owner[i]
    cut = path[: path.index(p) + 1]
    if i in a.plus:
        return highest(len(cut))
    if i in a.fees:
        return a.fees[i]
    if i in a.visiting:
        raise ValueError(("cycle", i, y))
    a.visiting.add(i)
    seq = [ypacket(y, a, u + 1, v, y[u], cut) for u, v in a.raw[i]]
    H = old.bill(seq)
    if packets(False, H, highest(len(cut))) > 0:
        raise ValueError(("price", i, path, y))
    a.visiting.remove(i)
    a.fees[i] = H
    return H


def amount(y, a, i, path):
    """仅取低位费用后面的整段结余，逐笔带上付款父名。"""
    m = a.mark[i]
    out = ((m, EMPTY),) if a.cover[i][m] in a.plus else ()
    if i not in a.link:
        return out
    z = a.link[i]
    owns = a.mark[z] == i
    if owns:
        out = ((m, price(y, a, z, path + (i,))),)
    full = a.parents[z][1] == i
    p = (path + (i,)) if full else path[: path.index(a.parents[z][1]) + 1]
    out += amount(y, a, z, p)
    if full:
        # 超过或恰好取到本宿主的开界时，截尾作一个闭合双宿主。
        key = highest(len(path) + 1)
        for k, (u, h) in enumerate(out):
            if packets(False, h, key) >= 0:
                out = out[:k] + ((u, DELTA),)
                break
    return out


def emit_shared(a, i, price, path):
    """在 i 取一枚高行，再写所有给这笔钱的私人根及低树。"""
    z = len(a)
    a.append(a[i] + (wy.extend((), a.mu[i], 1),) + ((),) * (z - i - 1))
    use = path[: path.index(i) + 1] if i in path else path + (i,)
    for val in old.contract(price):
        t = len(a)
        a.append(a[z] + (L,) + ((),) * (t - z - 1))
        put_ykids(a, t, use, val)
    a.shared[z] = (i, price, len(a))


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
        # 一位已经留了对应收据时，此处只发出共享的真实高行。
        if path[-1] == u and u in a.holders:
            w = tuple(b for j, b in r if j == n)
            before, top = a.headers[u]
            if (
                w
                and w[-1] != EMPTY
                and packets(False, w[-1], top) <= 0
                and w == fee_add(before, w[-1:])
            ):
                if high:
                    raise ValueError(("unexpected G body", z, g))
                emit_shared(a, u, w[-1], path)
                put_ykids(a, z, path, g.low)
                return
        axes = [L, B]
        fees = [UNIT, UNIT]
        bill0 = (EMPTY, EMPTY)
        i = 0
        result = ()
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
            single = (highest(index + 1),)
            # 依次使用旧的实低行、补上的 η 或 λ，最后才可取满高行。
            while bill0 != target:
                depth = len(axes)
                if depth > len(source) and fee_less(single, target):
                    remaining = fee_minus(bill0, target)
                    result = tuple((index, x) for x in remaining) + r[i:]
                    c[q] = wy.extend((), a.mu.get(q, q), 1)
                    a.mu[z] = a.mu.get(q, q)
                    for j, v in enumerate(a[q]):
                        if v >= c[q]:
                            c[j] = c[q]
                    i = len(r)
                    break
                if depth > len(source):
                    raise ValueError(("too many", z, r, bill0, target, source))
                if depth < len(source):
                    h = source[depth]
                    if fee_less(target, fee_add(bill0, spots[depth])):
                        mark = fee_minus(bill0, target)
                    else:
                        mark = spots[depth]
                else:
                    if q in a.mu:
                        h = wy.extend(wy.extend((), a.mu[q], 1), q, 0)
                    else:
                        h = wy.extend((), q, 0)
                    mark = (
                        single if fee_less(single, target) else fee_minus(bill0, target)
                    )
                if not mark:
                    raise ValueError(("no payment", z, r))
                bill0 = fee_add(bill0, mark)
                c[q] = h
                axes.append(h)
                fees.append(mark)
                for j, v in enumerate(a[q]):
                    if v >= h:
                        c[j] = (
                            (
                                wy.extend((), j, 0)
                                if j == h[0][1]
                                else wy.extend((h[0], wy.END), j, 0)
                            )
                            if len(h) == 3 and h[0][1] <= j < h[1][1]
                            else h
                        )
        a.axes[z] = tuple(axes)
        a.fees[z] = tuple(fees)
        primary = False
        if fees[-1] != UNIT:
            root = wy.root(axes[-1])
            if root == u:
                c[u] = wy.extend((), a.mu.get(u, u), 1)
                primary = True
            elif not result:
                a.signal[z] = (root, fees[-1], path[: path.index(root) + 1])
        a.append(tuple(c))
        if result and result[0][1] != EMPTY:
            a.holders[z] = a.mu[z]
            j0 = len(path)
            base = highest(j0 + 1)
            unbounded = result[0][1] == DELTA
            top = base if unbounded else result[0][1]
            prefix = ()
            for w in a.fees[z]:
                prefix = fee_add(prefix, w)
            a.headers[z] = (prefix, top)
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
                emit_shared(a, z, top, path)
            if primary:
                a.primary[z] = (u, fees[-1] + (EMPTY,), z + 1)
        elif primary:
            if result:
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
                a.primary[z] = (u, fees[-1] + (EMPTY,), len(a))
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
        related = len(a.axes[j][-1]) == 3
        r0 = a.holders[q] if related else q
        marker = y[q] + prof[q].mass(wy.extend((), r0, 1))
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
        b.headers = {u: h for u, h in a.headers.items() if u <= j}
        b.signal = {}
        b.axes = dict(a.axes)
        b.fees = dict(a.fees)
        # 未来位置号即将用到私人尾，不能沿用外层同号的 μ 记录。
        b.holders = {q: v for q, v in a.holders.items() if q <= j}
        b.mu = {q: v for q, v in a.mu.items() if q <= j}
        if related:
            if len(c) != 1:
                raise ValueError(("bad quarter", c))
            emit_shared(b, q, c[0], early)
        else:
            b.append(a[q] + (wy.extend((), q, 1),) + ((),) * (j - q))
            private(b, j + 1, q, c, early)
        out.extend(render(b, j + 1, future))
    return tuple(out)


def ywrite(gs):
    a = WriteTable(wy.encode((1, 2, 4), check=False))
    a.axes = {2: (L, B)}
    a.fees = {2: (UNIT, UNIT)}
    a.mu = {}
    a.holders = {}
    a.shared = {}
    a.headers = {}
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
                DELTA
                if w == (bare(base + i, base + i),)
                else bpacket(w, base + i + 1, 0, len(w), base + i, path),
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
                if mark == DELTA:
                    h.append(bare(z, z))
                else:
                    put_bkids(h, z + 1, z, t, mark)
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
        if t == CEILING:
            return t
        return super().tip(t, m)

    def resolve(self, bt, h):
        if h == border(bt):
            return border(not bt)
        if h > border(bt):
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
        if h > border(self.bt):
            raise s.Missing(self.bt, h)
        return s.Translator.head(self, h)


@lru_cache(maxsize=4)
def get(bt, check=True):
    return Front(bt, check=check)


def translate(z, bt=False, change=None, *, check=True):
    if z > border(bt):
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
    if y > Y_TOP or (check and not wy.standard(y)):
        raise ValueError("需要不超过 1,3,9 的标准 Y 词")
    out = get(False, check).value(y)
    if check and (not bt_standard(out) or get(True, True).value(out) != y):
        raise ArithmeticError("BT 标准性或重读失败")
    return out


def invert(b, *, check=True):
    b = tuple(b)
    if b > B_TOP or (check and not bt_standard(b)):
        raise ValueError("需要区间内的标准 BT 表")
    out = get(True, check).value(b)
    if check and (not wy.standard(out) or get(False, True).value(out) != b):
        raise ArithmeticError("Y 标准性或重读失败")
    return out

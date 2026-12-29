"""弱 ω-Y 与 BTBMS 的双裸字母算法，至 (0)(1^(2,2))。研究稿见 delta_letters.md。

只在公用表中记录共享点和私人段。另一真双裸头在自身的根系内递归。
predict 和 invert 核对标准性和字面往返。运行断言不担保纸面证明的前提。
"""

from functools import lru_cache
from full import weak_y as wy, double_code as dc, template_self as s
from full.embedding import bt_standard
from low.native_bt import parse_bt
from low.native_bt import _copy
from . import alias138 as old
from .alias138 import (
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
    charge,
    parts,
    fee_add,
    fee_less,
    fee_minus,
    sat,
    yy,
    reindex,
)
from .delta_letters_caps import inflate, deflate

Y_TOP = (1, 3, 8, 9, 2, 5, 13, 21, 25)
B_TOP = parse_bt("(0)(1^(2,2))")
Y = (4, 9, 22, 35, 41)
BT = dc.encode(True, B_TOP)[0]


def border(bt):
    """闭字母区间的上端，按实头使用，未作升层。"""
    return BT if bt else Y


def prepare(y):
    """识别实际高父、共享点、私人根和可用的复合行。费用先保存出处。"""
    table = wy.encode(y, check=False)
    mask = list(table)
    users, holders, private = {}, {}, {}
    for i, c in enumerate(table):
        if i < 3 or c[2] < P:
            continue
        h = wy.peak(c)
        if wy.degree(h):
            q = wy.bad_root(c)
            x = wy.root(h)
            if x != q:
                u = max(j for j, b in enumerate(c) if b)
                if u == q:
                    if i + 1 < len(y) and table[i + 1][i] > L:
                        raise ValueError(("G high", i, y))
                    users[i] = q
                    holders[q] = x
                else:
                    if users.get(u) != q or c[u] != L:
                        raise ValueError(("private", i, y))
                    private[i] = u
                mask[i] = c[:q] + (wy.extend(h, q, 0),) + c[q + 1 :]
    # 只用影表取原有低行和普通主列。真正的底子树及私人段始终在原词上读。
    aa = old.prepare(wy.decode(tuple(mask), check=True))
    a = old.ReadTable(table)
    a.__dict__.update(vars(aa))
    a.holders = holders
    a.users = users
    a.hot = {}
    r = old.rows(aa)
    a.after = {}
    a.end = {}
    a.prices = {}
    a.members = {}
    a.visiting = set()
    for z, q in users.items():
        t = z + 1
        members = []
        while private.get(t) == z:
            end = _stop(y, t + 1, y[t])
            members.append((t, end))
            t = end
        a.after[z] = t
        a.end[z] = _stop(y, t, y[z])
        a.members[z] = members
    for z, q in users.items():
        stop = a.end[z]
        for i in range(a.after[z], stop):
            for k, (h, v) in enumerate(r[i]):
                if len(h) == 3 and wy.root(h) == q:
                    if k + 1 < len(r[i]) or i + 1 < stop:
                        a.hot[i, k] = z
                    elif users.get(i + 1) == q:
                        a.hot[i, k] = i + 1
                        if a.after[i + 1] == a.end[i + 1]:
                            a.omit.add(i + 1)
                            a.stop[i + 1] = a.end[i + 1]
    a.amount = {}
    a.before = {}
    for i in reversed(range(3, len(a))):
        if i in users:
            q = users[i]
            x = holders[q]
            z = a.after[i]
            more = ()
            if (
                z < len(a)
                and a[z][i] == L
                and a[z][q] == wy.extend(wy.extend((), x, 1), q, 0)
                and a[z][x] == wy.extend((), x, 1)
            ):
                more = a.amount[z]
            a.amount[i] = (i,) + more
        if i in holders:
            if users.get(i + 1) != i:
                raise ValueError(("missing G", y, i))
            x = holders[i]
            prefix = ()
            for k, (h, v) in enumerate(r[i]):
                if len(h) == 3 and h[0][1] == x:
                    prefix += (a.hot.get((i, k)),)
            a.before[i] = prefix
            a.amount[i] = a.amount[i + 1]
        elif i not in users and a[i][2] >= P:
            a.amount[i] = (None,) * a.length[i]
    return a


def user_price(y, a, g, path):
    """把 g 的私人段装为一个附高，使用到高根为止的次行名表。"""
    if g is None:
        return EMPTY
    if g in a.prices:
        return a.prices[g]
    if g in a.visiting:
        raise ValueError(("circular J", g, path))
    a.visiting.add(g)
    x = a.holders[a.users[g]]
    short = path[: path.index(x) + 1]
    seq = [ypacket(y, a, u + 1, v, y[u], short) for u, v in a.members[g]]
    z = old.bill(seq)
    a.visiting.remove(g)
    a.prices[g] = z
    return z


def inherited(y, a, seq, path, root):
    w = (highest(root + 1),)
    for g in seq:
        w = fee_add(w, (user_price(y, a, g, path),))
    return w


def emit_shared(a, i, price, path):
    """在 i 取满一枚高行，再写所有给这笔钱的私人根及低树。"""
    z = len(a)
    a.append(a[i] + (wy.extend((), a.holders[i], 1),) + ((),) * (z - i - 1))
    x = a.holders[i]
    short = path[: path.index(x) + 1]
    for val in old.contract(price):
        t = len(a)
        a.append(a[z] + (L,) + ((),) * (t - z - 1))
        put_ykids(a, t, short, val)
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
        if i in a.users:
            # 保留的共享点直接在本父支付整段，其后可能再向高根付款。
            q = a.users[i]
            root = t.index(a.holders[q])
            if q != t[-1]:
                raise ValueError(("不在共享末端", i, q, t, end))
            row = tuple(
                (j, b) for b in inherited(y, a, a.before[q] + a.amount[i][:1], t, root)
            ) + tuple((root, user_price(y, a, m, t)) for m in a.amount[i][1:])
            return Tree(Tip(sat(j), (row, ())), ypacket(y, a, a.after[i], end, y[i], t))
        levels = []
        for k, (q, flag) in enumerate(a.levels[i][2:], 2):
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
                while (
                    levels
                    and levels[-1][0] == r
                    and packets(False, levels[-1][1], mark[0]) < 0
                ):
                    levels.pop()
            if (i, k) in a.hot:
                mark = (user_price(y, a, a.hot[i, k], t),)
                while (
                    levels
                    and levels[-1][0] == r
                    and packets(False, levels[-1][1], mark[0]) < 0
                ):
                    levels.pop()
            levels.extend((r, m) for m in mark)
        if i in a.holders:
            # 把影表的裸补足改成真实结余。只在同父组内删幂。
            k = t.index(a.holders[i])
            n = a.length[i]
            if levels[-n:] != [(k, EMPTY)] * n:
                raise ValueError(("共享费不足", i, k, n, levels))
            del levels[-n:]
            cost = tuple(user_price(y, a, m, t) for m in a.amount[i])
            while (
                levels
                and levels[-1][0] == k
                and packets(False, levels[-1][1], cost[0]) < 0
            ):
                levels.pop()
            levels.extend((k, m) for m in cost)
        r = tuple(levels)
        own = sat(j)
        w = ypacket(
            y,
            a,
            a.after[i + 1]
            if i in a.holders and a.after[i + 1] == a.end[i + 1]
            else a.stop.get(i, i + 1),
            end,
            y[i],
            t + (i,),
        )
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
                # 达到 K_x 后的整段只在最后一个高行收取。
                is_shared = q != u and fee_less((highest(index + 1),), target)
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
                elif depth < len(source) and not fee_less(
                    target, fee_add(bill0, spots[depth])
                ):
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
                        c[j] = (
                            wy.extend((), j, 0) if len(h) == 3 and j == h[0][1] else h
                        )
        a.axes[z] = tuple(axes)
        a.fees[z] = tuple(fees)
        primary = False
        if fees[-1] != UNIT and wy.degree(axes[-1]) == 0:
            root = wy.root(axes[-1])
            if root == u:
                c[u] = wy.extend((), u, 1)
                primary = True
                key = highest(path.index(root) + 1)
                if packets(False, fees[-1][0], key) > 0:
                    fees[-1] = (key,) + fees[-1]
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
        tail = fees[-1][1:] if primary else fees[-1]
        if z in a.mu and tail and tail[0] != EMPTY:
            a.holders[z] = a.mu[z]
            j0 = len(path)
            base = path.index(a.holders[z])
            prefix = ()
            for w in a.fees[z]:
                prefix = fee_add(prefix, w)
            a.headers[z] = (prefix, tail[0])
            head = tuple((j0, v) for v in fee_add(prefix, tail[:1])) + tuple(
                (base, v) for v in tail[1:]
            )
            full = Tip(sat(j0), (head, ()))
            if not high or high[0].tip != full or high[0].low == EMPTY:
                if len(tail) > 1:
                    raise ValueError(("no carry", z, tail, high, full))
                emit_shared(a, z, tail[0], path)
            if primary:
                a.primary[z] = (u, fees[-1], z + 1)
        elif primary:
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


def build(bt, g):
    return (old.bwrite if bt else ywrite)(g)


def unpack(bt, h):
    return (old.bread if bt else yread)(h)


def _decode(h):
    return ((),) + _copy(h[1:], 1, -1)


def _encode(t):
    return (sf.tg.HEAD,) + _copy(t[1:], 0, 1)


class Front(old.Front):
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
        raise ValueError("需要不超过 1,3,8,9,2,5,13,21,25 的标准 Y 词")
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

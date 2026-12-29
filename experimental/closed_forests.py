"""交错单、双宿主列和递归闭附高的直接读写，见 closed_forests.md。

本模块是候选配对。两端各自须通过原生判据，还须经另一方向逐字复原。
"""

from __future__ import annotations

from itertools import groupby

from full import blocks
from full import weak_y as wy
from full.embedding import bt_standard
from full.fan import BudgetExceeded, Inconsistent
from full.normal_y import normalize
from full.ordinal_y import thin
from low import static_norm as st
from low.native_bt import _copy

from . import graded_trees as gt
from . import mixed_parents as mp
from .graded_trees import Outside, _need
from .mixed_parents import (
    Fee,
    Tree,
    _cut,
    _last,
    _mark,
    _preorder,
    _release,
    _rename,
    _restore,
    _scan,
    _walk,
)
from .reverse_all import decode, successor

Key = tuple[int, tuple]
Z = (0, ())
I = ((),)


def height(x: int, key: Key) -> tuple:
    """在宿主 x 写回 Δ^d，真正的独立根在此处表示单裸 [x]。"""
    d, body = key
    unit = ((x, ()),)
    return (unit * 2,) * d + tuple(c or unit for c in _copy(body, 0, x + d + 1))


def _names(h):
    for c in h:
        for p, t in c:
            yield p
            yield from _names(t)


def key(x, h) -> Key:
    unit = ((x, ()),)
    d = 0
    while d < len(h) and h[d] == unit * 2:
        d += 1
    stripped = tuple(() if c == unit else c for c in h[d:])
    _need(all(t > x + d for t in _names(stripped)), "高度含有早于宿主的名字")
    return d, _copy(stripped, 0, -x - d - 1)


def prices(b):
    return tuple(tuple((p, key(x, h)) for p, h in c) for x, c in enumerate(b))


def _forest(b):
    """按本次实际出现的键排序，0 号只表示裸。复用换父算法的标价和截断。"""
    g = prices(b)
    codes = sorted({Z} | {h for c in g for p, h in c})
    book = {h: i for i, h in enumerate(codes)}
    # 单、双宿主的静态表标准判据不直接用到一般闭附高上。
    sub = [[] for _ in g]
    for x in range(len(g) - 1, 0, -1):
        records = []
        for p, block in groupby(g[x], key=lambda s: s[0]):
            word = tuple(book[h] for _, h in block)
            if not records and not word[0]:
                if len(word) == 1:
                    records.append(Fee(p, 0, 0))
                    continue
                word = word[1:]
            records.append(Fee(p, None, word))
        _need(records, "分量内部出现空根")
        sub[records[0].parent].append(Tree(x, tuple(records), tuple(reversed(sub[x]))))
    return tuple(reversed(sub[0])), codes


def _body_word(body, max_columns):
    if not body:
        return ()
    if not any(body):
        return (1,) * (len(body) - 1)
    return thin(invert(body, check=False, max_columns=max_columns))


def _body_forest(word, max_nodes, upper):
    if all(x == 1 for x in word):
        return ((),) * (len(word) + 1)
    inner = normalize(word)
    _need(inner < upper, "闭附高的内词未严格下降")
    return predict(inner, check=False, max_nodes=max_nodes)


def _asks(kids, name):
    if not kids:
        return False
    p, a, d = kids[0].groups[0]
    return a is None or (a, d) >= name


class _Writer(mp._Writer):
    def __init__(self, wrapper, max_columns, codes):
        super().__init__(wrapper, max_columns)
        self.codes = codes
        self.inside = {}

    def full(self, d):
        return d and not self.codes[d][1]

    def root(self, q, d):
        degree, body = self.codes[d]
        x = super().root(q, degree + bool(body))
        if body and body != I:
            if body not in self.inside:
                self.inside[body] = _body_word(body, self.max_columns)
            word = self.inside[body]
            y = decode(self.W)
            shift = 2 * y[x] - y[q] - 1
            if self.max_columns is not None and len(y) + len(word) > self.max_columns:
                raise BudgetExceeded("写入闭附高时超过列数预算")
            self.W = list(wy.rows(y + tuple(shift + n for n in word), check=False))
        return x

    def raise_root(self, q, d):
        x = self.root(q, d)
        degree, body = self.codes[d]
        if not body:
            return x, x
        m = super().root(q, degree)
        self.W[m] = ((self.W[m][0][0], x),) + self.W[m][1:]
        return x, m

    def _cap(self, x, q, d):
        """高行无人使用时，在此写三枚辅助列。"""
        h = wy.extend((), q, self.codes[d][0])
        v = self.to(x, h)
        u = self.W[v]
        m = self.put(((u[0][0], v),) + u[1:])
        self.put(((u[0][0], m), (u[1][0], x)))

    def start(self, p, r, ts, pos):
        """只有底行的实根先分列一次，额外的一列记作同一逻辑根。"""
        if len(self.W[p]) != 1 or not any(
            a is None and any(self.full(d) for d in word)
            for t in _walk(ts)
            for _, a, word in t.groups
        ):
            return self.run(p, r, ts, pos)
        k = next(
            (i for i, t in enumerate(ts) if t.groups == (Fee(r, None, (0,)),)), len(ts)
        )
        if not k:
            return self.run(p, r, ts, pos)
        head = ts[:k]
        q = self.root(p, 0)
        chosen, _ = _scan(r, head)
        new = _mark(head, chosen, p, 0)
        leaf = _last(new)
        a, b, d = leaf.groups[-1]
        early = dict(pos)
        if a == r and b == p and d == 0 and len(leaf.groups) > 1:
            early.setdefault(("keep", leaf.x, r, p), p)
        due = self.run(q, r, new, early)
        if k == len(ts):
            return due
        if due:
            self.root(*due)
        return self.run(p, r, ts[k:], pos)

    def vector(self, t, positions, *, low=False):
        """从各个实际付款点顺次取行。low 只降低最后一组。"""
        out = []
        prev = ()
        for j, (p, a, d) in enumerate(t.groups):
            _need(a is not None and p in positions, "未标价或缺少实父")
            b = positions[p]
            if j and j == len(t.groups) - 1 and not d:
                b = positions.get(("keep", t.x, p, a), b)
            level = (
                0
                if low and j + 1 == len(t.groups) and not self.full(d)
                else self.codes[d][0]
            )
            h = wy.extend((), a, level)
            _need(h > prev, "换父后的目标行未上升")
            while prev < h:
                v = successor(self.W[b], b, prev)
                _need(prev < v <= h, "换父后跳过了目标位置")
                out.append((v, b))
                prev = v
        return tuple(out)

    def tokens(self, p, r, ts, pos):
        pos = {**pos, r: p}
        j = next(
            (i for i, t in enumerate(ts) if t.groups[0].anchor is not None), len(ts)
        )
        due = self.start(p, r, ts[:j], pos)
        while j < len(ts):
            if due and due[0] >= p:
                self.root(*due)
                due = None
            t = ts[j]
            high = self.vector(t, pos)
            _, a, d = t.groups[-1]
            if t.children or self.full(d):
                child = self.put(high)
                if self.full(d) and not _asks(t.children, (a, d)):
                    self._cap(child, a, d)
                due = self.tokens(child, t.x, t.children, pos)
                j += 1
                continue
            k = j + 1
            while (
                k < len(ts) and ts[k][1:] == t[1:] and self.vector(ts[k], pos) == high
            ):
                k += 1
            low = self.vector(t, pos, low=True)
            H = decode(self.W + [high])[-1]
            L = decode(self.W + [low])[-1]
            _need(H >= L, "叶段宽度非正")
            n, rem = divmod(k - j, H - L + 1)
            for _ in range(n):
                self.put(high)
            if rem == 1:
                self.put(low)
            elif rem:
                v = decode(self.W) + (L + rem - 1,)
                self.put(wy.rows(v, check=False)[-1])
            _, a, d = t.groups[-1]
            due = (a, d) if d else None
            j = k
        return due

    def run(self, q, r, f, pos):
        if not f:
            return None
        pos = {**pos, r: q}
        chosen, (d, first, j) = _scan(r, f)
        atom = (Fee(r, None, (d,)),)
        k = next((i for i, t in enumerate(f) if t.groups == atom), len(f))
        before = f[:k]
        if k == len(f) or f[k].x != first.x:
            loc = next((i for i, t in enumerate(before) if t.x == first.x), None)
            if loc is not None and not j:
                owed = self.run(q, r, before[:loc], pos)
                if owed and owed[0] >= q:
                    self.root(*owed)
                last = False
            else:
                probe, last = _cut(before, first.x, j, q)
                _need(last is not None, "缺少探测位置")
                tmp = dict(pos)
                following = next((t for t in _walk(f) if t.x == first.x + 1), None)
                # 在本列还有下一笔或另有同一侧客户时，探测行要沿用高处的真实父号。
                if (
                    j + 1 < len(first.groups)
                    or len(first.groups[j].value) > 1
                    or (following and following.groups[0].parent > r)
                    or d > 0
                ):
                    tmp["active", first.x, q] = True
                _need(not self.run(q, r, probe, tmp), "探测位置以前尚有未结项")
            if last and not self.full(d):
                due = (q, d) if d else None
            else:
                _, m = self.raise_root(q, d)
                layer = _mark(before, chosen, q, d)
                after = dict(pos)
                leaf = _last(layer)
                p, a, v = leaf.groups[-1]
                # 换父后的裸末笔保持原来的实根，除非这一探测已被激活。
                if (
                    p == r
                    and a is not None
                    and not v
                    and len(leaf.groups) > 1
                    and not pos.get(("active", leaf.x, a))
                ):
                    after.setdefault(("keep", leaf.x, r, a), q)
                due = self.run(m, r, layer, after)
        else:
            due = self.run(q, r, before, pos)
        for t in f[k:]:
            _need(t.groups == atom, "当前根下的相同末段未连续")
            if due and (due[0] > q or due[0] == q and (due[1] > d or not t.children)):
                self.root(*due)
            if self.full(d):
                child = self.root(q, d)
                kids = _mark(t.children, chosen, q, d)
                if not _asks(kids, (q, d)):
                    self._cap(child, q, d)
                due = self.tokens(child, t.x, kids, pos)
                continue
            tail = t.children
            stop = next(
                (i for i, s in enumerate(tail) if s.groups[0].anchor == 0), len(tail)
            )
            if stop:
                owner, m = self.raise_root(q, d)
                due = self.tokens(m, t.x, _mark(tail[:stop], chosen, q, d), pos)
            else:
                owner = self.root(q, d)
                due = None
            if stop < len(tail):
                if due and due[0] >= owner:
                    self.root(*due)
                due = self.tokens(owner, t.x, _mark(tail[stop:], chosen, q, d), pos)
        return due


def raw(b, *, max_columns=None, verify=True):
    """构造一个单根表的未标准化 Y 词。verify 检查每个实地址及其付款父。"""
    f, codes = _forest(tuple(b))
    split = next((j for j, t in enumerate(f) if t.groups[0].anchor == 0), len(f))
    a = _Writer(bool(split), max_columns, codes)
    if split:
        due = a.start(1, 0, f[:split], {})
        if due:
            a.root(*due)
    if split < len(f):
        due = a.tokens(0, 0, f[split:], {})
        if due:
            a.root(*due)
    u = decode(a.W)
    if verify and wy.rows(u, check=False) != tuple(a.W):
        raise Inconsistent("原始 Y 没有复现指定的行父图")
    return u


def _plain(f, codes):
    out = [()]
    positions = {0: 0}

    def visit(f):
        for i, g, c in f:
            row = []
            positions[i] = len(out)
            for j, (p, a, w) in enumerate(g):
                _need(a is None or a == 0, "读回时遗留活动名字")
                if not j and not w[0] and a is None:
                    w = (0,) + w
                _need(p in positions and positions[p] < len(out), "付款父不可见")
                row.extend((positions[p], codes[k] if k else ()) for k in w)
            out.append(tuple(row))
            visit(c)

    visit(f)
    return tuple(out)


def _canonical(c):
    return tuple(
        tuple((p, height(x, h or Z)) for p, h in col)
        for x, col in enumerate(st.normalize(c))
    )


def _trim(u):
    """若两次底根间的首块在后方完整重写且首次只多一裸，取后一份。"""
    v = u.index(2, 2) if 2 in u[2:] else 0
    if (
        v >= 5
        and u[v - 1] == u[v - 2] + 1
        and 2 * v - 2 < len(u)
        and u[1 : v - 1] == u[v : 2 * v - 2]
        and u[2 * v - 2] > u[v - 1]
    ):
        return (1,) + u[v:]
    return u


def _strip(y, max_nodes, upper):
    """先用副词的首点定位闭高度。去掉的段不参与后文的父号。"""
    table = wy.rows(y, check=False)
    x = 0
    fees = []
    nums = []
    alphabet = {Z}
    while x < len(y):
        row = table[x]
        v = y[x]
        z = x + 1
        body = I
        if row:
            h, p = row[-1]
            j = wy.degree(h)
            if j > 0 and wy.root(h) == p and len(h) == 2 and row[0][1] == p:
                if (
                    z < len(y)
                    and y[z] == 2 * v - y[p]
                    and table[z] == ((row[0][0], x),) + row[1:]
                ):
                    end = z + 1
                    while end < len(y) and y[end] >= y[z]:
                        end += 1
                    u = tuple(m - y[z] + 1 for m in y[z:end])
                    body = _body_forest(u, max_nodes, upper)
                    z = end
                alphabet.update(((j - 1, body), (j, ())))
        fees.append(body)
        nums.append(v)
        x = z
    return tuple(nums), fees, sorted(alphabet)


class _Reader(gt._Reader):
    def __init__(self, y, max_nodes, upper):
        y, fees, vals = _strip(_trim(y), max_nodes, upper)
        self.codes = vals
        self.idx = {g: i for i, g in enumerate(vals)}
        self.fees = fees
        super().__init__(y, max_nodes)
        self.rows = wy.rows(y, check=False)
        # 同一数值的两个次列曾合成一个时，补出较短的前一棵。
        for i in range(len(y) - 3, 0, -1):
            m = i + 1
            if not self.ch[i] or self.ch[i][0] != m or not self.ch[m]:
                continue
            p = self.rows[i][0][1]
            if self.A[i][p][0][1] != p or self.y[m] != 2 * self.y[i] - self.y[p] - 1:
                continue
            cut = next(
                (
                    j
                    for j in self.ch[m]
                    if len(self.rows[j]) == 1 or self.rows[j][1][1] != m
                ),
                None,
            )
            if cut is not None and cut > m + 1:
                if max_nodes is not None and len(y) + cut - m > max_nodes:
                    raise BudgetExceeded("补回次列子树超过给定节点数")
                y = y[:m] + y[m:cut] + y[m:]
                self.fees[m:m] = self.fees[m:cut]
                super().__init__(y, max_nodes)
                self.rows = wy.rows(y, check=False)

    def _skip(self, x, q, d):
        """只消去逐行符合 G、M'、W 的首棵子树。"""
        k, body = self.codes[d]
        if not k or body:
            return 0
        h = wy.extend((), q, k)
        a = x + 1
        if (
            a + 2 >= len(self.y)
            or self.ch[x][:1] != [a]
            or self.ch[a] != [a + 1]
            or self.ch[a + 1] != [a + 2]
            or self.ch[a + 2]
        ):
            return 0
        g = self.rows[a]
        if len(g) < 2 or g[-1] != (h, x) or any(p != x for _, p in g):
            return 0
        if self.rows[a + 1] != ((g[0][0], a),) + g[1:]:
            return 0
        if self.rows[a + 2] != ((g[0][0], a + 1), (g[1][0], x)):
            return 0
        return 1

    def record(self, x, anchors, ids):
        groups = []
        last = None
        for p, g in groupby(self.rows[x], key=lambda pair: pair[1]):
            h = list(g)[-1][0]
            a = h[0][1]
            _need(a in anchors and p in ids, "记录访问了未登记的价格或父号")
            d = anchors[a]
            if not groups or groups[-1][1] != a:
                groups.append([ids[p], a, (d,)])
                last = p
        _need(last is not None, "记录不可为空")
        low = gt._value(self.A, self.P, last, a, 0)
        high = gt._value(self.A, self.P, last, a, self.codes[d][0])
        v = self.y[x] - sum(
            self.P[i].mass(self.A[x][i]) for i in range(last + 1, x) if self.A[x][i]
        )
        _need(low <= v <= high, "末笔超出所选价格区间")
        if self.ch[x]:
            _need(v == high, "有可见孩子的点应取上端")
            self.count(1)
            children, due = self.run(x, anchors, {**ids, x: x}, self._skip(x, a, d))
            return [[x, groups, children]], due
        n = v - low + 1
        self.count(n)
        due = (a, d, v == low) if d else None
        return [[x, [list(z) for z in groups], []] for _ in range(n)], due

    def run(self, p, anchors, ids, start=0):
        f = []
        due = None
        for x in self.ch[p][start:]:
            h = self.A[x][p]
            if self.y[x] == self.y[p] + 1 or h[0][1] != p:
                if due and due[0] == p:
                    _release(f, due, 0)
                sub, due = self.record(x, anchors, ids)
                f.extend(sub)
                continue
            j = wy.degree(h)
            d = self.idx[j - 1, self.fees[x]] if j else 0
            _need(len(h) == 2, "主列上有误用的复合地址")
            children = self.ch[x]
            kids = []
            pending = None
            skip = 0
            if j and children and self.A[children[0]][x] >= h:
                _need(self.fees[x] == I, "同一主列兼有闭副词与全接触")
                d = self.idx[j, ()]
                kids, pending = self.run(
                    x, {**anchors, p: d}, {**ids, x: x}, self._skip(x, p, d)
                )
            elif children:
                m = children[0]
                z = self.ch[m]
                new = {**anchors, p: d}
                if (
                    d
                    and self.y[m] == 2 * self.y[x] - self.y[p] - 1
                    and z
                    and len(self.rows[z[0]]) > 1
                    and self.rows[z[0]][1][1] == m
                ):
                    kids, pending = self.run(m, new, {**ids, x: x, m: x})
                    skip = 1
                if len(children) > skip:
                    tail, pending = self.run(x, new, {**ids, x: x}, skip)
                    kids.extend(tail)
            sub = _restore(kids, p, d)
            lowered = due and due[0] == p and d < due[1]
            if due and due[0] == p:
                if d < due[1]:
                    _release(f, due, d)
                else:
                    _need(d == due[1], "应结清的主价反而升高")
                due = None
                if not children and d:
                    continue
            if sub and all(g[0][1] is None and g[0][2] > (d,) for i, g, c in sub):
                copy = _rename(sub, x, ids[p])
                old = _preorder(f)
                large = _preorder(copy)
                if (
                    len(large) > len(old) or lowered and d and not self.codes[d][1]
                ) and large[: len(old)] == old:
                    f = copy
                    due = pending
                    continue
            self.count(1)
            f.append([x, [[ids[p], None, (d,)]], sub])
            due = pending
        if due and due[0] == p:
            _release(f, due, 0)
            due = None
        return f, due


def read_raw(u, *, max_nodes=None, upper=None):
    """从薄词解析出未作水平归约的静态父槽表。"""
    u = tuple(u)
    _need(u and u[0] == 1 and all(x > 1 for x in u[1:]), "需要单根词")
    _need(len(u) == 1 or u[1] == 2, "请先按根的底行分列")
    a = _Reader(u, max_nodes, normalize(u) if upper is None else upper)
    f, due = a.run(0, {0: 0}, {0: 0})
    _need(not due, "尚有末笔未支付")
    return _plain(f, a.codes)


def predict(y, *, check=True, max_nodes=None):
    """读 Y，得到闭高树的标准 BT 候选。每个分量都重新编写核验。"""
    y = tuple(y)
    out = []
    for part in blocks.split_y(y, check=check):
        b = _canonical(read_raw(thin(part), max_nodes=max_nodes, upper=part))
        if normalize(raw(b)) != part:
            raise Outside("解析所得的父表不能重现原始输入")
        out.append(b)
    b = blocks.pack_bt(out)
    if check and not bt_standard(b):
        raise Outside("输出不在真正的 BT 标准初段")
    return b


def invert(b, *, check=True, max_columns=None):
    """读 BT，按价格递归生成 Y，要求能按另一方向回到原式。"""
    b = tuple(b)
    terms = blocks.split_bt(b, check=check)
    y = blocks.pack_y(normalize(raw(t, max_columns=max_columns)) for t in terms)
    if check:
        if not wy.standard(y):
            raise Inconsistent("输出未通过原生 Y 的返回判据")
        if predict(y, check=False) != b:
            raise Inconsistent("从生成词恢复的父表不同")
    return y

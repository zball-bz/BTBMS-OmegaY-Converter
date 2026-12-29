"""容许反复引用分量首根的一槽树。输入字母为裸、闭内表、K₀、Δ。

本模块实现两个不同的有限递归。序数意义及解码覆盖范围见 first_name.md。
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import NamedTuple

from full import blocks
from full import weak_y as wy
from full.embedding import bt_standard
from full.fan import BudgetExceeded, Inconsistent
from full.normal_y import normalize
from full.ordinal_y import thin

from . import closed_forests as cf
from . import graded_trees as gt
from . import mixed_parents as mp
from .graded_trees import Outside, _need
from .reverse_all import decode

BARE = ()
I = (1, ((),))
K = (2, ())
L = (3, ())


def _letter(x, d):
    if not d:
        return ()
    if d[0] == 1:
        return cf.height(x, (0, d[1]))
    return letter(x, 2 if d == K else 3)


def _grade(x, h):
    if not h:
        return BARE
    if h == letter(x, 2):
        return K
    if h == letter(x, 3):
        return L
    degree, t = cf.key(x, h)
    _need(not degree and t, "不属于闭内表或早名")
    return (1, t)


def letter(x, d):
    """四字母试验的编号从 0 起。内部比较一律使用含内表的键。"""
    unit = (x, ())
    _need(0 <= d <= 3, "超出四种高度")
    return ((), ((unit,),), ((unit, (0, ())),), ((unit, unit),))[d]


class Edge(NamedTuple):
    i: int
    d: tuple
    kids: tuple[Edge, ...] = ()
    anchor: int | None = None


def _shape(b):
    _need(b and not b[0], "需要空首根")
    sub = [[] for c in b]
    for i in range(len(b) - 1, 0, -1):
        _need(len(b[i]) == 1, "非根列须只有一槽")
        p, h = b[i][0]
        d = _grade(i, h)
        _need(0 <= p < i, "父号超出单槽早名树")
        sub[p].append(Edge(i, d, tuple(reversed(sub[i])), 0 if not d else None))
    return tuple(reversed(sub[0]))


def _walk(ts) -> Iterator[Edge]:
    for t in ts:
        yield t
        yield from _walk(t.kids)


def _scan(ts, at_zero):
    # 到分量首根的实付款有两种方式，单独开 K，或借用已经达到 Δ 的主列。
    # 经 K 向下只能保留较低的入口。越过显式 K 后在下一层重新处理。
    selected = {}
    first = None

    def visit(sub, grant, blocked):
        nonlocal first
        for t in sub:
            if t.anchor is not None:
                continue
            if grant == K and t.d == L:
                visit(t.kids, K, True)
            elif grant and t.d == K:
                selected[t.i] = L
                visit(t.kids, K, blocked)
            else:
                selected[t.i] = t.d
                if first is None or t.d < first.d:
                    first = t
                stop = blocked or (at_zero and t.d == K)
                live = L if at_zero and not stop and t.d == L else None
                visit(t.kids, live, stop)

    visit(ts, None, False)
    _need(first is not None, "没有未定价的首字")
    return first, selected


def _probe(ts, i, q):
    for j, t in enumerate(ts):
        if t.i == i:
            return ts[:j] + (Edge(i, BARE, (), q),), j == len(ts) - 1 and not t.kids
        kids, last = _probe(t.kids, i, q)
        if last is not None:
            return ts[:j] + (t._replace(kids=kids),), last and j == len(ts) - 1
    return (), None


def _leading(ts):
    return next((i for i, t in enumerate(ts) if t.anchor is not None), len(ts))


class _Encoder(mp._Writer):
    def __init__(self, wrapper, max_columns):
        super().__init__(wrapper, max_columns)
        self.dests = {}
        self.paid = {}
        self.home = {2: 1, 1: 0}

    def start(self, p, at_zero, f, home):
        if len(self.W[p]) == 1 and any(
            t.anchor is None and (t.d == L or at_zero and t.d == K) for t in _walk(f)
        ):
            p = self.root(p, 0)
        return self.main(p, at_zero, f, home)

    def open(self, q, d, lift=False):
        x = self.root(q, 1)
        row = self.W[x]
        if d == K:
            m = self.put(((row[0][0], x),) + row[1:])
            j = self.put(((row[0][0], m), (row[1][0], 1)))
            self.paid[j] = self.dests[q]
        elif I < d < K:
            s = cf._body_word(d[1], self.max_columns)
            if self.max_columns is not None and len(self.W) + len(s) > self.max_columns:
                raise BudgetExceeded("附高内词超过列数预算")
            w = decode(self.W)
            a = 2 * w[-1] - w[q] - 1
            self.W = list(wy.rows(w + tuple(v + a for v in s), check=False))
        if lift and d != L:
            alt = self.put(((row[0][0], x),) + row[1:-1])
            return x, alt
        return x, x

    def finish(self, due):
        if due:
            _need(I <= due[1] <= K, "纯双宿主不能欠一枚结尾主列")
            self.open(*due)

    def cap(self, x, q, kids):
        if kids:
            t = kids[0]
            if t.anchor is None or (t.anchor, t.d) >= (q, L):
                return
        g = self.to(x, wy.extend((), q, 1))
        row = self.W[g]
        m = self.put(((row[0][0], g),) + row[1:])
        self.put(((row[0][0], m), (row[1][0], x)))

    def tokens(self, p, ts, home):
        j = _leading(ts)
        due = self.start(p, False, ts[:j], home)
        for t in ts[j:]:
            if due and due[0] >= p:
                self.finish(due)
            a = t.anchor
            _need(a is not None, "已定锚的孩子在前，未定锚的在后")
            x = self.to(p, wy.extend((), a, int(t.d == L)))
            if t.d == L:
                self.cap(x, a, t.kids)
            if t.kids:
                due = self.tokens(x, t.kids, home)
            else:
                due = (a, t.d) if I <= t.d <= K else None
        return due

    def main(self, q, at_zero, ts, home):
        if not ts:
            return None
        if at_zero:
            home = q
        self.dests[q] = home
        top, selected = _scan(ts, at_zero)
        d = top.d
        j = next(
            (i for i, t in enumerate(ts) if t.anchor is None and t.d == d), len(ts)
        )
        pre = ts[:j]

        def bind(f):
            return tuple(
                Edge(t.i, t.d, bind(t.kids), q if selected.get(t.i) == d else t.anchor)
                for t in f
            )

        if j == len(ts) or ts[j].i != top.i:
            z, last = _probe(pre, top.i, q)
            _need(last is not None, "探测位置不在所选前段中")
            _need(self.main(q, at_zero, z, home) is None, "探测末笔仍欠价")
            if last and d != L:
                due = (q, d)
            else:
                _, m = self.open(q, d, True)
                if at_zero:
                    self.home[m] = q
                due = self.main(m, at_zero, bind(pre), home)
        else:
            due = self.main(q, at_zero, pre, home)
        for t in ts[j:]:
            _need(t.anchor is None and t.d == d, "根层末段失序")
            if due and (
                due[0] > q or due[0] == q and (due[1] > d or not t.kids and d != L)
            ):
                self.finish(due)
            c = bind(t.kids)
            if d == L:
                x, _ = self.open(q, d)
                self.cap(x, q, c)
                due = self.tokens(x, c, home)
            else:
                k = next((i for i, z in enumerate(c) if z.anchor == 0), len(c))
                x, m = self.open(q, d, k > 0)
                due = self.tokens(m, c[:k], home)
                if k < len(c):
                    if due and due[0] >= x:
                        self.finish(due)
                    due = self.tokens(x, c[k:], home)
        return due

    def word(self, f, split):
        if split:
            self.finish(self.start(1, True, f[:split], 1))
        if split < len(f):
            self.finish(self.tokens(0, f[split:], 0))
        y = decode(self.W)
        for x, q in self.paid.items():
            if x + 1 < len(y) and y[x + 1] > 4:
                dest = q
                while dest > 1 and y[x + 1] <= y[dest]:
                    parent = self.home.get(dest, 2)
                    _need(0 < parent < dest, "虚根位置没有下降")
                    dest = parent
                row = self.W[x]
                self.W[x] = (row[0], (row[1][0], dest))
        y = decode(self.W)
        if wy.rows(y, check=False) != tuple(self.W):
            raise Inconsistent("首根早名没有恢复原有行父")
        return y


def raw(b, *, max_columns=None):
    ts = _shape(tuple(b))
    k = _leading(ts)
    return _Encoder(bool(k), max_columns).word(ts, k)


def _trim(y):
    # 先保留第二份确实把第一份最后一裸提高了的情形。
    v = y.index(2, 2) if 2 in y[2:] else 0
    if (
        v >= 4
        and 2 * v - 2 < len(y)
        and y[v - 1] == y[v - 2] + 1
        and y[1 : v - 1] == y[v : 2 * v - 2]
        and y[2 * v - 2] > y[v - 1]
    ):
        return (1,) + y[v:]
    return y


def _strip(y, max_nodes, upper):
    rows = wy.rows(y, check=False)
    out = []
    names = {}
    early = set()
    x = 0
    while x < len(y):
        i = len(out)
        out.append(y[x])
        r = rows[x]
        if r and x + 1 < len(y):
            h, p = r[-1]
            if (
                h == wy.extend((), p, 1)
                and r[0][1] == p
                and y[x + 1] == 2 * y[x] - y[p]
                and rows[x + 1] == ((r[0][0], x),) + r[1:]
                and x + 2 < len(y)
                and len(rows[x + 2]) == 2
                and rows[x + 2][0][1] == x + 1
                and rows[x + 2][1][1] < x
            ):
                names[i] = K
                if rows[x + 2][1][1] < p and x + 3 < len(y) and y[x + 3] > y[p]:
                    early.add(i)
                x += 2
            elif (
                h == wy.extend((), p, 1)
                and r[0][1] == p
                and y[x + 1] == 2 * y[x] - y[p]
                and rows[x + 1] == ((r[0][0], x),) + r[1:]
            ):
                j = x + 1
                k = j + 1
                while k < len(y) and y[k] >= y[j]:
                    k += 1
                names[i] = (
                    1,
                    cf._body_forest(
                        tuple(u - y[j] + 1 for u in y[j:k]), max_nodes, upper
                    ),
                )
                x = k - 1
        x += 1
    return tuple(out), names, early


def _release(ts, d):
    _need(ts, "没有要降价的末叶")
    x = ts[-1]
    if x.kids:
        new = x._replace(kids=_release(x.kids, d))
    else:
        new = x._replace(d=d)
    return ts[:-1] + (new,)


def _restore(ts, p):
    return tuple(
        Edge(t.i, t.d, _restore(t.kids, p), None if t.anchor == p else t.anchor)
        for t in ts
    )


def _preorder(ts, k=0):
    for t in ts:
        yield k, t.anchor, t.d
        yield from _preorder(t.kids, k + 1)


class _Parser(gt._Reader):
    def __init__(self, y, max_nodes):
        u, self.names, self.early = _strip(_trim(thin(y)), max_nodes, y)
        super().__init__(u, max_nodes)
        self.rows = wy.rows(u, check=False)
        self.alts = [()]

    def decide(self, first):
        """先按付款位置读，如不合再试另一种有序前缀解释。"""
        i = len(self.done)
        if i >= len(self.path):
            self.alts.append(self.done + (not first,))
            take = first
        else:
            take = self.path[i]
        self.done += (take,)
        return take

    def trees(self):
        while self.alts:
            self.path = self.alts.pop()
            self.done = ()
            self.used = 1
            try:
                ts, due = self.run(0, {0: BARE})
                if not due and ts and ts[0].d == BARE and ts[0].kids:
                    yield _build(ts[0].kids + ts[1:])
            except (ValueError, KeyError, IndexError):
                pass

    def skip(self, x, q):
        u = x + 1
        if (
            u + 2 >= len(self.y)
            or self.ch[x][:1] != [u]
            or self.ch[u] != [u + 1]
            or self.ch[u + 1] != [u + 2]
            or self.ch[u + 2]
        ):
            return 0
        r = self.rows[u]
        return int(
            len(r) >= 2
            and r[-1] == (wy.extend((), q, 1), x)
            and all(p == x for _, p in r)
            and self.rows[u + 1] == ((r[0][0], u),) + r[1:]
            and self.rows[u + 2] == ((r[0][0], u + 1), (r[1][0], x))
        )

    def run(self, p, book, start=0):
        ts = ()
        due = None
        for x in self.ch[p][start:]:
            self.count(1)
            h = self.A[x][p]
            _need(len(h) == 2, "子树没有直接的单根地址")
            a = wy.root(h)
            if self.y[x] == self.y[p] + 1 or a != p:
                if due and due[0] == p:
                    ts = _release(ts, BARE)
                _need(a in book, "旧锚不在本次登记中")
                d = book[a]
                if d == L and not wy.degree(h):
                    d = K
                _need(wy.degree(h) == int(d == L), "接触次数越界")
                children, due = self.run(x, book, self.skip(x, a) if d == L else 0)
                if not self.ch[x] and I <= d <= K:
                    due = (a, d)
                ts += (Edge(x, d, children, a),)
                continue
            j = wy.degree(h)
            _need(j <= 1, "主列超过首次")
            z = self.ch[x]
            m = z[0] if z else None
            d = BARE if not j else self.names.get(x, I)
            kids = ()
            pending = None
            alias = False
            if j and z and self.A[m][x] >= h:
                d = L
                kids, pending = self.run(x, {**book, p: d}, self.skip(x, p))
            elif z:
                n = self.ch[m]
                alias = bool(
                    j
                    and self.y[m] == 2 * self.y[x] - self.y[p] - 1
                    and n
                    and len(self.rows[n[0]]) > 1
                    and self.rows[n[0]][1][1] == m
                )
                if alias:
                    kids, pending = self.run(m, {**book, p: d})
                if len(z) > int(alias):
                    tail, pending = self.run(x, {**book, p: d}, int(alias))
                    kids += tail
            sub = _restore(kids, p)
            lowered = False
            possible = due and due[0] == p and (d < due[1] or due[1] == d == K)
            if due and due[0] == p and not (due[1] == K and d == L):
                lowered = d < due[1] or d == due[1] == K and x in self.early
                _need(d <= due[1], "末笔需要更高的价")
                if d < due[1]:
                    ts = _release(ts, d)
                due = None
                if not z and d:
                    continue
            if I <= d < K and z and any(v in self.early for v in self.ch[m]):
                lowered = False
            if (
                (not d or possible)
                and sub
                and all(t.anchor is None and t.d > d for t in sub)
            ):
                old = tuple(_preorder(ts))
                new = tuple(_preorder(sub))
                if (
                    len(new) > len(old)
                    and new[: len(old)] == old
                    and (not d or self.decide(lowered))
                ):
                    ts = sub
                    due = pending
                    continue
            ts += (Edge(x, d, sub),)
            due = pending
        if due and due[0] == p:
            ts = _release(ts, BARE)
            due = None
        return ts, due


def _build(ts):
    cols = [()]

    def visit(f, p):
        for t in f:
            _need(t.anchor in (None, 0), "仍有悬空的首根标记")
            x = len(cols)
            cols.append(((p, _letter(x, t.d)),))
            visit(t.kids, x)

    visit(ts, 0)
    return tuple(cols)


def _read(part, max_nodes=None):
    a = _Parser(part, max_nodes)
    for t in a.trees():
        try:
            if bt_standard(t) and normalize(raw(t)) == part:
                return t
        except (ValueError, IndexError, KeyError):
            pass
    raise Outside("没有子树解析能还原输入")


def _one_y(part, max_nodes):
    b = _read(part, max_nodes)
    _need(any(e.d == K for e in _walk(_shape(b))), "没有首根早名")
    return b


def predict(y, *, check=True, max_nodes=None):
    """Y 到 BT。这里只收实际用到 K 的分量。"""
    pieces = blocks.split_y(tuple(y), check=check)
    b = blocks.pack_bt(_one_y(t, max_nodes) for t in pieces)
    if check and not bt_standard(b):
        raise Outside("不满足原生可达性")
    return b


def invert(b, *, check=True, max_columns=None):
    """BT 到 Y，独立运行反向读法核验。"""
    b = tuple(b)
    out = []
    for t in blocks.split_bt(b, check=check):
        _need(any(e.d == K for e in _walk(_shape(t))), "没有首根早名")
        y = normalize(raw(t, max_columns=max_columns))
        if check and _read(y) != t:
            raise Inconsistent("首根早名读写不一致")
        out.append(y)
    u = blocks.pack_y(out)
    if check and not wy.standard(u):
        raise Inconsistent("原生 Y 标准性失败")
    return u

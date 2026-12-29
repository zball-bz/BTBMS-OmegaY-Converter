"""混合父列表的试验互译。可用裸槽及任意 J_d(x)=Δ_x^(d-1)I_x。

英文接口沿用同目录约定。predict 读标准 Y，invert 读标准 BT。
只依赖两边原生算法及静态表标准化，不按对照表试搜。见 mixed_parents.md。
"""

from __future__ import annotations

from collections.abc import Iterator
from itertools import groupby
from typing import NamedTuple

from full import blocks, palette
from full import weak_y as wy
from full.embedding import bt_standard
from full.fan import BudgetExceeded, Inconsistent
from full.normal_y import normalize
from full.ordinal_y import thin

from . import graded_trees as gt
from .column_words import _canonical
from .graded_trees import Outside, _need
from .reverse_all import decode, successor


# 一个尚未读过的同父段存成 (原父号, None, 次数串)。
# 已标记时存成 (原父号, 实根号, 单个次数)，其中 0 表示低端。
class Fee(NamedTuple):
    parent: int
    anchor: int | None
    value: int | tuple[int, ...]


class Tree(NamedTuple):
    x: int
    groups: tuple[Fee, ...]
    children: tuple[Tree, ...]


def _forest(b):
    _need(b and not b[0], "单根分量没有空根")
    _need(palette.standard(palette.encode(b)), "未通过高度表的标准性检查")
    sub = [[] for _ in b]
    for x in range(len(b) - 1, 0, -1):
        records = []
        for p, block in groupby(b[x], key=lambda e: e[0]):
            word = []
            for _, h in block:
                k = palette.rank_letter(x, h)
                _need(not k or k % 2, "这里只收裸槽和 J 型高度")
                word.append((k + 1) // 2)
            if not records and word[0] == 0:
                if len(word) == 1:
                    records.append(Fee(p, 0, 0))
                    continue
                word = word[1:]
            records.append(Fee(p, None, tuple(word)))
        _need(records, "分量内部出现空根")
        sub[records[0].parent].append(Tree(x, tuple(records), tuple(reversed(sub[x]))))
    return tuple(reversed(sub[0]))


def _walk(f) -> Iterator[Tree]:
    for t in f:
        yield t
        yield from _walk(t.children)


def _last(f):
    while f[-1].children:
        f = f[-1].children
    return f[-1]


def _scan(r, forest):
    """初段已有价的组不参加寻小。第一笔未结费用的父仍可见时，本列才加入。"""
    active = {r}
    chosen = {}
    best = None
    for t in _walk(forest):
        for j, (p, a, v) in enumerate(t.groups):
            if a is not None:
                continue
            if p in active:
                active.add(t.x)
                chosen[t.x] = j
                if best is None or v[0] < best[0]:
                    best = v[0], t, j
            break
    _need(best is not None, "本层没有可见的未定价记录")
    return chosen, best


def _mark(f, chosen, q, d):
    out = []
    for i, g, c in f:
        if i in chosen:
            j = chosen[i]
            p, _, word = g[j]
            if word[0] == d:
                # 换父后即使还有续槽，也要保留早阶段的名。下一轮可能改变付款点。
                part = ()
                if j or len(word) == 1:
                    part += (Fee(p, q, d),)
                if len(word) > 1:
                    part += (Fee(p, None, word[1:]),)
                g = g[:j] + part + g[j + 1 :]
        out.append(Tree(i, g, _mark(c, chosen, q, d)))
    return tuple(out)


def _cut(f, target, j, q):
    for a, (i, g, c) in enumerate(f):
        if i == target:
            p, _, w = g[j]
            leaf = Tree(i, g[:j] + (Fee(p, q, 0),), ())
            last = a + 1 == len(f) and not c and j + 1 == len(g) and len(w) == 1
            return f[:a] + (leaf,), last
        child, last = _cut(c, target, j, q)
        if last is not None:
            return f[:a] + (Tree(i, g, child),), last and a + 1 == len(f)
    return (), None


class _Writer:
    def __init__(self, wrapper, max_columns):
        self.W = list(wy.rows((1, 2) if wrapper else (1,)))
        self.max_columns = max_columns

    def put(self, row):
        if self.max_columns is not None and len(self.W) >= self.max_columns:
            raise BudgetExceeded("生成词超过给定的列数")
        self.W.append(tuple(row))
        return len(self.W) - 1

    def to(self, p, stop):
        h = ()
        u = []
        while h < stop:
            v = successor(self.W[p], p, h)
            _need(h < v <= stop, "目标不在父列的可用表中")
            u.append((v, p))
            h = v
        return self.put(u)

    def root(self, q, d):
        return self.to(q, wy.extend((), q, d))

    def renew(self, q, d):
        f = self.root(q, d)
        if not d:
            return f
        m = self.root(q, d - 1)
        self.W[m] = ((self.W[m][0][0], f),) + self.W[m][1:]
        return m

    def vector(self, t, positions, *, low=False):
        """从各个实际付款点顺次取行。low 只降低最后一组。"""
        out = []
        prev = ()
        for j, (p, a, d) in enumerate(t.groups):
            _need(a is not None and p in positions, "未标价或缺少实父")
            b = positions[p]
            if j and j == len(t.groups) - 1 and not d:
                b = positions.get(("keep", t.x, p, a), b)
            level = 0 if low and j + 1 == len(t.groups) else max(0, d - 1)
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
        due = self.run(p, r, ts[:j], pos)
        while j < len(ts):
            if due and due[0] >= p:
                self.root(*due)
                due = None
            t = ts[j]
            high = self.vector(t, pos)
            if t.children:
                child = self.put(high)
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
            if last:
                due = (q, d) if d else None
            else:
                m = self.renew(q, d)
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
            tail = t.children
            stop = next(
                (i for i, s in enumerate(tail) if s.groups[0].anchor == 0), len(tail)
            )
            if stop:
                m = self.renew(q, d)
                owner = m - 1 if d else m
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
    f = _forest(tuple(b))
    split = next((j for j, t in enumerate(f) if t.groups[0].anchor == 0), len(f))
    a = _Writer(bool(split), max_columns)
    if split:
        due = a.run(1, 0, f[:split], {})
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


# 以下读入临时森林。记录的第三个分量统一用元组包裹，以便补回同父的段首字。
def _rename(ts, src, dst):
    return [
        [x, [[dst if p == src else p, a, w] for p, a, w in g], _rename(kids, src, dst)]
        for x, g, kids in ts
    ]


def _restore(ts, q, d, hidden=frozenset()):
    out = []
    for x, groups, c in ts:
        opened = False
        g = []
        for p, a, word in groups:
            if opened or p in hidden or a is not None and a != q:
                g.append([p, a, word])
            else:
                if a is None and word[0] <= d:
                    word = (d,) + word
                g.append([p, None, word])
                opened = True
        out.append([x, g, _restore(c, q, d, hidden if opened else hidden | {x})])
    return out


def _preorder(f):
    out = []
    positions = {}

    def visit(f, depth):
        for i, g, c in f:
            positions[i] = len(positions) + 1
            for j, (p, a, w) in enumerate(g):
                for k, v in enumerate(w):
                    out.append((depth, bool(j or k), positions.get(p, -p), a, v))
            visit(c, depth + 1)

    visit(f, 0)
    return tuple(out)


def _release(f, due, d):
    _need(due[2] and f, "末次降级没有对应的低端")
    t = f[-1]
    while t[2]:
        t = t[2][-1]
    last = t[1][-1]
    last[2] = last[2][:-1] + (d,)


def _plain(f):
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
                row.extend((positions[p], (2 * k - 1,) if k else ()) for k in w)
            out.append(tuple(row))
            visit(c)

    visit(f)
    return tuple(out)


class _Reader(gt._Reader):
    def __init__(self, y, max_nodes):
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
                super().__init__(y, max_nodes)
                self.rows = wy.rows(y, check=False)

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
        high = gt._value(self.A, self.P, last, a, max(0, d - 1))
        v = self.y[x] - sum(
            self.P[i].mass(self.A[x][i]) for i in range(last + 1, x) if self.A[x][i]
        )
        _need(low <= v <= high, "末笔超出所选价格区间")
        if self.ch[x]:
            _need(v == high, "有可见孩子的点应取上端")
            self.count(1)
            children, due = self.run(x, anchors, {**ids, x: x})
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
            d = wy.degree(h)
            _need(len(h) == 2, "主列上有误用的复合地址")
            children = self.ch[x]
            kids = []
            pending = None
            skip = 0
            if children:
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
                if len(large) > len(old) and large[: len(old)] == old:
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


def read_raw(u, *, max_nodes=None):
    """从薄词解析出未作水平归约的静态父槽表。"""
    u = tuple(u)
    _need(u and u[0] == 1 and all(x > 1 for x in u[1:]), "需要单根词")
    _need(len(u) == 1 or u[1] == 2, "请先按根的底行分列")
    a = _Reader(u, max_nodes)
    f, due = a.run(0, {0: 0}, {0: 0})
    _need(not due, "尚有末笔未支付")
    return _plain(f)


def predict(y, *, check=True, max_nodes=None):
    """读 Y，得到裸及 J_d 高度的标准 BT 候选。每个分量都重新编写核验。"""
    y = tuple(y)
    out = []
    for part in blocks.split_y(y, check=check):
        b = _canonical(read_raw(thin(part), max_nodes=max_nodes))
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

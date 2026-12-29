"""各列可有多槽、列内同父的 J_d 和裸槽。研究算法，详见 column_words.md。

两个方向分别作原生 Y 标准化和静态 BT 归约。每个输出可回代核实；
尚未由有限子序的严格性推出在全部标准词中的秩相同。
"""

from __future__ import annotations

from dataclasses import dataclass

from full import blocks, palette
from full import weak_y as wy
from full.embedding import bt_standard
from full.fan import Inconsistent
from full.normal_y import normalize
from full.ordinal_y import thin
from low import static_norm as st

from . import graded_trees as gt
from .graded_trees import Outside, _need
from .j_trees import price


@dataclass
class Branch:
    word: tuple[int, ...]
    below: tuple[Branch, ...] = ()
    anchor: int | None = None

    @property
    def head(self):
        return self.word[0]

    @property
    def grade(self):
        return self.head

    @property
    def children(self):
        return self.below


def _initial(b):
    _need(b and not b[0], "需要一棵单根树")
    _need(palette.standard(palette.encode(b)), "未通过高度表的标准性检查")
    sub = [[] for _ in b]
    for i in range(len(b) - 1, 0, -1):
        c = b[i]
        _need(c, "非首列不应为空根")
        p = c[0][0]
        _need(all(t == p for t, _ in c), "每列只处理同一个父号")
        fees = tuple(len(h) for _, h in c)
        _need(
            all(not h or h == price(len(h), i) for _, h in c), "仅支持裸槽和正次数 J_d"
        )
        # 预留最低的普通单位。单裸列写为初始标记。
        active = fees == (0,)
        word = fees[1:] if fees[0] == 0 and not active else fees
        sub[p].append(Branch(word, tuple(reversed(sub[i])), 0 if active else None))
    return tuple(reversed(sub[0]))


def _min(ts):
    return min(
        (
            n
            for e in ts
            if e.anchor is None
            for n in (e.head, _min(e.below))
            if n is not None
        ),
        default=None,
    )


def _mark(ts, q, d):
    out = []
    for t in ts:
        if t.anchor is not None:
            out.append(t)
            continue
        w = t.word
        a = None
        if t.head == d:
            # 同一笔在升层时消耗。价串用尽才改成旧名标记。
            if len(w) > 1:
                w = w[1:]
            else:
                a = q
        out.append(Branch(w, _mark(t.below, q, d), a))
    return tuple(out)


def _probe(ts, q, d):
    for i, t in enumerate(ts):
        if t.anchor is not None:
            continue
        if t.head == d:
            return ts[:i] + (Branch((0,), (), q),), i == len(
                ts
            ) - 1 and not t.below and len(t.word) == 1
        if _min(t.below) == d:
            z, last = _probe(t.below, q, d)
            return ts[:i] + (Branch(t.word, z),), last and i == len(ts) - 1
    raise Inconsistent("未找到待探测的价格")


class _Writer(gt._Writer):
    def pair(self, q, d):
        # 次数零只插一列，保留 (q,0) 作为后段的共同最低行。
        return super().pair(q, d) if d else self.root(q, 0)

    def run(self, q, ts):
        if not ts:
            return None
        d = _min(ts)
        _need(d is not None, "根层全是已结项")
        k = next(
            (i for i, t in enumerate(ts) if t.anchor is None and t.word == (d,)),
            len(ts),
        )
        older = ts[:k]
        if _min(older) == d:
            j = next(
                i
                for i, t in enumerate(older)
                if t.anchor is None and (t.head == d or _min(t.below) == d)
            )
            if older[j].head == d:
                # 同父续槽在根层开价，切口恰在本列以前。
                due = self.run(q, older[:j])
                if due and due[0] >= q:
                    self.root(*due)
                last = False
            else:
                first, last = _probe(older, q, d)
                _need(self.run(q, first) is None, "有尚未结清的前段")
            if last:
                due = (q, d) if d else None
            else:
                m = self.pair(q, d)
                due = self.run(m, _mark(older, q, d))
        else:
            due = self.run(q, older)
        for t in ts[k:]:
            _need(t.anchor is None and t.word == (d,), "根层尾组不合")
            if due and (due[0] > q or due[0] == q and (due[1] > d or not t.below)):
                self.root(*due)
            c = t.below
            j = next((i for i, u in enumerate(c) if u.anchor == 0), len(c))
            if j:
                m = self.pair(q, d)
                f = m - 1 if d else m
                due = self.tokens(m, _mark(c[:j], q, d))
            else:
                f = self.root(q, d)
                due = None
            if j < len(c):
                if due and due[0] >= f:
                    self.root(*due)
                due = self.tokens(f, c[j:])
        return due


def raw(b, *, max_columns=None):
    """单根表的原始 Y 表示，根下有强孩子时先插 2。"""
    ts = _initial(tuple(b))
    split = next((i for i, t in enumerate(ts) if t.anchor == 0), len(ts))
    w = _Writer(max_columns, bool(split))
    if split:
        due = w.run(1, ts[:split])
        if due:
            w.root(*due)
    if split < len(ts):
        due = w.tokens(0, ts[split:])
        if due:
            w.root(*due)
    return tuple(w.y)


def _restore(ts, q, d):
    out = []
    for t in ts:
        if t.anchor is not None and t.anchor != q:
            out.append(t)
            continue
        new = t.word if t.anchor == q or t.head > d else (d,) + t.word
        out.append(Branch(new, _restore(t.below, q, d)))
    return tuple(out)


def _traverse(ts, depth=0):
    for t in ts:
        for i, d in enumerate(t.word):
            yield depth, i, t.anchor, d
        yield from _traverse(t.below, depth + 1)


def _cross(older, ts, d):
    if not ts or any(t.anchor is not None or t.word <= (d,) for t in ts):
        return False
    old = tuple(_traverse(older))
    new = tuple(_traverse(ts))
    return len(new) > len(old) and new[: len(old)] == old


def _release(ts, due, d):
    _need(ts and due[2], "没有可重定次的末叶")
    tail = ts[-1]
    while tail.below:
        tail = tail.below[-1]
    tail.word = (d,)


class _Reader(gt._Reader):
    def run(self, p, anchors):
        f = []
        due = None
        for x in self.ch[p]:
            h = self.A[x][p]
            _need(h, "缺少首父事件")
            bare = self.y[x] == self.y[p] + 1
            if due and due[0] == p and (bare or h[0][1] != p):
                _release(f, due, 0)
                due = None
            if bare:
                sub, due = self.run(x, anchors)
                self.count(1)
                f.append(Branch((0,), sub, 0))
                continue
            if h[0][1] != p:
                a, d, L, X = self._interval(p, self.y[x], anchors)
                if self.ch[x]:
                    _need(self.y[x] == X, "带子树的标记没有取满")
                    sub, due = self.run(x, anchors)
                    self.count(1)
                    f.append(Branch((d,), sub, a))
                else:
                    n = self.y[x] - L + 1
                    self.count(n)
                    f.extend(Branch((d,), (), a) for _ in range(n))
                    due = (a, d, self.y[x] == L) if d else None
                continue
            _need(len(h) == 2, "新开的主列地址有额外后缀")
            d = wy.degree(h)
            kids = self.ch[x]
            inside = []
            pending = None
            if kids:
                m = kids[0]
                rest = kids
                if d and self.y[m] > self.y[x] + 1:
                    _need(self.y[m] == 2 * self.y[x] - self.y[p] - 1, "次列数值不符")
                    inside, pending = self.run(m, {**anchors, p: d})
                    inside = list(inside)
                    rest = kids[1:]
                elif not d:
                    inside, pending = self.run(x, {**anchors, p: d})
                    rest = ()
                for j in rest:
                    _need(self.y[j] == self.y[x] + 1, "主列的额外孩子不止底行")
                    sub, pending = self.run(j, anchors)
                    self.count(1)
                    inside.append(Branch((0,), sub, 0))
            restored = _restore(inside, p, d)
            if due and due[0] == p:
                if d < due[1]:
                    _release(f, due, d)
                else:
                    _need(d == due[1], "末标上升")
                due = None
                if not kids and d:
                    continue
            if _cross(f, restored, d):
                f = list(restored)
                due = pending
                continue
            self.count(1)
            f.append(Branch((d,), restored))
            due = pending
        if due and due[0] == p:
            _release(f, due, 0)
            due = None
        return tuple(f), due


def _table(f):
    b = [()]

    def visit(p, ts):
        for t in ts:
            _need(t.anchor in (None, 0), "遗留未消去的内部名字")
            h = t.word
            if not h[0] and t.anchor != 0:
                h = (0,) + h
            i = len(b)
            b.append(tuple((p, (2 * k - 1,) if k else ()) for k in h))
            visit(i, t.below)

    visit(0, f)
    return tuple(b)


def read_raw(y, *, max_nodes=None):
    """完整读入薄词，把开头的根分列也读成一枚真实裸点。返回未经 BT 归约的表。"""
    y = tuple(y)
    _need(y and y[0] == 1 and all(v > 1 for v in y[1:]), "需要非空单根分量")
    _need(len(y) == 1 or y[1] == 2, "须先对根作底行分列")
    f, due = _Reader(y, max_nodes).run(0, {})
    _need(not due, "入口留有未清项")
    return _table(f)


def _canonical(c):
    return palette.decode(
        tuple(tuple((p, k[0] if k else 0) for p, k in col) for col in st.normalize(c))
    )


def predict(y, *, check=True, max_nodes=None):
    """从标准 Y 直接求同父列候选，逐分量回写核验。"""
    y = tuple(y)
    out = []
    for z in blocks.split_y(y, check=check):
        b = _canonical(read_raw(thin(z), max_nodes=max_nodes))
        if normalize(raw(b)) != z:
            raise Outside("不满足同父列读回公式")
        out.append(b)
    b = blocks.pack_bt(out)
    if check and not bt_standard(b):
        raise Inconsistent("所得 BT 不在标准初段")
    return b


def invert(b, *, check=True, max_columns=None):
    """从每列同父的 J_d 表反编译 Y。默认也要求从 Y 恢复原件。"""
    b = tuple(b)
    terms = blocks.split_bt(b, check=check)
    y = blocks.pack_y(normalize(raw(z, max_columns=max_columns)) for z in terms)
    if check:
        if not wy.standard(y):
            raise Inconsistent("生成的 Y 未通过标准性")
        if predict(y, check=False) != b:
            raise Inconsistent("同父列的解码没有返回原件")
    return y

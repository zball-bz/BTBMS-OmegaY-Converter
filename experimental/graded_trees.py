"""裸边及每条正边一笔 J_d 的混合树。见 graded_trees.md。

按树上的最小次数递归写 Y，再按原生 Y 的首父树解析。
两套算法都不调用全次数收费猜想。子集内保序仍不蕴含完整秩相等。
"""

from __future__ import annotations

from dataclasses import dataclass

from full import blocks, palette
from full import weak_y as wy
from full.embedding import bt_standard
from full.fan import BudgetExceeded, Inconsistent
from full.normal_y import normalize
from full.ordinal_y import thin

from .j_trees import price


class Outside(ValueError):
    """输入不在本子语言，或一项语法检验失败。"""


def _need(p, reason):
    if not p:
        raise Outside(reason)


@dataclass(frozen=True)
class Node:
    grade: int
    children: tuple[Node, ...] = ()
    # None 表示尚待处理的正次数。已经指定实根时，0 次数表示前段末尾的探测位置。
    anchor: int | None = None

    def key(self):
        return self.grade, tuple(t.key() for t in self.children)


def _sorted(items):
    last = None
    for item in items:
        k = item.key()
        if last is not None and last < k:
            return False
        last = k
    return True


def shape(b):
    """检查单个分量，返回树根的所有孩子。"""
    _need(b and b[0] == (), "每个分量须从空根开始")
    path = [0]
    children = [[] for _ in b]
    for x, c in enumerate(b[1:], 1):
        _need(len(c) == 1, "只处理每个非根列恰有一笔的树")
        p, h = c[0]
        d = len(h)
        _need(not d or h == price(d, x), "正槽高应为双宿主若干列后接一列单宿主")
        while path and path[-1] != p:
            path.pop()
        _need(path, "父号不在最右链上")
        path.append(x)
        children[p].append(x)
    _need(palette.standard(palette.encode(b)), "单槽高度表不满足原生返回上界")
    trees = [None] * len(b)
    for x in reversed(range(len(b))):
        kids = tuple(trees[j] for j in children[x])
        _need(_sorted(kids), "兄弟子树须按先序词不增")
        if not x:
            return kids
        d = len(b[x][0][1])
        trees[x] = Node(d, kids, None if d else 0)


def assemble(forest):
    """把带等级的单根树写成原生 BT，父号按先序重建。"""
    b = [()]

    def visit(p, ts):
        for node in ts:
            _need(node.anchor is None and node.grade >= 0, "尚有未结清的标记")
            i = len(b)
            b.append(((p, price(node.grade, i) if node.grade else ()),))
            visit(i, node.children)

    visit(0, forest)
    return tuple(b)


def _min_grade(ts):
    return min(
        (
            z
            for t in ts
            if t.anchor is None
            for z in (t.grade, _min_grade(t.children))
            if z is not None
        ),
        default=None,
    )


def _marked(ts, q, d):
    return tuple(
        Node(
            t.grade,
            _marked(t.children, q, d) if t.anchor is None else t.children,
            q if t.anchor is None and t.grade == d else t.anchor,
        )
        for t in ts
    )


def _probe(ts, q, d):
    """首次出现次数 d 处截短，原节点换作只到 (q,0) 的探测叶。"""
    out = []
    for i, t in enumerate(ts):
        if t.anchor is None and t.grade == d:
            out.append(Node(0, (), q))
            return tuple(out), (i == len(ts) - 1 and not t.children)
        if t.anchor is None and _min_grade(t.children) == d:
            kids, terminal = _probe(t.children, q, d)
            out.append(Node(t.grade, kids, t.anchor))
            return tuple(out), (terminal and i == len(ts) - 1)
        out.append(t)
    raise Inconsistent("未找到应当存在的最低次数")


def _value(A, P, p, q, d):
    """直付到 h=(q,d) 的数。若 h 不在第 p 列的可用表中则拒绝。"""
    h = wy.extend((), q, d)
    tail = P[p].mass(h)
    return (
        1
        + tail
        + sum(P[i].mass(min(k, P[i].floor(h))) for i, k in enumerate(A[p]) if k)
    )


class _Writer:
    def __init__(self, max_columns, wrapper):
        self.max_columns = max_columns
        self.y = []
        self.A = []
        self.P = []
        self.put(1)
        if wrapper:
            self.put(2)

    def put(self, value):
        i = len(self.y)
        if self.max_columns is not None and i >= self.max_columns:
            raise BudgetExceeded("混合次数树的展开超过给定列数")
        c = wy._read(self.P, value)
        self.A.append(c)
        self.P.append(wy._profile(self.P, c, value))
        self.y.append(value)
        return i

    def cost(self, p, q, d):
        return _value(self.A, self.P, p, q, d)

    def root(self, q, d):
        return self.put(self.cost(q, q, d))

    def pair(self, q, d):
        f = self.root(q, d)
        # 次列仅底行改付给 f，最高行减一次，其余仍向 q 付。
        return self.put(2 * self.y[f] - self.y[q] - 1)

    def tokens(self, p, ts):
        """一整棵树在目前已登记的词段内，用真正的实位置上下界直接写数。"""
        i = next((j for j, t in enumerate(ts) if t.anchor is not None), len(ts))
        due = self.run(p, ts[:i])
        while i < len(ts):
            if due is not None and due[0] >= p:
                self.root(*due)
                due = None
            t = ts[i]
            a = t.anchor
            _need(a is not None, "标记段内含未处理的大次数")
            top = self.cost(p, a, max(0, t.grade - 1))
            if t.children:
                child = self.put(top)
                due = self.tokens(child, t.children)
                i += 1
            else:
                j = i + 1
                while j < len(ts) and ts[j] == t:
                    j += 1
                low = self.cost(p, a, 0)
                count, rest = divmod(j - i, top - low + 1)
                for _ in range(count):
                    self.put(top)
                if rest:
                    self.put(low + rest - 1)
                due = (a, t.grade) if t.grade else None
                i = j
        return due

    def run(self, q, ts):
        if not ts:
            return None
        d = _min_grade(ts)
        _need(d is not None, "顶层缺少实次数")
        k = next(
            (i for i, t in enumerate(ts) if t.anchor is None and t.grade == d), len(ts)
        )
        before = ts[:k]
        if _min_grade(before) == d:
            first, last = _probe(before, q, d)
            if self.run(q, first) is not None:
                raise Inconsistent("探测位置之前尚有未结项")
            if last:
                due = (q, d)
            else:
                m = self.pair(q, d)
                due = self.run(m, _marked(before, q, d))
        else:
            due = self.run(q, before)
        for t in ts[k:]:
            _need(t.grade == d and t.anchor is None, "根层末段次数不一致")
            if due is not None and (
                due[0] > q or due[0] == q and (due[1] > d or not t.children)
            ):
                self.root(*due)
            # 裸孩子直接挂在本主列上。有正价孩子时才需要次列。
            children = t.children
            split = next(
                (i for i, t in enumerate(children) if t.anchor == 0), len(children)
            )
            if split:
                m = self.pair(q, d)
                f = m - 1
                due = self.tokens(m, _marked(children[:split], q, d))
            else:
                f = self.root(q, d)
                due = None
            if split < len(children):
                if due and due[0] >= f:
                    self.root(*due)
                due = self.tokens(f, children[split:])
        return due


def raw(b, *, max_columns=None):
    """单根原始词，首次在根处分列。便于再作其它拼接和原生正规化。"""
    ts = shape(b)
    if not ts:
        return (1,)
    split = next((i for i, t in enumerate(ts) if t.anchor == 0), len(ts))
    a = _Writer(max_columns, bool(split))
    if split:
        debt = a.run(1, ts[:split])
        if debt:
            a.root(*debt)
    if split < len(ts):
        debt = a.tokens(0, ts[split:])
        if debt:
            a.root(*debt)
    return tuple(a.y)


def _code(b, max_columns):
    if any(not c[0][1] for c in b[1:]):
        return normalize(raw(b, max_columns=max_columns))
    ts = shape(b)
    k = next((i for i, t in enumerate(ts) if t.children), None)
    if k is None:
        return (1,) + tuple(t.grade + 2 for t in ts)
    head = (1,) + tuple(t.grade + 2 for t in ts[: k + 1]) + (ts[k].grade + 3, 2)
    w = raw(b, max_columns=max_columns)
    return head + w[2:]


class _Reader:
    def __init__(self, y, max_nodes):
        self.y = y
        self.max_nodes = max_nodes
        self.used = 1
        self.A, self.P = wy._unpack(y + (1,), False)
        self.ch = [[] for _ in y]
        stack = []
        for i, v in enumerate(y):
            while stack and y[stack[-1]] >= v:
                stack.pop()
            if stack:
                self.ch[stack[-1]].append(i)
            stack.append(i)

    def count(self, n):
        self.used += n
        if self.max_nodes is not None and self.used > self.max_nodes:
            raise BudgetExceeded("还原树或重写前使用的临时树超过给定节点数")

    def _interval(self, p, v, anchors):
        best = None
        for a, d in anchors.items():
            if a >= p:
                continue
            try:
                lo = _value(self.A, self.P, p, a, 0)
                high = _value(self.A, self.P, p, a, max(0, d - 1))
            except ValueError:
                continue
            if lo <= v <= high:
                _need(best is None, "多个价格区间相交")
                best = a, d, lo, high
        _need(best is not None, "数字不在可用的标记区间")
        return best

    @staticmethod
    def _rewrite(before, inside, d):
        # 重写必须从头重做被探测的全部材料，且至少多走一个位置。
        def items(f, depth=1):
            for grade, children in f:
                yield depth, grade
                yield from items(children, depth + 1)

        if any(k <= d for k, c in inside):
            return False
        old = tuple(items(before))
        new = tuple(items(inside))
        return len(new) > len(old) and new[: len(old)] == old

    def run(self, q, anchors):
        f = []
        due = None
        for i in self.ch[q]:
            h = self.A[i][q]
            _need(h, "首父无行")
            kids = self.ch[i]
            if self.y[i] == self.y[q] + 1:
                self.count(1)
                sub, due = self.run(i, anchors)
                f.append([0, sub])
                continue
            if h[0][1] != q:
                # 旧名。复合地址也可能以本列为末根，只按首根判断。
                a, d, lo, high = self._interval(q, self.y[i], anchors)
                if kids:
                    _need(self.y[i] == high, "有孩子的标记必须取上端")
                    self.count(1)
                    sub, due = self.run(i, anchors)
                    f.append([d, sub])
                else:
                    n = self.y[i] - lo + 1
                    self.count(n)
                    f.extend([d, ()] for _ in range(n))
                    due = a, d, self.y[i] == lo
                continue
            d = wy.degree(h)
            _need(len(h) == 2 and d > 0, "该位置应直接取正次自由地址")
            if kids:
                m = kids[0]
                sub = []
                pending = None
                rem = kids
                if self.y[m] > self.y[i] + 1:
                    _need(
                        self.y[m] == 2 * self.y[i] - self.y[q] - 1 and self.ch[m],
                        "次列的数值或子树不合法",
                    )
                    sub, pending = self.run(m, {**anchors, q: d})
                    rem = kids[1:]
                for a in rem:
                    _need(self.y[a] == self.y[i] + 1, "主列上另有不合要求的子树")
                    lower, pending = self.run(a, anchors)
                    sub.append([0, lower])
                    self.count(1)
            if due and due[0] == q:
                if d < due[1]:
                    _need(due[2] and f, "降次时前一枚标志应在区间左端")
                    tail = f[-1]
                    while tail[1]:
                        tail = tail[1][-1]
                    tail[0] = d
                    if kids and self._rewrite(f, sub, d):
                        f, due = sub, pending
                        continue
                else:
                    _need(d == due[1], "末标次数逆转")
                due = None
                if not kids:
                    continue
            self.count(1)
            if kids:
                f.append([d, sub])
                due = pending
            else:
                f.append([d, ()])
                due = None
        return f, due

    def result(self):
        y = self.y
        _need(y[:2] == (1, 2), "原始入口应为 1,2")
        roots = []
        for i in self.ch[0]:
            sub, due = self.run(i, {})
            _need(due is None, "这一分支仍有未闭合的标志")
            if i == 1 and len(y) > 2 and y[2] > 3:
                roots.extend(sub)
            else:
                self.count(1)
                roots.append([0, sub])

        def pure(nodes):
            return tuple(Node(d, pure(t)) for d, t in nodes)

        return assemble(pure(roots))


def _candidates(part):
    if part[1] == 2:
        yield part
        return

    def restore(t):
        yield t
        # 同一底根下的后一份复制若带有真裸孩子，标准化会删去前份。
        # 第一处 3 给出了那一份的末界。先补回一份，再做整词核验。
        i = next((j for j in range(2, len(t)) if t[j] <= 3), None)
        if i is not None and i > 2 and t[i] == 3:
            yield t[:i] + t[1:]

    if 2 in part[2:]:
        yield from restore((1,) + part[part.index(2, 2) :])
    yield from restore(thin(part))


def _one(part, max_nodes):
    if part == (1,):
        return ((),)
    for raw_y in _candidates(part):
        try:
            b = _Reader(raw_y, max_nodes).result()
            if _code(b, None) == part:
                return b
        except (Outside, Inconsistent, ValueError):
            continue
    raise Outside("无法把输入识别为单槽混合树的树码")


def predict(y, *, check=True, max_nodes=None):
    """直接识别并回代。拒绝树族外输入，无须先尝试每个 BT 前缀。"""
    y = tuple(y)
    out = []
    for part in blocks.split_y(y, check=check):
        b = _one(part, max_nodes)
        out.append(b)
    forest = blocks.pack_bt(out)
    if check and not bt_standard(forest):
        raise Outside("所得父表不是目标初段的标准项")
    return forest


def invert(b, *, check=True, max_columns=None):
    """直接编写 Y 词。默认独立回读及原生标准性检验。"""
    b = tuple(b)
    y = blocks.pack_y(_code(t, max_columns) for t in blocks.split_bt(b, check=check))
    if check:
        if not wy.standard(y):
            raise Inconsistent("混合次数树的输出不是 Y 标准项")
        if predict(y, check=False) != b:
            raise Inconsistent("纯树码回读失败")
    return y

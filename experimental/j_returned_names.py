"""末笔的双宿主复制前面整行旧名。见 j_returned_names.md。"""

from dataclasses import dataclass
from functools import lru_cache
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _copy, bt_step

from . import j_branching_names as names
from . import j_nested_names as nested
from . import j_open_lists as lists
from . import j_open_trees as trees
from .j_exterior import _mixed, _path
from .j_prices import _decode
from .reverse_open import _need


def _head(t):
    x = len(t) - 1
    _need(x >= 1 and all(len(c) == 1 for c in t[1:]) and not t[0], "只处理单根单槽树")
    p, h = t[-1][0]
    _need(
        len(h) == 1 and len(h[0]) >= 3 and h[0][0] == (x, ()),
        "最外附高需单列、至少两枚旧名",
    )
    row = h[0]
    _need(all(q < x for q, _ in row[1:]), "旧名必须都早于宿主")
    return x, p, row


def _replace(t, h):
    _, p, c = _head(t)
    return t[:-1] + (((p, (c[:-1] + ((c[-1][0], h),),)),),)


def unroll(t, n):
    """直接写第 n 支。要求 t 的末笔内高恰为一个双宿主。"""
    _need(type(n) is int and n >= 0, "份数须为非负整数")
    x, _, c = _head(t)
    _need(c[-1][1] == (((x + 1, ()),) * 2,), "末旧名不是一枚双宿主价")
    core = (c[:-1] + ((c[-1][0], ()),),)
    h = ()
    for i in range(n, 0, -1):
        row = _copy(core, x, i)[0]
        h = (row[:-1] + ((row[-1][0], h),),)
    return _replace(t, h)


def recover(b):
    """从正份的标准表反读上端和份数。若反读上端不是标准表则拒绝。"""
    x, _, row = _head(b)
    t = _replace(b, (((x + 1, ()),) * 2,))
    h = row[-1][1]
    n = 0
    while h:
        _need(len(h) == 1 and h[0], "末路不只一列")
        n += 1
        h = h[0][-1][1]
    _need(n and unroll(t, n) == b and bt_standard(t), "未找到相符的标准上端")
    return t, n


class _Trace(names._Stack):
    def _take(self, i, prior, final):
        self.cutpoint = prior, self.W[-1][-1][0], self.lower.get(len(self.frames))
        return super()._take(i, prior, final)

    def _end(self, i, s, first):
        _need(s == inf and not first, "缺少末双宿主")
        prior, mark, was_low = self.cutpoint
        # 末名是在一枚更早的、只收过裸名的旧位置上进入，故不能就此开一笔正价。
        h, j = self.W[-1][-1]
        a = wy.root(h)
        if (
            len(h) == 2
            and not wy.degree(h)
            and a < j
            and a in self.history[i]
            and a not in self.masks[i]
        ):
            self.masks[i][a] = (0, -1)
        # 试开下一层，它的首个名字就是原来第一枚旧名。
        a, g = names.many._choose(self, i, (1, self.lead + 1 + max(self.book)), False)
        if g == names.unary._at(a, 1) and names._role(self.W, len(self.W) - 1, a) > 1:
            names.rec._advance(self, a, 1, inf)
        else:
            if g > self.W[-1][-1][0]:
                nested._lift(self.W, g)
            names._direct(self.W, len(self.W) - 1, g)
        x = len(self.W) - 2
        p = getattr(self, "pivot", -1)
        if p < 0 or self.W[p][-1][0] != self.W[x][-1][0]:
            p = x
        raw = _mixed(self.W, p)
        self.W = self.W[:-3]
        # 探测时可以在旧事件之间插入新地址，故按地址而非项数裁剪。
        self.W[-1] = tuple((h, j) for h, j in self.W[-1] if h <= mark)
        _need(self.W[-1] and self.W[-1][-1][0] == mark, "旧名分界在探测后丢失")
        if was_low:
            self.lower[len(self.frames)] = True
        self._take(i, prior, True)
        return raw, _decode(self.W), p


def _trace(t):
    x, p, row = _head(t)
    path = _path(t)
    fields = names._parse(x, (row,), path)
    q = fields[0][0]
    head = t[:-1] + (((p, trees.height(x, 1, q)),),)
    bare = fields[0][1] is None
    if bare:
        top = max(trees.key(j, c[0][1])[2] for j, c in enumerate(head[1:], 1)) + ((),)
        state = _Trace(trees._build(lists._term(head, (top,)), lists._Capture))
    else:
        state = _Trace(nested._start(head))
    state.lead = path.index(q)
    state.ids = path
    return state.sequence(fields, first_bare=bare)


@dataclass(frozen=True)
class Entry:
    t: tuple
    raw: tuple
    p: int
    reduction: int

    @property
    def width(self):
        return len(self.raw) - 1 - self.p

    @property
    def gap(self):
        return self.raw[-1] - 1 - self.raw[self.p]

    def branch(self, n):
        _need(type(n) is int and n >= 0, "份数须为非负整数")
        return self.raw[:-1] + tuple(
            z + i * self.gap for i in range(1, n + 1) for z in self.raw[self.p : -1]
        )

    def word(self, n):
        _need(type(n) is int and n > 0, "这里只反读正份")
        w = self.branch(n)
        return w[:-3] + (w[-3] - self.reduction,)

    def compare(self, n):
        w = self.word(n)
        a, b = self.branch(n - 1), self.branch(n)
        _need(
            a == wy.step(self.raw, n - 1, check=False)
            and b == wy.step(self.raw, n, check=False),
            "平移算式不符",
        )
        g = unroll(self.t, n)
        _need(
            bt_standard(g) and g == bt_step(self.t, n) and recover(g) == (self.t, n),
            "BT 展开不符",
        )
        left, mid, right = map(normalize, (a, w, b))
        _need(left < mid < right, "相邻真支未包夹")
        return g, left, mid, right

    def predict(self, y):
        """已知上端时，用相邻真支定位，再回写检验。"""
        y = tuple(y)
        _need(
            wy.standard(y) and normalize(self.raw[:-1]) < y < normalize(self.raw),
            "词不在本次查找区间",
        )
        left, right = 0, 1
        while normalize(self.branch(right)) < y:
            left, right = right, 2 * right
        while left + 1 < right:
            m = (left + right) // 2
            if normalize(self.branch(m)) < y:
                left = m
            else:
                right = m
        _need(normalize(self.word(right)) == y, "不在这列正份的像内")
        return unroll(self.t, right)


@lru_cache(maxsize=2048)
def certify(t):
    _need(bt_standard(t), "上端须为真标准表")
    unroll(t, 0)
    u, v, p = _trace(t)
    x = len(u) - 4
    _need(
        0 < p <= x and len(v) == x + 1 and v[:-1] == u[:x] and v[-1] <= u[x],
        "裁剪所得的终结点不在原列以下",
    )
    A, e, a = wy.cut(u, check=False)
    ell = wy.extend((), 0, 0)
    _need(
        a == p and e[:p] == A[p] and e[p] == ell and max(e[p:]) == ell,
        "接缝没有只保留最低行",
    )
    _need(
        all(c[p] for c in A[p + 1 : -1])
        and (p == x or wy.encode(v, check=False)[-1][p]),
        "复制区中有点脱离实锚",
    )
    _need(u[-1] - 1 > u[p] and normalize(u) == names.invert(t), "试开没有恢复上端")
    return Entry(t, u, p, u[x] - v[-1])


def invert(b):
    """从带有完整回抄的 BT 正份，直接得其 Y 候选。"""
    t, n = recover(b)
    return normalize(certify(t).word(n))

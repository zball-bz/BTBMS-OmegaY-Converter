"""在任意深度的末笔，反读最后整列的重复。见 j_returned_names.md 第五节。"""

from functools import lru_cache
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step

from . import j_crossing_names as names
from . import j_nested_names as nested
from . import j_open_lists as lists
from . import j_open_trees as trees
from . import j_returned_names as direct
from .j_exterior import _path
from .reverse_open import _need


def route(t):
    """每层将最后费用留空，得到与真实号无关的旧名头。"""
    _need(len(t) > 1 and not t[0] and all(len(c) == 1 for c in t[1:]), "需单根单槽输入")
    node = names._parse(len(t) - 1, t[-1][0][1], _path(t))
    stack = []
    while isinstance(node, tuple):
        stack.append(node[:-1] + ((node[-1][0], None),))
        node = node[-1][1]
    _need(stack and len(stack[-1]) >= 2, "直接宿主须有多枚旧名")
    return stack, node


def pack(t, stack, node):
    for head in reversed(stack):
        node = head[:-1] + ((head[-1][0], node),)
    return t[:-1] + (((t[-1][0][0], names.emit(len(t) - 1, node)),),)


def unroll(t, n):
    """只重复最深一枚带多名的头，保持外层原样。"""
    _need(type(n) is int and n >= 0, "份数须非负整数")
    stack, kind = route(t)
    _need(kind == inf, "末价不是双宿主")
    return pack(t, stack + stack[-1:] * n, None)


def recover(g):
    """用末路相同头的最长连续段恢复唯一上端。"""
    stack, kind = route(g)
    _need(kind is None, "末名不是裸名")
    l = len(stack)
    while l >= 2 and stack[l - 1] == stack[l - 2]:
        l -= 1
    n = len(stack) - l
    _need(n >= 1, "末路无重复")
    t = pack(g, stack[:l], inf)
    _need(bt_standard(t) and unroll(t, n) == g, "复原的上端不标准")
    return t, n


class _Trace(direct._Trace, names._Stack):
    """用回到较晚名的付款器进入最高层，最后一笔用有限入口计算。"""

    def sequence(self, entries, **kwargs):
        old = getattr(self, "lead", None)
        self.lead = self.ids.index(entries[0][0])
        try:
            return super().sequence(entries, **kwargs)
        finally:
            self.lead = old


def _trace(t):
    x = len(t) - 1
    p, h = t[-1][0]
    path = _path(t)
    fields = names._parse(x, h, path)
    q = fields[0][0]
    head = t[:-1] + (((p, trees.height(x, 1, q)),),)
    bare = fields[0][1] is None
    if bare:
        top = max(trees.key(j, c[0][1])[2] for j, c in enumerate(head[1:], 1)) + ((),)
        state = _Trace(trees._build(lists._term(head, (top,)), lists._Capture))
    else:
        state = _Trace(nested._start(head))
    state.ids = path
    return state.sequence(fields, first_bare=bare)


class Entry(direct.Entry):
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
